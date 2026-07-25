from pinecone import Pinecone

pc = Pinecone(
    api_key="pcsk_4jD6bL_47QKuxcsJ2gXRLWWnLJHNn5hkgYGf946XGgF6pss8serpyYXt2iCsYR8xAqraUt"
)

index = pc.Index("resume-db")

print(index.describe_index_stats())