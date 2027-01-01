"""
Learns what the user picks, and feeds it back to the Planner and the Critic.

The only signal is what the user published on YouTube or Adobe Stock
(``.agents/published.json``); nobody rates works by hand. A work counts as *passed over* only when a newer
work was already picked; anything newer than that is *pending* and is never counted.

Image statistics do not predict picks (AUC about 0.6 over 760 previews), so nothing here
scores beauty. The Critic compares a new work with picked ones by eye; the log of those
predictions is then checked against what the user really picked.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

from lib.diversity import GENRE_TAXONOMY, WorkEntry, infer_genre
from lib.drive_upload import choose_still, fetch_still
from lib.registry import PROJECT_ROOT, Entry, all_works, past_feedback

PUBLISHED_JSON = PROJECT_ROOT / ".agents" / "published.json"
CRITIC_LOG = PROJECT_ROOT / ".agents" / "critic_log.jsonl"
TASTE_MD = PROJECT_ROOT / ".agents" / "TASTE.md"
SKETCH_ROOT = PROJECT_ROOT / "sketch"
MIN_EVIDENCE = 8  # fewer judged works than this is reported as "not enough evidence"


def _load() -> dict[str, dict]:
    if PUBLISHED_JSON.exists():
        return json.loads(PUBLISHED_JSON.read_text(encoding="utf-8"))
    return {"checked": {}, "works": {}}


def days_since_check(site: str) -> int | None:
    """Days since the site was last read, or None if it never was."""
    checked = _load()["checked"].get(site)
    return (date.today() - date.fromisoformat(checked)).days if checked else None


def match_titles(titles: list[str]) -> list[str]:
    """The works that published titles ("kinetic hopf fibration 4d") name."""
    return sorted({name for name in title_works(titles) if name})


def title_works(titles: list[str]) -> list[str]:
    """The work each title names, or ""."""
    def key(text: str) -> str:
        return re.sub(r"[^a-z0-9]", "", re.sub(r"(\.mp4|_p\d+)$", "", text.strip().lower()))

    works = {key(p.name): p.name for p in SKETCH_ROOT.iterdir() if p.is_dir()}
    return [works.get(key(t), "") for t in titles]


def add_published(site: str, names: list[str]) -> int:
    """Add works to a site's list and mark the site as read today. Returns how many were new."""
    data = _load()
    known = set(data["works"].get(site, []))
    data["works"][site] = sorted(known | set(names))
    data["checked"][site] = date.today().isoformat()
    PUBLISHED_JSON.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return len(data["works"][site]) - len(known)


def youtube_uploads() -> dict[str, dict[str, str]]:
    """``{work: {"id": ..., "privacy": ...}}``, from uploads and from ``scripts/publish.py sync``."""
    return _load().get("youtube_uploads", {})


def record_upload(name: str, video_id: str, privacy: str) -> None:
    """Remember an upload. Only a public video counts as published."""
    data = _load()
    data.setdefault("youtube_uploads", {})[name] = {"id": video_id, "privacy": privacy}
    if privacy == "public":
        data["works"]["youtube"] = sorted({*data["works"].get("youtube", []), name})
    PUBLISHED_JSON.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def record_channel(videos: list[tuple[str, str]]) -> int:
    """Remember the channel's public videos, ``(title, ID)``; returns how many works were new."""
    found = {}
    for name, (_, video_id) in zip(title_works([title for title, _ in videos]), videos):
        if name:
            found.setdefault(name, {"id": video_id, "privacy": "public"})
    data = _load()
    data["youtube_uploads"] = dict(sorted({**data.get("youtube_uploads", {}), **found}.items()))
    PUBLISHED_JSON.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return add_published("youtube", list(found))


def is_published(site: str, name: str) -> bool:
    return name in _load()["works"].get(site, [])


def verdicts() -> dict[str, str]:
    """``{work: "picked" | "passed" | "pending"}`` for every registered work, newest first."""
    picked = {name for names in _load()["works"].values() for name in names}
    result, seen_pick = {}, False
    for entry in all_works():
        seen_pick = seen_pick or entry.name in picked
        if entry.name not in result:
            result[entry.name] = "picked" if entry.name in picked else "passed" if seen_pick else "pending"
    return result


def preview_path(name: str) -> Path | None:
    """The work's still on this computer. Git does not hold the stills; Google Drive does (``fetch_still``)."""
    folder = SKETCH_ROOT / name
    still = choose_still(name, [p.name for p in folder.glob("*.png")])
    return folder / still if still else None


def _genre(entry: Entry) -> str:
    return entry.field("Genre") or infer_genre(
        WorkEntry(name=entry.name, concept=entry.field("Concept"), techniques=entry.field("Techniques"))
    )


def exemplars(genre: str = "", picked: int = 3, passed: int = 2, exclude: str = "") -> dict[str, list[Entry]]:
    """
    Recent picked and passed-over works that have a preview (fetched from Drive if needed); same genre first.

    Only works with a composition archetype count: older ones use the banned infographic layout.
    """
    status = verdicts()
    works = [e for e in all_works() if e.name != exclude and e.field("Composition Archetype") and (SKETCH_ROOT / e.name).is_dir()]
    ranked = sorted(works, key=lambda e: bool(genre) and _genre(e) != genre) if genre else works
    result: dict[str, list[Entry]] = {"picked": [], "passed": []}
    for entry in ranked:
        group = result.get(status.get(entry.name, ""))
        if group is not None and len(group) < (picked if status[entry.name] == "picked" else passed):
            if preview_path(entry.name) or fetch_still(SKETCH_ROOT / entry.name):
                group.append(entry)
        if len(result["picked"]) >= picked and len(result["passed"]) >= passed:
            break
    return result


def log_prediction(name: str, wins: int, of: int, verdict: str, reason: str) -> None:
    """Record the Critic's view (``of`` = 0 for an experiment), to be checked later against the user's pick."""
    row = {"date": date.today().isoformat(), "work": name, "wins": wins, "of": of, "verdict": verdict, "reason": reason}
    with CRITIC_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _last_views() -> dict[str, dict]:
    """The last log line of each work."""
    lines = CRITIC_LOG.read_text(encoding="utf-8").splitlines() if CRITIC_LOG.exists() else []
    return {row["work"]: row for row in map(json.loads, filter(str.strip, lines))}


def viewing_order() -> list[dict]:
    """
    Works the user has not chosen from yet, the most promising first. It is an order, not a selection.
    Experiments were not compared with anything, so they are spread through the list: one after every two others.
    """
    status = verdicts()
    waiting = [row for row in _last_views().values()
               if row["verdict"] in ("keep", "approve") and status.get(row["work"]) == "pending"]
    ranked = sorted((r for r in waiting if r["of"]), key=lambda r: -r["wins"] / r["of"])
    experiments = [r for r in waiting if not r["of"]]
    order = []
    while ranked or experiments:
        order += ranked[:2] + experiments[:1]
        ranked, experiments = ranked[2:], experiments[1:]
    return order


def _calibration(status: dict[str, str]) -> list[str]:
    """Does the Critic's order agree with what the user picks?"""
    judged = [r for r in _last_views().values()
              if r["verdict"] in ("keep", "approve") and r["of"] and status.get(r["work"]) in ("picked", "passed")]
    lines = [f"Works with a comparison and a known outcome: {len(judged)}."]
    if len(judged) < MIN_EVIDENCE:
        return lines + [f"Not enough evidence yet (needs {MIN_EVIDENCE})."]
    high = [r for r in judged if r["wins"] * 2 > r["of"]]
    low = [r for r in judged if r["wins"] * 2 <= r["of"]]
    for label, rows in (("won more than half of the comparisons", high), ("won half or fewer", low)):
        picks = sum(status[r["work"]] == "picked" for r in rows)
        lines.append(f"- Published of those that {label}: {picks}/{len(rows)}")
    surprises = [r for r in low if status[r["work"]] == "picked"]
    lines += [f"- Ranked low, yet published: `{r['work']}` — the Critic said: {r['reason']}" for r in surprises[-5:]]
    return lines


def _rates(works: list[Entry], status: dict[str, str], key) -> list[str]:
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for entry in works:
        label = key(entry)
        if label and status[entry.name] != "pending":
            counts[label][1] += 1
            counts[label][0] += status[entry.name] == "picked"
    return [
        f"| {label} | {p}/{n} | " + (f"{p / n:.0%} |" if n >= MIN_EVIDENCE else "not enough evidence |")
        for label, (p, n) in sorted(counts.items())
    ]


def build_profile() -> str:
    """Write the taste profile the Planner and the Critic read."""
    works = list({e.name: e for e in reversed(all_works())}.values())[::-1]
    status = verdicts()
    tagged = [e for e in works if e.field("Composition Archetype")]
    header = ["| Group | Picked | Rate |", "| --- | --- | --- |"]
    lines = [
        "# Taste profile", "",
        "Generated by `uv run python scripts/taste.py profile`. Do not edit.", "",
        "Use this to see what the user enjoys, never as a pass mark and never for **what** to depict. Experiments do not read it. The diversity",
        "prescription comes first, and copying the subject, palette or layout of a picked work is clustering.", "",
        "## Earlier comments by the user (closed list, newest first)", "",
    ]
    seen = set()
    for entry in past_feedback():
        comment = entry.field("Comment")
        if len(comment) > 8 and comment.lower() not in seen:
            seen.add(comment.lower())
            lines.append(f"- `{entry.name}`: {comment}")
    lines += ["", "## Pick rate by month", "", *header,
              *_rates(works, status, lambda e: (re.match(r"\d{4}-\d{2}", e.field("Date")) or [""])[0])]
    for axis in ("Genre", "Composition Archetype", "Motion Archetype"):
        lines += ["", f"## Pick rate by {axis.lower()}", "", *header,
                  *_rates(tagged, status, lambda e, a=axis: e.field(a))]
    lines += ["", "## Critic calibration", "", *_calibration(status), "", "## Recent picks", ""]
    lines += [f"- `{e.name}`" for e in works if status[e.name] == "picked"][:12]
    lines += ["", "## Recently passed over", "", "Not picked although a newer work was. Not a rejection, only a weaker signal.", ""]
    lines += [f"- `{e.name}`" for e in works if status[e.name] == "passed"][:8]
    text = "\n".join(lines) + "\n"
    TASTE_MD.write_text(text, encoding="utf-8")
    return text


GENRES = [name for name, _ in GENRE_TAXONOMY]
