from dotenv import load_dotenv
load_dotenv()

import json
from graph import build_graph
from searchagent.job_search_agent import print_ranked_result

def main():
    app = build_graph()
    final_state = app.invoke({"file_path": "data/sample_resume.pdf"})

    # 1. Profile Agent Output
    profile = final_state.get("profile", {})
    print("\n" + "=" * 70)
    print("PROFILE AGENT OUTPUT")
    print("=" * 70)
    print(f"  title: {profile.get('title', '')}")
    print(f"  seniority: {profile.get('seniority', '')}")
    print(f"  domain: {profile.get('domain', '')}")
    print(f"  key_skills: {profile.get('key_skills', [])}")

    # 2. Job Search Agent Output
    jobs = final_state.get("jobs", [])
    print("\n" + "=" * 70)
    print("JOB SEARCH AGENT OUTPUT")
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

    # 3. Ranker Agent Output
    result = final_state.get("result", {})
    ranked_jobs = result.get("jobs", [])
    scores = result.get("scores", {})
    print("\n" + "=" * 70)
    print("RANKER AGENT OUTPUT")
    print("=" * 70)
    for i, job in enumerate(ranked_jobs, start=1):
        jid = job.get("job_id", "")
        print(f"Rank {i}:")
        print(f"  job_id: {jid}")
        print(f"  title: {job.get('title', '')}")
        print(f"  company: {job.get('company', '')}")
        print(f"  location: {job.get('location', '')}")
        print(f"  score: {scores.get(jid, 0.0)}")
        print(f"  reason: {job.get('rank_reason', '')}")
        print(f"  link: {job.get('link', '')}")
        print("-" * 70)

if __name__ == "__main__":
    main()