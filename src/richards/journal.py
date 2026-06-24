
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional, cast
from . import scheduling
from .config import CONFIG_DIR

JOURNAL_FILE = CONFIG_DIR / "journal.json"


class Journal:

    def __init__(self, now: Optional[Callable[[], datetime]] = None) -> None:
        self._now = now or datetime.now
        self.entries = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if JOURNAL_FILE.exists():
            with open(JOURNAL_FILE, "r") as f:
                data = json.load(f)
                entries: list[dict[str, Any]] = data.get("entries", [])
                return entries
        return []

    def _save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(JOURNAL_FILE, "w") as f:
            json.dump({"entries": self.entries}, f, indent=2)

    def add_entry(self, content: str, tags: Optional[list[str]] = None,
                  mood: Optional[str] = None,
                  confidence: Optional[int] = None,
                  entry_type: str = "note") -> dict[str, Any]:
        now = self._now()
        entry = {
            "id": max((e.get("id", 0) for e in self.entries), default=0) + 1,
            "timestamp": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"),
            "content": content,
            "tags": tags or [],
            "mood": mood,
            "confidence": confidence,
            "type": entry_type,
        }
        self.entries.append(entry)
        self._save()
        return entry

    def get_entries(self, n: int = 10, tag: Optional[str] = None,
                    entry_type: Optional[str] = None,
                    date: Optional[str] = None) -> list[dict[str, Any]]:
        filtered = self.entries
        if tag:
            tag_lower = tag.lower()
            filtered = [e for e in filtered if tag_lower in [t.lower() for t in e.get("tags", [])]]
        if entry_type:
            filtered = [e for e in filtered if e.get("type") == entry_type]
        if date:
            filtered = [e for e in filtered if e.get("date") == date]
        return filtered[-n:]

    def search(self, query: str) -> list[dict[str, Any]]:
        query_lower = query.lower()
        results = []
        for entry in self.entries:
            if query_lower in entry.get("content", "").lower():
                results.append(entry)
            elif any(query_lower in t.lower() for t in entry.get("tags", [])):
                results.append(entry)
        return results

    def get_today(self) -> list[dict[str, Any]]:
        today = self._now().strftime("%Y-%m-%d")
        return [e for e in self.entries if e.get("date") == today]

    def get_stats(self) -> dict[str, Any]:
        if not self.entries:
            return {
                "total_entries": 0,
                "days_active": 0,
                "tags_used": [],
                "types": {},
                "avg_confidence": 0,
                "streak": 0,
            }

        dates = cast("set[str]", set(e.get("date") for e in self.entries))
        all_tags = []
        for e in self.entries:
            all_tags.extend(e.get("tags", []))
        tag_counts: dict[str, int] = {}
        for t in all_tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1

        type_counts: dict[str, int] = {}
        for e in self.entries:
            t = e.get("type", "note")
            type_counts[t] = type_counts.get(t, 0) + 1

        confidences = [e["confidence"] for e in self.entries if e.get("confidence") is not None]
        avg_conf = sum(confidences) / len(confidences) if confidences else 0

        streak = scheduling.current_streak(dates, self._now())

        top_tags = sorted(tag_counts.items(), key=lambda x: -x[1])[:10]

        return {
            "total_entries": len(self.entries),
            "days_active": len(dates),
            "top_tags": top_tags,
            "types": type_counts,
            "avg_confidence": round(avg_conf, 1),
            "streak": streak,
            "moods": self._mood_summary(),
        }

    def _mood_summary(self) -> dict[str, int]:
        moods: dict[str, int] = {}
        for e in self.entries:
            m = e.get("mood")
            if m:
                moods[m] = moods.get(m, 0) + 1
        return moods

    def delete_entry(self, entry_id: int) -> bool:
        for i, e in enumerate(self.entries):
            if e.get("id") == entry_id:
                self.entries.pop(i)
                self._save()
                return True
        return False

    def export_markdown(self, filepath: Optional[str] = None) -> str:
        if filepath is None:
            filepath = str(CONFIG_DIR / "journal_export.md")

        lines = ["# R.I.C.H.A.R.D.S. Learning Journal\n"]
        lines.append(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        lines.append(f"Total entries: {len(self.entries)}\n")
        lines.append("---\n")

        current_date = None
        for entry in self.entries:
            date = entry.get("date", "Unknown")
            if date != current_date:
                lines.append(f"\n## {date}\n")
                current_date = date

            time_str = entry.get("time", "")
            entry_type = entry.get("type", "note").upper()
            tags = ", ".join(entry.get("tags", []))
            mood = entry.get("mood", "")
            confidence = entry.get("confidence", "")

            lines.append(f"### [{time_str}] {entry_type}")
            if tags:
                lines.append(f"**Tags:** {tags}")
            if mood:
                lines.append(f"**Mood:** {mood}")
            if confidence:
                lines.append(f"**Confidence:** {confidence}/10")
            lines.append("")
            lines.append(entry.get("content", ""))
            lines.append("")
            lines.append("---")
            lines.append("")

        content = '\n'.join(lines)
        with open(filepath, "w") as f:
            f.write(content)

        return filepath

    def get_reflection_prompt(self) -> str:
        recent = self.get_entries(n=10)
        if not recent:
            return "No journal entries to reflect on yet."

        entries_text = ""
        for e in recent:
            entries_text += f"\n[{e.get('date')} {e.get('time')}] ({e.get('type', 'note')})\n"
            if e.get('tags'):
                entries_text += f"Tags: {', '.join(e['tags'])}\n"
            if e.get('mood'):
                entries_text += f"Mood: {e['mood']}\n"
            if e.get('confidence') is not None:
                entries_text += f"Confidence: {e['confidence']}/10\n"
            entries_text += e.get('content', '') + "\n"

        return f"""The user has been keeping a learning journal. Here are their recent entries:

{entries_text}

As R.I.C.H.A.R.D.S., reflect on these entries. Look for:
1. Patterns in what they're learning and how they feel about it
2. Connections between topics they might not have noticed
3. Suggestions for what to explore next based on their questions and interests
4. Encouragement based on their progress and breakthroughs
5. Areas where their confidence is low that could benefit from focused review

Format your reflection in terminal style with borders and structure.
Be warm, insightful, and specific to their actual entries."""


def render_entry_terminal(entry: dict[str, Any]) -> str:
    type_icons = {
        "note": "📝",
        "reflection": "🔮",
        "question": "❓",
        "breakthrough": "💡",
        "experiment": "🔬",
    }
    icon = type_icons.get(entry.get("type", "note"), "📝")
    tags = " ".join(f"[{t}]" for t in entry.get("tags", []))
    mood = entry.get("mood", "")
    conf = entry.get("confidence")
    conf_bar = ""
    if conf is not None:
        filled = int(conf)
        conf_bar = f"  Confidence: {'█' * filled}{'░' * (10 - filled)} {conf}/10"

    lines = [
        f"  ┌─ #{entry.get('id', '?')} ─ {entry.get('date', '')} {entry.get('time', '')} ─ {entry.get('type', 'note').upper()} {icon}",
    ]
    if tags:
        lines.append(f"  │ Tags: {tags}")
    if mood:
        lines.append(f"  │ Mood: {mood}")
    if conf_bar:
        lines.append(f"  │{conf_bar}")
    lines.append("  │")

    content = entry.get("content", "")
    for line in content.split('\n'):
        wrapped = _wrap_text(line, 56)
        for w in wrapped:
            lines.append(f"  │ {w}")

    lines.append("  └" + "─" * 58)
    return '\n'.join(lines)


def render_stats_terminal(stats: dict[str, Any]) -> str:
    lines = [
        "  ═══════════════════════════════════════════════════",
        "  JOURNAL STATISTICS",
        "  ═══════════════════════════════════════════════════",
        f"  Total Entries:    {stats['total_entries']}",
        f"  Days Active:      {stats['days_active']}",
        f"  Current Streak:   {stats['streak']} day(s)",
        f"  Avg Confidence:   {stats['avg_confidence']}/10",
        "",
        "  ENTRY TYPES:",
    ]
    for t, c in stats.get("types", {}).items():
        lines.append(f"    {t:<15} {c}")

    lines.append("")
    lines.append("  TOP TAGS:")
    for tag, count in stats.get("top_tags", []):
        bar = "█" * min(count, 20)
        lines.append(f"    {tag:<15} {bar} {count}")

    moods = stats.get("moods", {})
    if moods:
        lines.append("")
        lines.append("  MOOD DISTRIBUTION:")
        for mood, count in sorted(moods.items(), key=lambda x: -x[1]):
            bar = "▓" * min(count, 20)
            lines.append(f"    {mood:<15} {bar} {count}")

    lines.append("  ═══════════════════════════════════════════════════")
    return '\n'.join(lines)


def _wrap_text(text: str, width: int) -> list[str]:
    if not text:
        return [""]
    words = text.split()
    lines = []
    current = ""
    for word in words:
        if len(current) + len(word) + 1 > width:
            lines.append(current)
            current = word
        else:
            current = current + " " + word if current else word
    if current:
        lines.append(current)
    return lines if lines else [""]
