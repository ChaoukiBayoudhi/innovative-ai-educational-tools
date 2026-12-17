from __future__ import annotations
from typing import Any


def schedule_exams(
    exams: list[dict[str, Any]],
    slots: list[dict[str, Any]],
    rooms: list[dict[str, Any]],
    proctors: list[str] | None = None,
    max_per_student_per_day: int = 1,
) -> dict[str, Any]:
    # Sort most constrained first (largest enrollment / student list)
    ordered = sorted(
        exams,
        key=lambda e: (-len(e.get("students", [])), -int(e.get("enrollment", len(e.get("students", []))))),
    )
    proctor_list = list(proctors or [])
    proctor_load: dict[str, int] = {p: 0 for p in proctor_list}

    student_slot: dict[str, set[str]] = {}
    student_day_count: dict[tuple[str, str], int] = {}
    room_slot_used: set[tuple[str, str]] = set()
    proctor_slot_used: set[tuple[str, str]] = set()

    assignments: list[dict[str, Any]] = []
    unscheduled: list[dict[str, Any]] = []

    for exam in ordered:
        eid = exam["id"]
        students = list(exam.get("students", []))
        enrollment = int(exam.get("enrollment", len(students)))
        placed = False

        for slot in slots:
            sid = slot["id"]
            day = str(slot.get("day", sid))
            if any(sid in student_slot.get(s, set()) for s in students):
                continue
            if any(student_day_count.get((s, day), 0) >= max_per_student_per_day for s in students):
                continue
            room = next(
                (
                    r for r in sorted(rooms, key=lambda x: int(x["capacity"]))
                    if int(r["capacity"]) >= enrollment and (r["id"], sid) not in room_slot_used
                ),
                None,
            )
            if room is None:
                continue

            assigned_proctor = None
            if proctor_list:
                avail = [p for p in proctor_list if (p, sid) not in proctor_slot_used]
                if not avail:
                    continue
                assigned_proctor = min(avail, key=lambda p: (proctor_load[p], p))
                proctor_load[assigned_proctor] += 1
                proctor_slot_used.add((assigned_proctor, sid))

            room_slot_used.add((room["id"], sid))
            for s in students:
                student_slot.setdefault(s, set()).add(sid)
                student_day_count[(s, day)] = student_day_count.get((s, day), 0) + 1

            assignments.append({
                "exam_id": eid,
                "slot_id": sid,
                "day": day,
                "room_id": room["id"],
                "room_capacity": int(room["capacity"]),
                "enrollment": enrollment,
                "proctor": assigned_proctor,
            })
            placed = True
            break

        if not placed:
            unscheduled.append({"exam_id": eid, "enrollment": enrollment, "reason": "no_feasible_slot_room_proctor"})

    audit = audit_exam_schedule(assignments, exams, rooms)
    spread = (max(proctor_load.values()) - min(proctor_load.values())) if proctor_load else 0
    return {
        "assignments": assignments,
        "unscheduled": unscheduled,
        "proctor_load": proctor_load,
        "proctor_load_spread": spread,
        "audit": audit,
    }


def audit_exam_schedule(
    assignments: list[dict[str, Any]],
    exams: list[dict[str, Any]],
    rooms: list[dict[str, Any]],
) -> dict[str, Any]:
    exam_map = {e["id"]: e for e in exams}
    room_map = {r["id"]: int(r["capacity"]) for r in rooms}
    room_slot: dict[tuple[str, str], str] = {}
    student_slot: dict[tuple[str, str], str] = {}
    clashes: list[str] = []
    capacity_issues: list[str] = []

    for a in assignments:
        eid, sid, rid = a["exam_id"], a["slot_id"], a["room_id"]
        if (rid, sid) in room_slot:
            clashes.append(f"Room double-booking: {rid} at {sid} ({room_slot[(rid, sid)]} & {eid})")
        else:
            room_slot[(rid, sid)] = eid

        ex = exam_map.get(eid, {})
        enr = int(a.get("enrollment", ex.get("enrollment", len(ex.get("students", [])))))
        cap = room_map.get(rid, 0)
        if enr > cap:
            capacity_issues.append(f"Capacity exceeded: {eid} ({enr}) > {rid} ({cap})")

        for s in ex.get("students", []):
            if (s, sid) in student_slot:
                clashes.append(f"Student clash: {s} at {sid} ({student_slot[(s, sid)]} & {eid})")
            else:
                student_slot[(s, sid)] = eid

    return {
        "valid": not clashes and not capacity_issues,
        "clash_count": len(clashes),
        "capacity_issue_count": len(capacity_issues),
        "clashes": clashes,
        "capacity_issues": capacity_issues,
    }
