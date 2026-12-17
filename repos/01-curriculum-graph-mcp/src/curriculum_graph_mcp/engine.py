"""Core DAG construction, forward-reference detection, drift analysis, and export engine."""

from __future__ import annotations

import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from .models import ConceptNode, CurriculumGraph, ForwardReferenceIssue, Location, ParsedFileSummary
from .parsers import discover_course_files, parse_course_file, slugify


def build_curriculum_graph(course_dir: str | Path, save_path: str | Path | None = None) -> CurriculumGraph:
    """Scan a course directory and construct its concept prerequisite DAG."""
    root = Path(course_dir).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Course directory does not exist: {root}")

    files = discover_course_files(root)
    parsed_docs = [parse_course_file(fp, root, idx + 1) for idx, fp in enumerate(files)]
    parsed_docs.sort(key=lambda d: (d.chapter, d.rel_path))

    graph = CurriculumGraph(course_dir=str(root))
    edge_set: set[tuple[str, str]] = set()

    def ensure_node(cid: str, title: str, kind: str) -> ConceptNode:
        if cid not in graph.concepts:
            graph.concepts[cid] = ConceptNode(id=cid, title=title or cid, kind=kind)
        else:
            node = graph.concepts[cid]
            # Upgrade placeholder title when an explicit definition arrives
            if node.title == node.id and title and title != cid:
                node.title = title
            if node.kind == "concept" and kind in {"definition", "theorem", "lemma", "proposition"}:
                node.kind = kind
        return graph.concepts[cid]

    # Pass 1: register all definitions first so introduction points are known regardless of parse order
    for doc in parsed_docs:
        defined_ids: list[str] = []
        required_ids: list[str] = []
        assessed_ids: list[str] = []
        ref_ids: list[str] = []

        for ev in doc.events:
            node = ensure_node(ev.concept_id, ev.title, ev.kind)
            if ev.event_type == "define":
                node.definitions.append(ev.location)
                defined_ids.append(ev.concept_id)
                if node.introduced_at is None or (ev.location.chapter, ev.location.file, ev.location.line) < (
                    node.introduced_at.chapter,
                    node.introduced_at.file,
                    node.introduced_at.line,
                ):
                    node.introduced_at = ev.location
            elif ev.event_type == "require":
                node.references.append(ev.location)
                required_ids.append(ev.concept_id)
            elif ev.event_type == "reference":
                node.references.append(ev.location)
                ref_ids.append(ev.concept_id)
            elif ev.event_type == "assess":
                node.assessments.append(ev.location)
                assessed_ids.append(ev.concept_id)

        for src, dst in doc.prereq_edges:
            if src != dst:
                edge_set.add((src, dst))

        graph.files.append(
            ParsedFileSummary(
                file=doc.rel_path,
                chapter=doc.chapter,
                chapter_title=doc.chapter_title,
                role=doc.role,
                concepts_defined=sorted(set(defined_ids)),
                concepts_required=sorted(set(required_ids)),
                concepts_assessed=sorted(set(assessed_ids)),
                references=sorted(set(ref_ids)),
            )
        )

    # Populate node prerequisites from edges
    for src, dst in sorted(edge_set):
        ensure_node(src, src, "concept")
        ensure_node(dst, dst, "concept")
        if src not in graph.concepts[dst].prerequisites:
            graph.concepts[dst].prerequisites.append(src)
        graph.edges.append((src, dst))

    if save_path:
        out = Path(save_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(graph.to_dict(), indent=2), encoding="utf-8")

    return graph


def _transitive_prereqs(graph: CurriculumGraph, concept_id: str) -> list[str]:
    """Return all transitive prerequisites in BFS order (excluding cycles)."""
    visited: set[str] = set()
    order: list[str] = []
    queue: deque[str] = deque(graph.concepts.get(concept_id, ConceptNode(concept_id, concept_id)).prerequisites)
    while queue:
        cur = queue.popleft()
        if cur in visited or cur == concept_id:
            continue
        visited.add(cur)
        order.append(cur)
        if cur in graph.concepts:
            for nxt in graph.concepts[cur].prerequisites:
                if nxt not in visited:
                    queue.append(nxt)
    return order


def check_prerequisites(
    graph: CurriculumGraph, concept: str, target_chapter: int | None = None
) -> dict[str, Any]:
    """Verify whether a concept and all of its prerequisites are satisfied before target_chapter."""
    cid = slugify(concept)
    if cid not in graph.concepts:
        return {
            "concept": cid,
            "found": False,
            "message": f"Concept '{cid}' not found in curriculum graph.",
        }

    node = graph.concepts[cid]
    direct = sorted(set(node.prerequisites))
    transitive = _transitive_prereqs(graph, cid)
    effective_chapter = target_chapter if target_chapter is not None else (
        node.introduced_at.chapter if node.introduced_at else None
    )

    missing: list[str] = []
    introduced_too_late: list[dict[str, Any]] = []
    satisfied: list[dict[str, Any]] = []

    for prereq_id in transitive:
        pnode = graph.concepts.get(prereq_id)
        if not pnode or pnode.introduced_at is None:
            missing.append(prereq_id)
            continue
        entry = {
            "id": prereq_id,
            "title": pnode.title,
            "introduced_chapter": pnode.introduced_at.chapter,
            "introduced_file": pnode.introduced_at.file,
        }
        if effective_chapter is not None and pnode.introduced_at.chapter > effective_chapter:
            introduced_too_late.append(entry)
        else:
            satisfied.append(entry)

    return {
        "concept": cid,
        "title": node.title,
        "found": True,
        "introduced_at": node.introduced_at.to_dict() if node.introduced_at else None,
        "target_chapter": effective_chapter,
        "direct_prerequisites": direct,
        "transitive_prerequisites": transitive,
        "satisfied": satisfied,
        "introduced_too_late": introduced_too_late,
        "missing_definitions": sorted(set(missing)),
        "ready": len(missing) == 0 and len(introduced_too_late) == 0,
    }


def detect_forward_references(graph: CurriculumGraph) -> list[ForwardReferenceIssue]:
    """Flag every concept or label used/required in a chapter earlier than its introduction."""
    issues: list[ForwardReferenceIssue] = []
    seen: set[tuple[str, str, int]] = set()

    for node in sorted(graph.concepts.values(), key=lambda n: n.id):
        if node.introduced_at is None:
            continue
        intro_ch = node.introduced_at.chapter

        for loc in node.references:
            if loc.chapter < intro_ch:
                key = (node.id, loc.file, loc.line)
                if key not in seen:
                    seen.add(key)
                    issues.append(
                        ForwardReferenceIssue(
                            concept_id=node.id,
                            concept_title=node.title,
                            used_at=loc,
                            introduced_at=node.introduced_at,
                            reason="reference",
                            severity="error" if loc.role in {"exam", "qcm", "lab"} else "warning",
                        )
                    )

        for loc in node.assessments:
            if loc.chapter < intro_ch:
                key = (node.id, loc.file, loc.line)
                if key not in seen:
                    seen.add(key)
                    issues.append(
                        ForwardReferenceIssue(
                            concept_id=node.id,
                            concept_title=node.title,
                            used_at=loc,
                            introduced_at=node.introduced_at,
                            reason="assessment",
                            severity="error",
                        )
                    )

    # Also detect prerequisite edge inversions (prereq introduced AFTER dependent)
    for src, dst in sorted(set(graph.edges)):
        src_node = graph.concepts.get(src)
        dst_node = graph.concepts.get(dst)
        if not src_node or not dst_node:
            continue
        if src_node.introduced_at and dst_node.introduced_at:
            if src_node.introduced_at.chapter > dst_node.introduced_at.chapter:
                loc = dst_node.introduced_at
                key = (src, loc.file, loc.line)
                if key not in seen:
                    seen.add(key)
                    issues.append(
                        ForwardReferenceIssue(
                            concept_id=src,
                            concept_title=src_node.title,
                            used_at=loc,
                            introduced_at=src_node.introduced_at,
                            reason="requires",
                            severity="error",
                        )
                    )

    issues.sort(key=lambda i: (i.used_at.chapter, i.used_at.file, i.used_at.line, i.concept_id))
    return issues


def detect_cycles(graph: CurriculumGraph) -> list[list[str]]:
    """Find directed prerequisite cycles using DFS."""
    adj: dict[str, list[str]] = defaultdict(list)
    for src, dst in graph.edges:
        adj[src].append(dst)

    visited: set[str] = set()
    on_stack: list[str] = []
    on_stack_set: set[str] = set()
    cycles: list[list[str]] = []
    seen_canonical: set[tuple[str, ...]] = set()

    def dfs(u: str) -> None:
        visited.add(u)
        on_stack.append(u)
        on_stack_set.add(u)
        for v in sorted(adj.get(u, [])):
            if v not in visited:
                dfs(v)
            elif v in on_stack_set:
                idx = on_stack.index(v)
                cycle = on_stack[idx:] + [v]
                # Canonical rotation for deduplication
                core = cycle[:-1]
                min_pos = core.index(min(core))
                canon = tuple(core[min_pos:] + core[:min_pos])
                if canon not in seen_canonical:
                    seen_canonical.add(canon)
                    cycles.append(cycle)
        on_stack.pop()
        on_stack_set.remove(u)

    for node_id in sorted(graph.concepts):
        if node_id not in visited:
            dfs(node_id)
    return cycles


def detect_orphan_and_drift(
    graph: CurriculumGraph, removed_concepts: list[str] | None = None
) -> dict[str, Any]:
    """Report missing definitions, cycles, orphan concepts, and downstream drift impact."""
    missing_definitions: list[dict[str, Any]] = []
    orphans: list[dict[str, Any]] = []

    dependents: dict[str, list[str]] = defaultdict(list)
    for src, dst in graph.edges:
        dependents[src].append(dst)

    for node in sorted(graph.concepts.values(), key=lambda n: n.id):
        if node.introduced_at is None:
            missing_definitions.append(
                {
                    "id": node.id,
                    "title": node.title,
                    "referenced_in": [
                        {"file": loc.file, "line": loc.line, "chapter": loc.chapter}
                        for loc in (node.references + node.assessments)
                    ],
                }
            )
        else:
            later_refs = [
                loc for loc in node.references if loc.chapter > node.introduced_at.chapter or loc.file != node.introduced_at.file
            ]
            if not later_refs and not node.assessments and not dependents.get(node.id):
                orphans.append(
                    {
                        "id": node.id,
                        "title": node.title,
                        "kind": node.kind,
                        "introduced_at": node.introduced_at.to_dict(),
                    }
                )

    cycles = detect_cycles(graph)

    # Impact analysis for removed/refactored concepts
    impact: dict[str, Any] = {}
    for raw_cid in removed_concepts or []:
        cid = slugify(raw_cid)
        affected_concepts: set[str] = set()
        queue: deque[str] = deque([cid])
        while queue:
            cur = queue.popleft()
            for dep in dependents.get(cur, []):
                if dep not in affected_concepts and dep != cid:
                    affected_concepts.add(dep)
                    queue.append(dep)

        affected_files: dict[str, set[str]] = defaultdict(set)
        all_check = {cid} | affected_concepts
        for target_id in all_check:
            tnode = graph.concepts.get(target_id)
            if not tnode:
                continue
            for loc in tnode.definitions + tnode.references + tnode.assessments:
                affected_files[loc.file].add(f"{target_id} ({loc.role}, L{loc.line})")

        impact[cid] = {
            "exists": cid in graph.concepts,
            "downstream_concepts": sorted(affected_concepts),
            "affected_files": {
                fname: sorted(entries) for fname, entries in sorted(affected_files.items())
            },
        }

    return {
        "missing_definitions": missing_definitions,
        "cycles": cycles,
        "orphan_concepts": orphans,
        "drift_impact": impact,
    }


def get_concept_timeline(graph: CurriculumGraph, concept: str | None = None) -> dict[str, Any]:
    """Return introduced -> reinforced -> assessed timeline for one concept or all concepts."""
    if concept:
        cid = slugify(concept)
        node = graph.concepts.get(cid)
        if not node:
            return {"found": False, "concept": cid, "message": f"Concept '{cid}' not found."}
        return {"found": True, "timeline": _format_node_timeline(node)}

    timelines = [
        _format_node_timeline(node)
        for node in sorted(
            graph.concepts.values(),
            key=lambda n: (n.introduced_at.chapter if n.introduced_at else 9999, n.id),
        )
    ]
    return {"count": len(timelines), "timelines": timelines}


def _format_node_timeline(node: ConceptNode) -> dict[str, Any]:
    return {
        "id": node.id,
        "title": node.title,
        "kind": node.kind,
        "introduced_at": node.introduced_at.to_dict() if node.introduced_at else None,
        "reinforced_at": [loc.to_dict() for loc in node.references],
        "assessed_at": [loc.to_dict() for loc in node.assessments],
        "prerequisites": sorted(set(node.prerequisites)),
    }


def export_graph(graph: CurriculumGraph, fmt: str = "mermaid") -> str:
    """Export the curriculum DAG as Mermaid, Graphviz DOT, or JSON."""
    fmt_lower = fmt.lower().strip()
    if fmt_lower == "json":
        return json.dumps(graph.to_dict(), indent=2)

    if fmt_lower == "dot":
        lines = ["digraph CurriculumDAG {", '  rankdir=LR;', '  node [shape=box, style=rounded];']
        for cid, node in sorted(graph.concepts.items()):
            ch = f"Ch.{node.introduced_at.chapter}" if node.introduced_at else "MISSING"
            label = f"{node.title}\\n({ch})"
            color = "red" if node.introduced_at is None else "black"
            lines.append(f'  "{cid}" [label="{label}", color="{color}"];')
        for src, dst in sorted(set(graph.edges)):
            lines.append(f'  "{src}" -> "{dst}";')
        lines.append("}")
        return "\n".join(lines)

    # Default: Mermaid flowchart (quote labels containing parentheses/brackets/colons)
    def safe_id(raw: str) -> str:
        return "n_" + raw.replace("-", "_").replace(":", "_")

    lines = ["flowchart TD"]
    for cid, node in sorted(graph.concepts.items()):
        ch = f"Ch.{node.introduced_at.chapter}" if node.introduced_at else "MISSING"
        title = node.title.replace('"', "'")
        label = f"{title} ({ch})"
        lines.append(f'  {safe_id(cid)}["{label}"]')
    for src, dst in sorted(set(graph.edges)):
        lines.append(f"  {safe_id(src)} --> {safe_id(dst)}")
    return "\n".join(lines)


def summarize_graph(graph: CurriculumGraph) -> dict[str, Any]:
    """Produce a concise summary combining counts and issue totals."""
    fwd = detect_forward_references(graph)
    drift = detect_orphan_and_drift(graph)
    defined_count = sum(1 for n in graph.concepts.values() if n.introduced_at is not None)
    return {
        "course_dir": graph.course_dir,
        "files_parsed": len(graph.files),
        "concepts_total": len(graph.concepts),
        "concepts_defined": defined_count,
        "prerequisite_edges": len(set(graph.edges)),
        "forward_references_count": len(fwd),
        "missing_definitions_count": len(drift["missing_definitions"]),
        "cycles_count": len(drift["cycles"]),
        "orphan_concepts_count": len(drift["orphan_concepts"]),
    }
