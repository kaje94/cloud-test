"""Agent configuration, read from env at startup."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str | None = None) -> str:
    val = os.environ.get(name) or default
    if val is None:
        raise RuntimeError(f"Missing required env var: {name}")
    return val


@dataclass(frozen=True)
class Config:
    anthropic_api_key: str
    anthropic_url: str | None
    mcp_url: str
    mcp_api_key: str | None
    model: str
    max_tokens: int

    @classmethod
    def from_env(cls) -> "Config":
        max_tokens = _env("MAX_TOKENS", "4096")
        if not max_tokens.isdigit() or int(max_tokens) < 1:
            raise RuntimeError("MAX_TOKENS must be a positive whole number")
        return cls(
            anthropic_api_key=_env("ANTHROPIC_API_KEY"),
            # Set by a Choreo Cloud LLM binding; unset, the SDK calls Anthropic directly.
            anthropic_url=os.environ.get("ANTHROPIC_URL") or None,
            mcp_url=_env("MCP_URL", "http://localhost:9090/mcp"),
            # Set by a Choreo Cloud MCP binding; the MCP proxy wants it in X-API-Key.
            mcp_api_key=os.environ.get("MCP_API_KEY") or None,
            model=_env("MODEL", "claude-sonnet-5-5"),
            max_tokens=int(max_tokens),
        )
