from langgraph.graph import StateGraph, END
from schemas import PipelineState
from stubs import parse_resume, build_profile, search_jobs, rank_jobs
# later, one at a time, swap the line above for:
# from parser import parse_resume
# from profile_agent import build_profile
# from job_search_agent import search_jobs
# from ranker_agent import rank_jobs

def parser_node(state: PipelineState) -> dict:
    return {"parsed": parse_resume(state["file_path"])}

def profile_node(state: PipelineState) -> dict:
    return {"profile": build_profile(state["parsed"])}

def job_search_node(state: PipelineState) -> dict:
    return {"jobs": search_jobs(state["profile"])}

def ranker_node(state: PipelineState) -> dict:
    return {"result": rank_jobs(state["profile"], state["jobs"])}

def build_graph():
    g = StateGraph(PipelineState)
    g.add_node("parser", parser_node)
    g.add_node("profile", profile_node)
    g.add_node("job_search", job_search_node)
    g.add_node("ranker", ranker_node)

    g.set_entry_point("parser")
    g.add_edge("parser", "profile")
    g.add_edge("profile", "job_search")
    g.add_edge("job_search", "ranker")
    g.add_edge("ranker", END)

    return g.compile()