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

CONFIG = Config.from_env()

# Demo-grade memory: one agent per conversation_id, lost on restart.
MAX_SESSIONS = 100
SESSIONS: "OrderedDict[str, Agent]" = OrderedDict()
_lock = threading.Lock()

_mcp_client = create_mcp_client(CONFIG)


@asynccontextmanager
async def lifespan(app):
    # The MCP server must be running first.
    _mcp_client.start()
    app.state.tools = _mcp_client.list_tools_sync()
    log.info("connected to helpdesk MCP server, tools: %s", sorted(t.tool_name for t in app.state.tools))
    yield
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


def _agent_for(conversation_id: str) -> Agent:
    with _lock:
        agent = SESSIONS.get(conversation_id)
        if agent is None:
            agent = build_agent(CONFIG, app.state.tools)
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
    except Exception as exc:
        log.exception("agent invocation failed")
        raise HTTPException(status_code=500, detail="agent invocation failed") from exc
    return AskResponse(answer=str(result))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080)
