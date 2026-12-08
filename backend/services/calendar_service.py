"""Calendar & meeting scheduling assistance adapted from MILO EN/Hinglish deadline parser."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlencode

from backend.db import Database
from backend.services.document_service import user_exports_dir


def parse_natural_datetime(raw_text: str, now_local: Optional[datetime] = None) -> tuple[str, datetime, bool]:
    """Parse English & Hinglish dates/times ('kal subah 11 baje', 'tomorrow 4 pm', '2 ghante baad')."""
    now = now_local or datetime.now().astimezone()
    txt = " ".join(str(raw_text or "").strip().split())
    matched_span: Optional[tuple[int, int]] = None
    dt: Optional[datetime] = None

    def _apply_hhmm(base: datetime, hour: int, minute: int, ampm: Optional[str]) -> datetime:
        h = hour
        if ampm:
            ap = ampm.lower()
            if ap == "pm" and h < 12:
                h += 12
            elif ap == "am" and h == 12:
                h = 0
        return base.replace(hour=max(0, min(23, h)), minute=max(0, min(59, minute)), second=0, microsecond=0)

    m_rel = re.search(
        r"\b(?:in\s+(\d+)\s*(minutes?|mins?|m|hours?|hrs?|h|days?|d)|(\d+)\s*(minutes?|mins?|ghante|ghanta|din)\s+baad)\b",
        txt,
        re.IGNORECASE,
    )
    if m_rel:
        qty = int(m_rel.group(1) or m_rel.group(3))
        unit = (m_rel.group(2) or m_rel.group(4)).lower()
        if unit.startswith(("h", "ghant")):
            dt = now + timedelta(hours=qty)
        elif unit.startswith(("d", "din")):
            dt = now + timedelta(days=qty)
        else:
            dt = now + timedelta(minutes=qty)
        matched_span = m_rel.span()

    if dt is None:
        m_iso = re.search(
            r"\b(?:on\s+)?(\d{4}-\d{2}-\d{2})(?:\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?)?\b",
            txt,
            re.IGNORECASE,
        )
        if m_iso:
            base = datetime.strptime(m_iso.group(1), "%Y-%m-%d").replace(tzinfo=now.tzinfo)
            if m_iso.group(2):
                dt = _apply_hhmm(base, int(m_iso.group(2)), int(m_iso.group(3) or 0), m_iso.group(4))
            else:
                dt = base.replace(hour=10, minute=0, second=0, microsecond=0)
            matched_span = m_iso.span()

    if dt is None:
        m_day = re.search(
            r"\b(tomorrow|kal|today|tonight|aaj)"
            r"(?:\s+(?:(morning|subah)|(afternoon|dopahar)|(evening|shaam)|(night|raat)))?"
            r"(?:\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)?)?\b",
            txt,
            re.IGNORECASE,
        )
        if m_day:
            day_kw = m_day.group(1).lower()
            base = now + timedelta(days=1) if day_kw in ("tomorrow", "kal") else now
            if m_day.group(6):
                hr = int(m_day.group(6))
                mn = int(m_day.group(7) or 0)
                ap = m_day.group(8)
                if ap and ap.lower() == "baje":
                    ap = "pm" if (m_day.group(4) or m_day.group(5) or day_kw == "tonight") and hr < 12 else None
                dt = _apply_hhmm(base, hr, mn, ap)
            elif m_day.group(2):
                dt = base.replace(hour=9, minute=0, second=0, microsecond=0)
            elif m_day.group(3):
                dt = base.replace(hour=14, minute=0, second=0, microsecond=0)
            elif m_day.group(4):
                dt = base.replace(hour=18, minute=0, second=0, microsecond=0)
            elif m_day.group(5) or day_kw == "tonight":
                dt = base.replace(hour=21, minute=0, second=0, microsecond=0)
            else:
                dt = base.replace(hour=10, minute=0, second=0, microsecond=0)
            matched_span = m_day.span()

    if dt is None:
        m_tm = re.search(r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)\b", txt, re.IGNORECASE)
        if m_tm:
            ap = m_tm.group(3).lower()
            cand = _apply_hhmm(now, int(m_tm.group(1)), int(m_tm.group(2) or 0), ap if ap in ("am", "pm") else None)
            if cand <= now:
                cand = cand + timedelta(days=1)
            dt = cand
            matched_span = m_tm.span()

    if matched_span is not None and dt is not None:
        before = txt[: matched_span[0]].strip()
        after = txt[matched_span[1] :].strip()
        clean_title = " ".join(p for p in (before, after) if p).strip(" ,.-:") or txt
        return clean_title[:120], dt, True

    return txt[:120], (now + timedelta(hours=24)).replace(minute=0, second=0, microsecond=0), False


def prepare_calendar_event(
    db: Database,
    title: str,
    when_text: str = "",
    duration_minutes: int = 30,
    notes: str = "",
    user_id: str = "local_default",
) -> dict[str, Any]:
    """Create a user-isolated reminder + downloadable .ics file + Google Calendar pre-fill link."""
    parsed_title, start_dt, explicit = parse_natural_datetime(when_text or title)
    final_title = title.strip() if title.strip() else parsed_title
    end_dt = start_dt + timedelta(minutes=max(15, min(duration_minutes, 240)))

    start_utc = start_dt.astimezone(timezone.utc)
    end_utc = end_dt.astimezone(timezone.utc)
    event_id = f"evt_{uuid.uuid4().hex[:10]}"
    ics_name = f"{event_id}.ics"
    base_dir = user_exports_dir(user_id)
    ics_path = (base_dir / ics_name).resolve()

    ics_content = "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//MILO Hackathon Edition//EN",
            "BEGIN:VEVENT",
            f"UID:{event_id}@milo.local",
            f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART:{start_utc.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end_utc.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{final_title.replace(chr(10), ' ')}",
            f"DESCRIPTION:{notes.replace(chr(10), ' ')[:400]}",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
    )
    ics_path.write_text(ics_content, encoding="utf-8")

    gcal_params = urlencode(
        {
            "action": "TEMPLATE",
            "text": final_title,
            "dates": f"{start_utc.strftime('%Y%m%dT%H%M%SZ')}/{end_utc.strftime('%Y%m%dT%H%M%SZ')}",
            "details": notes[:500],
        }
    )
    gcal_url = f"https://calendar.google.com/calendar/render?{gcal_params}"

    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO reminders (id, user_id, title, start_iso, end_iso, notes, ics_filename, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                user_id,
                final_title,
                start_dt.isoformat(),
                end_dt.isoformat(),
                notes[:500],
                ics_name,
                datetime.now(timezone.utc).isoformat(),
            ),
        )

    return {
        "event_id": event_id,
        "title": final_title,
        "start_iso": start_dt.isoformat(),
        "end_iso": end_dt.isoformat(),
        "explicit_time_parsed": explicit,
        "ics_filename": ics_name,
        "ics_download_path": f"/api/v1/exports/{ics_name}",
        "google_calendar_url": gcal_url,
    }
