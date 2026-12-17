#!/usr/bin/env python3
"""Standardize all tool repos: hygiene, server HTTP, integrations, examples stubs, pyproject."""

from __future__ import annotations

import ast
import json
import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS = ROOT / "repos"
TEMPLATES = ROOT / "templates"
META = json.loads((ROOT / "tool_meta.json").read_text())

TOOL_META_BY_DIR = {m["dir"]: m for m in META}

PEDAGOGY = {
    "curriculum-graph-mcp": ("Prerequisite DAGs & Bloom coverage", "Curriculum graph theory; prerequisite integrity"),
    "slide-pacing-mcp": ("Cognitive load & slide pacing", "Sweller Cognitive Load Theory"),
    "course-sync-mcp": ("Cross-artifact course drift", "Single source of truth / content lockfiles"),
    "lab-forge-mcp": ("Sandbox labs + mutation testing", "Misconception-driven mutation testing"),
    "bug-lab-mcp": ("Deliberate bug-injection labs", "Debugging pedagogy / adversarial review"),
    "qcm-psychometrics-mcp": ("MCQ item analysis", "Classical Test Theory; distractor analysis"),
    "exam-isomorph-mcp": ("Isomorphic exam variants", "Fairness-preserving isomorphic generation"),
    "viva-agent": ("Oral defense questioning", "Socratic viva / illusion-of-competence probes"),
    "deep-probe-mcp": ("Deep Socratic probing", "Bloom Analyze/Evaluate/Create beyond recall"),
    "mental-model-mcp": ("Mental-model elicitation", "Misconception mapping"),
    "adaptive-digest-skill": ("Adaptive summarization", "Mastery-calibrated asymmetric compression"),
    "exam-lens-mcp": ("Post-exam diagnostics", "Error → concept heatmap"),
    "faded-example-mcp": ("Faded worked examples", "Sweller Expertise Reversal; Renkl fading L0–L4"),
    "rubric-calibrator-mcp": ("Inter-rater reliability", "Cohen's kappa; Quadratic Weighted Kappa"),
    "parsons-trace-mcp": ("Parsons + execution traces", "Parsons problems; sys.settrace tables"),
    "notation-lint-mcp": ("Math notation lint", "Cross-chapter symbol overload detection"),
    "cbm-calibration-mcp": ("Certainty-Based Marking", "Gardner-Medwin CBM; Brier score"),
    "bilingual-parity-mcp": ("EN/FR course parity", "Bilingual structural parity audit"),
    "ects-audit-mcp": ("ECTS/LMD progression", "LMD compensation; eliminatory marks"),
    "exam-slot-mcp": ("Conflict-free exam scheduling", "Constraint scheduling; fatigue caps"),
    "attendance-gate-mcp": ("Attendance standing", "Justified/unjustified absence budgets"),
    "jury-defense-mcp": ("PFE defense readiness & jury", "Conflict-free jury scheduling"),
    "appeal-triage-mcp": ("Grade appeal triage", "Arithmetic-first SLA triage; extension equity"),
    "workload-balance-mcp": ("Deadline & faculty load", "Hell-week detection; TD-equivalent balancing"),
}

CATEGORIES = {
    "Course Authoring": [
        "curriculum-graph-mcp", "slide-pacing-mcp", "course-sync-mcp",
        "notation-lint-mcp", "bilingual-parity-mcp", "adaptive-digest-skill",
    ],
    "Labs & Code Pedagogy": [
        "lab-forge-mcp", "bug-lab-mcp", "parsons-trace-mcp", "faded-example-mcp", "viva-agent",
    ],
    "Assessment & Psychometrics": [
        "qcm-psychometrics-mcp", "exam-isomorph-mcp", "rubric-calibrator-mcp",
        "cbm-calibration-mcp", "exam-lens-mcp",
    ],
    "Deep Understanding": ["deep-probe-mcp", "mental-model-mcp"],
    "Academic Administration": [
        "ects-audit-mcp", "exam-slot-mcp", "attendance-gate-mcp",
        "jury-defense-mcp", "appeal-triage-mcp", "workload-balance-mcp",
    ],
}


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if content.endswith("\n") else content + "\n")


def public_engine_fns(engine_path: Path) -> list[tuple[str, str]]:
    tree = ast.parse(engine_path.read_text())
    out = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            doc = (ast.get_docstring(node) or f"Call engine.{node.name}").split("\n")[0]
            out.append((node.name, doc))
    return out


def ensure_hygiene(repo: Path) -> None:
    write(repo / "LICENSE", (TEMPLATES / "LICENSE").read_text())
    write(repo / ".gitignore", (TEMPLATES / "gitignore").read_text())
    write(repo / ".github" / "workflows" / "ci.yml", (TEMPLATES / "ci.yml").read_text())


def patch_pyproject(repo: Path, meta: dict) -> None:
    ppt = repo / "pyproject.toml"
    text = ppt.read_text()
    mcp_script = f'{meta["project_name"]} = "{meta["pkg"]}.server:main"'
    if f'{meta["project_name"]} =' not in text and f'{meta["project_name"]}=' not in text:
        if "[project.scripts]" in text:
            # append mcp script after scripts section first line of entries
            text = text.replace(
                "[project.scripts]\n",
                f"[project.scripts]\n{mcp_script}\n",
            )
        else:
            text += f"\n[project.scripts]\n{mcp_script}\n"
        ppt.write_text(text)


SERVER_MAIN_BLOCK = '''
def main(argv: list[str] | None = None) -> int:
    """Run the MCP server over stdio (default) or Streamable HTTP."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__ or "MCP server")
    parser.add_argument(
        "--transport",
        choices=("stdio", "http"),
        default="stdio",
        help="MCP transport (default: stdio)",
    )
    parser.add_argument("--port", type=int, default=8000, help="HTTP port when --transport http")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP host when --transport http")
    args = parser.parse_args(argv)

    try:
        server = _create_fastmcp_server()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.transport == "stdio":
        server.run()
        return 0

    # Streamable HTTP / SSE for remote connectors (ChatGPT, ngrok, etc.)
    run = getattr(server, "run", None)
    try:
        # Prefer FastMCP run(transport=...) when supported
        server.run(transport="streamable-http", host=args.host, port=args.port)
        return 0
    except TypeError:
        pass
    try:
        server.run(transport="sse", host=args.host, port=args.port)
        return 0
    except TypeError:
        print(
            "This mcp version does not support HTTP/SSE transport via run(). "
            "Upgrade mcp>=1.2.0 or use integrations/chatgpt/http_bridge.py.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
'''


def rewrite_admin_server(repo: Path, meta: dict) -> None:
    """Rewrite 19-24 style servers to unified FastMCP + main + HTTP."""
    pkg = meta["pkg"]
    slug = meta["project_name"]
    engine = repo / "src" / pkg / "engine.py"
    fns = public_engine_fns(engine)
    imports = ", ".join(name for name, _ in fns)
    tools = []
    for name, doc in fns:
        # Inspect signature lightly via AST
        tree = ast.parse(engine.read_text())
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        params = []
        call_args = []
        defaults = list(node.args.defaults)
        # pad defaults to match args
        num_args = len(node.args.args)
        num_def = len(defaults)
        for i, a in enumerate(node.args.args):
            if a.arg == "self":
                continue
            has_default = i >= num_args - num_def
            ann = "Any"
            if a.annotation:
                ann = ast.unparse(a.annotation)
            if has_default:
                dval = defaults[i - (num_args - num_def)]
                params.append(f"{a.arg}: {ann} = {ast.unparse(dval)}")
            else:
                params.append(f"{a.arg}: {ann}")
            call_args.append(a.arg)
        sig = ", ".join(params)
        call = ", ".join(call_args)
        tools.append(
            textwrap.dedent(
                f'''
                @mcp.tool()
                def tool_{name}({sig}) -> str:
                    """{doc}"""
                    result = {name}({call})
                    if isinstance(result, str):
                        return result
                    return json.dumps(result, indent=2, default=str)
                '''
            ).strip()
        )
    body = "\n\n    ".join(tools)
    content = f'''"""MCP server for {slug} (stdio + optional Streamable HTTP)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import {imports}


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI."
        ) from exc

    mcp = FastMCP("{slug}")

    {body}

    return mcp


{SERVER_MAIN_BLOCK}
'''
    write(repo / "src" / pkg / "server.py", content)


def patch_existing_server(repo: Path, meta: dict) -> None:
    path = repo / "src" / meta["pkg"] / "server.py"
    text = path.read_text()
    # Ensure create function name exists
    if "def build_server" in text and "def _create_fastmcp_server" not in text:
        rewrite_admin_server(repo, meta)
        return
    # Replace or append main + __main__
    if "def main" in text:
        # Remove old main and __main__ block, append new
        text = re.sub(
            r"\ndef main\([\s\S]*?(?=\nif __name__|\Z)",
            "\n",
            text,
        )
        text = re.sub(r"\nif __name__ == [\"']__main__[\"']:[\s\S]*\Z", "\n", text)
        # ensure sys imported
        if "import sys" not in text:
            text = text.replace("from __future__ import annotations\n", "from __future__ import annotations\nimport sys\n")
        text = text.rstrip() + "\n" + SERVER_MAIN_BLOCK
        # Fix: old main called _create_fastmcp_server — our new main does too
        write(path, text)
    else:
        rewrite_admin_server(repo, meta)


def ensure_examples(repo: Path, meta: dict) -> None:
    ex = repo / "examples"
    if ex.exists() and any(ex.rglob("*")):
        # still ensure sample_input.json if missing for JSON tools
        if not (ex / "sample_input.json").exists() and not list(ex.glob("*.json")):
            pass
        else:
            return
    ex.mkdir(exist_ok=True)
    slug = meta["project_name"]
    samples = {
        "exam-isomorph-mcp": {
            "input": {"template_id": "linear_system_2x2", "count": 2, "seed": 42},
            "note": "CLI: exam-isomorph-cli list",
        },
        "viva-agent": {
            "input": {"code": "def add(a,b):\\n    return a+b\\n", "duration_minutes": 5},
        },
        "deep-probe-mcp": {
            "input": {"concept": "Transformers", "constraint": "bounded memory", "assumption": "stationary inputs"},
        },
        "mental-model-mcp": {
            "input": {"student_explanation": "Gradient descent always finds the global minimum."},
        },
        "adaptive-digest-skill": {
            "input": {
                "topics": [{"name": "SQL joins", "mastery": 0.9}, {"name": "Transactions", "mastery": 0.3}],
                "error_logs": [{"topic": "Transactions", "error": "lost update"}],
            },
        },
        "exam-lens-mcp": {
            "input": {"course_dir": "./course_fixture"},
        },
        "faded-example-mcp": {
            "input": {
                "problem_title": "Binary search",
                "steps": ["set lo/hi", "mid", "compare", "narrow", "return"],
                "direction": "forward",
            },
        },
        "rubric-calibrator-mcp": {
            "input": {
                "rater_a": [4, 3, 5, 4, 2],
                "rater_b": [4, 4, 5, 3, 2],
                "criteria": [
                    {"name": "Clarity", "levels": {"3": "good writing", "2": "adequate", "1": "poor"}}
                ],
            },
        },
        "parsons-trace-mcp": {
            "input": {"code": "def f(x):\\n    y = x + 1\\n    return y\\n", "func_name": "f", "args": [3]},
        },
        "notation-lint-mcp": {
            "input": {"course_dir": "./course_fixture"},
        },
        "cbm-calibration-mcp": {
            "input": {
                "responses": [
                    {"correct": True, "certainty": 3},
                    {"correct": False, "certainty": 3},
                    {"correct": True, "certainty": 1},
                ]
            },
        },
        "bilingual-parity-mcp": {
            "input": {"en_path": "./course_fixture/en.md", "fr_path": "./course_fixture/fr.md"},
        },
        "ects-audit-mcp": {
            "input": {
                "student_record": {
                    "student_id": "S101",
                    "modules": [
                        {"id": "ALG", "semester": "S1", "ue": "UE1", "grade": 13.0, "coef": 2, "credits": 4},
                        {"id": "DB", "semester": "S1", "ue": "UE1", "grade": 8.0, "coef": 1, "credits": 2},
                        {"id": "SEC", "semester": "S1", "ue": "UE2", "grade": 4.0, "coef": 1, "credits": 4},
                    ],
                },
                "degree_rules": {"required_credits": 10, "pass_mark": 10.0, "eliminatory_mark": 5.0},
            },
        },
        "exam-slot-mcp": {
            "input": {
                "exams": [{"id": "E1", "students": ["A", "B"], "duration": 2}],
                "slots": ["Mon-9", "Mon-14"],
                "rooms": [{"id": "R1", "capacity": 30}],
                "proctors": ["P1", "P2"],
            },
        },
        "attendance-gate-mcp": {
            "input": {
                "records": [
                    {"student_id": "S1", "session": "W1", "status": "present"},
                    {"student_id": "S1", "session": "W2", "status": "absent_unjustified"},
                ],
                "policy": {"max_unjustified": 3, "warn_at": 2},
            },
        },
        "jury-defense-mcp": {
            "input": {
                "submissions": [
                    {"id": "T1", "milestones": ["report", "code", "slides"], "supervisor": "DrA"}
                ],
                "required_milestones": ["report", "code", "slides"],
            },
        },
        "appeal-triage-mcp": {
            "input": {
                "appeals": [
                    {
                        "id": "A1",
                        "student_id": "S1",
                        "component_scores": [4, 5, 3],
                        "recorded_total": 11,
                        "age_days": 6,
                        "evidence_attached": True,
                    }
                ],
                "sla_days": 5,
            },
        },
        "workload-balance-mcp": {
            "input": {
                "assessments": [
                    {"title": "Lab1", "week": 5, "weight": 2},
                    {"title": "Exam", "week": 5, "weight": 3},
                    {"title": "Essay", "week": 6, "weight": 1},
                ],
                "week_cap_weight": 3.0,
            },
        },
    }
    payload = samples.get(slug, {"input": {"note": f"See CLI for {slug}"}})
    write(ex / "sample_input.json", json.dumps(payload, indent=2))
    # minimal fixtures for path-based tools
    if slug in {"exam-lens-mcp", "notation-lint-mcp"}:
        fix = ex / "course_fixture"
        fix.mkdir(exist_ok=True)
        write(fix / "ch01.md", "# Intro\\n\\nDefine $x$ as input.\\n\\n## Concept: Gradient\\n")
        write(fix / "ch02.tex", "\\\\section{Training}\\nLet $x$ be learning rate.\\n")
    if slug == "bilingual-parity-mcp":
        fix = ex / "course_fixture"
        fix.mkdir(exist_ok=True)
        write(fix / "en.md", "# Attention\\n\\n$$E=mc^2$$\\n\\n```python\\nprint(1)\\n```\\n\\n## Exercise 1\\n")
        write(fix / "fr.md", "# Attention\\n\\n$$E=mc^2$$\\n\\n```python\\nprint(1)\\n```\\n\\n## Exercice 1\\n")


def write_integrations(repo: Path, meta: dict) -> None:
    slug = meta["project_name"]
    pkg = meta["pkg"]
    fns = [f["name"] for f in meta["functions"]]

    write(
        repo / "integrations" / "claude-code" / "install.sh",
        textwrap.dedent(
            f'''\
            #!/usr/bin/env bash
            set -euo pipefail
            ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
            pip install -e "$ROOT.[mcp]"
            claude mcp add {slug} -- python3 -m {pkg}.server
            mkdir -p "$HOME/.claude/skills/{slug}"
            cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/{slug}/SKILL.md"
            echo "Installed {slug} for Claude Code."
            '''
        ),
    )
    write(
        repo / "integrations" / "claude-code" / ".mcp.json",
        json.dumps(
            {
                "mcpServers": {
                    slug: {
                        "command": "python3",
                        "args": ["-m", f"{pkg}.server"],
                        "cwd": "${workspaceFolder}",
                    }
                }
            },
            indent=2,
        ),
    )
    write(
        repo / "integrations" / "cursor" / "mcp.json",
        json.dumps(
            {
                "mcpServers": {
                    slug: {
                        "command": "python3",
                        "args": ["-m", f"{pkg}.server"],
                    }
                }
            },
            indent=2,
        ),
    )
    write(
        repo / "integrations" / "cursor" / f"{slug}.mdc",
        textwrap.dedent(
            f'''\
            ---
            description: When to call the {slug} MCP tool vs editing files directly
            globs:
            alwaysApply: false
            ---

            # {slug}

            Use the `{slug}` MCP / CLI for **deterministic verification** (numbers, schedules,
            psychometrics, graphs). Do **not** invent scores, conflicts, or kappa values in prose.

            Prefer `python3 -m {pkg}.server` (MCP) or the package CLI with JSON in → JSON out.
            Edit course files directly only for authoring; then re-run this tool to verify.
            '''
        ),
    )
    write(
        repo / "integrations" / "gemini" / "settings.json",
        json.dumps(
            {
                "mcpServers": {
                    slug: {
                        "command": "python3",
                        "args": ["-m", f"{pkg}.server"],
                    }
                }
            },
            indent=2,
        ),
    )
    write(
        repo / "integrations" / "gemini" / "README.md",
        f"Register `{slug}` via `settings.json` mcpServers, then copy `skill/SKILL.md` into your Gemini user skills folder.\n",
    )

    # OpenAPI + HTTP bridge
    paths = {}
    for fn in fns:
        paths[f"/tools/{fn}"] = {
            "post": {
                "operationId": fn,
                "summary": fn,
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {"type": "object"}}},
                },
                "responses": {
                    "200": {
                        "description": "Engine result",
                        "content": {"application/json": {"schema": {"type": "object"}}},
                    }
                },
            }
        }
    openapi = {
        "openapi": "3.1.0",
        "info": {"title": slug, "version": "0.1.0"},
        "paths": paths,
    }
    write(repo / "integrations" / "chatgpt" / "openapi.yaml", json.dumps(openapi, indent=2))
    # Also write a proper yaml-ish openapi as json is fine for GPT Actions import; add .json too
    write(repo / "integrations" / "chatgpt" / "openapi.json", json.dumps(openapi, indent=2))

    fn_list = ", ".join(fns)
    write(
        repo / "integrations" / "chatgpt" / "http_bridge.py",
        textwrap.dedent(
            f'''\
            #!/usr/bin/env python3
            """Stdlib HTTP bridge exposing engine functions for Custom GPT Actions / ngrok."""

            from __future__ import annotations

            import json
            import sys
            from http.server import BaseHTTPRequestHandler, HTTPServer
            from pathlib import Path
            from urllib.parse import urlparse

            ROOT = Path(__file__).resolve().parents[2]
            sys.path.insert(0, str(ROOT / "src"))

            import {pkg}.engine as engine  # noqa: E402

            TOOLS = {{{", ".join(repr(f) + ": engine." + f for f in fns)}}}


            class Handler(BaseHTTPRequestHandler):
                def _json(self, code: int, payload: object) -> None:
                    body = json.dumps(payload, default=str).encode()
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

                def do_GET(self) -> None:  # noqa: N802
                    if urlparse(self.path).path in ("/", "/health"):
                        self._json(200, {{"ok": True, "tools": list(TOOLS)}})
                        return
                    self._json(404, {{"error": "not_found"}})

                def do_POST(self) -> None:  # noqa: N802
                    path = urlparse(self.path).path
                    prefix = "/tools/"
                    if not path.startswith(prefix):
                        self._json(404, {{"error": "not_found"}})
                        return
                    name = path[len(prefix) :]
                    fn = TOOLS.get(name)
                    if fn is None:
                        self._json(404, {{"error": "unknown_tool", "tool": name}})
                        return
                    length = int(self.headers.get("Content-Length", "0"))
                    raw = self.rfile.read(length) if length else b"{{}}"
                    try:
                        payload = json.loads(raw.decode() or "{{}}")
                    except json.JSONDecodeError:
                        self._json(400, {{"error": "invalid_json"}})
                        return
                    if not isinstance(payload, dict):
                        self._json(400, {{"error": "body_must_be_object"}})
                        return
                    try:
                        result = fn(**payload)
                    except TypeError as exc:
                        self._json(400, {{"error": "bad_arguments", "detail": str(exc)}})
                        return
                    except Exception as exc:  # noqa: BLE001
                        self._json(500, {{"error": "engine_error", "detail": str(exc)}})
                        return
                    self._json(200, result)

                def log_message(self, fmt: str, *args) -> None:
                    sys.stderr.write("%s - %s\\n" % (self.address_string(), fmt % args))


            def main() -> int:
                host, port = "127.0.0.1", 8080
                if len(sys.argv) > 1:
                    port = int(sys.argv[1])
                httpd = HTTPServer((host, port), Handler)
                print(f"http_bridge for {slug} on http://{{host}}:{{port}} tools={{list(TOOLS)}}", flush=True)
                httpd.serve_forever()
                return 0


            if __name__ == "__main__":
                raise SystemExit(main())
            '''
        ),
    )
    write(
        repo / "integrations" / "chatgpt" / "README.md",
        textwrap.dedent(
            f'''\
            # ChatGPT integration for `{slug}`

            ## Option A — MCP Streamable HTTP
            ```bash
            pip install -e ".[mcp]"
            python -m {pkg}.server --transport http --port 8000
            ```
            Expose via HTTPS (e.g. ngrok) and connect an MCP connector.

            ## Option B — Custom GPT Actions
            1. Run `python integrations/chatgpt/http_bridge.py 8080`
            2. Import `openapi.json` (or `openapi.yaml`) into a Custom GPT Action
            3. Point the server URL at your HTTPS tunnel

            Engine tools: {fn_list}
            '''
        ),
    )


def awesome_readme(repo: Path, meta: dict) -> None:
    slug = meta["project_name"]
    pkg = meta["pkg"]
    tagline, grounding = PEDAGOGY.get(slug, ("Verification-first education tool", "Deterministic pedagogy engines"))
    fns = meta["functions"]
    rows = "\n".join(
        f"| `{f['name']}` | {', '.join(f['args']) or '—'} | {f['doc'] or 'See engine docstring'} |"
        for f in fns
    )
    content = f'''# {slug}

**{tagline}** — deterministic, zero-dependency Python engine with optional FastMCP transport, CLI, and Agent Skill.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Zero Core Deps](https://img.shields.io/badge/core%20deps-zero-brightgreen)
![MCP Ready](https://img.shields.io/badge/MCP-ready-purple)
![CI](https://img.shields.io/badge/CI-unittest-success)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Why This Tool Exists

LLM-only prompts invent numbers, schedules, and psychometric scores. `{slug}` replaces guesswork with a **stdlib-only** `engine.py` that agents must call for verification-critical outputs.

## Research / Pedagogical Grounding

{grounding}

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
python -m {pkg}.server          # MCP stdio
python -m {pkg}.server --transport http --port 8000
```

## Tool API Reference

| Function | Inputs | Description |
|---|---|---|
{rows}

Errors: invalid / empty inputs raise `ValueError` (or return structured issue lists). Engines never call network APIs.

## One-Click Integrations

### Claude Code
```bash
bash integrations/claude-code/install.sh
# or: claude mcp add {slug} -- python3 -m {pkg}.server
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
'''
    write(repo / "README.md", content)


def process_all() -> None:
    for meta in META:
        repo = REPOS / meta["dir"]
        print(f"standardize {meta['dir']}...")
        ensure_hygiene(repo)
        patch_pyproject(repo, meta)
        patch_existing_server(repo, meta)
        ensure_examples(repo, meta)
        write_integrations(repo, meta)
        awesome_readme(repo, meta)
    print("done", len(META))


if __name__ == "__main__":
    process_all()
