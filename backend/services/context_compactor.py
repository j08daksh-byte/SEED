"""Token economy & context compaction adapted from MILO ContextCompactor."""

from __future__ import annotations

import re


class ContextCompactor:
    """Normalizes whitespace and compacts oversized page/thread text for free-tier TPM limits."""

    def __init__(self, avg_chars_per_token: float = 4.0) -> None:
        self.avg_chars_per_token = avg_chars_per_token

    def estimate_tokens(self, text: str) -> int:
        if not text:
            return 0
        char_est = int(len(text) / self.avg_chars_per_token)
        word_est = len(re.findall(r"\w+|[^\w\s]", text))
        return max(1, max(char_est, word_est))

    @staticmethod
    def clean_whitespace(text: str) -> str:
        lines = [line.strip() for line in (text or "").splitlines()]
        out: list[str] = []
        prev_blank = False
        for line in lines:
            if not line:
                if not prev_blank:
                    out.append("")
                    prev_blank = True
            else:
                out.append(re.sub(r"[ \t]+", " ", line))
                prev_blank = False
        return "\n".join(out).strip()

    def compact_prompt(self, text: str, max_chars: int = 7500) -> str:
        cleaned = self.clean_whitespace(text)
        if len(cleaned) <= max_chars:
            return cleaned
        marker = "\n... [Compacted middle context for token economy] ...\n"
        if max_chars <= len(marker):
            return cleaned[:max_chars]
        avail = max_chars - len(marker)
        head_chars = int(avail * 0.4)
        tail_chars = avail - head_chars
        return f"{cleaned[:head_chars].rstrip()}{marker}{cleaned[-tail_chars:].lstrip()}"
