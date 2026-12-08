"""PDF, CSV, text, image metadata extraction & Markdown/PDF report export."""

from __future__ import annotations

import csv
import hashlib
import io
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image
from pypdf import PdfReader
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from backend.config import DATA_DIR
from backend.services.context_compactor import ContextCompactor
from backend.services.redactor import sanitize_text

EXPORTS_DIR = DATA_DIR / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
_compactor = ContextCompactor()


def user_exports_dir(user_id: str = "local_default") -> Path:
    if user_id == "local_default":
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        return EXPORTS_DIR
    safe_uid = re.sub(r"[^a-zA-Z0-9_-]", "_", user_id)[:64] or "user"
    target = (EXPORTS_DIR / safe_uid).resolve()
    target.relative_to(EXPORTS_DIR.resolve())
    target.mkdir(parents=True, exist_ok=True)
    return target


def extract_uploaded_document(filename: str, content_bytes: bytes) -> dict[str, Any]:
    """Extract clean text and structural stats from PDF, CSV, code/text, or image metadata."""
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", Path(filename).name)[:100] or "upload.txt"
    ext = Path(safe_name).suffix.lower()
    if len(content_bytes) > 8 * 1024 * 1024:
        raise ValueError("Uploaded file exceeds 8 MB limit.")

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(content_bytes))
        pages_text: list[str] = []
        for idx, page in enumerate(reader.pages[:30], 1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages_text.append(f"[Page {idx}]\n{txt}")
        combined = "\n\n".join(pages_text)
        compacted = _compactor.compact_prompt(sanitize_text(combined), max_chars=9000)
        return {
            "filename": safe_name,
            "kind": "pdf",
            "page_count": len(reader.pages),
            "char_count": len(combined),
            "extracted_text": compacted or "(No selectable text extracted from PDF; may be scanned image PDF.)",
        }

    if ext == ".csv":
        decoded = content_bytes.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(decoded.strip()))
        rows = list(reader)
        headers = reader.fieldnames or []
        numeric_metrics: dict[str, dict[str, float]] = {}
        for h in headers[:15]:
            vals: list[float] = []
            for r in rows[:500]:
                raw = str(r.get(h) or "").replace("$", "").replace("₹", "").replace(",", "").strip()
                try:
                    vals.append(float(raw))
                except ValueError:
                    pass
            if vals and len(vals) == min(len(rows), 500):
                numeric_metrics[h] = {
                    "sum": round(sum(vals), 2),
                    "mean": round(sum(vals) / len(vals), 2),
                    "min": min(vals),
                    "max": max(vals),
                }
        preview_lines = decoded.splitlines()[:25]
        return {
            "filename": safe_name,
            "kind": "csv",
            "row_count": len(rows),
            "columns": headers,
            "numeric_metrics": numeric_metrics,
            "extracted_text": _compactor.compact_prompt(sanitize_text("\n".join(preview_lines)), max_chars=6000),
        }

    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        img = Image.open(io.BytesIO(content_bytes))
        return {
            "filename": safe_name,
            "kind": "image",
            "format": img.format,
            "width": img.width,
            "height": img.height,
            "extracted_text": (
                f"Image file '{safe_name}' ({img.format}, {img.width}x{img.height}px). "
                "Note: Active text-only model cannot inspect image pixels unless a vision model is configured."
            ),
        }

    # Text / Markdown / JSON / Code
    decoded = content_bytes.decode("utf-8", errors="replace")
    return {
        "filename": safe_name,
        "kind": "text",
        "char_count": len(decoded),
        "extracted_text": _compactor.compact_prompt(sanitize_text(decoded), max_chars=9000),
    }


def generate_briefing_document(
    title: str,
    content_markdown: str,
    fmt: str = "pdf",
    user_id: str = "local_default",
) -> dict[str, Any]:
    """Generate a downloadable Markdown or PDF briefing/prep report inside user-scoped exports."""
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip().lower()).strip("_")[:48] or "milo_report"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    chosen_fmt = "md" if fmt.lower().strip() in ("md", "markdown") else "pdf"
    filename = f"{slug}_{stamp}.{chosen_fmt}"
    base_dir = user_exports_dir(user_id)
    out_path = (base_dir / filename).resolve()
    out_path.relative_to(base_dir.resolve())

    clean_md = sanitize_text(content_markdown)

    if chosen_fmt == "md":
        full_md = f"# {title}\n*Generated by MILO on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*\n\n{clean_md}\n"
        out_path.write_text(full_md, encoding="utf-8")
    else:
        doc = SimpleDocTemplate(str(out_path), pagesize=LETTER)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(title.replace("&", "&amp;").replace("<", "&lt;"), styles["Title"]),
            Spacer(1, 10),
            Paragraph(f"Generated by MILO ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')})", styles["Italic"]),
            Spacer(1, 14),
        ]
        for para in clean_md.split("\n\n"):
            escaped = (
                para.strip()
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br/>")
            )
            if escaped:
                story.append(Paragraph(escaped, styles["BodyText"]))
                story.append(Spacer(1, 8))
        doc.build(story)

    raw_bytes = out_path.read_bytes()
    return {
        "filename": filename,
        "format": chosen_fmt,
        "byte_size": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "download_path": f"/api/v1/exports/{filename}",
    }
