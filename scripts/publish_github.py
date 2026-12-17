#!/usr/bin/env python3
"""Init, commit, tag, and publish each tool repo + hub as public GitHub repos."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS = ROOT / "repos"
OWNER = "ChaoukiBayoudhi"
META = json.loads((ROOT / "tool_meta.json").read_text())

DOMAIN_TOPICS = {
    "curriculum-graph-mcp": ["latex", "curriculum", "prerequisites"],
    "slide-pacing-mcp": ["latex", "beamer", "cognitive-load"],
    "course-sync-mcp": ["latex", "content-sync"],
    "lab-forge-mcp": ["labs", "mutation-testing"],
    "bug-lab-mcp": ["labs", "debugging"],
    "qcm-psychometrics-mcp": ["assessment", "psychometrics"],
    "exam-isomorph-mcp": ["assessment", "exams"],
    "viva-agent": ["assessment", "oral-exam"],
    "deep-probe-mcp": ["socratic", "bloom"],
    "mental-model-mcp": ["misconceptions"],
    "adaptive-digest-skill": ["summarization", "mastery"],
    "exam-lens-mcp": ["assessment", "diagnostics"],
    "faded-example-mcp": ["worked-examples", "cognitive-load"],
    "rubric-calibrator-mcp": ["assessment", "psychometrics", "kappa"],
    "parsons-trace-mcp": ["parsons", "python"],
    "notation-lint-mcp": ["latex", "math"],
    "cbm-calibration-mcp": ["assessment", "cbm", "psychometrics"],
    "bilingual-parity-mcp": ["bilingual", "french"],
    "ects-audit-mcp": ["ects", "lmd", "admin"],
    "exam-slot-mcp": ["scheduling", "admin"],
    "attendance-gate-mcp": ["attendance", "admin"],
    "jury-defense-mcp": ["thesis", "admin"],
    "appeal-triage-mcp": ["admin", "appeals"],
    "workload-balance-mcp": ["admin", "workload"],
}

BASE_TOPICS = [
    "mcp",
    "mcp-server",
    "education",
    "ai-agents",
    "claude-code",
    "cursor",
    "gemini",
    "chatgpt",
]


def run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), f"(in {cwd.name})")
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True)


def repo_exists(slug: str) -> bool:
    r = subprocess.run(
        ["gh", "repo", "view", f"{OWNER}/{slug}", "--json", "name"],
        capture_output=True,
        text=True,
    )
    return r.returncode == 0


def ensure_git_repo(path: Path, slug: str, message: str) -> None:
    if not (path / ".git").exists():
        run(["git", "init", "-b", "main"], cwd=path)
    run(["git", "add", "-A"], cwd=path)
    # commit only if there is something to commit
    status = run(["git", "status", "--porcelain"], cwd=path, check=False)
    if status.stdout.strip():
        run(["git", "commit", "-m", message], cwd=path)
    # tag
    tags = run(["git", "tag", "-l", "v0.1.0"], cwd=path, check=False)
    if "v0.1.0" not in tags.stdout:
        run(["git", "tag", "v0.1.0"], cwd=path)


def publish_tool(meta: dict) -> str:
    slug = meta["project_name"]
    path = REPOS / meta["dir"]
    ensure_git_repo(path, slug, f"feat: initial verified release of {slug} v0.1.0")

    if repo_exists(slug):
        print(f"exists: {OWNER}/{slug} — setting remote and pushing")
        remotes = run(["git", "remote"], cwd=path, check=False).stdout
        if "origin" not in remotes:
            run(["git", "remote", "add", "origin", f"https://github.com/{OWNER}/{slug}.git"], cwd=path)
        else:
            run(["git", "remote", "set-url", "origin", f"https://github.com/{OWNER}/{slug}.git"], cwd=path)
        run(["git", "push", "-u", "origin", "main"], cwd=path)
        run(["git", "push", "origin", "--tags"], cwd=path, check=False)
    else:
        run(
            [
                "gh",
                "repo",
                "create",
                f"{OWNER}/{slug}",
                "--public",
                "--source=.",
                "--remote=origin",
                "--push",
                "--description",
                meta.get("project_name", slug) + " — verification-first education MCP",
            ],
            cwd=path,
        )
        run(["git", "push", "origin", "--tags"], cwd=path, check=False)

    topics = BASE_TOPICS + DOMAIN_TOPICS.get(slug, [])
    # gh repo edit --add-topic one at a time for compatibility
    for t in topics:
        subprocess.run(
            ["gh", "repo", "edit", f"{OWNER}/{slug}", "--add-topic", t],
            cwd=path,
            check=False,
            capture_output=True,
            text=True,
        )
    url = f"https://github.com/{OWNER}/{slug}"
    print("published", url)
    return url


def publish_hub() -> str:
    # Hub should not include nested .git from tool repos when committing.
    # We publish hub as index + scripts + archives listing, linking out to tool repos.
    # Use a clean staging approach: init git at ROOT but gitignore repos/*/.git is automatic
    # Actually nested repos: git will not add nested .git contents as files; it may warn.
    # Safer: create hub commit that tracks repos as normal files by removing nested .git
    # NO - we need nested .git for tool remotes. Hub should NOT vendor full repos with .git.
    #
    # Strategy: hub repo contains README, install_all, scripts, templates, archives zips,
    # tool_meta.json, CURSOR handoff — and a repos/ mirror WITHOUT .git (or use submodule links only).
    #
    # For simplicity: hub tracks everything except repos/*/ .git via a publish directory.
    hub_dir = ROOT / ".hub_publish"
    if hub_dir.exists():
        import shutil

        shutil.rmtree(hub_dir)
    hub_dir.mkdir()
    import shutil

    for name in [
        "README.md",
        "install_all.py",
        "LICENSE",
        "tool_meta.json",
        "CURSOR_GROK_HANDOFF.md",
        "scripts",
        "templates",
        "archives",
    ]:
        src = ROOT / name
        if not src.exists():
            continue
        dst = hub_dir / name
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)

    # Copy repos without .git
    (hub_dir / "repos").mkdir()
    for d in sorted(REPOS.iterdir()):
        if not d.is_dir():
            continue
        dest = hub_dir / "repos" / d.name

        def _ignore(directory: str, names: list[str]) -> set[str]:
            return {".git"} if ".git" in names else set()

        shutil.copytree(d, dest, ignore=_ignore)

    # hub LICENSE
    if not (hub_dir / "LICENSE").exists():
        shutil.copy2(ROOT / "templates" / "LICENSE", hub_dir / "LICENSE")

    write_gitignore = hub_dir / ".gitignore"
    write_gitignore.write_text((ROOT / "templates" / "gitignore").read_text())

    ensure_git_repo(hub_dir, "innovative-ai-educational-tools", "feat: hub index for innovative AI educational tools v0.1.0")
    slug = "innovative-ai-educational-tools"
    if repo_exists(slug):
        remotes = run(["git", "remote"], cwd=hub_dir, check=False).stdout
        if "origin" not in remotes:
            run(["git", "remote", "add", "origin", f"https://github.com/{OWNER}/{slug}.git"], cwd=hub_dir)
        run(["git", "push", "-u", "origin", "main"], cwd=hub_dir)
        run(["git", "push", "origin", "--tags"], cwd=hub_dir, check=False)
    else:
        run(
            [
                "gh",
                "repo",
                "create",
                f"{OWNER}/{slug}",
                "--public",
                "--source=.",
                "--remote=origin",
                "--push",
                "--description",
                "Hub index for 24+ verification-first education MCP servers, skills, and CLIs",
            ],
            cwd=hub_dir,
        )
        run(["git", "push", "origin", "--tags"], cwd=hub_dir, check=False)
    for t in BASE_TOPICS + ["awesome", "university", "teaching"]:
        subprocess.run(
            ["gh", "repo", "edit", f"{OWNER}/{slug}", "--add-topic", t],
            check=False,
            capture_output=True,
        )
    return f"https://github.com/{OWNER}/{slug}"


def main() -> int:
    urls = []
    for meta in META:
        try:
            urls.append(publish_tool(meta))
        except subprocess.CalledProcessError as exc:
            print("ERROR publishing", meta["project_name"], exc.stderr or exc.stdout, file=sys.stderr)
            return 1
    hub = publish_hub()
    urls.append(hub)
    (ROOT / "PUBLISH_REPORT.md").write_text(
        "# Publish report\n\n" + "\n".join(f"- {u}" for u in urls) + "\n"
    )
    print("HUB", hub)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
