# Local Markdown RAG App

A local Retrieval-Augmented Generation (RAG) application for document-based question answering over Markdown files.

The app indexes local Markdown documents, retrieves relevant chunks using hybrid search, and generates source-grounded responses using a local LLM.

It is designed as a reference implementation for understanding the practical building blocks behind RAG systems:

- Document ingestion
- Chunking
- Embeddings
- Vector search
- Keyword search
- Hybrid retrieval
- Prompt construction
- Context depth tuning
- Streaming responses
- Simple authentication
- Role-based retrieval
- Short-term conversation memory

---

## What This Project Does

This app lets you place Markdown files inside role-based folders and ask questions through a simple browser UI.

Example questions:

```text
Explain Kafka partitions
What is Redis persistence?
What is RAG?
How does zero-copy transfer work?
How is that different from consumer groups?
```

The system retrieves relevant chunks from your Markdown files and asks a local LLM to answer using only that retrieved context.

---

## Important Concept: This Is RAG, Not Training

This project does **not** train or fine-tune Llama on your files.

Instead, it uses **RAG — Retrieval-Augmented Generation**.

The flow is:

```text
Markdown files
   ↓
Split into chunks
   ↓
Convert chunks into embeddings
   ↓
Store embeddings in Qdrant
   ↓
Store text chunks for BM25 keyword search
   ↓
User asks a question
   ↓
Retrieve relevant chunks using hybrid search
   ↓
Send chunks + question to Llama
   ↓
Stream grounded answer back to the UI
```

The model does not permanently learn your documents.

Your documents remain the source of truth. The LLM only explains the retrieved context.

---

## Current Features

- Local Markdown document ingestion
- Local embeddings using Ollama
- Qdrant vector database
- BM25 keyword search
- Hybrid vector + keyword retrieval
- Simple username/password login
- Role-based document retrieval
- Context Depth dropdown for controlling `top_k`
- Streaming responses through FastAPI
- Short-term conversation memory
- Prompt handling for standalone vs follow-up questions
- Split frontend files: `index.html`, `styles.css`, and `app.js`
- Source metadata returned with responses

---

## Components Used

- **Ollama** for local model execution
- **Llama 3 8B** for response generation
- **mxbai-embed-large** for local embeddings
- **Qdrant** as the vector database
- **BM25** using `rank-bm25` for keyword retrieval
- **FastAPI** for the backend API
- **React via CDN** for the frontend
- **Markdown files** as the knowledge source

---

## Architecture

```text
                          ┌────────────────────┐
                          │   Markdown Files   │
                          │  ai-engineer/docs  │
                          │ systems-engineer   │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐
                          │  Ingestion Script  │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐
                          │  Chunking Engine   │
                          └─────────┬──────────┘
                                    ↓
                    ┌───────────────┴────────────────┐
                    ↓                                ↓
          ┌────────────────────┐           ┌────────────────────┐
          │ Embedding Model    │           │ BM25 Chunk Index   │
          │ mxbai-embed-large  │           │ bm25_chunks.json   │
          └─────────┬──────────┘           └─────────┬──────────┘
                    ↓                                ↓
          ┌────────────────────┐           ┌────────────────────┐
          │ Qdrant Vector DB   │           │ Keyword Retriever  │
          └─────────┬──────────┘           └─────────┬──────────┘
                    ↓                                ↓
                    └───────────────┬────────────────┘
                                    ↓
                          ┌────────────────────┐
                          │ Hybrid Retrieval   │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐
                          │ Prompt Builder     │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐
                          │ llama3:8b / Ollama │
                          └─────────┬──────────┘
                                    ↓
                          ┌────────────────────┐
                          │ Streaming Answer   │
                          └────────────────────┘
```

---

## Project Structure

```text
local-rag-agent/
│
├── docs/
│   ├── ai-engineer/
│   │   ├── llm-101.md
│   │   └── rag-101.md
│   │
│   └── systems-engineer/
│       ├── kafka-101.md
│       ├── redis-101.md
│       └── zero-copy-101.md
│
├── app/
│   ├── api.py
│   ├── ingest.py
│   ├── query.py
│   ├── simple_auth.py
│   └── config.py
│
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── bm25_chunks.json
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Prerequisites

Install the following:

1. **Python 3.10+**
2. **Docker Desktop**
3. **Ollama**
4. **Git**

Verify installations:

```bash
python --version
docker --version
ollama --version
```

---

## Local Models Required

Pull the local chat model:

```bash
ollama pull llama3:8b
```

Pull the embedding model:

```bash
ollama pull mxbai-embed-large
```

Alternative embedding model:

```bash
ollama pull nomic-embed-text
```

This project assumes:

```text
Chat model: llama3:8b
Embedding model: mxbai-embed-large
```

---

## Installation

Clone the repository:

```bash
git clone https://github.com/<your-username>/local-rag-agent.git
cd local-rag-agent
```

Create a virtual environment.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Git Bash / macOS / Linux

```bash
python -m venv .venv
source .venv/Scripts/activate
```

For macOS/Linux, use:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## `requirements.txt`

Your `requirements.txt` should contain:

```txt
fastapi
uvicorn
qdrant-client
ollama
pydantic
python-frontmatter
markdown
rank-bm25
```

---

## Start Qdrant

Create or verify `docker-compose.yml`:

```yaml
services:
  qdrant:
    image: qdrant/qdrant
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage

volumes:
  qdrant_data:
```

Start Qdrant:

```bash
docker compose up -d
```

Check Qdrant:

```text
http://localhost:6333
```

---

## Add Markdown Files

Place Markdown files inside the correct role-based folder.

Example:

```text
docs/
├── ai-engineer/
│   ├── llm-101.md
│   ├── rag-101.md
│   └── embeddings.md
│
└── systems-engineer/
    ├── kafka-101.md
    ├── redis-101.md
    └── zero-copy-101.md
```

The folder name decides which role can retrieve the document.

```text
docs/ai-engineer/...       → accessible to ai-engineer
docs/systems-engineer/...  → accessible to systems-engineer
```

After adding or modifying Markdown files, rerun ingestion.

---

## Ingest Documents

Run:

```bash
python app/ingest.py
```

This will:

1. Read all `.md` files recursively from `docs/`
2. Detect access role from folder name
3. Split files into chunks
4. Generate embeddings using Ollama
5. Store vectors and metadata in Qdrant
6. Save chunks into `bm25_chunks.json` for keyword search

Expected output:

```text
Ingested 42 chunks from 5 Markdown files.
Saved BM25 keyword index with 42 chunks.
```

---

## Run the API

Start the FastAPI server:

```bash
uvicorn app.api:app --reload
```

Expected output:

```text
Uvicorn running on http://127.0.0.1:8000
Application startup complete.
```

---

## Use the Chat UI

Open:

```text
http://127.0.0.1:8000
```

Do not open the HTML file directly with `file://`.

Correct:

```text
http://127.0.0.1:8000
```

Incorrect:

```text
file:///C:/Users/your-name/index.html
```

FastAPI serves the frontend and API from the same origin to avoid CORS issues.

---

## Demo Users

The project uses simple username/password authentication for local learning.

```text
alice / alice123 → ai-engineer
bob / bob123     → systems-engineer
```

User-role mapping is defined in:

```text
app/simple_auth.py
```

Example:

```python
USERS = {
    "alice": {
        "password": "alice123",
        "role": "ai-engineer"
    },
    "bob": {
        "password": "bob123",
        "role": "systems-engineer"
    }
}
```

This is intentionally simple and not production-grade authentication.

---

## API Endpoints

### `GET /`

Serves the frontend app.

---

### `POST /login`

Validates username/password and returns the user role.

Request:

```json
{
  "username": "alice",
  "password": "alice123"
}
```

Response:

```json
{
  "username": "alice",
  "role": "ai-engineer"
}
```

---

### `POST /ask`

Non-streaming question answering endpoint.

Request:

```json
{
  "username": "alice",
  "password": "alice123",
  "question": "Explain RAG",
  "top_k": 5,
  "conversation_history": []
}
```

Response:

```json
{
  "answer": "RAG stands for Retrieval-Augmented Generation...",
  "role": "ai-engineer",
  "sources": [
    {
      "source": "rag-101.md",
      "chunk_index": 2,
      "access_role": "ai-engineer",
      "retrieval_type": "vector+keyword",
      "hybrid_score": 0.91
    }
  ]
}
```

---

### `POST /ask/stream`

Streaming question answering endpoint.

Request:

```json
{
  "username": "alice",
  "password": "alice123",
  "question": "Explain RAG",
  "top_k": 5,
  "conversation_history": []
}
```

Response:

```text
Streams the answer progressively as plain text.
```

---

## Test API Using Git Bash / Warp Terminal

### Login

```bash
curl -X POST "http://127.0.0.1:8000/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"alice123"}'
```

### Non-streaming Ask

```bash
curl -X POST "http://127.0.0.1:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"alice123","question":"Explain RAG","top_k":5,"conversation_history":[]}'
```

### Streaming Ask

```bash
curl -N -X POST "http://127.0.0.1:8000/ask/stream" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"alice123","question":"Explain RAG","top_k":5,"conversation_history":[]}'
```

The `-N` flag disables curl buffering so streamed tokens appear progressively.

---

## Test API Using PowerShell

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/ask" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"username":"alice","password":"alice123","question":"Explain RAG","top_k":5,"conversation_history":[]}'
```

---

## Context Depth / `top_k`

The UI includes a dropdown called **Context Depth**.

This controls how many relevant chunks are retrieved and sent to the model.

Options:

```text
Focused     → 3 chunks
Balanced    → 5 chunks
Broader     → 8 chunks
Deep        → 10 chunks
Very Deep   → 15 chunks
```

Default:

```text
Balanced — 5 chunks
```

Higher values may improve recall, but can also add noise and increase response time.

---

## Role-Based Retrieval

Each chunk stored in Qdrant includes:

```json
{
  "source": "rag-101.md",
  "chunk_index": 3,
  "text": "...",
  "access_role": "ai-engineer"
}
```

When a user asks a question:

```text
alice logs in
   ↓
role = ai-engineer
   ↓
Qdrant filter: access_role == ai-engineer
   ↓
Only AI chunks are retrieved
```

For systems engineering:

```text
bob logs in
   ↓
role = systems-engineer
   ↓
Qdrant filter: access_role == systems-engineer
   ↓
Only systems chunks are retrieved
```

Important principle:

> Authorization happens before the LLM sees the context.

The app does not retrieve all chunks and ask the LLM to hide unauthorized content.

---

## Hybrid Search

The app supports hybrid retrieval:

```text
Vector search using Qdrant
+
Keyword search using BM25
=
Hybrid retrieval
```

Vector search helps with semantic meaning.

Keyword search helps with exact terms like:

```text
OAuth
SAML
PKCE
KafkaConsumer
Redis AOF
RDB
NullPointerException
ERR_CONN_RESET
config keys
class names
method names
```

The final retriever:

1. Retrieves candidate chunks from Qdrant
2. Retrieves candidate chunks from BM25
3. Normalizes scores
4. Merges and deduplicates chunks
5. Sorts by hybrid score
6. Sends the top chunks to the LLM

---

## Conversation Memory

The frontend keeps recent chat messages in memory and sends them with each request as:

```json
"conversation_history": [
  {
    "role": "user",
    "content": "Explain Kafka partitions"
  },
  {
    "role": "assistant",
    "content": "Kafka partitions are..."
  }
]
```

The backend uses this only for follow-up questions.

Example follow-up:

```text
How is that different from consumer groups?
```

Standalone questions ignore previous conversation.

Example standalone question:

```text
What is Redis?
```

This avoids the model continuing a previous topic when the user asks a new independent question.

---

## Prompting Behavior

The prompt is designed around these principles:

```text
Current user question has highest priority.
Retrieved document context is the source of truth.
Conversation history is used only for clear follow-up questions.
Standalone questions ignore previous conversation.
The model should not invent facts.
The model should say when the answer is not in the provided documents.
```

Expected unknown-answer behavior:

```text
I could not find this in the provided documents.
```

---

## How Answering Works

When you ask:

```text
Explain Redis persistence
```

The system does this:

```text
Question
   ↓
Authenticate user
   ↓
Determine role
   ↓
Create query embedding
   ↓
Run Qdrant vector search with role filter
   ↓
Run BM25 keyword search with role filter
   ↓
Merge hybrid results
   ↓
Build prompt using retrieved context
   ↓
Stream answer from llama3:8b
   ↓
Return answer with source information
```

---

## Example Questions

For `ai-engineer`:

```text
What is RAG?
Explain embeddings
How does chunking affect retrieval?
What is prompt injection?
How does conversation memory work?
```

For `systems-engineer`:

```text
Explain Kafka consumer groups
What is Redis pub/sub?
How does zero-copy transfer work?
Explain eventual consistency
Compare RDB and AOF
```

---

## Updating Documents

When you add, remove, or edit files in `docs/`, rerun:

```bash
python app/ingest.py
```

This refreshes:

```text
Qdrant vectors
bm25_chunks.json
```

Current behavior:

```text
Recreates/reindexes the document collection.
```

This is simple and suitable for a local reference project.

For larger projects, use incremental indexing.

---

## Troubleshooting

### 1. `422 Unprocessable Entity`

FastAPI expected fields that were missing from the JSON body.

Make sure `/ask` receives:

```json
{
  "username": "alice",
  "password": "alice123",
  "question": "Explain RAG",
  "top_k": 5,
  "conversation_history": []
}
```

---

### 2. `Failed to fetch`

Usually caused by opening frontend files directly.

Fix:

```text
Open http://127.0.0.1:8000
```

Do not open:

```text
file:///...
```

Also make sure FastAPI is running:

```bash
uvicorn app.api:app --reload
```

---

### 3. `GET /styles.css 404` or `GET /app.js 404`

Use the `web/` folder and FastAPI static mount.

Correct browser paths:

```text
http://127.0.0.1:8000/web/styles.css
http://127.0.0.1:8000/web/app.js
```

If these do not open, check your folder structure.

---

### 4. `QdrantClient object has no attribute search`

Your installed Qdrant client version may not support `client.search()`.

Use:

```python
client.query_points(...)
```

instead of:

```python
client.search(...)
```

---

### 5. Ollama model not found

Pull the models:

```bash
ollama pull llama3:8b
ollama pull mxbai-embed-large
```

---

### 6. Qdrant connection error

Make sure Qdrant is running:

```bash
docker compose up -d
```

Check containers:

```bash
docker ps
```

---

### 7. BM25 file missing

If keyword search fails because `bm25_chunks.json` is missing, rerun:

```bash
python app/ingest.py
```

---

## Recommended Development Flow

```text
1. Add Markdown files under docs/ai-engineer or docs/systems-engineer
2. Run python app/ingest.py
3. Start Qdrant with docker compose up -d
4. Start API with uvicorn app.api:app --reload
5. Open http://127.0.0.1:8000
6. Login as alice or bob
7. Ask questions
8. Tune chunking, prompt, top_k, and retrieval weights
```

---

## Current Limitations

This is still a local reference implementation.

Current limitations:

- Simple username/password auth only
- No JWT/OAuth/SSO
- No persistent chat sessions
- No reranking
- No incremental document indexing
- No PDF/DOCX/HTML support yet
- No production deployment setup
- No monitoring or evaluation framework
- No document upload UI
- No production-grade secrets management

---

## Possible Improvements

Future enhancements:

- Add JWT or OAuth2/OIDC authentication
- Add persistent chat sessions
- Add reranking after hybrid retrieval
- Add incremental indexing using file hashes
- Add Markdown-aware chunking by headings
- Add PDF/DOCX/HTML parsing
- Add source preview in UI
- Add document upload and reindex API
- Add evaluation test set
- Add observability and logs
- Add Dockerfile for the API
- Add production deployment setup
- Add document-level ACLs beyond simple role folders

---

## Best Practices

### Keep chunks meaningful

Good chunks should preserve context.

For Markdown files, prefer chunking around headings:

```markdown
# Topic
## Section
### Subsection
```

### Store metadata

Each chunk should store useful metadata:

```json
{
  "source": "file-name.md",
  "file_path": "docs/ai-engineer/file-name.md",
  "chunk_index": 1,
  "text": "chunk text",
  "access_role": "ai-engineer"
}
```

### Filter before the LLM

Do not send unauthorized chunks to the model.

Correct:

```text
Filter by role during retrieval.
```

Incorrect:

```text
Retrieve everything and ask the LLM to hide restricted content.
```

### Keep answers grounded

The LLM should answer only from retrieved context.

### Return sources

Always show which files/chunks were used.

This improves trust and makes debugging easier.

---

## Mental Model

This project works because each component has a clear job:

```text
Markdown files = source of truth
Qdrant = semantic vector search
BM25 = exact keyword search
Hybrid retrieval = better context selection
Embeddings = convert meaning into vectors
Llama = explains retrieved knowledge
FastAPI = controls the workflow
React frontend = chat interface
```

The model does not permanently learn your files.

Your app retrieves relevant document chunks and gives them to the model at question time.

---

## License

No license is currently provided.

This repository is shared for personal learning and reference only.
Reuse, redistribution, or modification is not permitted without permission.

Note: A license may be added later.

---

## Author

Built as a local AI engineering reference project.

