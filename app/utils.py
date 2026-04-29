from __future__ import annotations

import re
from typing import Iterable


SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？；;.!?])\s*")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    normalized = normalize_text(text)
    chunks = []
    for line in normalized.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in SENTENCE_SPLIT_RE.split(line) if p.strip()]
        chunks.extend(parts if parts else [line])
    return chunks


def contains_any(text: str, keywords: Iterable[str]) -> bool:
    return any(k in text for k in keywords)


def truncate(text: str, max_len: int = 260) -> str:
    text = text.strip()
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def severity_rank(severity: str) -> int:
    order = {"低": 1, "中": 2, "高": 3, "严重": 4}
    return order.get(severity, 0)
