from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.auth import authenticate
from app.query import ask_local_agent

app = FastAPI(title="Local Markdown RAG Agent")


class LoginRequest(BaseModel):
    username: str
    password: str


class QueryRequest(BaseModel):
    username: str
    password: str
    question: str
    top_k: int = Field(default=5, ge=1, le=20)


@app.get("/")
def home():
    html_path = Path("index.html")

    if not html_path.exists():
        return {
            "error": "index.html not found. Put it in the project root."
        }

    return FileResponse(html_path)


@app.post("/login")
def login(request: LoginRequest):
    try:
        role = authenticate(
            username=request.username,
            password=request.password
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return {
        "username": request.username,
        "role": role
    }


@app.post("/ask")
def ask(request: QueryRequest):
    try:
        role = authenticate(
            username=request.username,
            password=request.password
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return ask_local_agent(
        question=request.question,
        top_k=request.top_k,
        role=role
    )
