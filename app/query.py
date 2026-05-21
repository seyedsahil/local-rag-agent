import ollama
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue

COLLECTION_NAME = "local_md_docs"
QDRANT_URL = "http://localhost:6333"
EMBED_MODEL = "mxbai-embed-large"
CHAT_MODEL = "llama3:8b"

client = QdrantClient(url=QDRANT_URL)


def get_embedding(text: str) -> list[float]:
    response = ollama.embeddings(
        model=EMBED_MODEL,
        prompt=text
    )
    return response["embedding"]


def retrieve_context(question: str, top_k: int = 5, role: str = "ai-engineer") -> list[dict]:
    query_vector = get_embedding(question)

    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=Filter(
            must=[
                FieldCondition(
                    key="access_role",
                    match=MatchValue(value=role),
                )
            ]
        ),
        limit=top_k,
        with_payload=True
    )

    chunks = []

    for point in response.points:
        chunks.append({
            "score": point.score,
            "source": point.payload.get("source"),
            "chunk_index": point.payload.get("chunk_index"),
            "access_role": point.payload.get("access_role"),
            "text": point.payload.get("text")
        })

    return chunks


def build_prompt(question: str, chunks: list[dict]) -> str:
    context = "\n\n".join(
        [
            f"Source: {chunk['source']} | Chunk: {chunk['chunk_index']}\n{chunk['text']}"
            for chunk in chunks
        ]
    )

    return f"""
You are a local documentation assistant.

Answer the user's question using only the context below.

Rules:
- If the answer is not present in the context, say: "I could not find this in the provided documents."
- Do not invent facts.
- Keep the answer clear and technical.
- Mention the source file names used.

Context:
{context}

User question:
{question}

Answer:
"""


def ask_local_agent(question: str, top_k: int = 5, role: str = "ai-engineer") -> dict:
    chunks = retrieve_context(
        question=question,
        top_k=top_k,
        role=role
    )

    prompt = build_prompt(question, chunks)

    response = ollama.chat(
        model=CHAT_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    answer = response["message"]["content"]

    sources = [
        {
            "source": chunk["source"],
            "chunk_index": chunk["chunk_index"],
            "access_role": chunk["access_role"],
            "score": chunk["score"]
        }
        for chunk in chunks
    ]

    return {
        "answer": answer,
        "role": role,
        "sources": sources
    }


if __name__ == "__main__":
    question = input("Ask a question: ")
    result = ask_local_agent(question)

    print("\nAnswer:\n")
    print(result["answer"])

    print("\nSources:\n")
    for source in result["sources"]:
        print(source)
