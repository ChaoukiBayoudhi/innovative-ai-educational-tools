# ChatGPT integration for `adaptive-digest-skill`

## Option A — MCP Streamable HTTP
```bash
pip install -e ".[mcp]"
python -m adaptive_digest_skill.server --transport http --port 8000
```
Expose via HTTPS (e.g. ngrok) and connect an MCP connector.

## Option B — Custom GPT Actions
1. Run `python integrations/chatgpt/http_bridge.py 8080`
2. Import `openapi.json` (or `openapi.yaml`) into a Custom GPT Action
3. Point the server URL at your HTTPS tunnel

Engine tools: build_asymmetric_digest
