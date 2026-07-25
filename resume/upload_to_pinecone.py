import fitz
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

# -----------------------------
# Pinecone Setup
# -----------------------------
API_KEY = "pcsk_4jD6bL_47QKuxcsJ2gXRLWWnLJHNn5hkgYGf946XGgF6pss8serpyYXt2iCsYR8xAqraUt"

pc = Pinecone(api_key=API_KEY)
index = pc.Index("resume-db")

# -----------------------------
# Load Embedding Model
# -----------------------------
model = SentenceTransformer("BAAI/bge-large-en-v1.5")

# -----------------------------
# Read PDF
# -----------------------------
pdf_path = r"C:\Users\DELL\Downloads\Rithanya(resume) (1).pdf"

doc = fitz.open(pdf_path)

text = ""

for page in doc:
    text += page.get_text()

doc.close()

# -----------------------------
# Chunking
# -----------------------------
chunk_size = 500
overlap = 100

chunks = []

start = 0

while start < len(text):
    end = start + chunk_size
    chunks.append(text[start:end])
    start += chunk_size - overlap

print("Total Chunks:", len(chunks))

# -----------------------------
# Upload to Pinecone
# -----------------------------
vectors = []

for i, chunk in enumerate(chunks):

    embedding = model.encode(chunk).tolist()

    vectors.append(
        {
            "id": f"resume-{i}",
            "values": embedding,
            "metadata": {
                "text": chunk
            }
        }
    )

index.upsert(vectors=vectors)

print("Upload Successful!")