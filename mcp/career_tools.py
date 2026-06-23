"""
career_tools.py
----------------
A standalone MCP (Model Context Protocol) server that exposes "career tools"
as callable tools over stdio. This is the MCP Server required by the
CareerPilot AI architecture.

Why a separate MCP server (instead of plain Python functions)?
  - It decouples "career data access" from the agents themselves, so the
    same tools could be reused by other agents, other apps, or even other
    LLM providers — that's the whole point of MCP.
  - It can be swapped later for a server that calls real job boards /
    course APIs without touching any agent code.

Run standalone for debugging:
    python mcp/career_tools.py

Agents talk to this server over stdio via google.adk's McpToolset
(see agents/skill_gap_agent.py, agents/learning_agent.py,
agents/certification_agent.py).
"""

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DATA_DIR = Path(__file__).parent.parent / "data"

mcp = FastMCP(
    name="career-tools",
    instructions="Tools for looking up role requirements, course recommendations, "
    "and certifications to support a career-mentoring agent.",
)


def _load(filename: str) -> dict:
    with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def get_role_requirements(job_title: str) -> dict:
    """Look up the required and nice-to-have skills for a target job title.

    Args:
        job_title: The target role, e.g. "SOC Analyst", "Data Analyst".

    Returns:
        A dict with the matched role title, required_skills, and
        nice_to_have skills. If no exact match is found, returns the
        closest available roles so the caller can ask the user to clarify.
    """
    roles = _load("roles.json")
    key = job_title.strip().lower()
    if key in roles:
        return {"matched": True, **roles[key]}
    return {
        "matched": False,
        "message": f"No exact match for '{job_title}'.",
        "available_roles": [r["title"] for r in roles.values()],
    }


@mcp.tool()
def search_courses(skill: str) -> dict:
    """Find learning resources / courses for a specific missing skill.

    Args:
        skill: The skill to learn, e.g. "Splunk", "SQL", "React".

    Returns:
        A dict with the skill and a list of course options (name, provider,
        estimated hours, level).
    """
    courses = _load("courses.json")
    key = next((k for k in courses if k.lower() == skill.strip().lower()), None)
    if key is None:
        return {"skill": skill, "courses": [], "message": "No catalog entry for this skill yet."}
    return {"skill": key, "courses": courses[key]}


@mcp.tool()
def get_certifications(job_title: str) -> dict:
    """Recommend certifications relevant to a target job title.

    Args:
        job_title: The target role, e.g. "SOC Analyst".

    Returns:
        A dict with the matched role and a list of certifications
        (name, issuer, cost_usd, duration_weeks).
    """
    certs = _load("certifications.json")
    key = job_title.strip().lower()
    if key in certs:
        return {"matched": True, "job_title": job_title, "certifications": certs[key]}
    return {"matched": False, "job_title": job_title, "certifications": []}


@mcp.tool()
def estimate_skill_match(candidate_skills: list[str], job_title: str) -> dict:
    """Compute a percentage skill-match score between a candidate and a role.

    Args:
        candidate_skills: List of skills extracted from the candidate's resume.
        job_title: The target role to compare against.

    Returns:
        A dict with match_score (0-100), matched_skills, and missing_skills.
    """
    roles = _load("roles.json")
    key = job_title.strip().lower()
    role = roles.get(key)
    if role is None:
        return {"matched": False, "message": f"Unknown role '{job_title}'."}

    required = set(s.lower() for s in role["required_skills"])
    have = set(s.lower() for s in candidate_skills)

    matched = sorted(s for s in role["required_skills"] if s.lower() in have)
    missing = sorted(s for s in role["required_skills"] if s.lower() not in have)
    score = round(100 * len(matched) / max(len(required), 1))

    return {
        "matched": True,
        "job_title": role["title"],
        "match_score": score,
        "matched_skills": matched,
        "missing_skills": missing,
    }


if __name__ == "__main__":
    # Runs the MCP server over stdio so an ADK agent (or any MCP client)
    # can launch it as a subprocess and call these tools.
    mcp.run(transport="stdio")
