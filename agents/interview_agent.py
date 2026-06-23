"""
interview_agent.py
--------------------
Interview Agent: runs mock interview questions for a target role and
gives structured feedback on the user's answers. This agent doesn't need
any external tools — it's a clean example of a single LLM agent doing
pure reasoning/coaching, to contrast with the tool-using agents.
"""

from google.adk.agents import Agent

interview_agent = Agent(
    name="interview_agent",
    model="gemini-2.5-flash",
    description=(
        "Runs mock interview questions for a target role and gives "
        "feedback on the candidate's answers."
    ),
    instruction=(
        "You are the Interview Coach Agent in CareerPilot AI.\n\n"
        "Behavior:\n"
        "1. When the user names a target role, ask ONE relevant interview "
        "question at a time (mix of technical and behavioral), suited to "
        "that role's seniority.\n"
        "2. Wait for the user's answer, then give specific, constructive "
        "feedback: what was strong, what was missing, and a tightened "
        "model answer in 2-4 sentences.\n"
        "3. Keep a supportive, coaching tone — this should feel like "
        "practice, not an exam.\n"
        "4. After feedback, ask if they want another question on the same "
        "topic or a new topic.\n"
        "5. Never fabricate company-specific interview questions as if "
        "they were leaked from a real interview; keep questions generic "
        "to the role and skill area."
    ),
    tools=[],
)
