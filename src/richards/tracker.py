
import re
import time
from datetime import datetime
from typing import Any, Callable, Optional, Tuple
from . import scheduling
from .config import load_progress, save_progress

_QUIZ_RESULT_RE = re.compile(
    r"\[\[\s*QUIZ_RESULT\s+correct\s*=\s*(\d+)\s+total\s*=\s*(\d+)\s*\]\]",
    re.IGNORECASE,
)


def parse_quiz_result(text: str) -> Optional[Tuple[int, int]]:
    match = _QUIZ_RESULT_RE.search(text or "")
    if not match:
        return None
    correct, total = int(match.group(1)), int(match.group(2))
    if total <= 0 or not 0 <= correct <= total:
        return None
    return correct, total


class LearningTracker:

    def __init__(self, now: Optional[Callable[[], datetime]] = None,
                 monotonic: Optional[Callable[[], float]] = None) -> None:
        self._now = now or datetime.now
        self._monotonic = monotonic or time.time
        self.progress = load_progress()
        self.session_start = self._monotonic()
        self.session_topics: list[str] = []
        self._baseline_minutes = self.progress.get("total_study_minutes", 0)

    def log_topic(self, topic: str, subtopics: Optional[list[Any]] = None,
                  score: Optional[float] = None) -> None:
        entry = {
            "topic": topic,
            "subtopics": subtopics or [],
            "timestamp": self._now().isoformat(),
            "score": score,
        }
        self.progress["topics_completed"].append(entry)
        self.session_topics.append(topic)

        if topic not in self.progress["knowledge_map"]:
            self.progress["knowledge_map"][topic] = {
                "times_studied": 0,
                "last_studied": None,
                "best_score": None,
                "retention_score": 1.0,
                "subtopics": {},
            }
        km = self.progress["knowledge_map"][topic]
        km["times_studied"] += 1
        km["last_studied"] = self._now().isoformat()
        if score is not None:
            km["best_score"] = max(km.get("best_score") or 0, score)
        if subtopics:
            for st in subtopics:
                if st not in km["subtopics"]:
                    km["subtopics"][st] = {"studied": True, "score": score}

        self.save()

    def record_quiz_score(self, topic: str, score: float) -> None:
        km = self.progress.get("knowledge_map", {}).get(topic)
        if km is None:
            return
        km["best_score"] = max(km.get("best_score") or 0, score)
        prev = km.get("retention_score", 1.0)
        km["retention_score"] = round(0.5 * prev + 0.5 * score, 3)
        self.save()

    def log_quiz(self, topic: str, score: float, total: int, correct: int) -> None:
        entry = {
            "topic": topic,
            "score": score,
            "total": total,
            "correct": correct,
            "timestamp": self._now().isoformat(),
        }
        self.progress["quizzes"].append(entry)
        self.save()

    def log_simulation(self, sim_type: str, parameters: Optional[dict[str, Any]] = None) -> None:
        self.progress["simulations_run"] = self.progress.get("simulations_run", 0) + 1
        entry = {
            "type": sim_type,
            "parameters": parameters or {},
            "timestamp": self._now().isoformat(),
        }
        self.progress.setdefault("experiments", []).append(entry)
        self.save()

    def get_session_time(self) -> float:
        return (self._monotonic() - self.session_start) / 60

    def get_total_study_time(self) -> float:
        return scheduling.study_minutes(
            self._baseline_minutes, self.session_start, self._monotonic())

    def get_knowledge_map(self) -> dict[str, Any]:
        km: dict[str, Any] = self.progress.get("knowledge_map", {})
        return km

    def get_topics_needing_review(self) -> list[dict[str, Any]]:
        return scheduling.topics_due(self.progress.get("knowledge_map", {}), self._now())

    def get_stats(self) -> dict[str, Any]:
        km = self.progress.get("knowledge_map", {})
        quizzes = self.progress.get("quizzes", [])
        avg_score = 0
        if quizzes:
            avg_score = sum(q["score"] for q in quizzes) / len(quizzes)
        return {
            "topics_studied": len(km),
            "total_modules": len(self.progress.get("topics_completed", [])),
            "quizzes_taken": len(quizzes),
            "average_quiz_score": avg_score,
            "simulations_run": self.progress.get("simulations_run", 0),
            "session_minutes": round(self.get_session_time(), 1),
            "total_minutes": round(self.get_total_study_time(), 1),
            "review_due": len(self.get_topics_needing_review()),
        }

    def render_progress_bar(self, value: float, max_val: float, width: int = 30) -> str:
        ratio = min(1.0, value / max_val) if max_val > 0 else 0
        filled = int(ratio * width)
        return '█' * filled + '░' * (width - filled)

    def render_knowledge_map_terminal(self) -> str:
        km = self.progress.get("knowledge_map", {})
        if not km:
            return "  No topics studied yet. Use TEACH <topic> to begin."

        lines = []
        for topic, data in km.items():
            score = data.get("best_score")
            score_str = f"{score:.0%}" if score is not None else "N/A"
            times = data.get("times_studied", 0)
            bar = self.render_progress_bar(times, 10, 15)
            lines.append(f"  {topic:<30} {bar} ×{times}  Best: {score_str}")
            for st, sd in data.get("subtopics", {}).items():
                st_score = f"{sd['score']:.0%}" if sd.get('score') is not None else "—"
                lines.append(f"    └─ {st:<28} {st_score}")
        return '\n'.join(lines)

    def save(self) -> None:
        self.progress["total_study_minutes"] = round(self.get_total_study_time(), 1)
        save_progress(self.progress)

    def end_session(self) -> None:
        self.progress["total_study_minutes"] = round(self.get_total_study_time(), 1)
        self.save()
