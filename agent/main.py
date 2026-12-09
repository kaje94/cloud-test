import os

# Choreo Cloud's tracing reads the newer GenAI conventions; set before any agent framework import.
os.environ.setdefault("OTEL_SEMCONV_STABILITY_OPT_IN", "gen_ai_latest_experimental")

import logging
import threading
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from strands import Agent
from strands.tools.mcp import MCPClient
import uvicorn

load_dotenv()

from agent import build_agent, create_mcp_client
from config import Config

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("helpdesk-agent")

# Demo-grade memory: one agent per conversation_id, lost on restart.
MAX_SESSIONS = 100
SESSIONS: "OrderedDict[str, Agent]" = OrderedDict()
_lock = threading.Lock()

# Connected on first use, so the server starts before the MCP server is reachable.
_mcp_lock = threading.Lock()
_mcp_client: MCPClient | None = None
_mcp_tools: list | None = None


def _tools(cfg: Config) -> list:
    global _mcp_client, _mcp_tools
    with _mcp_lock:
        if _mcp_tools is None:
            client = create_mcp_client(cfg)
            try:
                client.start()
                tools = client.list_tools_sync()
            except Exception as exc:
                log.warning("cannot reach the helpdesk MCP server at %s: %s", cfg.mcp_url, exc)
                try:
                    client.stop(None, None, None)
                except Exception:
                    pass
                raise HTTPException(status_code=503, detail="the helpdesk MCP server is not reachable yet") from exc
            _mcp_client, _mcp_tools = client, tools
            log.info("connected to helpdesk MCP server, tools: %s", sorted(t.tool_name for t in tools))
        return _mcp_tools


@asynccontextmanager
async def lifespan(app):
    yield
    if _mcp_client is not None:
        _mcp_client.stop(None, None, None)


app = FastAPI(title="IT Helpdesk Agent", version="0.1.0", lifespan=lifespan)

# The local web chat is served from another port.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


class AskRequest(BaseModel):
    question: str = Field(max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=128)


class AskResponse(BaseModel):
    answer: str


class ChatRequest(BaseModel):
    message: str = Field(max_length=4000)
    session_id: str | None = Field(default=None, max_length=128)


class ChatResponse(BaseModel):
    response: str


def _agent_for(conversation_id: str) -> Agent:
    cfg = Config.from_env()
    missing = cfg.missing()
    if missing:
        raise HTTPException(status_code=503, detail=f"not configured yet: {', '.join(missing)}")
    tools = _tools(cfg)
    with _lock:
        agent = SESSIONS.get(conversation_id)
        if agent is None:
            agent = build_agent(cfg, tools)
            SESSIONS[conversation_id] = agent
            while len(SESSIONS) > MAX_SESSIONS:
                SESSIONS.popitem(last=False)
        else:
            SESSIONS.move_to_end(conversation_id)
        return agent


def _answer(question: str, conversation_id: str | None) -> str:
    if not question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty")
    agent = _agent_for(conversation_id or str(uuid.uuid4()))
    try:
        return str(agent(question))
    except Exception as exc:
        log.exception("agent invocation failed")
        raise HTTPException(status_code=500, detail="agent invocation failed") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    return AskResponse(answer=_answer(req.question, req.conversation_id))


# Choreo Cloud's chat interface.
@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    return ChatResponse(response=_answer(req.message, req.session_id))


if __name__ == "__main__":
    # Locally 127.0.0.1:8080; on Choreo Cloud the agent sets HOST=0.0.0.0 and PORT=8000.
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8080")))
