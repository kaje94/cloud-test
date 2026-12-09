import os

# Before any agent framework import, so Choreo Cloud's tracing sees GenAI spans.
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

_mcp_client = None
_tools = None
_config = None


class NotReady(Exception):
    """Config or the MCP server is not available yet (for example, before the Choreo bindings exist)."""


def get_tools() -> tuple[Config, list]:
    # Connect on first use, so the server starts before its bindings and MCP server exist.
    global _mcp_client, _tools, _config
    with _lock:
        if _tools is None:
            try:
                cfg = Config.from_env()
                client = create_mcp_client(cfg)
                client.start()
                tools = client.list_tools_sync()
            except Exception as exc:
                raise NotReady(str(exc)) from exc
            _config, _mcp_client, _tools = cfg, client, tools
            log.info("connected to helpdesk MCP server, tools: %s", sorted(t.tool_name for t in tools))
        return _config, _tools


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
    cfg, tools = get_tools()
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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty")
    conversation_id = req.conversation_id or str(uuid.uuid4())
    try:
        result = _agent_for(conversation_id)(req.question)
    except NotReady as exc:
        log.warning("agent not ready: %s", exc)
        raise HTTPException(status_code=503, detail="agent is not ready: LLM or MCP server not configured") from exc
    except Exception as exc:
        log.exception("agent invocation failed")
        raise HTTPException(status_code=500, detail="agent invocation failed") from exc
    return AskResponse(answer=str(result))


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    # Choreo Cloud's console chat interface; same handler as /ask.
    answer = ask(AskRequest(question=req.message, conversation_id=req.session_id))
    return ChatResponse(response=answer.answer)


if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8000")))
