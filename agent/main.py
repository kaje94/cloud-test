import logging
import os

# Choreo tracing: set before any agent framework import.
os.environ.setdefault("OTEL_SEMCONV_STABILITY_OPT_IN", "gen_ai_latest_experimental")

import threading
import uuid
from collections import OrderedDict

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

# Connect on first use, so the app starts before Choreo's LLM and MCP bindings arrive.
_config: Config | None = None
_tools: list | None = None


def get_runtime() -> tuple[Config, list]:
    global _config, _tools
    with _lock:
        if _tools is None:
            config = Config.from_env()  # raises while a variable is missing
            client = create_mcp_client(config)
            client.start()
            _tools = client.list_tools_sync()
            _config = config
            log.info("connected to helpdesk MCP server, tools: %s", sorted(t.tool_name for t in _tools))
        return _config, _tools


app = FastAPI(title="IT Helpdesk Agent", version="0.1.0")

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


def _agent_for(conversation_id: str) -> Agent:
    config, tools = get_runtime()
    with _lock:
        agent = SESSIONS.get(conversation_id)
        if agent is None:
            agent = build_agent(config, tools)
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
    return AskResponse(answer=_answer(req.question, req.conversation_id))


def _answer(question: str, conversation_id: str | None) -> str:
    if not question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty")
    try:
        agent = _agent_for(conversation_id or str(uuid.uuid4()))
    except Exception as exc:
        log.exception("agent not ready: LLM or MCP configuration missing or MCP server unreachable")
        raise HTTPException(status_code=503, detail="agent not ready") from exc
    try:
        result = agent(question)
    except Exception as exc:
        log.exception("agent invocation failed")
        raise HTTPException(status_code=500, detail="agent invocation failed") from exc
    return str(result)


# Choreo's console chat calls this shape.
class ChatRequest(BaseModel):
    message: str = Field(max_length=4000)
    session_id: str | None = Field(default=None, max_length=128)


class ChatResponse(BaseModel):
    response: str


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    return ChatResponse(response=_answer(req.message, req.session_id))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
