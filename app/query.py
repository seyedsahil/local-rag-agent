import json
import re

import ollama
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from rank_bm25 import BM25Okapi

COLLECTION_NAME = "local_md_docs"
QDRANT_URL = "http://localhost:6333"
EMBED_MODEL = "mxbai-embed-large"
CHAT_MODEL = "llama3:8b"

client = QdrantClient(url=QDRANT_URL)

BM25_INDEX_FILE = "bm25_chunks.json"

_bm25_documents = None
_bm25_model = None
_bm25_tokenized_corpus = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_./:-]+", text.lower())


def load_bm25_index():
    global _bm25_documents, _bm25_model, _bm25_tokenized_corpus

    if _bm25_model is not None:
        return _bm25_documents, _bm25_model

    with open(BM25_INDEX_FILE, "r", encoding="utf-8") as f:
        _bm25_documents = json.load(f)

    _bm25_tokenized_corpus = [
        tokenize(doc["text"])
        for doc in _bm25_documents
    ]

    _bm25_model = BM25Okapi(_bm25_tokenized_corpus)

    return _bm25_documents, _bm25_model


def get_embedding(text: str) -> list[float]:
    response = ollama.embeddings(
        model=EMBED_MODEL,
        prompt=text
    )
    return response["embedding"]


def retrieve_keyword_context(
        question: str,
        top_k: int = 5,
        role: str = "ai-engineer"
) -> list[dict]:
    documents, bm25 = load_bm25_index()

    tokenized_query = tokenize(question)
    scores = bm25.get_scores(tokenized_query)

    ranked_indexes = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True
    )

    chunks = []

    for index in ranked_indexes:
        doc = documents[index]

        if doc.get("access_role") != role:
            continue

        score = float(scores[index])

        if score <= 0:
            continue

        chunks.append({
            "retrieval_type": "keyword",
            "score": score,
            "source": doc.get("source"),
            "file_path": doc.get("file_path"),
            "chunk_index": doc.get("chunk_index"),
            "access_role": doc.get("access_role"),
            "text": doc.get("text")
        })

        if len(chunks) >= top_k:
            break

    return chunks


def retrieve_vector_context(question: str, top_k: int = 5, role: str = "ai-engineer") -> list[dict]:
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


def retrieve_context(
        question: str,
        top_k: int = 5,
        role: str = "ai-engineer"
) -> list[dict]:
    candidate_k = max(top_k * 3, 10)

    vector_chunks = retrieve_vector_context(
        question=question,
        top_k=candidate_k,
        role=role
    )

    keyword_chunks = retrieve_keyword_context(
        question=question,
        top_k=candidate_k,
        role=role
    )

    hybrid_chunks = merge_hybrid_results(
        vector_chunks=vector_chunks,
        keyword_chunks=keyword_chunks,
        final_top_k=top_k
    )

    return hybrid_chunks


def normalize_scores(chunks: list[dict]) -> list[dict]:
    if not chunks:
        return []

    max_score = max(chunk["score"] for chunk in chunks)

    if max_score == 0:
        return chunks

    normalized = []

    for chunk in chunks:
        copied = chunk.copy()
        copied["normalized_score"] = chunk["score"] / max_score
        normalized.append(copied)

    return normalized


def merge_hybrid_results(
        vector_chunks: list[dict],
        keyword_chunks: list[dict],
        final_top_k: int
) -> list[dict]:
    vector_chunks = normalize_scores(vector_chunks)
    keyword_chunks = normalize_scores(keyword_chunks)

    merged = {}

    for chunk in vector_chunks:
        key = f"{chunk.get('file_path')}::{chunk.get('chunk_index')}"

        existing = merged.get(key)

        vector_score = chunk.get("normalized_score", 0)

        if not existing:
            chunk["hybrid_score"] = 0.7 * vector_score
            chunk["retrieval_type"] = "vector"
            merged[key] = chunk
        else:
            existing["hybrid_score"] += 0.7 * vector_score
            existing["retrieval_type"] += "+vector"

    for chunk in keyword_chunks:
        key = f"{chunk.get('file_path')}::{chunk.get('chunk_index')}"

        existing = merged.get(key)

        keyword_score = chunk.get("normalized_score", 0)

        if not existing:
            chunk["hybrid_score"] = 0.3 * keyword_score
            chunk["retrieval_type"] = "keyword"
            merged[key] = chunk
        else:
            existing["hybrid_score"] += 0.3 * keyword_score

            if "keyword" not in existing["retrieval_type"]:
                existing["retrieval_type"] += "+keyword"

    ranked = sorted(
        merged.values(),
        key=lambda chunk: chunk.get("hybrid_score", 0),
        reverse=True
    )

    return ranked[:final_top_k]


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
    chunks = retrieve_vector_context(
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
            "access_role": chunk.get("access_role"),
            "retrieval_type": chunk.get("retrieval_type"),
            "hybrid_score": chunk.get("hybrid_score"),
            "score": chunk.get("score")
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
    chunks = retrieve_vector_context(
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
            f"| role {chunk.get('access_role')} "
            f"| retrieval {chunk.get('retrieval_type')} "
            f"| hybrid_score {chunk.get('hybrid_score', 0):.3f}\n"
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
