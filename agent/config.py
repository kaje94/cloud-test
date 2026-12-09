"""Agent configuration, read from env on each request.

Locally these come from agent/.env. On Choreo Cloud the LLM binding ANTHROPIC injects ANTHROPIC_URL and
ANTHROPIC_API_KEY, and the MCP binding MCP injects MCP_URL and MCP_API_KEY. The first deploy has no bindings
yet, so a missing value is reported, not raised at startup.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _opt(name: str) -> str | None:
    return os.environ.get(name) or None


@dataclass(frozen=True)
class Config:
    anthropic_api_key: str | None
    anthropic_url: str | None
    mcp_url: str
    mcp_api_key: str | None
    model: str
    max_tokens: int

    @classmethod
    def from_env(cls) -> "Config":
        max_tokens = os.environ.get("MAX_TOKENS") or "4096"
        if not max_tokens.isdigit() or int(max_tokens) < 1:
            raise RuntimeError("MAX_TOKENS must be a positive whole number")
        url = _opt("ANTHROPIC_URL")
        if url:
            # The Anthropic SDK appends /v1/messages itself.
            url = url.rstrip("/")
            if url.endswith("/v1"):
                url = url[: -len("/v1")]
        return cls(
            anthropic_api_key=_opt("ANTHROPIC_API_KEY"),
            anthropic_url=url,
            mcp_url=_opt("MCP_URL") or "http://localhost:9090/mcp",
            mcp_api_key=_opt("MCP_API_KEY"),
            model=_opt("MODEL") or "claude-sonnet-5-5",
            max_tokens=int(max_tokens),
        )

    def missing(self) -> list[str]:
        """Names of required settings that are not set yet."""
        return [] if self.anthropic_api_key else ["ANTHROPIC_API_KEY"]
