# ChatGPT integration for `peer-review-calib-mcp`

## Option A — MCP Streamable HTTP
```bash
pip install -e ".[mcp]"
python -m peer_review_calib_mcp.server --transport http --port 8000
```
Expose via HTTPS (e.g. ngrok) and connect an MCP connector.

## Option B — Custom GPT Actions
1. Run `python integrations/chatgpt/http_bridge.py 8080`
2. Import `openapi.json` (or `openapi.yaml`) into a Custom GPT Action
3. Point the server URL at your HTTPS tunnel

Engine tools: calibrate_peer_reviews, detect_collusion_rings
