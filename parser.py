# parser.py
import fitz
from vector_store import embed_chunks_and_store
import uuid

def parse_resume(file_path: str) -> dict:
    doc = fitz.open(file_path)
    text = "".join(page.get_text() for page in doc)
    doc.close()

    chunk_size, overlap = 500, 100
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + chunk_size])
        start += chunk_size - overlap

    candidate_id = f"candidate_{uuid.uuid4().hex[:8]}"
    embed_chunks_and_store(chunks, candidate_id, namespace="resumes")

    return {
        "raw_text": text,
        "skills": [],       # still needs the Gemini/extraction step for structured fields
        "experience": [],
        "education": [],
        "candidate_id": candidate_id,
    }