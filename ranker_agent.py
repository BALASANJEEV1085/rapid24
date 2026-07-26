"""
ranker_agent.py

rank_jobs(profile, jobs) -> RankedResult
Uses Gemini LLM to intelligently rank jobs based on title match,
skills alignment, location, seniority fit, and overall relevance.
"""

import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas import CandidateProfile, JobListing, RankedResult

TOP_K = 10

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash",
    google_api_key=os.environ["GEMINI_API_KEY"],
)

RANKING_PROMPT = """You are an expert job recruiter. Given a candidate's profile and a list of job listings,
rank the jobs from BEST match to WORST match for this candidate.

Consider ALL of the following factors when ranking:
1. **Title Match** — How closely does the job title match the candidate's current title and seniority?
2. **Skills Alignment** — How well do the candidate's key skills match what the job likely requires?
3. **Seniority Fit** — Is the job appropriate for the candidate's experience level?
4. **Domain Relevance** — Does the job fall within the candidate's primary domain?
5. **Location** — Prefer remote jobs or jobs matching candidate preference.
6. **Company Reputation** — Well-known companies get a slight boost.

## Candidate Profile
- Title: {title}
- Seniority: {seniority}
- Domain: {domain}
- Key Skills: {key_skills}

## Job Listings
{jobs_text}

## Instructions
Return ONLY valid JSON — no markdown, no explanation. Use this exact format:
{{
  "ranked": [
    {{"job_id": "job1", "score": 0.95, "reason": "one-line reason"}},
    {{"job_id": "job2", "score": 0.82, "reason": "one-line reason"}}
  ]
}}

Score each job from 0.0 (terrible match) to 1.0 (perfect match).
Order from highest score to lowest. Include ALL jobs in the ranking.
"""


def _normalize_content(content) -> str:
    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ).strip()
    return content.strip()


def rank_jobs(profile: CandidateProfile, jobs: list[JobListing], top_k: int = TOP_K) -> RankedResult:
    # Build the jobs text for the prompt
    jobs_text = ""
    for job in jobs:
        jobs_text += f"- job_id: {job['job_id']}, title: {job['title']}, company: {job['company']}, location: {job['location']}, link: {job['link']}\n"

    prompt = RANKING_PROMPT.format(
        title=profile.get("title", ""),
        seniority=profile.get("seniority", ""),
        domain=profile.get("domain", ""),
        key_skills=", ".join(profile.get("key_skills", [])),
        jobs_text=jobs_text,
    )

    response = llm.invoke(prompt)
    content = _normalize_content(response.content)

    # Strip markdown code fences if present
    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
        content = content.strip()

    try:
        result = json.loads(content)
        ranked_list = result.get("ranked", [])
    except json.JSONDecodeError:
        print(f"[ranker_agent] WARNING: Gemini returned non-JSON, using fallback. Raw: {content[:200]}")
        # Fallback: return jobs in original order with default scores
        ranked_list = [{"job_id": j["job_id"], "score": 0.5, "reason": "fallback ranking"} for j in jobs]

    # Build a map of job_id -> job for quick lookup
    job_map = {j["job_id"]: j for j in jobs}

    # Sort by score descending and limit to top_k
    ranked_list = sorted(ranked_list, key=lambda x: x.get("score", 0), reverse=True)[:top_k]

    sorted_jobs = []
    scores = {}
    for entry in ranked_list:
        jid = entry.get("job_id", "")
        if jid in job_map:
            job = job_map[jid]
            # Attach the reason to the job for display
            job["rank_reason"] = entry.get("reason", "")
            sorted_jobs.append(job)
            scores[jid] = entry.get("score", 0.0)

    return {
        "jobs": sorted_jobs,
        "scores": scores,
    }