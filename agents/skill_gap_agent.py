"""
skill_gap_agent.py
-------------------
Skill Gap Agent: takes the candidate's skills (from the Resume Agent) and a
target job title, and computes a match score + missing skills by calling
the career-tools MCP server (estimate_skill_match, get_role_requirements).
"""

import sys
from pathlib import Path

from google.adk.agents import Agent
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from mcp import StdioServerParameters  # the installed MCP SDK, NOT our local mcp/ folder

CAREER_TOOLS_SERVER = Path(__file__).parent.parent / "mcp" / "career_tools.py"

career_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(CAREER_TOOLS_SERVER)],
        ),
        timeout=15,
    ),
    # Least-privilege: this agent only gets the two tools it actually needs.
    tool_filter=["get_role_requirements", "estimate_skill_match"],
)

skill_gap_agent = Agent(
    name="skill_gap_agent",
    model="gemini-2.5-flash",
    description=(
        "Compares a candidate's current skills against a target job title "
        "and reports a match score plus missing skills."
    ),
    instruction=(
        "You are the Skill Gap Agent in CareerPilot AI.\n\n"
        "When given a candidate's skills and a target job title:\n"
        "1. Call get_role_requirements to confirm the target role exists "
        "and see its required + nice-to-have skills.\n"
        "2. Call estimate_skill_match with the candidate's skills and the "
        "job title to get a match_score, matched_skills, and "
        "missing_skills.\n"
        "3. Present the result as:\n"
        "   'Match Score: X%' followed by a checklist of matched skills "
        "(✓) and missing skills (✗).\n"
        "4. If the role isn't found, show the user the available_roles "
        "from get_role_requirements and ask them to pick one.\n"
        "5. After reporting the gap, suggest the user ask the Learning "
        "Agent for a roadmap to close the missing skills, or the "
        "Certification Agent for relevant certifications."
    ),
    tools=[career_tools],
)
