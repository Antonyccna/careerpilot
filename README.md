# CareerPilot AI 🧭
### Multi-Agent Career Mentor for Job Seekers
**Track:** Concierge Agents

> An AI-powered career mentor that analyzes resumes, identifies skill gaps, creates learning roadmaps, recommends certifications, and prepares users for interviews — all through a coordinated team of specialist agents.

---

## Problem

Job seekers juggle five separate problems with five separate tools: writing an effective resume, understanding their skill gaps for a target role, choosing the right courses, picking certifications worth the money, and rehearsing for interviews. Most tools solve exactly one of these. CareerPilot AI combines all five into a single, conversational, multi-agent system.

## Solution

CareerPilot AI is an **Orchestrator Agent** backed by five specialist sub-agents. The orchestrator routes each user message to the right specialist based on intent — the user never needs to know which "mode" they're in, they just talk to CareerPilot AI.

## Architecture

```
                              User
                                |
                                v
                      Orchestrator Agent  (defined directly in app.py)
                  (routes by user intent)
                                |
        --------------------------------------------------
        |            |              |                |
        v            v              v                v
   Resume        Skill Gap      Learning         Interview
   Agent          Agent          Agent             Agent
                      |
                      v
              Certification Agent
     (targets the missing skills, not just the resume)
```

| Agent | Responsibility | Uses MCP tools? |
|---|---|---|
| `resume_agent` | Extracts skills/experience from resume text | No (custom redaction tool only) |
| `skill_gap_agent` | Computes match score vs. a target role | Yes |
| `learning_agent` | Builds a week-by-week roadmap | Yes |
| `certification_agent` | Recommends certifications | Yes |
| `interview_agent` | Mock interview Q&A + feedback | No (pure reasoning) |

The **Orchestrator Agent** itself lives in `app.py` rather than its own file — it's the root `Agent` with the other five passed in as `sub_agents`. ADK automatically gives it an LLM-based `transfer_to_agent` capability, so it routes each user turn based on intent.

### MCP Server

`mcp/career_tools.py` is a standalone MCP server (built with `FastMCP`, run over stdio) exposing four tools:

- `get_role_requirements(job_title)`
- `estimate_skill_match(candidate_skills, job_title)`
- `search_courses(skill)`
- `get_certifications(job_title)`

Each tool-using agent (`skill_gap_agent.py`, `learning_agent.py`, `certification_agent.py`) builds its own `McpToolset` that spawns `mcp/career_tools.py` as a subprocess over stdio, restricted to only the tools it needs (`tool_filter`) — least-privilege by design.

**Naming note:** the local `mcp/` folder shares a name with the installed `mcp` PyPI package (the official MCP SDK) that `career_tools.py` itself depends on. This works without collision because `mcp/` has **no `__init__.py`** (so Python never treats it as an importable package — it's only ever invoked by file path as a subprocess), and no code anywhere does `from mcp.career_tools import ...`. Don't add an `__init__.py` to this folder, or `import mcp` elsewhere in the project may start resolving to the local folder instead of the real SDK.

Backing data lives in `data/*.json` for a deterministic, offline-friendly demo — these are easy to swap for real job-board/course-catalog APIs without touching any agent code.

### Security Features

Resumes carry PII (name, email, phone, address). `security/sanitize.py` implements:

- **Upload validation** — only `.pdf`/`.txt`, capped at 5MB, rejected before any content is read.
- **PII redaction** — emails, phone numbers, and street addresses are stripped from resume text *before* it reaches the LLM or gets stored in session state.
- The Resume Agent is explicitly instructed to never repeat back contact info, even if asked.

(For production, swap the regex-based redaction for a dedicated PII-detection service, e.g. Google Cloud DLP.)

### Deployability

Built as a Streamlit app (`app.py`) for a one-command local run or one-click deploy to **Streamlit Community Cloud**. No infrastructure required beyond a Gemini API key.

## Course Concepts Demonstrated

| Concept | Where |
|---|---|
| ADK Multi-agent system | Orchestrator `Agent` in `app.py` + 5 sub-agents |
| MCP Server | `mcp/career_tools.py` |
| Security features | `security/sanitize.py` |
| Agent skills (resume upload) | `app.py` file upload + `resume_agent.py` |
| Deployability | Streamlit Cloud-ready `app.py` |

## Project Structure

```
careerpilot-ai/
├── app.py                       # Streamlit front-end + Orchestrator Agent
├── agents/
│   ├── resume_agent.py
│   ├── skill_gap_agent.py
│   ├── learning_agent.py
│   ├── interview_agent.py
│   └── certification_agent.py
├── mcp/
│   └── career_tools.py          # FastMCP server, 4 tools
├── security/
│   └── sanitize.py               # Upload validation + PII redaction (added — see note below)
├── data/
│   ├── roles.json
│   ├── courses.json
│   └── certifications.json
├── requirements.txt
├── README.md
└── .env
```

> **Note:** `security/` wasn't in the original folder sketch but was added since the hackathon rubric explicitly scores "Security features" — it's small (one file) and directly backs the PII-redaction behavior described above.

## Setup

1. **Clone and enter the project**
   ```bash
   git clone <your-repo-url>
   cd careerpilot-ai
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key**
   Open `.env` and replace the placeholder with your real key:
   ```
   GOOGLE_API_KEY=your-real-key-here
   ```
   `.env` is already listed in `.gitignore` — never commit your real key.

4. **Run the app**
   ```bash
   streamlit run app.py
   ```
   This opens at `http://localhost:8501`.

5. **Try it out**
   - Upload a resume (PDF or `.txt`) in the sidebar and click "Analyze resume."
   - Then chat: *"How well do I match a Data Analyst role?"*, *"Build me a learning plan for SQL and Tableau"*, *"What certifications should I get?"*, or *"Let's practice an interview for a Frontend Developer role."*

## Deploying to Streamlit Community Cloud

1. Push this repo to GitHub.
2. On [streamlit.io/cloud](https://streamlit.io/cloud), create a new app pointing at `app.py`.
3. Add `GOOGLE_API_KEY` under the app's **Secrets** settings (same key/value as `.env`).
4. Deploy — no other infrastructure needed.

## Notes for Judges

- 🚨 No API keys are committed to this repository — see `.env.example`.
- Sample data in `data/*.json` currently covers 4 roles (SOC Analyst, Data Analyst, Frontend Developer, ML Engineer); add more roles by extending these JSON files — no code changes required.
- The MCP server can be run/tested standalone: `python mcp_server/career_tools.py`.
