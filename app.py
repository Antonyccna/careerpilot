"""
app.py
------
CareerPilot AI — Streamlit front-end.

Flow:
  1. User uploads a resume (PDF or .txt) or pastes resume text.
  2. The file is validated (type/size) and PII-redacted *before* anything
     is sent to the LLM (see security/sanitize.py).
  3. A chat interface lets the user talk to the Orchestrator Agent, which
     routes to the right specialist sub-agent (Resume, Skill Gap,
     Learning, Certification, Interview).

Run:
    streamlit run app.py

Requires GOOGLE_API_KEY (Gemini) set in your environment or a .env file
(see .env.example).
"""

import asyncio
import uuid

import streamlit as st
from dotenv import load_dotenv
from google.genai import types

from agents.certification_agent import certification_agent
from agents.interview_agent import interview_agent
from agents.learning_agent import learning_agent
from agents.resume_agent import resume_agent
from agents.skill_gap_agent import skill_gap_agent
from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from security.sanitize import UploadValidationError, validate_upload

load_dotenv()

APP_NAME = "careerpilot-ai"
USER_ID = "demo-user"

st.set_page_config(page_title="CareerPilot AI", page_icon="🧭", layout="centered")
st.title("🧭 CareerPilot AI")
st.caption("A multi-agent career mentor — resume analysis, skill gaps, learning plans, certifications, and interview prep.")


# ---------------------------------------------------------------------------
# Orchestrator Agent (root agent)
# ---------------------------------------------------------------------------
# This is the entry point of the multi-agent system. It does not do any
# career-mentoring work itself — it routes each user turn to the right
# specialist sub-agent, using ADK's built-in LLM-based sub-agent transfer.
#
#                         User
#                           |
#                           v
#                  Orchestrator Agent
#                           |
#         ------------------------------------------
#         |          |            |            |
#         v          v            v            v
#    Resume     Skill Gap     Learning     Interview
#    Agent       Agent         Agent         Agent
#                    |
#                    v
#             Certification Agent
#
# IMPORTANT: Streamlit reruns this whole script top-to-bottom on every user
# interaction (file upload, chat message, etc). If we built the Agent at
# module level, it would be reconstructed every rerun and try to re-attach
# the already-parented sub-agent objects to a brand new orchestrator, which
# ADK rejects ("already has a parent agent"). @st.cache_resource ensures
# this only runs once per session.
@st.cache_resource
def build_root_agent() -> Agent:
    return Agent(
        name="careerpilot_orchestrator",
        model="gemini-2.5-flash",
        description="Routes career-mentoring requests to the right specialist agent.",
        instruction=(
            "You are CareerPilot AI, a multi-agent career mentor. You have five "
            "specialists available as sub-agents:\n"
            "- resume_agent: extracts skills/experience from an uploaded resume.\n"
            "- skill_gap_agent: compares the candidate's skills to a target "
            "job and reports a match score + missing skills.\n"
            "- learning_agent: builds a week-by-week learning roadmap for "
            "missing skills.\n"
            "- certification_agent: recommends certifications for a target "
            "role.\n"
            "- interview_agent: runs mock interview Q&A with feedback.\n\n"
            "Routing rules:\n"
            "1. If the user has just uploaded/pasted a resume, or asks 'what "
            "skills do I have', transfer to resume_agent.\n"
            "2. If the user names a target job/role and wants to know their "
            "fit, transfer to skill_gap_agent.\n"
            "3. If the user wants a study plan, course recommendations, or "
            "asks 'how do I learn X', transfer to learning_agent.\n"
            "4. If the user asks about certifications, transfer to "
            "certification_agent.\n"
            "5. If the user wants to practice interview questions, transfer "
            "to interview_agent.\n"
            "6. If the user's request is ambiguous or this is their first "
            "message, briefly introduce CareerPilot AI's five capabilities "
            "and ask what they'd like to start with — don't guess.\n\n"
            "Always let the specialist agent's response come back to the "
            "user verbatim; do not summarize or rewrite their output."
        ),
        sub_agents=[
            resume_agent,
            skill_gap_agent,
            learning_agent,
            certification_agent,
            interview_agent,
        ],
    )


# ---------------------------------------------------------------------------
# Session / runner setup (cached so we don't rebuild agents on every rerun)
# ---------------------------------------------------------------------------
@st.cache_resource
def get_runner() -> InMemoryRunner:
    return InMemoryRunner(agent=build_root_agent(), app_name=APP_NAME)


def run_async(coro):
    """Run an async coroutine from inside Streamlit's sync execution model."""
    return asyncio.run(coro)


async def ensure_session(runner: InMemoryRunner, session_id: str) -> None:
    existing = await runner.session_service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=session_id
    )
    if existing is None:
        await runner.session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )


async def send_message(runner: InMemoryRunner, session_id: str, text: str) -> str:
    await ensure_session(runner, session_id)
    new_message = types.Content(role="user", parts=[types.Part(text=text)])

    final_text_chunks = []
    async for event in runner.run_async(
        user_id=USER_ID, session_id=session_id, new_message=new_message
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    final_text_chunks.append(part.text)
    return "\n".join(final_text_chunks).strip()


runner = get_runner()

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []  # list[{"role": "user"|"assistant", "content": str}]

# ---------------------------------------------------------------------------
# Resume upload (validated + PII-redacted before it touches the agent)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("📄 Upload your resume")
    uploaded_file = st.file_uploader("PDF or .txt", type=["pdf", "txt"])

    if uploaded_file is not None and st.button("Analyze resume"):
        raw_bytes = uploaded_file.getvalue()
        try:
            validate_upload(uploaded_file.name, raw_bytes)
        except UploadValidationError as e:
            st.error(f"Upload rejected: {e}")
        else:
            if uploaded_file.name.lower().endswith(".pdf"):
                from pypdf import PdfReader
                import io

                reader = PdfReader(io.BytesIO(raw_bytes))
                resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            else:
                resume_text = raw_bytes.decode("utf-8", errors="ignore")

            prompt = (
                "Here is my resume text, please extract my skills and "
                f"experience summary:\n\n{resume_text}"
            )
            st.session_state.messages.append({"role": "user", "content": "📄 Uploaded resume for analysis."})
            with st.spinner("Resume Agent is reading your resume..."):
                reply = run_async(send_message(runner, st.session_state.session_id, prompt))
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.rerun()

    st.divider()
    st.caption(
        "🔒 Security note: emails, phone numbers, and street addresses are "
        "redacted from your resume text before it's sent to the model. "
        "Files are capped at 5MB and only PDF/.txt are accepted."
    )

# ---------------------------------------------------------------------------
# Chat interface
# ---------------------------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input(
    "Ask about skill gaps, learning plans, certifications, or practice an interview..."
)
if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("CareerPilot AI is thinking..."):
            reply = run_async(send_message(runner, st.session_state.session_id, user_input))
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})