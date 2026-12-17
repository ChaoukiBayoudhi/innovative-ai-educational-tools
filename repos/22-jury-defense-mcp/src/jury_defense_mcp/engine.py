from __future__ import annotations
from typing import Any


def audit_defense_readiness(
    submissions: list[dict[str, Any]],
    required_milestones: list[str] | None = None,
) -> dict[str, Any]:
    reqs = required_milestones or ["manuscript", "plagiarism_check", "slides", "advisor_signoff"]
    ready: list[str] = []
    blocked: list[dict[str, Any]] = []
    for sub in submissions:
        sid = str(sub["student_id"])
        milestones = sub.get("milestones", {})
        missing = [m for m in reqs if not milestones.get(m, False)]
        if missing:
            blocked.append({"student_id": sid, "missing": missing})
        else:
            ready.append(sid)
    return {"ready_count": len(ready), "blocked_count": len(blocked), "ready": ready, "blocked": blocked}


def schedule_jury_defenses(
    defenses: list[dict[str, Any]],
    faculty: list[str],
    rooms: list[str],
    slots: list[str],
) -> dict[str, Any]:
    load: dict[str, int] = {f: 0 for f in faculty}
    fac_slot_used: set[tuple[str, str]] = set()
    room_slot_used: set[tuple[str, str]] = set()
    assignments: list[dict[str, Any]] = []
    unscheduled: list[dict[str, Any]] = []

    for d in defenses:
        did = d["id"]
        supervisor = d["supervisor"]
        placed = False
        for slot in slots:
            if (supervisor, slot) in fac_slot_used:
                continue
            room = next((r for r in rooms if (r, slot) not in room_slot_used), None)
            if room is None:
                continue
            candidates = sorted(
                [f for f in faculty if f != supervisor and (f, slot) not in fac_slot_used],
                key=lambda f: (load[f], f),
            )
            if len(candidates) < 2:
                continue
            chair, reviewer = candidates[0], candidates[1]
            for person in (supervisor, chair, reviewer):
                fac_slot_used.add((person, slot))
                load[person] = load.get(person, 0) + 1
            room_slot_used.add((room, slot))
            assignments.append({
                "defense_id": did,
                "slot": slot,
                "room": room,
                "supervisor": supervisor,
                "chair": chair,
                "reviewer": reviewer,
            })
            placed = True
            break
        if not placed:
            unscheduled.append({"defense_id": did, "supervisor": supervisor})

    spread = (max(load.values()) - min(load.values())) if load else 0
    return {"assignments": assignments, "unscheduled": unscheduled, "faculty_load": load, "load_spread": spread}
