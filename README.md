# Local Markdown RAG Agent

A small local AI assistant that answers questions from your own Markdown (`.md`) documents using:

- **Ollama** for local LLM inference
- **Llama 3 8B** for answer generation
- **Qdrant** as the vector database
- **Local embedding model** for semantic search
- **FastAPI** as the backend API
- **Single-file React HTML UI** for chatting with your documents

This project is useful for building a private local documentation assistant, personal knowledge base, interview-prep assistant, or internal engineering notes chatbot.

---

## What This Project Does

This app lets you place Markdown files inside a `docs/` folder and ask natural language questions about them.

Example questions:

```text
Explain Kafka partitions
What is Redis persistence?
What is zero-copy transfer?
Explain RAG from my notes
Compare Kafka and Redis Streams
```

The system retrieves relevant chunks from your Markdown files and asks the local LLM to answer using that retrieved context.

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
User asks a question
   ↓
Find relevant chunks from Qdrant
   ↓
Send chunks + question to Llama
   ↓
Return answer with sources
```

This is usually the best approach for document Q&A because your documents can be updated anytime without retraining the model.

---

## Architecture

```text
                ┌────────────────────┐
                │   Markdown Files   │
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
                ┌────────────────────┐
                │ Embedding Model    │
                │ mxbai-embed-large  │
                └─────────┬──────────┘
                          ↓
                ┌────────────────────┐
                │ Qdrant Vector DB   │
                └─────────┬──────────┘
                          ↓
User Question ──→ Query Embedding
                          ↓
                ┌────────────────────┐
                │ Retrieve Chunks    │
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
                │ Answer + Sources   │
                └────────────────────┘
```

---

## Project Structure

```text
local-rag-agent/
│
├── docs/
│   ├── kafka-101.md
│   ├── redis-101.md
│   └── llm-101.md
│
├── app/
│   ├── api.py
│   ├── ingest.py
│   ├── query.py
│   └── config.py
│
├── local-rag-chat.html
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

Create a virtual environment:

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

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

Place your Markdown files inside the `docs/` folder.

Example:

```text
docs/
├── kafka-101.md
├── redis-101.md
├── zero-copy-101.md
├── llm-101.md
└── system-design-notes.md
```

The app currently indexes files ending with:

```text
.md
```

After adding or modifying Markdown files, you must run ingestion again.

---

## Ingest Documents

Run:

```bash
python app/ingest.py
```

This will:

1. Read all `.md` files from `docs/`
2. Split them into chunks
3. Generate embeddings using Ollama
4. Store vectors and metadata in Qdrant

Expected output:

```text
Ingested 42 chunks from 5 Markdown files.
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
file:///C:/Users/your-name/local-rag-chat.html
```

The HTML page should be served by FastAPI to avoid CORS issues.

---

## API Usage

The main API endpoint is:

```http
POST /ask
```

Request body:

```json
{
  "question": "Explain Kafka partitions",
  "top_k": 5
}
```

Response:

```json
{
  "answer": "Kafka partitions allow a topic to be split...",
  "sources": [
    {
      "source": "kafka-101.md",
      "chunk_index": 3,
      "score": 0.82
    }
  ]
}
```

---

## Test API Using PowerShell

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/ask" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"question":"Explain Kafka partitions","top_k":5}'
```

---

## Test API Using curl

### macOS / Linux

```bash
curl -X POST "http://127.0.0.1:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question":"Explain Kafka partitions","top_k":5}'
```

### Windows PowerShell

```powershell
curl.exe -X POST "http://127.0.0.1:8000/ask" `
  -H "Content-Type: application/json" `
  -d "{\"question\":\"Explain Kafka partitions\",\"top_k\":5}"
```

---

## Context Depth / `top_k`

The UI includes a dropdown called **Context Depth**.

This controls how many relevant chunks are retrieved from Qdrant and sent to the model.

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

## How Answering Works

When you ask:

```text
Explain Redis persistence
```

The system does this:

```text
Question
   ↓
Create question embedding
   ↓
Search similar chunks in Qdrant
   ↓
Retrieve top matching chunks
   ↓
Build prompt with retrieved context
   ↓
Ask llama3:8b
   ↓
Return answer and sources
```

The model is instructed to answer only using retrieved context.

If the documents do not contain the answer, the expected response is:

```text
I could not find this in the provided documents.
```

---

## Example Questions

```text
What is RAG?
Explain Kafka consumer groups
What is Redis pub/sub?
How does zero-copy transfer work?
Explain eventual consistency
Compare RDB and AOF
What are the failure modes mentioned in my notes?
```

---

## Updating Documents

When you add, remove, or edit files in `docs/`, rerun:

```bash
python app/ingest.py
```

This refreshes the Qdrant collection.

Current behavior:

```text
Recreates the collection and indexes all Markdown files again.
```

This is simple and good for small local projects.

For larger projects, you can later improve it with incremental indexing.

---

## Troubleshooting

### 1. `422 Unprocessable Entity`

FastAPI expected a JSON body but did not receive one.

Correct body:

```json
{
  "question": "Explain Kafka partitions",
  "top_k": 5
}
```

PowerShell users should prefer:

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/ask" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"question":"Explain Kafka partitions","top_k":5}'
```

---

### 2. `Failed to fetch`

Usually caused by opening the HTML file directly.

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

### 3. `QdrantClient object has no attribute search`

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

### 4. Ollama model not found

If you see an error like model not found, pull the model:

```bash
ollama pull llama3:8b
ollama pull mxbai-embed-large
```

---

### 5. Qdrant connection error

Make sure Qdrant is running:

```bash
docker compose up -d
```

Check containers:

```bash
docker ps
```

---

## Recommended Development Flow

```text
1. Add Markdown files to docs/
2. Run python app/ingest.py
3. Start API with uvicorn app.api:app --reload
4. Open http://127.0.0.1:8000
5. Ask questions
6. Tune chunking / top_k / prompt as needed
```

---

## Current Limitations

This is a simple local RAG starter project.

Current limitations:

- No user authentication
- No streaming responses
- No conversation memory
- No hybrid keyword + vector search
- No reranking
- No incremental document indexing
- No document-level access control
- No production deployment setup

---

## Possible Improvements

Future enhancements:

- Add chat history
- Add streaming responses
- Add source preview in UI
- Add Markdown-aware chunking by headings
- Add hybrid search
- Add reranking
- Add file upload support
- Add document delete/reindex API
- Add evaluation test set
- Add Dockerfile for the API
- Add local authentication
- Add support for PDFs and text files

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

Each chunk should store:

```json
{
  "source": "file-name.md",
  "chunk_index": 1,
  "text": "chunk text"
}
```

### Keep answers grounded

The LLM should be instructed to answer only from retrieved context.

### Return sources

Always show which files were used.

This improves trust and makes debugging easier.

---

## Mental Model

This project works because each component has a clear job:

```text
Markdown files = source of truth
Qdrant = remembers where relevant knowledge is
Embeddings = help find meaning
Llama = explains retrieved knowledge
FastAPI = controls the workflow
React HTML = simple chat interface
```

The model does not permanently learn your files.

Your app retrieves relevant document chunks and gives them to the model at question time.

---

## License

No license is currently provided.

This repository is shared for personal learning and reference only.
Reuse, redistribution, or modification is not permitted without permission.

Note: Might add the license later

---

## Author

Built as a local AI engineering learning project as part of portfolio building.

