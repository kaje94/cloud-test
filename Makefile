# Run the whole app locally: `make run`, then open http://localhost:3000. Ctrl+C stops all three parts.

PYTHON ?= python3
VENV := agent/.venv
STAMP := $(VENV)/.installed

.PHONY: run setup clean

run: setup
	@if [ -z "$$ANTHROPIC_API_KEY" ] && [ ! -f agent/.env ] && [ ! -f .env ]; then \
		echo "No Anthropic key: cp agent/.env.example agent/.env, then set ANTHROPIC_API_KEY."; exit 1; \
	fi
	@trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT; \
	(cd mcp-server && bal run) & bal_pid=$$!; \
	echo "Waiting for the MCP server on :9090 (the first build takes a while)..."; \
	until $(PYTHON) -c "import socket; socket.create_connection(('localhost', 9090), 1)" 2>/dev/null; do \
		kill -0 $$bal_pid 2>/dev/null || { echo "The MCP server stopped."; exit 1; }; \
		sleep 1; \
	done; \
	(cd agent && HOST=127.0.0.1 .venv/bin/python main.py) & \
	(cd web && $(PYTHON) -m http.server 3000 --bind 127.0.0.1) & \
	echo "Web chat: http://localhost:3000"; \
	wait

setup: $(STAMP)

$(STAMP): agent/requirements.txt
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install -q -r agent/requirements.txt
	@touch $@

clean:
	rm -rf $(VENV) mcp-server/target
