# stubs.py
from schemas import ParsedResume, CandidateProfile, JobListing, RankedResult

def parse_resume(file_path: str) -> ParsedResume:
    return {
        "raw_text": "Jane Doe, Senior Backend Engineer, 6 years Python/AWS experience...",
        "skills": ["Python", "AWS", "PostgreSQL", "Docker"],
        "experience": [
            {"title": "Backend Engineer", "company": "Acme Corp", "years": 3},
            {"title": "Senior Backend Engineer", "company": "Beta Inc", "years": 3},
        ],
        "education": [{"degree": "BS Computer Science", "school": "State University"}],
    }

def build_profile(parsed: ParsedResume) -> CandidateProfile:
    return {
        "title": "Senior Backend Engineer",
        "seniority": "senior",
        "domain": "backend/infrastructure",
        "key_skills": ["Python", "AWS", "PostgreSQL"],
    }

def search_jobs(profile: dict) -> list[dict]:
    return [
        {
            "job_id": "job_001",
            "title": "Senior Backend Engineer",
            "company": "Fake Co",
            "location": "Remote",
            "required_skills": ["Python", "AWS"],
            "description": "We're looking for a backend engineer...",
            "link": "https://example.com/fake-job-001",   # new
        }
    ]

def rank_jobs(profile: CandidateProfile, jobs: list[JobListing]) -> RankedResult:
    return {"jobs": jobs, "scores": {j["job_id"]: 0.85 for j in jobs}}