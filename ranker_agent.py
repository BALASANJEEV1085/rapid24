"""
ranker_agent.py

rank_jobs(profile, jobs) -> RankedResult
Combines: (a) exact skill overlap (set intersection), (b) Pinecone semantic
similarity between the candidate's profile text and each job's description.
"""

from schemas import CandidateProfile, JobListing, RankedResult
from vector_store import query_similar

TOP_K = 5
SKILL_WEIGHT = 0.4
SEMANTIC_WEIGHT = 0.6


def _skill_overlap_score(profile: CandidateProfile, job: JobListing) -> float:
    candidate_skills = {s.lower() for s in profile.get("key_skills", [])}
    required_skills = {s.lower() for s in job.get("required_skills", [])}
    if not required_skills:
        return 0.0  # job_search_agent doesn't populate this for most sites — see earlier note
    overlap = candidate_skills & required_skills
    return len(overlap) / len(required_skills)


def _semantic_score(profile: CandidateProfile, job: JobListing) -> float:
    profile_text = f"{profile['title']} {profile['domain']} {' '.join(profile['key_skills'])}"
    matches = query_similar(profile_text, namespace="jobs", top_k=20)
    for match in matches:
        if match["id"] == job["job_id"]:
            return match["score"]  # Pinecone cosine similarity, 0-1
    return 0.0


def rank_jobs(profile: CandidateProfile, jobs: list[JobListing], top_k: int = TOP_K) -> RankedResult:
    scores = {}
    for job in jobs:
        skill_score = _skill_overlap_score(profile, job)
        semantic_score = _semantic_score(profile, job)
        scores[job["job_id"]] = round(SKILL_WEIGHT * skill_score + SEMANTIC_WEIGHT * semantic_score, 4)

    sorted_jobs = sorted(jobs, key=lambda j: scores[j["job_id"]], reverse=True)[:top_k]

    return {
        "jobs": sorted_jobs,
        "scores": {j["job_id"]: scores[j["job_id"]] for j in sorted_jobs},
    }