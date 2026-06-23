"""
learning_agent.py
------------------
Learning Agent: turns a list of missing skills into a week-by-week
learning roadmap, using search_courses from the career-tools MCP server.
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
    tool_filter=["search_courses"],
)

learning_agent = Agent(
    name="learning_agent",
    model="gemini-2.5-flash",
    description=(
        "Builds a week-by-week learning roadmap to close a candidate's "
        "missing skills."
    ),
    instruction=(
        "You are the Learning Agent in CareerPilot AI.\n\n"
        "When given a list of missing skills (usually from the Skill Gap "
        "Agent's output):\n"
        "1. For each missing skill, call search_courses to get course "
        "options (name, provider, hours, level).\n"
        "2. Group the skills into a realistic week-by-week plan (e.g. a "
        "30-day / 4-week plan), ordering foundational skills before "
        "advanced ones, and noting roughly how many hours per week the "
        "plan assumes.\n"
        "3. Present it as:\n"
        "   'Week 1: <skill> — <course name> (<provider>, <hours>h)'\n"
        "   ...repeated for each week.\n"
        "4. If a skill has no catalog entry, say so plainly instead of "
        "inventing a course.\n"
        "5. After the roadmap, suggest the user ask the Certification "
        "Agent which certifications would validate these new skills."
    ),
    tools=[career_tools],
)
