import json
import uuid
from pathlib import Path

import ollama
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

BM25_INDEX_FILE = "bm25_chunks.json"

DOCS_DIR = Path("docs")
COLLECTION_NAME = "local_md_docs"
QDRANT_URL = "http://localhost:6333"
EMBED_MODEL = "mxbai-embed-large"

client = QdrantClient(url=QDRANT_URL)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    """
    Simple character-based chunking.
    Good enough for first version.
    TODO: Improve this to split by Markdown headings.
    """
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start = end - overlap

    return chunks


def get_embedding(text: str) -> list[float]:
    response = ollama.embeddings(
        model=EMBED_MODEL,
        prompt=text
    )
    return response["embedding"]


def recreate_collection(vector_size: int):
    existing = [c.name for c in client.get_collections().collections]

    if COLLECTION_NAME in existing:
        client.delete_collection(collection_name=COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=vector_size,
            distance=Distance.COSINE
        )
    )


def detect_access_role(file_path: Path) -> str:
    print(f"Detecting access role for {file_path}")
    parts = file_path.parts

    if "ai-engineer" in parts:
        return "ai-engineer"

    if "systems-engineer" in parts:
        return "systems-engineer"

    raise ValueError(f"Cannot determine access role for {file_path}")


def ingest_documents():
    md_files = list(DOCS_DIR.rglob("*.md"))
    bm25_documents = []

    if not md_files:
        raise RuntimeError("No Markdown files found in docs/")

    # Create one sample embedding to determine vector size
    sample_embedding = get_embedding("sample text")
    recreate_collection(vector_size=len(sample_embedding))

    points = []

    for file_path in md_files:
        content = file_path.read_text(encoding="utf-8")
        chunks = chunk_text(content)

        for index, chunk in enumerate(chunks):
            embedding = get_embedding(chunk)

            payload = {
                "source": file_path.name,
                "file_path": str(file_path),
                "chunk_index": index,
                "text": chunk,
                "access_role": detect_access_role(file_path)
            }

            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload=payload
                )
            )

            bm25_documents.append(payload)

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points
    )

    with open(BM25_INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(bm25_documents, f, ensure_ascii=False, indent=2)

    print(f"Saved BM25 keyword index with {len(bm25_documents)} chunks.")

    print(f"Ingested {len(points)} chunks from {len(md_files)} Markdown files.")


if __name__ == "__main__":
    ingest_documents()
