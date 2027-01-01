"""
Work registry: keeps ``sketch/WORKS.md`` short.

It holds only the newest ``KEEP`` entries. Older entries live, unchanged and by month, in
``docs/archive/``, where ``search_works`` finds them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKS_MD = PROJECT_ROOT / "sketch" / "WORKS.md"
ARCHIVE_DIR = PROJECT_ROOT / "docs" / "archive"
PAST_FEEDBACK_MD = ARCHIVE_DIR / "FEEDBACK.md"
KEEP = 40


@dataclass(frozen=True)
class Entry:
    name: str
    text: str  # the whole "## name ..." block, exactly as written

    def field(self, key: str) -> str:
        match = re.search(rf"^- \*\*{re.escape(key)}\*\*:[ \t]*(.*)$", self.text, flags=re.MULTILINE)
        return match.group(1).strip() if match else ""


def split_entries(text: str) -> tuple[str, list[Entry]]:
    """Split a registry file into its preamble and its ``## `` entries."""
    preamble, *blocks = re.split(r"^(?=## )", text, flags=re.MULTILINE)
    return preamble, [Entry(b.splitlines()[0][3:].strip().strip("`"), b) for b in blocks]


def _read(path: Path) -> tuple[str, list[Entry]]:
    return split_entries(path.read_text(encoding="utf-8")) if path.exists() else ("", [])


def _works_archives() -> list[Path]:
    return sorted(ARCHIVE_DIR.glob("works-*.md"), reverse=True)


def all_works() -> list[Entry]:
    """Every registered work, newest first."""
    return _read(WORKS_MD)[1] + [e for p in _works_archives() for e in _read(p)[1]]


def past_feedback() -> list[Entry]:
    """Comments the user wrote before publishing became the signal, newest first."""
    return _read(PAST_FEEDBACK_MD)[1]


def _join(entries: list[Entry]) -> str:
    return "".join(e.text if e.text.endswith("\n") else e.text + "\n" for e in entries)


def _prepend(path: Path, title: str, entries: list[Entry]) -> None:
    preamble, existing = _read(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((preamble or f"# {title}\n\n") + _join(entries + existing), encoding="utf-8")


def archive(keep: int = KEEP) -> int:
    """Move entries beyond the newest ``keep`` into the archive; returns how many. Safe to run repeatedly."""
    preamble, works = _read(WORKS_MD)
    by_month: dict[str, list[Entry]] = {}
    for entry in works[keep:]:
        month = re.match(r"\d{4}-\d{2}", entry.field("Date"))
        by_month.setdefault(month.group(0) if month else "0000-undated", []).append(entry)
    # The archive is written before the source is cut, so an interruption cannot lose entries.
    for month, entries in by_month.items():
        _prepend(ARCHIVE_DIR / f"works-{month}.md", f"Works archive: {month}", entries)
    if by_month:
        WORKS_MD.write_text(preamble + _join(works[:keep]), encoding="utf-8")
    return len(works[keep:])


def search_works(words: list[str], limit: int = 10) -> list[tuple[int, Entry]]:
    """Works ranked by how many of ``words`` their entry contains (at least half of them)."""
    words = [w.lower() for w in words]
    scored = [(sum(w in e.text.lower() for w in words), e) for e in all_works()]
    hits = [(s, e) for s, e in scored if s * 2 >= len(words) and s]
    return sorted(hits, key=lambda h: -h[0])[:limit]
