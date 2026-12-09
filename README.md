# IT Helpdesk agent

An IT helpdesk assistant that runs on a laptop. Three parts:

| Folder | What | Runs on |
|---|---|---|
| `mcp-server/` | Ballerina MCP server with four tools over in-memory data: `list_my_tickets`, `get_ticket`, `create_ticket`, `list_known_outages` | `http://localhost:9090/mcp` |
| `agent/` | Python agent (Strands Agents, Claude) that uses the MCP tools, with a `POST /chat` API | `http://localhost:8080` |
| `web/` | Static chat page that calls the agent | `http://localhost:3000` |

## Prerequisites

- Ballerina Swan Lake (`bal`)
- Python 3.11 or later
- An Anthropic API key

## Run locally

Start each in its own terminal, in this order.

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

## Chat API

```sh
curl -s localhost:8080/chat -H 'Content-Type: application/json' \
  -d '{"message": "What tickets do I have open?", "session_id": "demo"}'
```

Returns `{"response": "...", "session_id": "demo"}`. Reuse a `session_id` to continue a conversation.
