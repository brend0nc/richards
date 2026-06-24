
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import fsrs
from .config import CONFIG_DIR

REVIEW_FILE = CONFIG_DIR / "wiki_reviews.json"


def _quality_to_grade(quality: int) -> int:
    if quality < 3:
        return 1
    if quality == 3:
        return 2
    if quality == 4:
        return 3
    return 4


class WikiReviewer:

    def __init__(self) -> None:
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if REVIEW_FILE.exists():
            with open(REVIEW_FILE, "r") as f:
                return json.load(f)  # type: ignore[no-any-return]
        return {"cards": {}, "sessions": [], "stats": {"total_reviews": 0, "total_correct": 0}}

    def _save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(REVIEW_FILE, "w") as f:
            json.dump(self.data, f, indent=2)


    def add_card(self, page_name: str, question: str, answer: str, tags: list[Any] | None = None) -> str:
        card_id = f"{page_name}:{len(self.data['cards'])}"
        self.data["cards"][card_id] = {
            "page": page_name,
            "question": question,
            "answer": answer,
            "tags": tags or [],
            "created": datetime.now().isoformat(),
            "stability": 0.0,
            "difficulty": 0.0,
            "lapses": 0,
            "easiness": 2.5,
            "interval": 1,
            "repetitions": 0,
            "next_review": datetime.now().isoformat(),
            "last_reviewed": None,
            "history": [],
        }
        self._save()
        return card_id

    def add_cards_bulk(self, cards: list[dict[str, Any]]) -> list[str]:
        added = []
        for card in cards:
            card_id = self.add_card(
                card["page"], card["question"], card["answer"], card.get("tags", [])
            )
            added.append(card_id)
        return added

    def remove_cards_for_page(self, page_name: str) -> int:
        to_remove = [cid for cid, c in self.data["cards"].items() if c["page"] == page_name]
        for cid in to_remove:
            del self.data["cards"][cid]
        self._save()
        return len(to_remove)


    def review_card(self, card_id: str, quality: int) -> None:
        card = self.data["cards"].get(card_id)
        if not card:
            return

        grade = _quality_to_grade(quality)
        last_reviewed = card.get("last_reviewed")
        if last_reviewed:
            elapsed = max(0.0, (datetime.now() - datetime.fromisoformat(last_reviewed)).total_seconds() / 86400.0)
        else:
            elapsed = 0.0
        prior = None
        if card.get("stability"):
            prior = {
                "stability": float(card["stability"]),
                "difficulty": float(card.get("difficulty", 5.0)),
                "reps": float(card.get("repetitions", 0)),
                "lapses": float(card.get("lapses", 0)),
            }
        result = fsrs.schedule(prior, grade, elapsed)

        card["stability"] = result["stability"]
        card["difficulty"] = result["difficulty"]
        card["lapses"] = int(result["lapses"])
        card["repetitions"] = int(result["reps"])
        card["interval"] = int(result["interval_days"])
        card["easiness"] = round(max(1.3, 3.5 - card["difficulty"] * 0.2), 2)

        card["next_review"] = (datetime.now() + timedelta(days=card["interval"])).isoformat()
        card["last_reviewed"] = datetime.now().isoformat()
        card["history"].append({
            "date": datetime.now().isoformat(),
            "quality": quality,
            "interval": card["interval"],
        })

        self.data["stats"]["total_reviews"] += 1
        if quality >= 3:
            self.data["stats"]["total_correct"] += 1

        self._save()


    def get_due_cards(self, limit: int = 10) -> list[dict[str, Any]]:
        now = datetime.now()
        due = []
        for card_id, card in self.data["cards"].items():
            next_review = datetime.fromisoformat(card["next_review"])
            if now >= next_review:
                overdue_days = (now - next_review).days
                due.append({
                    "id": card_id,
                    "page": card["page"],
                    "question": card["question"],
                    "answer": card["answer"],
                    "tags": card["tags"],
                    "overdue_days": overdue_days,
                    "repetitions": card["repetitions"],
                    "easiness": card["easiness"],
                })
        due.sort(key=lambda x: -x["overdue_days"])
        return due[:limit]

    def get_due_count(self) -> int:
        now = datetime.now()
        return sum(
            1 for c in self.data["cards"].values()
            if datetime.fromisoformat(c["next_review"]) <= now
        )

    def get_cards_for_page(self, page_name: str) -> list[dict[str, Any]]:
        return [
            {"id": cid, **card}
            for cid, card in self.data["cards"].items()
            if card["page"] == page_name
        ]


    def get_generate_prompt(self, page_name: str, page_content: str, existing_questions: list[Any] | None = None) -> str:
        existing = ""
        if existing_questions:
            existing = "\n\nEXISTING QUESTIONS (do not duplicate):\n"
            for q in existing_questions:
                existing += f"- {q}\n"

        return f"""You are R.I.C.H.A.R.D.S. generating spaced repetition review questions from a wiki page.

PAGE: {page_name}
CONTENT:
{page_content}
{existing}
Generate 3-5 review questions that test understanding of the key concepts on this page.
Mix question types: factual recall, conceptual understanding, and application.

RESPOND in this exact format (one per line, no extra text):

Q: [question text]
A: [concise answer]
TAGS: [comma-separated tags]

Q: [question text]
A: [concise answer]
TAGS: [comma-separated tags]

Keep answers concise — they should be checkable in a few seconds.
Focus on the most important concepts that are worth remembering long-term."""

    def parse_generated_cards(self, response: str, page_name: str) -> list[dict[str, Any]]:
        cards = []
        current_q = None
        current_a = None
        current_tags: list[str] = []

        for line in response.split("\n"):
            line = line.strip()
            if line.startswith("Q:"):
                if current_q and current_a:
                    cards.append({
                        "page": page_name,
                        "question": current_q,
                        "answer": current_a,
                        "tags": current_tags,
                    })
                current_q = line[2:].strip()
                current_a = None
                current_tags = []
            elif line.startswith("A:"):
                current_a = line[2:].strip()
            elif line.startswith("TAGS:"):
                current_tags = [t.strip() for t in line[5:].split(",") if t.strip()]

        if current_q and current_a:
            cards.append({
                "page": page_name,
                "question": current_q,
                "answer": current_a,
                "tags": current_tags,
            })

        return cards


    def get_stats(self) -> dict[str, Any]:
        cards = self.data["cards"]
        total = len(cards)
        due = self.get_due_count()

        mature = sum(1 for c in cards.values() if c["repetitions"] >= 3)
        learning = sum(1 for c in cards.values() if 0 < c["repetitions"] < 3)
        new = sum(1 for c in cards.values() if c["repetitions"] == 0)

        page_counts: dict[str, int] = {}
        for c in cards.values():
            page_counts[c["page"]] = page_counts.get(c["page"], 0) + 1

        total_reviews = self.data["stats"]["total_reviews"]
        total_correct = self.data["stats"]["total_correct"]
        retention = (total_correct / total_reviews * 100) if total_reviews > 0 else 0

        avg_ease = 0
        if cards:
            avg_ease = sum(c["easiness"] for c in cards.values()) / len(cards)

        return {
            "total_cards": total,
            "due_now": due,
            "mature": mature,
            "learning": learning,
            "new": new,
            "total_reviews": total_reviews,
            "retention_rate": round(retention, 1),
            "avg_easiness": round(avg_ease, 2),
            "pages_with_cards": len(page_counts),
            "page_breakdown": sorted(page_counts.items(), key=lambda x: -x[1]),
        }


def render_review_stats(stats: dict[str, Any]) -> str:
    lines = [
        "  ═══════════════════════════════════════════════════",
        "  WIKI REVIEW — SPACED REPETITION STATUS",
        "  ═══════════════════════════════════════════════════",
        f"  Total Cards:      {stats['total_cards']}",
        f"  Due Now:          {stats['due_now']}",
        f"  Mature (3+ reps): {stats['mature']}",
        f"  Learning:         {stats['learning']}",
        f"  New:              {stats['new']}",
        "",
        f"  Total Reviews:    {stats['total_reviews']}",
        f"  Retention Rate:   {stats['retention_rate']}%",
        f"  Avg Easiness:     {stats['avg_easiness']}",
        "",
        f"  Pages with Cards: {stats['pages_with_cards']}",
    ]

    if stats["page_breakdown"]:
        lines.append("")
        lines.append("  CARDS PER PAGE:")
        for page, count in stats["page_breakdown"][:10]:
            bar = "█" * min(count, 20)
            lines.append(f"    {page:<25} {bar} {count}")

    lines.append("  ═══════════════════════════════════════════════════")
    return "\n".join(lines)
