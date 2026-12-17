from __future__ import annotations

import json
import re
import shutil
import socket
import sys
from pathlib import Path
from typing import Any


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse a minimal subset of YAML (maps/lists/scalars) without PyYAML."""
    raw_lines = text.splitlines()
    lines: list[str] = []
    for line in raw_lines:
        if line.strip() and not line.lstrip().startswith("#"):
            lines.append(line)
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    key_re = re.compile(r"^(\s*)([A-Za-z0-9_]+)\s*:\s*(.*)$")
    list_re = re.compile(r"^(\s*)-\s+(.*)$")

    def _next_significant(idx: int) -> str | None:
        for j in range(idx + 1, len(lines)):
            return lines[j]
        return None

    def parse_scalar(raw: str) -> Any:
        raw = raw.strip()
        if not raw:
            return ""
        if raw in {"true", "false"}:
            return raw == "true"
        if re.fullmatch(r"-?\d+", raw):
            return int(raw)
        if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
            return raw[1:-1]
        return raw

    for i, line in enumerate(lines):
        lm = list_re.match(line)
        if lm:
            indent = len(lm.group(1))
            while len(stack) > 1 and stack[-1][0] >= indent:
                stack.pop()
            parent = stack[-1][1]
            if not isinstance(parent, list):
                raise ValueError("list item without parent list")
            parent.append(parse_scalar(lm.group(2)))
            continue
        km = key_re.match(line)
        if not km:
            raise ValueError(f"unparseable line: {line}")
        indent = len(km.group(1))
        key = km.group(2)
        rest = km.group(3)
        while len(stack) > 1 and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if not isinstance(parent, dict):
            raise ValueError("mapping entry without parent map")
        if rest == "":
            nxt = _next_significant(i)
            child: Any = [] if nxt and list_re.match(nxt) else {}
            parent[key] = child
            stack.append((indent, child))
        elif rest.strip() == "[]":
            child = []
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = parse_scalar(rest)
    return root


def load_env_contract(path: str) -> dict[str, Any]:
    """Load a lab environment contract from JSON or minimal YAML."""
    p = Path(path)
    if not p.exists():
        raise ValueError(f"contract path not found: {path}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in {".json"}:
        data = json.loads(text)
    else:
        data = _parse_simple_yaml(text)
    if not isinstance(data, dict):
        raise ValueError("contract root must be a mapping")
    return data


def _port_listening(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((host, port)) == 0


def preflight_lab_env(
    contract: dict[str, Any] | None = None,
    contract_path: str | None = None,
) -> dict[str, Any]:
    """Check Python version, binaries, ports, and env vars from a contract."""
    if contract is None:
        if not contract_path:
            raise ValueError("contract or contract_path required")
        contract = load_env_contract(contract_path)

    checks: list[dict[str, Any]] = []

    min_py = str(contract.get("python_min", "3.10"))
    req_parts = tuple(int(x) for x in min_py.split("."))
    cur_parts = sys.version_info[: len(req_parts)]
    py_ok = cur_parts >= req_parts
    checks.append(
        {
            "check": "python_version",
            "expected_min": min_py,
            "actual": ".".join(str(x) for x in sys.version_info[:3]),
            "ok": py_ok,
        }
    )

    for cmd in contract.get("commands", []):
        found = shutil.which(str(cmd))
        checks.append({"check": "command", "name": str(cmd), "ok": found is not None, "path": found})

    for port in contract.get("ports_free", []):
        listening = _port_listening("127.0.0.1", int(port))
        checks.append(
            {"check": "port_free", "port": int(port), "ok": not listening, "listening": listening}
        )

    for port in contract.get("ports_listening", []):
        listening = _port_listening("127.0.0.1", int(port))
        checks.append(
            {"check": "port_listening", "port": int(port), "ok": listening, "listening": listening}
        )

    import os

    for var in contract.get("env_vars", []):
        present = os.environ.get(str(var)) is not None
        checks.append({"check": "env_var", "name": str(var), "ok": present})

    failed = [c for c in checks if not c["ok"]]
    return {
        "checks": checks,
        "failed_count": len(failed),
        "ready": len(failed) == 0,
        "contract_source": contract_path or "inline",
    }