# Safe Shell MCP Server

Minimal MCP server to run a safelisted set of commands on Linux/macOS.

## Quickstart

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python server.py
```

## 5ire configuration
Create a file named `mcp.json`:

```json
{
  "mcpServers": {
    "safe-shell": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["/absolute/path/to/server.py"],
      "env": {"PYTHONUNBUFFERED": "1"},
      "workingDirectory": "/absolute/path/to",
      "transport": "stdio",
      "enabled": true
    }
  }
}
```

- macOS: `~/Library/Application Support/5ire/mcp.json`
- Linux: `~/.config/5ire/mcp.json`

## Tools
- `list_commands()`
- `run_command(name, args=None, timeout_seconds=15)`

## Security
- No shell invocation
- Strict arg validation
- Timeout (1–60s)
- Output length capped
