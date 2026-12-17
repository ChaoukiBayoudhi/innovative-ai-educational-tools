# Innovative AI Educational Tools

Verification-first **MCP servers**, **Agent Skills**, and **CLIs** for university teaching, assessment engineering, and academic administration — bilingual EN/FR Computer Science, AI, Secure Coding, and Software Engineering.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Zero Core Deps](https://img.shields.io/badge/core%20deps-zero-brightgreen)
![MCP Ready](https://img.shields.io/badge/MCP-ready-purple)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**Hub repo:** [ChaoukiBayoudhi/innovative-ai-educational-tools](https://github.com/ChaoukiBayoudhi/innovative-ai-educational-tools)

Each tool ships as a public standalone repository under [`ChaoukiBayoudhi`](https://github.com/ChaoukiBayoudhi) with the same architecture:

`engine.py` (stdlib only) → `cli.py` | `server.py` (optional FastMCP) | OpenAPI HTTP bridge → Claude Code / Cursor / Gemini / ChatGPT

## Why this suite

Public education MCP servers are mostly LMS read wrappers. Tutoring stacks focus on RAG chat personas. This suite fills the gap with **deterministic, zero-dependency engines** agents must call instead of inventing scores, schedules, or psychometric numbers.

## Architecture

```mermaid
flowchart LR
  artifacts[CourseArtifacts_JSON] --> engine[engine.py_stdlib]
  engine --> cli[cli.py]
  engine --> mcp[server.py_FastMCP]
  engine --> bridge[OpenAPI_http_bridge]
  cli --> agents[Claude_Cursor_Gemini_ChatGPT]
  mcp --> agents
  bridge --> agents
```

## Catalog (24 tools)

### Course Authoring

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 01 | [curriculum-graph-mcp](https://github.com/ChaoukiBayoudhi/curriculum-graph-mcp) | Prerequisite DAG, cycles/orphans, Bloom coverage |
| 02 | [slide-pacing-mcp](https://github.com/ChaoukiBayoudhi/slide-pacing-mcp) | Cognitive-load Beamer/Markdown pacing |
| 03 | [course-sync-mcp](https://github.com/ChaoukiBayoudhi/course-sync-mcp) | Cross-artifact drift & glossary parity |
| 11 | [adaptive-digest-skill](https://github.com/ChaoukiBayoudhi/adaptive-digest-skill) | Mastery-calibrated asymmetric digests |
| 16 | [notation-lint-mcp](https://github.com/ChaoukiBayoudhi/notation-lint-mcp) | Math symbol overload linter |
| 18 | [bilingual-parity-mcp](https://github.com/ChaoukiBayoudhi/bilingual-parity-mcp) | EN/FR structural parity auditor |

### Labs & Code Pedagogy

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 04 | [lab-forge-mcp](https://github.com/ChaoukiBayoudhi/lab-forge-mcp) | Sandbox labs + misconception mutants |
| 05 | [bug-lab-mcp](https://github.com/ChaoukiBayoudhi/bug-lab-mcp) | Surgical bug-injection labs |
| 08 | [viva-agent](https://github.com/ChaoukiBayoudhi/viva-agent) | Oral-defense questioning protocol |
| 13 | [faded-example-mcp](https://github.com/ChaoukiBayoudhi/faded-example-mcp) | Renkl/Sweller faded examples L0–L4 |
| 15 | [parsons-trace-mcp](https://github.com/ChaoukiBayoudhi/parsons-trace-mcp) | Parsons problems + `sys.settrace` tables |

### Assessment & Psychometrics

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 06 | [qcm-psychometrics-mcp](https://github.com/ChaoukiBayoudhi/qcm-psychometrics-mcp) | MCQ item analysis & distractors |
| 07 | [exam-isomorph-mcp](https://github.com/ChaoukiBayoudhi/exam-isomorph-mcp) | Fair isomorphic exam variants |
| 12 | [exam-lens-mcp](https://github.com/ChaoukiBayoudhi/exam-lens-mcp) | Post-exam concept heatmap |
| 14 | [rubric-calibrator-mcp](https://github.com/ChaoukiBayoudhi/rubric-calibrator-mcp) | Kappa / QWK + EN/FR ambiguity lint |
| 17 | [cbm-calibration-mcp](https://github.com/ChaoukiBayoudhi/cbm-calibration-mcp) | Gardner-Medwin CBM + Brier |

### Deep Understanding

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 09 | [deep-probe-mcp](https://github.com/ChaoukiBayoudhi/deep-probe-mcp) | Socratic Bloom Analyze/Evaluate/Create probes |
| 10 | [mental-model-mcp](https://github.com/ChaoukiBayoudhi/mental-model-mcp) | Causal mental-model elicitation |

### Academic Administration

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 19 | [ects-audit-mcp](https://github.com/ChaoukiBayoudhi/ects-audit-mcp) | LMD/ECTS compensation & retakes |
| 20 | [exam-slot-mcp](https://github.com/ChaoukiBayoudhi/exam-slot-mcp) | Conflict-free exam scheduling |
| 21 | [attendance-gate-mcp](https://github.com/ChaoukiBayoudhi/attendance-gate-mcp) | Absence budgets & ledger integrity |
| 22 | [jury-defense-mcp](https://github.com/ChaoukiBayoudhi/jury-defense-mcp) | PFE readiness & jury scheduling |
| 23 | [appeal-triage-mcp](https://github.com/ChaoukiBayoudhi/appeal-triage-mcp) | Grade-appeal triage & extension equity |
| 24 | [workload-balance-mcp](https://github.com/ChaoukiBayoudhi/workload-balance-mcp) | Hell-week deadlines & TD-eq load |

### Phase 5 — Next Wave (#25–#32)

| # | Tool | GitHub | Capability |
|---|---|---|---|
| 25 | [accreditation-matrix-mcp](https://github.com/ChaoukiBayoudhi/accreditation-matrix-mcp) | ABET/CTI/EUR-ACE/AACSB CLO↔outcome evidence gaps |
| 26 | [udl-accessibility-mcp](https://github.com/ChaoukiBayoudhi/udl-accessibility-mcp) | Local UDL/WCAG structural audit for `.tex`/`.md`/`.html` |
| 27 | [peer-review-calib-mcp](https://github.com/ChaoukiBayoudhi/peer-review-calib-mcp) | Outlier reviewers, consensus weights, collusion rings |
| 28 | [plagiarism-style-mcp](https://github.com/ChaoukiBayoudhi/plagiarism-style-mcp) | Privacy-first draft-evolution stylometry (explainable) |
| 29 | [syllabus-contract-mcp](https://github.com/ChaoukiBayoudhi/syllabus-contract-mcp) | Weights/policies/calendar machine-checkable contract |
| 30 | [lab-env-preflight-mcp](https://github.com/ChaoukiBayoudhi/lab-env-preflight-mcp) | `env-contract.yaml` classroom readiness verifier |
| 31 | [feedback-quality-mcp](https://github.com/ChaoukiBayoudhi/feedback-quality-mcp) | Nicol & Macfarlane-Dick feedback quality audit |
| 32 | [concept-transfer-mcp](https://github.com/ChaoukiBayoudhi/concept-transfer-mcp) | Far-transfer Domain A→B prompts + answer checks |

Local working copies live under [`repos/`](repos/). Original zip backups remain in [`archives/`](archives/).

## Unified installer

```bash
python3 install_all.py --list
python3 install_all.py --tools all --cursor --claude --gemini
# then for each selected tool:
pip install -e "repos/01-curriculum-graph-mcp[mcp]"
```

Per-tool integration snippets: `repos/<NN-slug>/integrations/{claude-code,cursor,gemini,chatgpt}/`.

## Design invariants

1. **Zero third-party runtime deps** in `engine.py` (stdlib only).
2. Optional FastMCP (`mcp>=1.2.0`) in `server.py` — stdio + `--transport http`.
3. CLI: JSON in → JSON out for every primary capability.
4. `skill/SKILL.md` teaches agents *when* to call the engine (never invent numbers).

## Verify locally

```bash
export PY=python3
for d in repos/*/; do
  (cd "$d" && $PY -m py_compile $(find . -name '*.py') && PYTHONPATH=src $PY -m unittest discover -s tests -v)
done
```

## License

MIT for hub scripts and each published tool repository.
