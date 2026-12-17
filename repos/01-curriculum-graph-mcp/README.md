# curriculum-graph-mcp

**Prerequisite DAGs & Bloom coverage** — deterministic, zero-dependency Python engine with optional FastMCP transport, CLI, and Agent Skill.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Zero Core Deps](https://img.shields.io/badge/core%20deps-zero-brightgreen)
![MCP Ready](https://img.shields.io/badge/MCP-ready-purple)
![CI](https://img.shields.io/badge/CI-unittest-success)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Why This Tool Exists

LLM-only prompts invent numbers, schedules, and psychometric scores. `curriculum-graph-mcp` replaces guesswork with a **stdlib-only** `engine.py` that agents must call for verification-critical outputs.

## Research / Pedagogical Grounding

Curriculum graph theory; prerequisite integrity

## Architecture

```mermaid
flowchart LR
  artifacts[CourseArtifacts_or_JSON] --> engine[engine.py_stdlib]
  engine --> cli[cli.py]
  engine --> mcp[server.py_FastMCP]
  engine --> bridge[OpenAPI_http_bridge]
  cli --> agents[Claude_Cursor_Gemini_ChatGPT]
  mcp --> agents
  bridge --> agents
```

## Quickstart

```bash
pip install -e .
pip install -e ".[mcp]"   # optional FastMCP
# CLI (JSON in → JSON out) — see skill/SKILL.md and examples/
python -m curriculum_graph_mcp.server          # MCP stdio
python -m curriculum_graph_mcp.server --transport http --port 8000
```

## Tool API Reference

| Function | Inputs | Description |
|---|---|---|
| `build_curriculum_graph` | course_dir, save_path | Scan a course directory and construct its concept prerequisite DAG. |
| `check_prerequisites` | graph, concept, target_chapter | Verify whether a concept and all of its prerequisites are satisfied before target_chapter. |
| `detect_forward_references` | graph | Flag every concept or label used/required in a chapter earlier than its introduction. |
| `detect_cycles` | graph | Find directed prerequisite cycles using DFS. |
| `detect_orphan_and_drift` | graph, removed_concepts | Report missing definitions, cycles, orphan concepts, and downstream drift impact. |
| `get_concept_timeline` | graph, concept | Return introduced -> reinforced -> assessed timeline for one concept or all concepts. |
| `export_graph` | graph, fmt | Export the curriculum DAG as Mermaid, Graphviz DOT, or JSON. |
| `summarize_graph` | graph | Produce a concise summary combining counts and issue totals. |

Errors: invalid / empty inputs raise `ValueError` (or return structured issue lists). Engines never call network APIs.

## One-Click Integrations

### Claude Code
```bash
bash integrations/claude-code/install.sh
# or: claude mcp add curriculum-graph-mcp -- python3 -m curriculum_graph_mcp.server
```

### Cursor AI
Merge [`integrations/cursor/mcp.json`](integrations/cursor/mcp.json) into `.cursor/mcp.json` and copy the `.mdc` rule into `.cursor/rules/`.

### Gemini
Merge [`integrations/gemini/settings.json`](integrations/gemini/settings.json) into Gemini MCP settings; register `skill/SKILL.md` as a user skill.

### ChatGPT
Use MCP Streamable HTTP (`--transport http`) **or** `integrations/chatgpt/http_bridge.py` + `openapi.json` as Custom GPT Actions. See [`integrations/chatgpt/README.md`](integrations/chatgpt/README.md).

## Concrete Example

See [`examples/sample_input.json`](examples/sample_input.json) (and any course fixtures under `examples/`). Run the CLI or HTTP bridge, then compare against the engine’s deterministic JSON output.

## Testing & Development

```bash
python -m py_compile $(find . -name '*.py')
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Roadmap

- Richer fixtures and bilingual EN/FR golden files
- Expanded edge-case tests
- Optional Streamable HTTP hardening for remote MCP connectors

## License

MIT — see [LICENSE](LICENSE).
