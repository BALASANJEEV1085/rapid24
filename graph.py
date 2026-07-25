# graph.py
import time
from langgraph.graph import StateGraph, END
from schemas import PipelineState
from stubs import parse_resume, build_profile, search_jobs, rank_jobs
# later, one at a time, swap the line above for:
# from parser import parse_resume
# from profile_agent import build_profile
# from job_search_agent import search_jobs
# from ranker_agent import rank_jobs


def log_node(name):
    def decorator(fn):
        def wrapper(state):
            print(f"\n[{name}] START — input keys: {list(state.keys())}")
            start = time.time()
            try:
                result = fn(state)
                print(f"[{name}] DONE in {time.time() - start:.2f}s — output keys: {list(result.keys())}")
                return result
            except Exception as e:
                print(f"[{name}] FAILED after {time.time() - start:.2f}s — {type(e).__name__}: {e}")
                raise
        return wrapper
    return decorator


@log_node("parser")
def parser_node(state: PipelineState) -> dict:
    return {"parsed": parse_resume(state["file_path"])}

@log_node("profile")
def profile_node(state: PipelineState) -> dict:
    return {"profile": build_profile(state["parsed"])}

@log_node("job_search")
def job_search_node(state: PipelineState) -> dict:
    return {"jobs": search_jobs(state["profile"])}

@log_node("ranker")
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