from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

REVIEW_INTERVALS: list[int] = [1, 3, 7, 14, 30]


def review_interval_days(times_studied: int, retention_score: float = 1.0) -> int:
    idx = min(max(times_studied - 1, 0), len(REVIEW_INTERVALS) - 1)
    base = REVIEW_INTERVALS[idx]
    retention = min(max(retention_score, 0.0), 1.0)
    factor = 0.4 + 0.6 * retention
    return max(1, round(base * factor))


def topics_due(knowledge_map: dict[str, dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    due: list[dict[str, Any]] = []
    for topic, data in knowledge_map.items():
        raw = data.get("last_studied")
        if not raw:
            continue
        try:
            last = datetime.fromisoformat(raw)
        except (ValueError, TypeError):
            continue
        times = int(data.get("times_studied", 1))
        retention = float(data.get("retention_score", 1.0))
        next_review = last + timedelta(days=review_interval_days(times, retention))
        if now >= next_review:
            due.append({
                "topic": topic,
                "last_studied": raw,
                "times_studied": times,
                "overdue_days": (now - next_review).days,
            })
    due.sort(key=lambda item: -int(item["overdue_days"]))
    return due


def current_streak(dates: set[str], today: datetime) -> int:
    streak = 0
    check = today
    while check.strftime("%Y-%m-%d") in dates:
        streak += 1
        check = check - timedelta(days=1)
    return streak


def study_minutes(baseline: float, session_start: float, now: float) -> float:
    return baseline + max(0.0, (now - session_start) / 60.0)
