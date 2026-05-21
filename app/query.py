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


def is_follow_up_question(question: str) -> bool:
    q = question.lower().strip()

    follow_up_signals = [
        "that",
        "this",
        "it",
        "they",
        "them",
        "those",
        "these",
        "same",
        "above",
        "previous",
        "earlier",
        "compare",
        "difference",
        "different",
        "how is",
        "how are",
        "why does",
        "why do",
        "explain more",
        "tell me more",
        "give example",
        "give examples",
        "can you expand",
        "expand on",
        "what about",
        "in that case",
        "in this case"
    ]

    return any(signal in q for signal in follow_up_signals)


def build_prompt(
        question: str,
        chunks: list[dict],
        conversation_history: list | None = None
) -> str:
    context = "\n\n".join(
        [
            f"Source: {chunk['source']} | Chunk: {chunk['chunk_index']}\n{chunk['text']}"
            for chunk in chunks
        ]
    )

    should_use_history = is_follow_up_question(question)

    chat_history = (
        format_conversation_history(conversation_history)
        if should_use_history
        else "Not used. The current question is treated as a standalone question."
    )

    return f"""
You are a local documentation assistant.

Your job is to answer the CURRENT USER QUESTION using the RETRIEVED DOCUMENT CONTEXT.

Very important:
- The current user question has highest priority.
- Retrieved document context is the source of truth.
- Conversation history is only used when the current question is clearly a follow-up.
- If the current question is standalone, ignore previous conversation completely.
- Do not continue answering the previous question unless the current question clearly asks for that.

Question classification:
- Use conversation history only for follow-up questions like:
  "How is that different?", "Explain more", "What about this?", "Compare them".
- Do not use conversation history for standalone questions like:
  "What is Redis?", "Explain Kafka", "What is RAG?", "What is OAuth?".

Rules:
- Answer only the current user question.
- Use only the retrieved document context as factual support.
- If the answer is not present in the retrieved context, say:
  "I could not find this in the provided documents."
- Do not invent facts.
- Do not repeat the same point unnecessarily.
- Keep the answer concise and technical.
- Mention the source file names used.

Conversation history:
{chat_history}

Retrieved document context:
{context}

Current user question:
{question}

Answer the current user question only:
"""


def format_conversation_history(conversation_history: list | None) -> str:
    if not conversation_history:
        return "No previous conversation."

    formatted_messages = []

    recent_messages = conversation_history[-4:]

    for message in recent_messages:
        role = message.role if hasattr(message, "role") else message.get("role")
        content = message.content if hasattr(message, "content") else message.get("content")

        if role not in ["user", "assistant"]:
            continue

        if not content:
            continue

        formatted_messages.append(f"{role.upper()}: {content}")

    if not formatted_messages:
        return "No previous conversation."

    return "\n\n".join(formatted_messages)


def ask_local_agent(
        question: str,
        top_k: int = 5,
        role: str = "ai-engineer",
        conversation_history: list | None = None
) -> dict:
    chunks = retrieve_context(
        question=question,
        top_k=top_k,
        role=role
    )

    prompt = build_prompt(
        question=question,
        chunks=chunks,
        conversation_history=conversation_history
    )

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


def stream_local_agent(
        question: str,
        top_k: int = 5,
        role: str = "ai-engineer",
        conversation_history: list | None = None
):
    chunks = retrieve_context(
        question=question,
        top_k=top_k,
        role=role
    )

    prompt = build_prompt(
        question=question,
        chunks=chunks,
        conversation_history=conversation_history
    )

    stream = ollama.chat(
        model=CHAT_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        stream=True
    )

    for part in stream:
        content = part.get("message", {}).get("content", "")

        if content:
            yield content

    sources_text = "\n\n---\nSources:\n"

    for chunk in chunks:
        sources_text += (
            f"- {chunk['source']} "
            f"| chunk {chunk['chunk_index']} "
            f"| role {chunk['access_role']} "
            f"| score {chunk['score']:.3f}\n"
        )

    yield sources_text


if __name__ == "__main__":
    question = input("Ask a question: ")
    result = ask_local_agent(question)

    print("\nAnswer:\n")
    print(result["answer"])

    print("\nSources:\n")
    for source in result["sources"]:
        print(source)
