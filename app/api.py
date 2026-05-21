from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.auth import authenticate
from app.query import ask_local_agent, stream_local_agent

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "web"

app = FastAPI(title="Local Markdown RAG Agent")

app.mount(
    "/web",
    StaticFiles(directory=FRONTEND_DIR),
    name="web"
)


class LoginRequest(BaseModel):
    username: str
    password: str


class ChatMessage(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    username: str
    password: str
    question: str
    top_k: int = Field(default=5, ge=1, le=20)
    conversation_history: list[ChatMessage] = []


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.post("/login")
def login(request: LoginRequest):
    try:
        role = authenticate(request.username, request.password)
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
        role = authenticate(request.username, request.password)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return ask_local_agent(
        question=request.question,
        top_k=request.top_k,
        role=role,
        conversation_history=request.conversation_history
    )


@app.post("/ask/stream")
def ask_stream(request: QueryRequest):
    try:
        role = authenticate(request.username, request.password)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return StreamingResponse(
        stream_local_agent(
            question=request.question,
            top_k=request.top_k,
            role=role,
            conversation_history=request.conversation_history
        ),
        media_type="text/plain"
    )
