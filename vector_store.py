"""
vector_store.py

Shared Pinecone client — used by parser.py (resumes namespace) and
job_search_agent.py (jobs namespace).
"""

import os
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
index = pc.Index(os.environ["PINECONE_INDEX"])
model = SentenceTransformer("BAAI/bge-large-en-v1.5")


def embed_and_store(text: str, id: str, namespace: str, metadata: dict = None) -> None:
    vector = model.encode(text).tolist()
    index.upsert(
        vectors=[{"id": id, "values": vector, "metadata": metadata or {}}],
        namespace=namespace,
    )


def embed_chunks_and_store(chunks: list[str], candidate_id: str, namespace: str) -> None:
    """Chunk-level version — what your script is actually doing today."""
    vectors = [
        {
            "id": f"{candidate_id}-chunk{i}",
            "values": model.encode(chunk).tolist(),
            "metadata": {"candidate_id": candidate_id, "text": chunk},
        }
        for i, chunk in enumerate(chunks)
    ]
    index.upsert(vectors=vectors, namespace=namespace)


def query_similar(text: str, namespace: str, top_k: int = 5) -> list[dict]:
    vector = model.encode(text).tolist()
    results = index.query(vector=vector, namespace=namespace, top_k=top_k, include_metadata=True)
    return results["matches"]