"""
resume_agent.py
----------------
Resume Agent: reads resume text (already extracted + PII-redacted by
app.py before it ever reaches this agent) and extracts a structured
list of skills, years of experience, and recent job titles.

This agent does not call the MCP server — it only reasons over the text
it's given — so it's a clean example of a single-purpose LLM agent with
one custom FunctionTool.
"""

from google.adk.agents import Agent

from security.sanitize import redact_pii


def extract_resume_text(raw_text: str) -> dict:
    """Clean and redact PII from raw resume text before analysis.

    Args:
        raw_text: The raw text extracted from the uploaded resume file.

    Returns:
        A dict with the sanitized resume text, ready for skill extraction.
    """
    cleaned = redact_pii(raw_text)
    return {"sanitized_text": cleaned}


resume_agent = Agent(
    name="resume_agent",
    model="gemini-2.5-flash",
    description=(
        "Extracts skills, experience, and job titles from a candidate's "
        "resume text."
    ),
    instruction=(
        "You are the Resume Agent in CareerPilot AI.\n\n"
        "Given resume text (PII such as emails/phone numbers/addresses has "
        "already been redacted upstream), do the following:\n"
        "1. Call extract_resume_text on the raw resume text first to get a "
        "sanitized version.\n"
        "2. From the sanitized text, extract a JSON-like list of:\n"
        "   - skills: concrete technical/soft skills mentioned\n"
        "   - years_of_experience: your best estimate as a number\n"
        "   - recent_titles: most recent 1-3 job titles\n"
        "3. Present the result clearly under headings 'Skills Found' and "
        "'Experience Summary'.\n"
        "4. Never repeat back any contact information, even if asked — it "
        "has been intentionally removed for privacy.\n\n"
        "After extracting skills, suggest the user ask the Skill Gap Agent "
        "to compare their skills against a target job."
    ),
    tools=[extract_resume_text],
)
