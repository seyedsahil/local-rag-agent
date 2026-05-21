from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.query import ask_local_agent

app = FastAPI(title="Local Markdown RAG Agent")


class QueryRequest(BaseModel):
    question: str


@app.get("/")
def home():
    html_path = Path("index.html")

    if not html_path.exists():
        return {
            "error": "index.html not found. Put it in the project root."
        }

    return FileResponse(html_path)


@app.post("/ask")
def ask(request: QueryRequest):
    return ask_local_agent(request.question)
