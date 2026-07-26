
import asyncio
import os

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

from schemas import CandidateProfile, JobListing, RankedResult
from vector_store import embed_and_store

load_dotenv()

JOBSPY_MCP_DIR = os.environ.get("JOBSPY_MCP_DIR", "./searchagent/mcp_server/jobspy-mcp-server")

# Map our seniority levels to search-term modifiers / filters JobSpy understands.
SENIORITY_SEARCH_HINTS = {
    "entry-level": "entry level",
    "junior": "junior",
    "mid": "",  # no modifier — plain title search
    "senior": "senior",
    "lead": "lead",
}

DEFAULT_SITES = ["indeed", "linkedin", "zip_recruiter", "google"]
DEFAULT_RESULTS_WANTED = 10
DEFAULT_LOCATION = "Remote"
DEFAULT_HOURS_OLD = 24 * 7  # only jobs posted within the last week


def _build_search_term(profile: CandidateProfile) -> str:
    """Combine title + seniority hint into a JobSpy search_term, avoiding
    duplication when the title already contains the seniority word."""
    hint = SENIORITY_SEARCH_HINTS.get(profile.get("seniority", ""), "")
    title = profile["title"]
    if not hint or hint.lower() in title.lower():
        return title
    return f"{hint} {title}".strip()


async def _call_jobspy_mcp(search_term: str, location: str) -> list[dict]:
    """Launch the JobSpy MCP server and call scrape_jobs_tool directly.
    Returns a list of raw parsed job dicts (see _parse_markdown_jobs)."""
    mcp_client = MultiServerMCPClient(
        {
            "jobspy": {
                "command": "uv",
                "args": ["run", "jobspy-mcp-server"],
                "cwd": JOBSPY_MCP_DIR,
                "transport": "stdio",
            }
        }
    )
    tools = await mcp_client.get_tools()
    tool_by_name = {t.name: t for t in tools}

    scrape_tool = tool_by_name.get("scrape_jobs_tool")
    if scrape_tool is None:
        raise RuntimeError(
            f"scrape_jobs_tool not found. Available tools: {list(tool_by_name)}"
        )

    raw_result = await scrape_tool.ainvoke(
        {
            "search_term": search_term,
            "location": location,
            "site_name": DEFAULT_SITES,
            "results_wanted": DEFAULT_RESULTS_WANTED,
            "job_type": "fulltime",
            "hours_old": DEFAULT_HOURS_OLD,
        }
    )

    text_chunks: list[str] = []
    if isinstance(raw_result, list):
        for block in raw_result:
            if isinstance(block, dict) and block.get("type") == "text":
                text_chunks.append(block.get("text", ""))
            elif isinstance(block, str):
                text_chunks.append(block)
    elif isinstance(raw_result, str):
        text_chunks.append(raw_result)

    full_text = "\n".join(text_chunks)
    return _parse_markdown_jobs(full_text)


def _parse_markdown_jobs(text: str) -> list[dict]:
    """
    Parse the MCP server's Markdown job summary into a list of raw dicts.
    Each job block looks like:

        ## 1. Back End Developer
        **Company:** Tata Technologies
        **Location:** Pune City, Maharashtra, India
        **Source:** Linkedin
        **Posted:** 2026-07-20
        **Apply:** https://www.linkedin.com/jobs/view/4442569798
        **Level:**

    Fields are optional/blank sometimes (e.g. Location, Level) — handled
    gracefully as empty strings.
    """
    import re

    jobs: list[dict] = []
    # Split on "## <number>. <title>" headers
    blocks = re.split(r"\n##\s+\d+\.\s+", text)
    for block in blocks[1:]:  # blocks[0] is the intro text before the first job
        lines = block.strip().splitlines()
        if not lines:
            continue
        title = lines[0].strip()

        def _field(label: str) -> str:
            m = re.search(rf"\*\*{label}:\*\*[ \t]*(.*)", block)
            return m.group(1).strip() if m else ""

        jobs.append(
            {
                "title": title,
                "company": _field("Company"),
                "location": _field("Location"),
                "source": _field("Source"),
                "posted": _field("Posted"),
                "apply_url": _field("Apply"),
                "level": _field("Level"),
            }
        )
    return jobs


def _to_job_listing(raw: dict, idx: int) -> JobListing:
    """Map a parsed job dict (from _parse_markdown_jobs) into our JobListing schema."""
    apply_url = raw.get("apply_url") or ""
    posted = raw.get("posted") or "date unknown"
    return {
        "job_id": f"job{idx + 1}",
        "title": raw.get("title") or "Unknown title",
        "company": raw.get("company") or "Unknown company",
        "location": raw.get("location") or "Unknown location",
        "required_skills": [],  # not available from this MCP server's summary output
        "description": f"Posted: {posted}",
        "link": apply_url,
    }


def _embed_job(job: JobListing) -> None:
    """Embed a job listing into Pinecone's 'jobs' namespace so
    ranker_agent.py's semantic similarity scoring has something to match
    against. Uses title + company + location as the embedded text, since
    this MCP server doesn't provide a full job description."""
    job_text = f"{job['title']} {job['company']} {job['location']}"
    embed_and_store(
        text=job_text,
        id=job["job_id"],
        namespace="jobs",
        metadata={"title": job["title"], "company": job["company"]},
    )


def search_jobs(profile: CandidateProfile) -> list[JobListing]:
    """
    Drop-in replacement for stubs.search_jobs.
    Synchronous on the outside (matches graph.py's call sites); runs the
    async MCP call underneath via asyncio.run.
    """
    search_term = _build_search_term(profile)
    location = DEFAULT_LOCATION  # swap for profile["location"] if you add that field

    raw_jobs = asyncio.run(_call_jobspy_mcp(search_term, location))

    seen = set()
    deduped = []
    for job in raw_jobs:
        title = job.get("title", "").strip().lower()
        company = job.get("company", "").strip().lower()
        identifier = f"{title}||{company}"
        if identifier not in seen and title and company:
            seen.add(identifier)
            deduped.append(job)

    # results_wanted applies per-site in JobSpy, so merged results across
    # multiple sites can exceed it — cap to the overall total we actually want.
    raw_jobs = deduped[:DEFAULT_RESULTS_WANTED]

    jobs = [_to_job_listing(job, i) for i, job in enumerate(raw_jobs)]

    for job in jobs:
        try:
            _embed_job(job)
        except Exception as e:
            # Don't let a single embedding failure break the whole search —
            # ranker_agent will just score that job 0.0 for semantic similarity.
            print(f"Warning: failed to embed job {job['job_id']}: {e}")

    return jobs


def print_ranked_result(result: RankedResult) -> None:
    """Pretty-print the pipeline's final RankedResult, one job per block."""
    jobs = result.get("jobs", [])

    if not jobs:
        print("No jobs found.")
        return

    print(f"\nFound {len(jobs)} job(s):\n")
    print("=" * 70)

    for i, job in enumerate(jobs[:10], start=1):
        print(f"Job {i}:")
        print(f"  job_id: {job.get('job_id', '')}")
        print(f"  title: {job.get('title', '')}")
        print(f"  company: {job.get('company', '')}")
        print(f"  location: {job.get('location', '')}")
        
        desc = job.get('description', '')
        posted_val = desc.replace("Posted: ", "") if desc.startswith("Posted: ") else desc
        print(f"  posted: {posted_val}")
        
        print(f"  link: {job.get('link', '')}")
        print("-" * 70)

    print()