import fitz

pdf_path = r"C:\Users\DELL\Downloads\Rithanya(resume) (1).pdf"

doc = fitz.open(pdf_path)

text = ""

for page in doc:
    text += page.get_text()

doc.close()

# ----------------------------
# Chunking
# ----------------------------

chunk_size = 500

chunks = []

for i in range(0, len(text), chunk_size):
    chunks.append(text[i:i + chunk_size])

print(f"Total Chunks: {len(chunks)}")

for i, chunk in enumerate(chunks):
    print(f"\n------------ Chunk {i+1} ------------")
    print(chunk)