# Master Handoff & Execution Playbook for Cursor AI (Grok Build)

> **Purpose**: Hand off the **Innovative AI Educational & Academic Administration Tools** suite (24 verified MCP servers, Agent Skills, and CLI tools) so Cursor AI (Grok build) can inspect, verify, standardize, make every tool installable across **Claude Code, Gemini, ChatGPT, and Cursor AI**, publish awesome GitHub repositories, and research + build the next wave of innovative tools (**#25+**).

**Local Workspace Path (Mac)**:
`/Users/chaoukibayoudhi/Documents/My_society/Innovative_AI_Educational_tools`

---

## 1. Current State & Complete Inventory (24 Tools, 49/49 Tests Passing)

Every tool was built with a **zero-dependency pure-Python core engine** (`engine.py`) separated from the optional **FastMCP transport** (`server.py`, `mcp>=1.2.0`), plus a standalone **CLI** (`cli.py`), a companion **Agent Skill** (`skill/SKILL.md`), `pyproject.toml`, `README.md`, and unit tests (`tests/`).

### A. Verified on Disk in Mac Folder (`01`–`21` + `01` unpacked)

| # | Directory / Repo Name | Archive | Size | Tests | Domain & Core Capability |
|---|---|---|---:|---:|---|
| 01 | `curriculum-graph-mcp` | `01-curriculum-graph-mcp.zip` *(also unpacked)* | 19,385 B | 7/7 | Prerequisite DAG builder, cycle/orphan detection, Bloom coverage audit across `.tex`/`.md` courses |
| 02 | `slide-pacing-mcp` | `02-slide-pacing-mcp.zip` | 16,899 B | 4/4 | Cognitive-load & Beamer/Markdown slide pacing scorer (dense code/text detection & split rules) |
| 03 | `course-sync-mcp` | `03-course-sync-mcp.zip` | 13,692 B | 4/4 | Cross-artifact drift checker syncing slides, handouts, labs, and exams |
| 04 | `lab-forge-mcp` | `04-lab-forge-mcp.zip` | 12,679 B | 4/4 | Sandbox-verified lab generator with mutation-tested unit suites |
| 05 | `bug-lab-mcp` | `05-bug-lab-mcp.zip` | 10,752 B | 4/4 | Deliberate bug-injection lab creator for debugging & adversarial code-review practice |
| 06 | `qcm-psychometrics-mcp` | `06-qcm-psychometrics-mcp.zip` | 11,115 B | 4/4 | MCQ item-analysis engine (difficulty, discrimination, distractor quality, balance checks) |
| 07 | `exam-isomorph-mcp` | `07-exam-isomorph-mcp.zip` | 8,642 B | 4/4 | Isomorphic exam variant generator & verifier preserving difficulty and learning objectives |
| 08 | `viva-agent` | `08-viva-agent.zip` | 7,014 B | 2/2 | Oral-defense (viva) questioning protocol, follow-up probing, and rubric tracker |
| 09 | `deep-probe-mcp` | `09-deep-probe-mcp.zip` | 5,054 B | 1/1 | Deep-understanding Socratic probing beyond surface recall |
| 10 | `mental-model-mcp` | `10-mental-model-mcp.zip` | 4,756 B | 1/1 | Student mental-model elicitation & misconception mapping |
| 11 | `adaptive-digest-skill` | `11-adaptive-digest-skill.zip` | 5,063 B | 1/1 | Adaptive course-summarization skill calibrated to learner mastery level |
| 12 | `exam-lens-mcp` | `12-exam-lens-mcp.zip` | 4,700 B | 1/1 | Post-exam diagnostic lens mapping student errors back to course concepts |
| 13 | `faded-example-mcp` | `13-faded-example-mcp.zip` | 4,677 B | 1/1 | Sweller Expertise Reversal / Renkl faded worked examples (`L0`–`L4` adaptive fading) |
| 14 | `rubric-calibrator-mcp` | `14-rubric-calibrator-mcp.zip` | 5,190 B | 1/1 | Inter-rater reliability (exact, within-1, Cohen's kappa, QWK, bias) & EN/FR rubric ambiguity linter |
| 15 | `parsons-trace-mcp` | `15-parsons-trace-mcp.zip` | 4,532 B | 1/1 | Parsons problem builder (shuffled blocks + distractors) & exact `sys.settrace` execution trace tables |
| 16 | `notation-lint-mcp` | `16-notation-lint-mcp.zip` | 4,316 B | 1/1 | Cross-chapter math symbol linter catching overloaded notation in `.tex`/`.md` courses |
| 17 | `cbm-calibration-mcp` | `17-cbm-calibration-mcp.zip` | 4,577 B | 1/1 | Gardner-Medwin Certainty-Based Marking (C1–C3 payoff matrix), Brier score, dangerous misconceptions |
| 18 | `bilingual-parity-mcp` | `18-bilingual-parity-mcp.zip` | 4,510 B | 1/1 | EN/FR course parity auditor (frames, sections, equations, code blocks, exercises, glossary terms) |
| 19 | `ects-audit-mcp` | `19-ects-audit-mcp.zip` | 5,150 B | 1/1 | LMD/ECTS weighted averages, UE/semester compensation, eliminatory marks, retake impact simulator |
| 20 | `exam-slot-mcp` | `20-exam-slot-mcp.zip` | 4,471 B | 1/1 | Conflict-free exam scheduler (student clashes, room capacity, fatigue caps, proctor load balancing) |
| 21 | `attendance-gate-mcp` | `21-attendance-gate-mcp.zip` | 4,069 B | 1/1 | Justified/unjustified absence standing, remaining absence budget, early warnings, ledger integrity audit |

### B. Remaining 3 Admin Archives (`22`–`24`)
These 3 tools are built, compiled, unit-tested (1/1 each), and verified (`zipfile.testzip() == None`), and were delivered via `19-24-academic-admin-mcps.zip` (21,933 B) because direct writes timed out during transfer:

| # | Directory / Repo Name | Archive | Size | Tests | Domain & Core Capability |
|---|---|---|---:|---:|---|
| 22 | `jury-defense-mcp` | `22-jury-defense-mcp.zip` | 4,184 B | 1/1 | PFE/thesis defense readiness clearance & conflict-free jury scheduling (chair/reviewer/supervisor) |
| 23 | `appeal-triage-mcp` | `23-appeal-triage-mcp.zip` | 4,156 B | 1/1 | Grade-appeal arithmetic verification, SLA-overdue triage, deadline-extension equity auditor |
| 24 | `workload-balance-mcp` | `24-workload-balance-mcp.zip` | 4,289 B | 1/1 | Cross-course student "hell week" deadline detector & faculty TD-equivalent service-load balancer |

**Top-level `README.md`**: Currently reflects tools #1–#18 (`3,158` bytes). Update it to cover all 24+ tools once verified.

---

## 2. Known Context & Design Standards

- **Target user profile**: University educator teaching bilingual EN/FR courses in Computer Science, AI/Agentic Systems, Secure Coding, Software Engineering, Java/Spring Boot, Python/Django, and Finance (LaTeX/Beamer, Markdown, Jupyter, Python, Java).
- **Prior web-search findings (why these tools are novel)**:
  - Education MCP servers on public registries (e.g., `vtop-mcp`, `schoox-mcp-server`) are primarily read-only LMS/student-portal wrappers.
  - Tutoring/supervision frameworks (`leap-framework`, `acesat-multiagent`, `theneoai-graduate-supervisor`, `alterlab-thesis-supervisor`) focus on RAG/chat personas or spaced repetition.
  - There is clear whitespace for **deterministic, zero-dependency, verification-first** engines across pedagogy, assessment engineering, and academic administration.
- **Core architecture invariant (MUST preserve in every tool)**:
  1. `engine.py` has **zero third-party runtime dependencies** (stdlib only).
  2. `server.py` wraps `engine.py` cleanly using optional `FastMCP` (`mcp>=1.2.0`) over **stdio** (plus optional Streamable HTTP/SSE mode for remote connectors).
  3. `cli.py` exposes every primary capability directly on the command line (JSON in → JSON out).
  4. `skill/SKILL.md` teaches AI agents *when* and *how* to invoke the tool accurately (never guessing numbers/schedules that the engine computes deterministically).

---

## 3. Step-by-Step Execution Plan for Cursor AI (Grok Build)

### Phase 1 — Inspect, Extract, Verify & Standardize
1. Check `ls -la` inside `/Users/chaoukibayoudhi/Documents/My_society/Innovative_AI_Educational_tools`.
2. If `22-jury-defense-mcp.zip`, `23-appeal-triage-mcp.zip`, or `24-workload-balance-mcp.zip` are not yet unpacked/present:
   - Check if `19-24-academic-admin-mcps.zip` is in the folder (or `~/Downloads/`) and run:
     ```bash
     unzip -o 19-24-academic-admin-mcps.zip 22-jury-defense-mcp.zip 23-appeal-triage-mcp.zip 24-workload-balance-mcp.zip
     ```
   - Ask the user to drop it in if missing before continuing to #22–#24.
3. Unpack **every** `.zip` archive cleanly into its own sibling directory (`repos/01-curriculum-graph-mcp/`, ..., `repos/24-workload-balance-mcp/`), keeping the original `.zip` backups untouched in an `archives/` subfolder (or root).
4. For **each** tool directory, run automated verification:
   ```bash
   python3 -m py_compile $(find . -name '*.py')
   python3 -m unittest discover -s tests -v
   ```
5. **Deep code review & hardening** (do NOT skip):
   - Expand unit tests on Tools **#09–#24** from 1 smoke test each to **4–6 focused tests each** covering edge cases, empty inputs, malformed records, boundary thresholds, tie-breaking, and bilingual EN/FR inputs.
   - Verify `server.py` imports cleanly with and without `mcp` installed, and actually exposes every public function from `engine.py` with full docstrings and type annotations (MCP clients rely on docstrings and JSON schemas!).
   - Add a `main()` entry point in `server.py` so `python -m <pkg_name>.server` runs over stdio immediately.
   - Add optional `--transport http --port 8000` flag (Streamable HTTP) for ChatGPT/remote connectors.
   - Add `examples/` with at least 1 realistic sample input JSON (or `.tex`/`.md` course fixture) + expected output JSON per repo.
   - Add `LICENSE` (MIT unless the user specifies another), `.gitignore`, and `.github/workflows/ci.yml` running `py_compile` + `unittest` across Python 3.10, 3.11, and 3.12.

### Phase 2 — Multi-Platform AI Integration & Installation (Mandatory for Every Tool)
Inside **each** repository, create an `integrations/` folder and make the tool **drop-in ready** for all 4 platforms:

1. **Claude Code**
   - `integrations/claude-code/install.sh` (or documented one-liner):
     ```bash
     claude mcp add <tool-name> -- python3 -m <pkg_name>.server
     ```
   - `integrations/claude-code/.mcp.json` snippet.
   - Copy/symlink instructions for `skill/SKILL.md` → `~/.claude/skills/<tool-name>/SKILL.md`.
2. **Cursor AI (Grok Build)**
   - `integrations/cursor/mcp.json` snippet (for `.cursor/mcp.json` or `~/.cursor/mcp.json`).
   - `.cursor/rules/<tool-name>.mdc` rule file explaining when Cursor should call the MCP tool vs. edit files directly.
3. **Gemini (Gemini CLI / Gemini Desktop / Agents)**
   - `integrations/gemini/settings.json` snippet (`mcpServers.<tool-name>` using `command: "python3"`, `args: ["-m", "<pkg_name>.server"]`, `cwd`).
   - Instructions for registering `skill/SKILL.md` as a Gemini user skill.
4. **ChatGPT (MCP Connector + Custom GPT Actions Fallback)**
   - `integrations/chatgpt/openapi.yaml` (clean OpenAPI 3.1 schema mapping every engine function to `POST /tools/<fn>`).
   - `integrations/chatgpt/http_bridge.py` (minimal stdlib-only `http.server` wrapper OR optional FastAPI wrapper so users can expose the tool over HTTPS/ngrok for Custom GPT Actions with zero vendor lock-in).
   - Clear instructions for connecting via MCP Streamable HTTP (`server.py --transport http`) or importing `openapi.yaml` into a Custom GPT Action.

### Phase 3 — Awesome Repository `README.md` for Every Single Tool
Write a thorough, visually clear, genuinely useful `README.md` for **each** of the 24+ repos containing:
1. Title, concise value-prop tagline, and badges (`Python 3.10+`, `Zero Core Deps`, `MCP Ready`, `CI`, `MIT License`).
2. **Why This Tool Exists** (the exact teaching/assessment/admin pain point and why existing LLM-only prompts fail without deterministic verification).
3. **Research / Pedagogical / Regulatory Grounding** (cite the underlying principle—e.g., Sweller Expertise Reversal, Renkl faded examples, Gardner-Medwin CBM, QWK/Cohen's kappa, LMD/ECTS compensation).
4. **Architecture Diagram** (clean Mermaid diagram showing `Course Artifacts / JSON` → `engine.py` → `CLI | FastMCP Server | OpenAPI Bridge` → `Claude Code / Cursor / Gemini / ChatGPT`).
5. **Quickstart** (install editable package `pip install -e .`, optional `pip install -e ".[mcp]"`, run CLI on `examples/`).
6. **Tool API Reference** (table of every exposed function, inputs, outputs, defaults, and error guarantees).
7. **One-Click Integration Guides** with copy-paste blocks for:
   - Claude Code
   - Cursor AI (Grok build)
   - Gemini
   - ChatGPT
8. **Concrete Example** (real input snippet + real JSON output verified by running the tool).
9. **Testing & Development** (`unittest`, `py_compile`, how to contribute).
10. **Roadmap & License**.

Also build a **top-level hub repository** (`innovative-ai-educational-tools` or `README.md` in the root) linking all 24+ individual repos with category tables (*Course Authoring*, *Labs & Code Pedagogy*, *Assessment & Psychometrics*, *Deep Understanding*, *Academic Administration*), a unified installer script (`install_all.py` that registers all selected tools in Claude Code / Cursor / Gemini), and an architecture overview.

### Phase 4 — GitHub Repository Creation, Commit & Push
1. Check GitHub CLI authentication and username first:
   ```bash
   gh auth status
   git config --list
   ```
2. **Confirm visibility & naming prefix with the user before creating repos** (e.g., `public` vs `private`, standalone repos vs. monorepo + individual repos).
3. Check whether each repo name already exists (`gh repo view <user>/<repo>`) so you never overwrite existing work.
4. For each tool repo (in clean order `01` → `24+`):
   - `git init -b main`
   - `git add .`
   - `git commit -m "feat: initial verified release of <tool-name> v0.1.0"`
   - `git tag v0.1.0`
   - `gh repo create <repo-name> --<visibility> --source=. --remote=origin --push`
   - Push tags (`git push origin --tags`) and add descriptive GitHub topics (`mcp`, `mcp-server`, `education`, `ai-agents`, `claude-code`, `cursor`, `gemini`, `chatgpt`, plus domain tags like `latex`, `assessment`, `psychometrics`, `ects`).
5. Push the top-level hub/index repository linking all published tool repos and verified CI badges.

### Phase 5 — Deeper Search, Critical Review & Build Next Wave of Innovative Tools (#25+)
After publishing #01–#24, perform fresh web/GitHub searches on **2025–2026 academic AI/MCP whitespace**, critically examine gaps in tools #01–#24, and design + build **6–10 more truly original, zero-dependency, verification-first tools**. Strong candidate directions to evaluate (verify novelty via search first!):

| Candidate # | Concept | Target Problem |
|---:|---|---|
| 25 | `accreditation-matrix-mcp` | Maps course CLOs, assessments, and student artifacts against **ABET / CTI / EUR-ACE / AACSB** program outcomes and computes evidence gaps |
| 26 | `udl-accessibility-mcp` | Audits `.tex`/Beamer, `.md`, `.html`, and slide decks for **UDL / WCAG** compliance (alt text, color contrast, math reading order, font size floors) |
| 27 | `peer-review-calib-mcp` | Calibrates student **double-blind peer reviews** (outlier reviewer detection, reviewer weighting via consensus, collusion/ring detection) |
| 28 | `plagiarism-style-mcp` | Lightweight local **stylometry & draft-evolution verifier** comparing commit/draft snapshots for authorship consistency (privacy-first, offline, explainable signals—never black-box AI accusations) |
| 29 | `room-timetable-mcp` | Full semester **weekly timetable solver** (CM/TD/TP room types, instructor unavailability windows, student cohort tracks, building travel buffers) |
| 30 | `syllabus-contract-mcp` | Parses syllabus PDFs/Markdown into a machine-checkable contract verifying grading weights sum to 100%, makeup/AI-use policies are explicit, and dates match the official academic calendar |
| 31 | `lab-env-preflight-mcp` | Deterministic **lab environment verifier** checking student/classroom Python, Java, Docker, Node, and port readiness against a lab's `env-contract.yaml` before class starts |
| 32 | `research-ethics-preflight-mcp` | Pre-submission **IRB / GDPR / data-privacy checklist auditor** for Master's/PhD student theses and AI experiments (anonymization, consent, retention, bias disclosure) |
| 33 | `concept-transfer-mcp` | Generates & verifies **far-transfer prompts** requiring learners to apply an abstract principle from Domain A (e.g., graph search) to an unfamiliar Domain B (e.g., supply-chain recovery) |
| 34 | `feedback-quality-mcp` | Audits instructor/TA/AI **written feedback** against Nicol & Macfarlane-Dick principles (actionable next step, tied to rubric criterion, growth-oriented phrasing, non-generic specificity) |

For **every** new tool built in Phase 5, repeat Phases 1–4 completely (zero-dependency `engine.py`, tests, CI, multi-platform integrations for Claude Code / Cursor / Gemini / ChatGPT, awesome `README.md`, GitHub repo push, and update the hub index).

---

## 4. Final Quality Checklist (Definition of Done)
- [ ] All 24 existing tools (+ new Phase 5 tools) unpacked cleanly with zero broken imports.
- [ ] `py_compile` passes with 0 errors across every `.py` file in every repo.
- [ ] `unittest` passes 100% in every repo (target: 4–6+ meaningful tests per tool).
- [ ] `server.py` exposes all `engine.py` functions with clear docstrings and type hints, working over stdio and optional Streamable HTTP.
- [ ] `integrations/` contains verified install configs for **Claude Code**, **Cursor AI (Grok build)**, **Gemini**, and **ChatGPT** (`openapi.yaml` + HTTP bridge).
- [ ] Every repo has an awesome `README.md`, `skill/SKILL.md`, `examples/`, `LICENSE`, `.gitignore`, and `.github/workflows/ci.yml`.
- [ ] All GitHub repos created (after confirming visibility with the user), committed, tagged, pushed, and linked from the hub index repo.
- [ ] Final summary report produced listing every GitHub URL, test count, and new tool created.
