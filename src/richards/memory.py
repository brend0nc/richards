
import json
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from .config import CONFIG_DIR

MEMORY_FILE = CONFIG_DIR / "memory.json"


class SessionMemory:

    def __init__(self) -> None:
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if MEMORY_FILE.exists():
            with open(MEMORY_FILE, "r") as f:
                return cast(dict[str, Any], json.load(f))
        return {
            "user_profile": {},
            "project_context": {},
            "query_history": [],
            "topics_explored": {},
            "insights": [],
            "preferences": {},
            "sessions": [],
        }

    def _save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(MEMORY_FILE, "w") as f:
            json.dump(self.data, f, indent=2)


    def start_session(self) -> None:
        self.data["sessions"].append({
            "start": datetime.now().isoformat(),
            "end": None,
            "topics": [],
            "queries": 0,
        })
        self._save()

    def end_session(self) -> None:
        if self.data["sessions"]:
            self.data["sessions"][-1]["end"] = datetime.now().isoformat()
            self._save()

    def get_last_session(self) -> dict[str, Any] | None:
        completed = [s for s in self.data["sessions"] if s.get("end")]
        return completed[-1] if completed else None

    def get_session_count(self) -> int:
        return len(self.data["sessions"])


    def log_query(self, query: str, source: str = "chat", topics: list[str] | None = None) -> None:
        entry = {
            "query": query[:200],
            "source": source,
            "topics": topics or [],
            "timestamp": datetime.now().isoformat(),
        }
        self.data["query_history"].append(entry)

        if self.data["sessions"]:
            self.data["sessions"][-1]["queries"] += 1
            if topics:
                self.data["sessions"][-1]["topics"].extend(topics)

        if len(self.data["query_history"]) > 200:
            self.data["query_history"] = self.data["query_history"][-200:]

        self._save()

    def get_recent_queries(self, n: int = 10) -> list[dict[str, Any]]:
        return cast("list[dict[str, Any]]", self.data["query_history"][-n:])


    def log_topic(self, topic: str, depth: str = "mentioned") -> None:
        topic_lower = topic.lower()
        if topic_lower not in self.data["topics_explored"]:
            self.data["topics_explored"][topic_lower] = {
                "first_seen": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat(),
                "depth": depth,
                "times_referenced": 1,
            }
        else:
            entry = self.data["topics_explored"][topic_lower]
            entry["last_seen"] = datetime.now().isoformat()
            entry["times_referenced"] += 1
            depth_order = ["mentioned", "explored", "studied", "mastered"]
            if depth_order.index(depth) > depth_order.index(entry.get("depth", "mentioned")):
                entry["depth"] = depth
        self._save()

    def get_top_topics(self, n: int = 10) -> list[dict[str, Any]]:
        topics = [
            {"topic": t, **data}
            for t, data in self.data["topics_explored"].items()
        ]
        return sorted(topics, key=lambda x: -x["times_referenced"])[:n]

    def get_recent_topics(self, n: int = 5) -> list[dict[str, Any]]:
        topics = [
            {"topic": t, **data}
            for t, data in self.data["topics_explored"].items()
        ]
        return sorted(topics, key=lambda x: x["last_seen"], reverse=True)[:n]


    def add_insight(self, insight: str, tags: list[str] | None = None) -> None:
        self.data["insights"].append({
            "insight": insight,
            "tags": tags or [],
            "timestamp": datetime.now().isoformat(),
        })
        if len(self.data["insights"]) > 100:
            self.data["insights"] = self.data["insights"][-100:]
        self._save()

    def get_recent_insights(self, n: int = 5) -> list[dict[str, Any]]:
        return cast("list[dict[str, Any]]", self.data["insights"][-n:])


    def set_profile(self, key: str, value: str) -> None:
        self.data["user_profile"][key] = value
        self._save()

    def get_profile(self) -> dict[str, Any]:
        return cast("dict[str, Any]", self.data["user_profile"])


    def set_context(self, key: str, value: str) -> None:
        self.data["project_context"][key] = {
            "value": value,
            "updated": datetime.now().isoformat(),
        }
        self._save()

    def get_context(self) -> dict[str, Any]:
        return {k: v["value"] for k, v in self.data["project_context"].items()}

    def clear_context(self, key: str | None = None) -> None:
        if key:
            self.data["project_context"].pop(key, None)
        else:
            self.data["project_context"] = {}
        self._save()


    def set_preference(self, key: str, value: str) -> None:
        self.data["preferences"][key] = value
        self._save()

    def get_preferences(self) -> dict[str, Any]:
        return cast("dict[str, Any]", self.data["preferences"])


    def get_context_prompt(self) -> str:
        parts = []

        profile = self.get_profile()
        if profile:
            profile_str = ", ".join(f"{k}: {v}" for k, v in profile.items())
            parts.append(f"USER PROFILE: {profile_str}")

        context = self.get_context()
        if context:
            ctx_str = ", ".join(f"{k}: {v}" for k, v in context.items())
            parts.append(f"CURRENT CONTEXT: {ctx_str}")

        recent = self.get_recent_topics(5)
        if recent:
            topics_str = ", ".join(
                f"{t['topic']} ({t['depth']}, referenced {t['times_referenced']}x)"
                for t in recent
            )
            parts.append(f"RECENT TOPICS: {topics_str}")

        insights = self.get_recent_insights(3)
        if insights:
            ins_str = "; ".join(i["insight"] for i in insights)
            parts.append(f"RECENT INSIGHTS: {ins_str}")

        last = self.get_last_session()
        if last:
            topics = list(set(last.get("topics", [])))[:5]
            parts.append(
                f"LAST SESSION: {last.get('start', 'unknown')[:10]}, "
                f"{last.get('queries', 0)} queries, "
                f"topics: {', '.join(topics) if topics else 'general'}"
            )

        count = self.get_session_count()
        if count > 1:
            parts.append(f"SESSION #{count} — returning user, adapt to their level")

        if not parts:
            return ""

        return "\n\nSESSION MEMORY (persistent cross-session context):\n" + "\n".join(parts)


    def get_boot_summary(self) -> str | None:
        last = self.get_last_session()
        if not last:
            return None

        recent_topics = self.get_recent_topics(3)
        due_text = ""
        topics_text = ""

        if recent_topics:
            topics_text = ", ".join(t["topic"] for t in recent_topics)

        last_date = last.get("start", "")[:10]
        queries = last.get("queries", 0)

        lines = [f"  Last session: {last_date} ({queries} queries)"]
        if topics_text:
            lines.append(f"  Recent focus: {topics_text}")

        insights = self.get_recent_insights(2)
        if insights:
            lines.append("  Recent insights:")
            for i in insights:
                lines.append(f"    └─ {i['insight'][:70]}")

        return "\n".join(lines)


    def get_stats(self) -> dict[str, Any]:
        return {
            "total_sessions": self.get_session_count(),
            "total_queries": len(self.data["query_history"]),
            "topics_tracked": len(self.data["topics_explored"]),
            "insights_recorded": len(self.data["insights"]),
            "profile_fields": len(self.data["user_profile"]),
            "context_fields": len(self.data["project_context"]),
        }


def render_memory_stats(stats: dict[str, Any]) -> str:
    lines = [
        "  ═══════════════════════════════════════════════════",
        "  SESSION MEMORY — CROSS-SESSION INTELLIGENCE",
        "  ═══════════════════════════════════════════════════",
        f"  Total Sessions:   {stats['total_sessions']}",
        f"  Total Queries:    {stats['total_queries']}",
        f"  Topics Tracked:   {stats['topics_tracked']}",
        f"  Insights:         {stats['insights_recorded']}",
        f"  Profile Fields:   {stats['profile_fields']}",
        f"  Context Fields:   {stats['context_fields']}",
        "  ═══════════════════════════════════════════════════",
    ]
    return "\n".join(lines)
