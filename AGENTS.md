# IT Helpdesk agent on Choreo Cloud

An IT helpdesk assistant: a Python agent (Strands Agents, Claude) that answers employees' IT questions using a
Ballerina MCP server's ticket and outage tools. It runs locally (see `README.md`) and on Choreo Cloud, organization
`tooling-team`, project `test-demo-cli-3`, built from branch `choreo-deploy` of
`https://github.com/kaje94/cloud-test`.

## Components

| Component | Kind | Path |
|---|---|---|
| `helpdesk-mcp` | MCP integration (Ballerina, `wso2-integrator`, type `mcp-server`) | `mcp-server/` |
| `test-demo-cli-3-agent` | Agent (Python 3.11, chat interface) | `agent/` |

`web/` is a local-only chat page and is not deployed.

Calls:

- `test-demo-cli-3-agent` → `helpdesk-mcp`: MCP binding `MCP` (injects `MCP_URL`, `MCP_API_KEY`).
- `test-demo-cli-3-agent` → Claude: LLM binding `ANTHROPIC` to provider `it-helpdesk-anthropic` (injects `ANTHROPIC_URL`,
  `ANTHROPIC_API_KEY`, `ANTHROPIC_PROVIDER`).

No secrets are set by hand: the Anthropic key lives in the LLM provider.

## Steps

1. **Create the MCP integration.**
   `choreo intg integration create helpdesk-mcp --type mcp-server --runtime wso2-integrator --repo https://github.com/kaje94/cloud-test --branch choreo-deploy --path mcp-server`
   **Done when** `choreo intg integration build list helpdesk-mcp-a8ce` shows a successful build.
2. **Create the agent.**
   `choreo am agent create test-demo-cli-3-agent --repo https://github.com/kaje94/cloud-test --branch choreo-deploy --path agent --language python --language-version 3.11 --run-command "python main.py" --interface chat --env-var HOST=0.0.0.0 --env-var PORT=8000`
   **Done when** `choreo am agent deployment show test-demo-cli-3-agent` shows the first build and deploy finished.
3. **Bind the LLM provider.**
   `choreo am agent llm create test-demo-cli-3-agent --name ANTHROPIC --provider it-helpdesk-anthropic`
   **Done when** the agent lists the `ANTHROPIC` LLM binding.
4. **Deploy the MCP integration** to development.
   **Done when** its deployment is active and its MCP proxy is `Deployed` in development.
5. **Bind the MCP proxy.**
   `choreo am agent mcp create test-demo-cli-3-agent --name MCP --proxy mcp-helpdesk-mcp-a8ce-mcp-1d44da93`
   **Done when** the agent lists the `MCP` binding.
6. **Redeploy the agent** so it picks up both bindings.
   **Done when** `needsDeploy` is false and `choreo am agent chat test-demo-cli-3-agent` answers "What tickets do I have
   open?" with ticket IDs.

## Change

This app runs on Choreo Cloud. A change request is done only when the change is live: commit and push to
`choreo-deploy`, then `build run` and deploy each changed component with the `choreo` CLI, then check it (for the
agent, a chat with `choreo am agent chat test-demo-cli-3-agent`).
