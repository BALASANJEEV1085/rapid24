# schemas.py
from typing import TypedDict

class ParsedResume(TypedDict):
    raw_text: str
    skills: list[str]
    experience: list[dict]
    education: list[dict]

class CandidateProfile(TypedDict):
    title: str
    seniority: str
    domain: str
    key_skills: list[str]

class JobListing(TypedDict):
    job_id: str
    title: str
    company: str
    location: str
    required_skills: list[str]
    description: str
    link: str

class RankedResult(TypedDict):
    jobs: list[JobListing]
    scores: dict[str, float]

class PipelineState(TypedDict, total=False):
    file_path: str
    parsed: ParsedResume
    profile: CandidateProfile
    jobs: list[JobListing]
    result: RankedResult

