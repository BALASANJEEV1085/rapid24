# parser.py
import os
import json
import fitz
import uuid
from vector_store import embed_chunks_and_store
from langchain_google_genai import ChatGoogleGenerativeAI


def _normalize_content(content) -> str:
    """response.content can be a plain string OR a list of content blocks,
    depending on the model — normalize to a string either way."""
    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ).strip()
    return content.strip()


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

    extracted = _extract_structured_fields(text)

    return {
        "raw_text": text,
        "skills": extracted["skills"],
        "experience": extracted["experience"],
        "education": extracted["education"],
        "candidate_id": candidate_id,
    }


def _extract_structured_fields(raw_text: str) -> dict:
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash",
        google_api_key=os.environ["GEMINI_API_KEY"],
    )

    prompt = f"""Extract structured data from this resume text.
Return ONLY valid JSON, no markdown formatting, no explanation, matching this exact shape:
{{
  "skills": ["skill1", "skill2"],
  "experience": [{{"title": "...", "company": "...", "years": 0}}],
  "education": [{{"degree": "...", "school": "..."}}]
}}

Resume text:
{raw_text}
"""

    response = llm.invoke(prompt)
    content = _normalize_content(response.content)

    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
        content = content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        print(f"[parser] WARNING: Gemini returned non-JSON, using empty fallback. Raw output: {content[:200]}")
        return {"skills": [], "experience": [], "education": []}


if __name__ == "__main__":
    result = parse_resume("data/sample_resume.pdf")
    print(json.dumps({k: v for k, v in result.items() if k != "raw_text"}, indent=2))