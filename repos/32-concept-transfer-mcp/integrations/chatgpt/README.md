# ChatGPT integration for `concept-transfer-mcp`

## Option A — MCP Streamable HTTP
```bash
pip install -e ".[mcp]"
python -m concept_transfer_mcp.server --transport http --port 8000
```
Expose via HTTPS (e.g. ngrok) and connect an MCP connector.

## Option B — Custom GPT Actions
1. Run `python integrations/chatgpt/http_bridge.py 8080`
2. Import `openapi.json` (or `openapi.yaml`) into a Custom GPT Action
3. Point the server URL at your HTTPS tunnel

Engine tools: generate_transfer_prompts, verify_transfer_answer
