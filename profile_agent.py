"""
profile_agent.py

build_profile(parsed: ParsedResume) -> CandidateProfile
Rule-based (no LLM call) — fast, free, deterministic.
"""

import re
from schemas import ParsedResume, CandidateProfile

DOMAIN_KEYWORDS = {
    "backend/infrastructure": ["backend", "python", "java", "golang", "node", "postgresql",
                                "aws", "docker", "kubernetes", "api", "microservices"],
    "frontend": ["frontend", "react", "vue", "angular", "javascript", "typescript", "css", "html"],
    "fullstack": ["fullstack", "full stack", "full-stack", "mern", "mean", "django", "flask"],
    "data_science/ai": ["data science", "machine learning", "deep learning", "ai", "ml",
                         "pandas", "pytorch", "tensorflow", "nlp", "llm"],
    "devops/cloud": ["devops", "cloud", "terraform", "ansible", "ci/cd", "jenkins", "azure", "gcp"],
    "mobile": ["mobile", "android", "ios", "flutter", "react native", "swift", "kotlin"],
}

CANONICAL_SKILL_MAP = {
    "js": "JavaScript", "javascript": "JavaScript", "ts": "TypeScript", "typescript": "TypeScript",
    "py": "Python", "python": "Python", "react.js": "React", "reactjs": "React", "react": "React",
    "node.js": "Node.js", "nodejs": "Node.js", "node": "Node.js",
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL",
    "k8s": "Kubernetes", "kubernetes": "Kubernetes",
    "aws": "AWS", "gcp": "GCP", "azure": "Azure", "docker": "Docker",
}


def clean_and_canonicalize_skills(skills: list[str]) -> list[str]:
    cleaned, seen = [], set()
    for skill in skills:
        if not skill or not isinstance(skill, str):
            continue
        for sub in re.split(r"[,/;|]", skill):
            s = sub.strip()
            if not s:
                continue
            canonical = CANONICAL_SKILL_MAP.get(s.lower(), s)
            if canonical.lower() not in seen:
                seen.add(canonical.lower())
                cleaned.append(canonical)
    return cleaned


def determine_seniority(years: float, title: str) -> str:
    t = (title or "").lower()
    if any(kw in t for kw in ["principal", "staff", "architect"]):
        return "principal/lead"
    if any(kw in t for kw in ["lead", "head of", "director", "manager"]):
        return "lead"
    if any(kw in t for kw in ["senior", "sr."]):
        return "senior"
    if years >= 8:
        return "principal/lead"
    if years >= 6:
        return "senior"
    if years >= 3:
        return "mid"
    if years > 0:
        return "junior"
    return "entry"


def determine_domain(skills: list[str], title: str, raw_text: str) -> str:
    title_s, skills_s, corpus_s = (title or "").lower(), " ".join(s.lower() for s in skills), (raw_text or "").lower()
    if "fullstack" in title_s or "full-stack" in title_s or "full stack" in title_s:
        return "fullstack"
    scores = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = 0
        for kw in keywords:
            pattern = r"\b" + re.escape(kw) + r"\b"
            score += 3 * bool(re.search(pattern, title_s))
            score += 2 * bool(re.search(pattern, skills_s))
            score += 1 * bool(re.search(pattern, corpus_s))
        scores[domain] = score
    best = max(scores, key=scores.get) if scores else "general_software"
    return best if scores.get(best, 0) > 0 else "general_software"


def extract_primary_title(experience: list[dict], raw_text: str) -> str:
    if experience and isinstance(experience[0], dict) and experience[0].get("title"):
        return experience[0]["title"].strip()
    match = re.search(
        r"(Senior|Junior|Lead|Principal|Staff)?\s*(Backend|Frontend|Fullstack|Data|DevOps|Software|Cloud|Mobile)?\s*(Engineer|Developer|Architect|Scientist)",
        raw_text or "", re.IGNORECASE,
    )
    return match.group(0).strip() if match else "Software Engineer"


def build_profile(parsed: ParsedResume) -> CandidateProfile:
    experience = parsed.get("experience", [])
    raw_text = parsed.get("raw_text", "")

    total_years = sum(
        exp.get("years", 0) for exp in experience
        if isinstance(exp, dict) and isinstance(exp.get("years"), (int, float))
    )

    key_skills = clean_and_canonicalize_skills(parsed.get("skills", []))
    title = extract_primary_title(experience, raw_text)

    return {
        "title": title,
        "seniority": determine_seniority(total_years, title),
        "domain": determine_domain(key_skills, title, raw_text),
        "key_skills": key_skills,
    }