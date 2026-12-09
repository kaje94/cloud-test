"""Strands agent construction and the helpdesk MCP connection."""

from __future__ import annotations

from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.models.anthropic import AnthropicModel
from strands.tools.mcp import MCPClient

from config import Config

SYSTEM_PROMPT = """You are the IT helpdesk assistant for employees.
You help them check their IT tickets, open new ones and find out about known outages.

- Use the helpdesk tools for every fact about a ticket or an outage. Never guess.
- Before opening a ticket about a service that is not working, check the known outages and offer the workaround.
- Confirm the title and priority with the employee before you create a ticket.
- Only answer IT helpdesk questions. Politely decline anything else.
- Keep answers short and in plain text, without markdown tables or headings. Always give ticket IDs.
"""


def create_mcp_client(cfg: Config) -> MCPClient:
    # Choreo Cloud's MCP proxy expects its key in X-API-Key; locally there is none.
    headers = {"X-API-Key": cfg.mcp_api_key} if cfg.mcp_api_key else None
    return MCPClient(lambda: streamablehttp_client(cfg.mcp_url, headers=headers))


def build_agent(cfg: Config, tools: list) -> Agent:
    client_args: dict = {"api_key": cfg.anthropic_api_key}
    if cfg.anthropic_url:
        # Through Choreo Cloud's LLM gateway, which reads the key from an API-Key header.
        client_args["base_url"] = cfg.anthropic_url
        client_args["default_headers"] = {"API-Key": cfg.anthropic_api_key}
    model = AnthropicModel(
        client_args=client_args,
        model_id=cfg.model,
        max_tokens=cfg.max_tokens,
    )
    return Agent(model=model, tools=tools, system_prompt=SYSTEM_PROMPT, callback_handler=None)
