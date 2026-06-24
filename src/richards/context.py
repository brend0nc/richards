from __future__ import annotations

from . import retrieval


def build_lesson_context(topic: str, *, memory_prompt: str = "",
                         pages: list[dict[str, str]] | None = None,
                         journal_notes: list[str] | None = None, k: int = 3) -> str:
    parts: list[str] = []
    if memory_prompt.strip():
        parts.append(memory_prompt.strip())
    if pages:
        hits = retrieval.search_pages(topic, pages, k=k)
        if hits:
            excerpts = "\n\n".join(f"[{h['name']}] {h['chunk']}" for h in hits)
            parts.append("RELEVANT NOTES FROM THE USER'S WIKI:\n" + excerpts)
    if journal_notes:
        notes = "\n".join(f"- {n.strip()}" for n in journal_notes[:5] if n.strip())
        if notes:
            parts.append("RECENT LEARNING-JOURNAL NOTES:\n" + notes)
    return "\n\n".join(parts)
