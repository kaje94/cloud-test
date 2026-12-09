# IT Helpdesk agent

![Browser chat on port 3000 calls the Python agent's POST /ask on port 8000, which uses Claude and the Ballerina MCP server's tools on port 9090.](docs/architecture-local.svg)

An IT helpdesk assistant that runs on a laptop. Three parts:

| Folder | What | Runs on |
|---|---|---|
| `mcp-server/` | Ballerina MCP server with four tools over in-memory data: `list_my_tickets`, `get_ticket`, `create_ticket`, `list_known_outages` | `http://localhost:9090/mcp` |
| `agent/` | Python agent (Strands Agents, Claude) that uses the MCP tools, with a `POST /ask` API | `http://localhost:8000` |
| `web/` | Static chat page that calls the agent | `http://localhost:3000` |

## Prerequisites

- Ballerina Swan Lake (`bal`)
- Python 3.11 or later
- An Anthropic API key

## Run locally

Set the key once: `cp agent/.env.example agent/.env`, then set `ANTHROPIC_API_KEY` in `agent/.env`.

Run everything at once:

```sh
make run
```

It creates the agent's virtualenv on the first run, starts the MCP server, waits for it, then starts the agent and
the web chat. Ctrl+C stops all three.

Or start each in its own terminal, in this order.

1. MCP server:

   ```sh
   cd mcp-server && bal run
   ```

2. Agent:

   ```sh
   cd agent
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env   # then set ANTHROPIC_API_KEY
   python main.py
   ```

3. Web chat:

   ```sh
   cd web && python -m http.server 3000
   ```

Open http://localhost:3000 and ask "What tickets do I have open?" or "The VPN keeps dropping".

## Ask API

```sh
curl -s localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "What tickets do I have open?", "conversation_id": "demo"}'
```

Returns `{"answer": "..."}`. Reuse a `conversation_id` to continue a conversation.

## Deploy on Choreo

The app runs on Choreo Cloud in the project `demo-run-6`, `development` environment, built from the `manual-run-5` branch. `web/` stays local.

| Component | Kind | Path | Bindings |
|---|---|---|---|
| `helpdesk-mcp` | MCP integration (Ballerina) | `mcp-server/` | Published as an MCP proxy |
| `helpdesk-agent-run-5` | Agent (Python, chat interface, port 8000) | `agent/` | LLM `ANTHROPIC` → `it-helpdesk-anthropic`; MCP `MCP` → `helpdesk-mcp` proxy |

The bindings inject `ANTHROPIC_URL`, `ANTHROPIC_API_KEY`, `MCP_URL` and `MCP_API_KEY`. The agent answers `503` until
they are set. Choreo's console chat calls `POST /chat` (`{message, session_id}` → `{response}`); `POST /ask` still works.

Tickets and conversations are in memory, so every redeploy resets them.

After a change, push, then rebuild and redeploy only what changed:

```sh
choreo project use demo-run-6
choreo intg integration build run <helpdesk-mcp id> --wait   # the id: choreo intg integration list
choreo intg integration deploy <helpdesk-mcp id> --build <build> --wait
choreo am agent build run helpdesk-agent-run-5 --wait
choreo am agent deploy helpdesk-agent-run-5 --wait
choreo am agent chat helpdesk-agent-run-5 --message "What tickets do I have open?"
```
