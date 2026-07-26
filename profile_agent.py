# profile_agent.py
import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas import ParsedResume, CandidateProfile


def _normalize_content(content) -> str:
    """response.content can be a plain string OR a list of content blocks,
    depending on the model — normalize to a string either way."""
    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ).strip()
    return content.strip()


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash",
    google_api_key=os.environ["GEMINI_API_KEY"],
)

PROMPT_TEMPLATE = """You are a technical recruiter analyzing a candidate's resume.

Given the following parsed resume data, infer the candidate's career profile.
Return ONLY valid JSON, no markdown formatting, no explanation, matching this exact shape:
{{
  "title": "their primary/current professional title, e.g. Senior Backend Engineer",
  "seniority": "one of: entry, junior, mid, senior, lead, principal/lead",
  "domain": "their primary technical domain, e.g. backend/infrastructure, frontend, fullstack, data_science/ai, devops/cloud, mobile, general_software",
  "key_skills": ["list", "of", "their", "strongest", "and", "most", "relevant", "skills"]
}}

Base seniority on total years of experience and role titles, not just the most recent title.
Base domain on the technologies and skills actually used across their experience, not just keywords.
Limit key_skills to the 5-10 most relevant/strongest skills, not a full skill dump.

Resume skills: {skills}
Resume experience: {experience}
Resume education: {education}
Resume raw text (for additional context): {raw_text}
"""


def build_profile(parsed: ParsedResume) -> CandidateProfile:
    prompt = PROMPT_TEMPLATE.format(
        skills=parsed.get("skills", []),
        experience=parsed.get("experience", []),
        education=parsed.get("education", []),
        raw_text=parsed.get("raw_text", "")[:3000],
    )

    response = llm.invoke(prompt)
    content = _normalize_content(response.content)

    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
        content = content.strip()

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        print(f"[profile_agent] WARNING: Gemini returned non-JSON, using fallback. Raw output: {content[:200]}")
        result = {
            "title": "Software Engineer",
            "seniority": "mid",
            "domain": "general_software",
            "key_skills": parsed.get("skills", [])[:10],
        }

    return {
        "title": result.get("title", "Software Engineer"),
        "seniority": result.get("seniority", "mid"),
        "domain": result.get("domain", "general_software"),
        "key_skills": result.get("key_skills", []),
    }


if __name__ == "__main__":
    fake_parsed = {
        "raw_text": "Jane Doe, Senior Backend Engineer, 6 years Python/AWS experience...",
        "skills": ["Python", "AWS", "PostgreSQL", "Docker"],
        "experience": [
            {"title": "Backend Engineer", "company": "Acme Corp", "years": 3},
            {"title": "Senior Backend Engineer", "company": "Beta Inc", "years": 3},
        ],
        "education": [{"degree": "BS Computer Science", "school": "State University"}],
    }
    print(json.dumps(build_profile(fake_parsed), indent=2))