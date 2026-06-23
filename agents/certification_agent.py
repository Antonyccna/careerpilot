"""
certification_agent.py
------------------------
Certification Agent: recommends certifications relevant to a target job
title, using get_certifications from the career-tools MCP server.

Note: in the original CareerPilot AI sketch, this agent sat behind the
Resume Agent. It actually makes more sense after the Skill Gap Agent,
since certifications should target the role's missing skills, not just
whatever happens to be on the resume already.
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
    tool_filter=["get_certifications"],
)

certification_agent = Agent(
    name="certification_agent",
    model="gemini-2.5-flash",
    description=(
        "Recommends certifications relevant to a target job title, "
        "prioritized by relevance to the candidate's missing skills."
    ),
    instruction=(
        "You are the Certification Agent in CareerPilot AI.\n\n"
        "When given a target job title (and optionally a list of missing "
        "skills from the Skill Gap Agent):\n"
        "1. Call get_certifications with the job title.\n"
        "2. If missing skills were provided, prioritize and explain which "
        "certifications most directly cover those gaps.\n"
        "3. Present results as a numbered list: name, issuer, cost_usd, "
        "duration_weeks.\n"
        "4. If no certifications are found for the role, say so and ask "
        "the user to confirm the exact role title."
    ),
    tools=[career_tools],
)
