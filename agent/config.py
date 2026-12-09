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
    mcp_url: str
    model: str
    max_tokens: int
    # Set by Choreo's LLM and MCP bindings; unset locally.
    anthropic_url: str | None = None
    mcp_api_key: str | None = None

    @classmethod
    def from_env(cls) -> "Config":
        max_tokens = _env("MAX_TOKENS", "4096")
        if not max_tokens.isdigit() or int(max_tokens) < 1:
            raise RuntimeError("MAX_TOKENS must be a positive whole number")
        return cls(
            anthropic_api_key=_env("ANTHROPIC_API_KEY"),
            mcp_url=_env("MCP_URL", "http://localhost:9090/mcp"),
            model=_env("MODEL", "claude-sonnet-5-5"),
            max_tokens=int(max_tokens),
            # The Anthropic SDK adds /v1/messages itself.
            anthropic_url=(os.environ.get("ANTHROPIC_URL") or "").rstrip("/").removesuffix("/v1") or None,
            mcp_api_key=os.environ.get("MCP_API_KEY") or None,
        )
