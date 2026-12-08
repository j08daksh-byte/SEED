"""Task prioritization & conflict-free daily schedule builder adapted from MILO Assistant."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from backend.db import Database
from backend.services.calendar_service import parse_natural_datetime


def parse_task_text(raw_text: str) -> dict[str, Any]:
    """Extract priority (P0-P3), optional EN/Hinglish deadline, duration, and clean title."""
    txt = " ".join(str(raw_text or "").strip().split())
    priority = "P1"
    if re.search(r"\b(p0|critical|urgent|highest|turant)\b", txt, re.I):
        priority = "P0"
    elif re.search(r"\b(p1|high|important|zaroori)\b", txt, re.I):
        priority = "P1"
    elif re.search(r"\b(p2|medium|normal)\b", txt, re.I):
        priority = "P2"
    elif re.search(r"\b(p3|low)\b", txt, re.I):
        priority = "P3"

    duration = 45
    m_dur = re.search(r"\b(\d{1,3})\s*(?:mins?|minutes?|m)\b", txt, re.I)
    if m_dur:
        duration = max(15, min(int(m_dur.group(1)), 180))

    clean_title, dt, has_explicit_time = parse_natural_datetime(txt)
    clean_title = re.sub(r"\b(p0|p1|p2|p3|urgent|critical|high|low)\b", "", clean_title, flags=re.I)
    clean_title = " ".join(clean_title.split()).strip(" .,-:") or txt[:100]

    return {
        "title": clean_title[:120],
        "priority": priority,
        "deadline_iso": dt.isoformat() if has_explicit_time else None,
        "duration_minutes": duration,
    }


def add_task(
    db: Database,
    raw_text: str,
    priority: Optional[str] = None,
    deadline_iso: Optional[str] = None,
    duration_minutes: Optional[int] = None,
    blocker_note: Optional[str] = None,
    user_id: str = "local_default",
) -> dict[str, Any]:
    parsed = parse_task_text(raw_text)
    task_id = f"TSK-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    final_prio = (priority or parsed["priority"]).upper()
    if final_prio not in ("P0", "P1", "P2", "P3"):
        final_prio = "P1"
    final_dl = deadline_iso or parsed["deadline_iso"]
    final_dur = max(15, min(int(duration_minutes or parsed["duration_minutes"]), 180))

    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO tasks (id, user_id, title, priority, deadline_iso, duration_minutes, status, blocker_note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
            """,
            (task_id, user_id, parsed["title"], final_prio, final_dl, final_dur, blocker_note, now, now),
        )
    return {
        "id": task_id,
        "user_id": user_id,
        "title": parsed["title"],
        "priority": final_prio,
        "deadline_iso": final_dl,
        "duration_minutes": final_dur,
        "status": "pending",
        "blocker_note": blocker_note,
    }


def complete_task(db: Database, task_id: str, user_id: str = "local_default") -> bool:
    with db.connect() as conn:
        cur = conn.execute(
            "UPDATE tasks SET status = 'completed', updated_at = ? WHERE id = ? AND user_id = ?",
            (datetime.now(timezone.utc).isoformat(), task_id, user_id),
        )
        return cur.rowcount == 1


def build_daily_execution_plan(
    db: Database, start_hour: int = 9, end_hour: int = 21, user_id: str = "local_default"
) -> dict[str, Any]:
    """Score pending tasks (MILO TaskPrioritizer formula) and schedule into conflict-free slots."""
    now_local = datetime.now().astimezone()
    day_start = now_local.replace(hour=start_hour, minute=0, second=0, microsecond=0)
    if now_local > day_start:
        # Round up to next 15-min boundary if scheduling mid-day
        rem = (15 - (now_local.minute % 15)) % 15
        cursor = (now_local + timedelta(minutes=rem)).replace(second=0, microsecond=0)
    else:
        cursor = day_start
    day_end = now_local.replace(hour=end_hour, minute=0, second=0, microsecond=0)

    with db.connect() as conn:
        task_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM tasks WHERE user_id = ? AND status != 'completed' ORDER BY created_at ASC",
                (user_id,),
            ).fetchall()
        ]
        reminder_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT title, start_iso, end_iso FROM reminders WHERE user_id = ? ORDER BY start_iso ASC",
                (user_id,),
            ).fetchall()
        ]

    # Collect fixed commitments for today
    busy_slots: list[tuple[datetime, datetime, str]] = []
    for rem in reminder_rows:
        try:
            st = datetime.fromisoformat(str(rem["start_iso"]).replace("Z", "+00:00")).astimezone(now_local.tzinfo)
            en = datetime.fromisoformat(str(rem["end_iso"]).replace("Z", "+00:00")).astimezone(now_local.tzinfo)
            if st.date() == now_local.date():
                busy_slots.append((st, en, rem["title"]))
        except Exception:
            continue
    busy_slots.sort(key=lambda x: x[0])

    # Score tasks using MILO TaskPrioritizer formula: Urgency (0-40) + Importance (0-40) + Readiness (-50..+20)
    importance_map = {"P0": 40.0, "P1": 30.0, "P2": 20.0, "P3": 10.0}
    scored_tasks: list[dict[str, Any]] = []
    for t in task_rows:
        urgency = 10.0
        if t.get("deadline_iso"):
            try:
                dl = datetime.fromisoformat(str(t["deadline_iso"]).replace("Z", "+00:00"))
                if dl.tzinfo is None:
                    dl = dl.replace(tzinfo=timezone.utc)
                diff_h = (dl.astimezone(timezone.utc) - datetime.now(timezone.utc)).total_seconds() / 3600.0
                if diff_h < 0:
                    urgency = 40.0
                elif diff_h <= 24:
                    urgency = 35.0
                elif diff_h <= 72:
                    urgency = 25.0
                else:
                    urgency = 15.0
            except Exception:
                urgency = 10.0
        importance = importance_map.get(t.get("priority", "P1"), 20.0)
        readiness = -50.0 if t.get("blocker_note") else 20.0
        score = round(max(0.0, urgency + importance + readiness), 2)
        scored_tasks.append({**t, "score": score, "urgency": urgency, "importance": importance, "readiness": readiness})

    scored_tasks.sort(key=lambda x: x["score"], reverse=True)

    # Greedy conflict-free time-slot placement
    schedule_blocks: list[dict[str, Any]] = []
    unscheduled: list[dict[str, Any]] = []

    for task in scored_tasks:
        if task.get("blocker_note"):
            unscheduled.append({**task, "reason": f"Blocked: {task['blocker_note']}"})
            continue
        dur = timedelta(minutes=int(task.get("duration_minutes") or 45))
        placed = False
        probe = cursor
        while probe + dur <= day_end:
            conflict = None
            for b_st, b_en, b_title in busy_slots:
                if probe < b_en and b_st < probe + dur:
                    conflict = b_en
                    break
            if conflict is None:
                schedule_blocks.append(
                    {
                        "task_id": task["id"],
                        "title": task["title"],
                        "priority": task["priority"],
                        "score": task["score"],
                        "start_time": probe.strftime("%H:%M"),
                        "end_time": (probe + dur).strftime("%H:%M"),
                        "duration_minutes": int(task.get("duration_minutes") or 45),
                    }
                )
                busy_slots.append((probe, probe + dur, task["title"]))
                busy_slots.sort(key=lambda x: x[0])
                cursor = probe + dur + timedelta(minutes=10)
                placed = True
                break
            else:
                probe = conflict + timedelta(minutes=5)
        if not placed:
            unscheduled.append({**task, "reason": "No remaining open slot today"})

    return {
        "date": now_local.strftime("%Y-%m-%d"),
        "pending_count": len(scored_tasks),
        "scheduled_blocks": schedule_blocks,
        "unscheduled": unscheduled,
        "fixed_commitments": [{"title": t, "start": s.strftime("%H:%M"), "end": e.strftime("%H:%M")} for s, e, t in busy_slots if not any(b["title"] == t for b in schedule_blocks)],
    }
