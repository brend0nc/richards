
import os
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from . import retrieval
from .config import CONFIG_DIR

WIKI_DIR = CONFIG_DIR / "wiki"
WIKI_PAGES_DIR = WIKI_DIR / "pages"
WIKI_RAW_DIR = WIKI_DIR / "raw"
WIKI_INDEX = WIKI_DIR / "index.md"
WIKI_LOG = WIKI_DIR / "log.md"
WIKI_SCHEMA = WIKI_DIR / "schema.md"


class Wiki:

    def __init__(self) -> None:
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        WIKI_PAGES_DIR.mkdir(parents=True, exist_ok=True)
        WIKI_RAW_DIR.mkdir(parents=True, exist_ok=True)

        if not WIKI_INDEX.exists():
            self._write_file(WIKI_INDEX, self._default_index())

        if not WIKI_LOG.exists():
            self._write_file(WIKI_LOG, self._default_log())

        if not WIKI_SCHEMA.exists():
            self._write_file(WIKI_SCHEMA, self._default_schema())


    def list_pages(self) -> list[dict[str, Any]]:
        pages = []
        for f in sorted(WIKI_PAGES_DIR.glob("*.md")):
            content = f.read_text()
            title = self._extract_title(content) or f.stem
            summary = self._extract_summary(content)
            tags = self._extract_tags(content)
            pages.append({
                "filename": f.name,
                "title": title,
                "summary": summary,
                "tags": tags,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                "size": len(content),
            })
        return pages

    def read_page(self, name: str) -> str | None:
        path = self._resolve_page(name)
        if path and path.exists():
            return path.read_text()
        return None

    def write_page(self, name: str, content: str) -> None:
        name = self._sanitize_filename(name)
        if not name.endswith(".md"):
            name += ".md"
        path = WIKI_PAGES_DIR / name
        self._write_file(path, content)

    def delete_page(self, name: str) -> bool:
        path = self._resolve_page(name, fuzzy=False)
        if path and path.exists():
            path.unlink()
            return True
        return False

    def search_pages(self, query: str) -> list[dict[str, Any]]:
        query_lower = query.lower()
        results = []
        for f in WIKI_PAGES_DIR.glob("*.md"):
            content = f.read_text()
            if query_lower in content.lower():
                matches: list[tuple[int, str]] = []
                for i, line in enumerate(content.split("\n"), 1):
                    if query_lower in line.lower():
                        matches.append((i, line.strip()))
                title = self._extract_title(content) or f.stem
                results.append({
                    "filename": f.name,
                    "title": title,
                    "matches": matches[:5],
                    "match_count": len(matches),
                })
        return results


    def list_sources(self) -> list[dict[str, Any]]:
        sources = []
        for f in sorted(WIKI_RAW_DIR.iterdir()):
            if f.is_file():
                sources.append({
                    "filename": f.name,
                    "size": f.stat().st_size,
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                })
        return sources

    def read_source(self, name: str) -> str | None:
        path = WIKI_RAW_DIR / name
        if path.exists():
            return path.read_text()
        return None

    def add_source(self, name: str, content: str) -> None:
        name = self._sanitize_filename(name)
        path = WIKI_RAW_DIR / name
        self._write_file(path, content)


    def read_index(self) -> str:
        return WIKI_INDEX.read_text()

    def write_index(self, content: str) -> None:
        self._write_file(WIKI_INDEX, content)

    def rebuild_index(self) -> None:
        pages = self.list_pages()
        lines = [
            "# R.I.C.H.A.R.D.S. Wiki Index",
            "",
            f"*Last rebuilt: {datetime.now().strftime('%Y-%m-%d %H:%M')}*",
            f"*Total pages: {len(pages)}*",
            "",
            "---",
            "",
        ]

        tagged: dict[str, list[dict[str, Any]]] = {}
        untagged: list[dict[str, Any]] = []
        for p in pages:
            if p["tags"]:
                for tag in p["tags"]:
                    tagged.setdefault(tag, []).append(p)
            else:
                untagged.append(p)

        if tagged:
            for tag in sorted(tagged.keys()):
                lines.append(f"## {tag.title()}")
                lines.append("")
                for p in tagged[tag]:
                    summary = f" — {p['summary']}" if p["summary"] else ""
                    lines.append(f"- [{p['title']}](pages/{p['filename']}){summary}")
                lines.append("")

        if untagged:
            lines.append("## Uncategorized")
            lines.append("")
            for p in untagged:
                summary = f" — {p['summary']}" if p["summary"] else ""
                lines.append(f"- [{p['title']}](pages/{p['filename']}){summary}")
            lines.append("")

        self.write_index("\n".join(lines))


    def read_log(self, n: int = 20) -> list[str]:
        content = WIKI_LOG.read_text()
        entries = re.findall(r"^## \[.+", content, re.MULTILINE)
        return entries[-n:]

    def append_log(self, action: str, detail: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n## [{timestamp}] {action} | {detail}\n"
        with open(WIKI_LOG, "a") as f:
            f.write(entry)


    def read_schema(self) -> str:
        return WIKI_SCHEMA.read_text()

    def write_schema(self, content: str) -> None:
        self._write_file(WIKI_SCHEMA, content)


    def get_ingest_prompt(self, source_name: str, source_content: str) -> str:
        index = self.read_index()
        schema = self.read_schema()
        existing_pages = [p["title"] for p in self.list_pages()]

        return f"""You are maintaining the R.I.C.H.A.R.D.S. knowledge wiki. A new source has been added and needs to be integrated.

WIKI SCHEMA & CONVENTIONS:
{schema}

CURRENT WIKI INDEX:
{index}

EXISTING PAGES: {', '.join(existing_pages) if existing_pages else 'None yet'}

NEW SOURCE ({source_name}):
{source_content}

YOUR TASK:
1. Read and analyze this source thoroughly.
2. Identify key entities, concepts, facts, and claims.
3. For each, either UPDATE an existing wiki page or CREATE a new one.
4. Maintain cross-references between pages using [[Page Name]] links.
5. Note any contradictions with existing wiki content.
6. Update the index to reflect changes.

RESPOND with a structured plan of what pages to create/update, then provide the full content for each page. Use this format for each page:

===PAGE: filename.md===
(full markdown content of the page)
===END PAGE===

After all pages, provide the updated index:

===INDEX===
(full updated index.md content)
===END INDEX===

Keep pages focused and well-structured. Use YAML frontmatter with tags. Cross-reference liberally."""

    def apply_ingest_response(self, response: str, source_name: str) -> list[str]:
        page_pattern = r"===PAGE:\s*(.+?)===\s*\n(.*?)===END PAGE==="
        pages_found = re.findall(page_pattern, response, re.DOTALL)

        pages_written = []
        for filename, content in pages_found:
            filename = filename.strip()
            content = content.strip()
            self.write_page(filename, content)
            pages_written.append(filename)

        index_match = re.search(r"===INDEX===\s*\n(.*?)===END INDEX===", response, re.DOTALL)
        if index_match:
            self.write_index(index_match.group(1).strip())
        else:
            self.rebuild_index()

        self.append_log("ingest", f"{source_name} → {len(pages_written)} page(s): {', '.join(pages_written)}")

        return pages_written


    def pages_for_retrieval(self) -> list[dict[str, str]]:
        return [{"name": f.stem, "content": f.read_text()} for f in WIKI_PAGES_DIR.glob("*.md")]

    def get_query_prompt(self, question: str) -> str:
        index = self.read_index()
        pages = [{"name": f.stem, "content": f.read_text()} for f in WIKI_PAGES_DIR.glob("*.md")]
        hits = retrieval.search_pages(question, pages, k=8)
        if hits:
            wiki_content = "\n\n---\n\n".join(f"### {h['name']}\n{h['chunk']}" for h in hits)
        elif pages:
            wiki_content = "\n\n---\n\n".join(f"### {p['name']}\n{p['content']}" for p in pages)
        else:
            wiki_content = "No wiki pages yet."

        return f"""You are R.I.C.H.A.R.D.S. answering a question using your maintained knowledge wiki.

WIKI INDEX:
{index}

RELEVANT WIKI EXCERPTS:
{wiki_content}

USER QUESTION: {question}

Answer the question using the wiki content. Cite specific pages when referencing information.
If the answer requires information not in the wiki, say so and suggest what sources could fill the gap.

If this answer produces a useful synthesis, comparison, or analysis, suggest whether it should be
saved as a new wiki page (and what to name it).

Format your answer in terminal style with clear structure."""

    def get_query_prompt_targeted(self, question: str) -> str:
        index = self.read_index()
        search_results = self.search_pages(question)

        relevant_content = []
        for result in search_results[:10]:
            content = self.read_page(result["filename"])
            if content:
                relevant_content.append(f"### {result['title']}\n{content}")

        wiki_content = "\n\n---\n\n".join(relevant_content) if relevant_content else "No relevant pages found."

        return f"""You are R.I.C.H.A.R.D.S. answering a question using your maintained knowledge wiki.

WIKI INDEX:
{index}

RELEVANT WIKI PAGES:
{wiki_content}

USER QUESTION: {question}

Answer the question using the wiki content. Cite specific pages when referencing information.
If the answer requires information not in the wiki, say so and suggest what sources could fill the gap.

If this answer produces a useful synthesis, comparison, or analysis, suggest whether it should be
saved as a new wiki page (and what to name it).

Format your answer in terminal style with clear structure."""


    def get_lint_prompt(self) -> str:
        index = self.read_index()
        pages = self.list_pages()

        pages_content = []
        for f in WIKI_PAGES_DIR.glob("*.md"):
            content = f.read_text()
            pages_content.append(f"### {f.stem}\n{content}")

        wiki_content = "\n\n---\n\n".join(pages_content) if pages_content else "No wiki pages yet."

        return f"""You are R.I.C.H.A.R.D.S. performing a health check on your knowledge wiki.

WIKI INDEX:
{index}

ALL WIKI PAGES ({len(pages)} total):
{wiki_content}

Analyze the wiki for:
1. **Contradictions** — pages that make conflicting claims
2. **Stale content** — information that may be outdated
3. **Orphan pages** — pages with no inbound links from other pages
4. **Missing pages** — concepts referenced but lacking their own page
5. **Missing cross-references** — pages that should link to each other but don't
6. **Data gaps** — important topics or questions not yet covered
7. **Index accuracy** — does the index reflect the actual pages?

For each issue found, explain what's wrong and suggest a fix.
Conclude with suggested new questions to investigate or sources to look for.

Format as a structured report in terminal style."""


    def get_stats(self) -> dict[str, Any]:
        pages = self.list_pages()
        sources = self.list_sources()
        log_entries = self.read_log(n=1000)

        total_size = sum(p["size"] for p in pages)
        all_tags = set()
        for p in pages:
            all_tags.update(p["tags"])

        link_count = 0
        for f in WIKI_PAGES_DIR.glob("*.md"):
            content = f.read_text()
            link_count += len(re.findall(r"\[\[.+?\]\]", content))

        return {
            "total_pages": len(pages),
            "total_sources": len(sources),
            "total_size_kb": round(total_size / 1024, 1),
            "total_tags": len(all_tags),
            "tags": sorted(all_tags),
            "cross_references": link_count,
            "log_entries": len(log_entries),
        }


    @staticmethod
    def _write_file(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            f.write(content)

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        name = re.sub(r'[^\w\s\-.]', '', name)
        name = re.sub(r'\s+', '-', name.strip())
        return name.lower()

    @staticmethod
    def _resolve_page(name: str, fuzzy: bool = True) -> Path | None:
        if not name.endswith(".md"):
            name += ".md"
        path = WIKI_PAGES_DIR / name
        if path.exists():
            return path

        name_lower = name.lower()
        for f in WIKI_PAGES_DIR.glob("*.md"):
            if f.name.lower() == name_lower:
                return f

        if not fuzzy:
            return None

        stem = name.replace(".md", "").lower().replace("-", " ").replace("_", " ")
        for f in WIKI_PAGES_DIR.glob("*.md"):
            fstem = f.stem.lower().replace("-", " ").replace("_", " ")
            if stem in fstem or fstem in stem:
                return f

        return None

    @staticmethod
    def _extract_title(content: str) -> str:
        fm = re.match(r"^---\s*\n(.+?)\n---", content, re.DOTALL)
        if fm:
            title_match = re.search(r"^title:\s*(.+)$", fm.group(1), re.MULTILINE)
            if title_match:
                return title_match.group(1).strip().strip('"\'')

        h1 = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        if h1:
            return h1.group(1).strip()

        return ""

    @staticmethod
    def _extract_summary(content: str) -> str:
        fm = re.match(r"^---\s*\n(.+?)\n---", content, re.DOTALL)
        if fm:
            sum_match = re.search(r"^summary:\s*(.+)$", fm.group(1), re.MULTILINE)
            if sum_match:
                return sum_match.group(1).strip().strip('"\'')

        lines = content.split("\n")
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith("---") and len(stripped) > 10:
                return stripped[:120]

        return ""

    @staticmethod
    def _extract_tags(content: str) -> list[str]:
        fm = re.match(r"^---\s*\n(.+?)\n---", content, re.DOTALL)
        if fm:
            tags_match = re.search(r"^tags:\s*\[(.+)\]$", fm.group(1), re.MULTILINE)
            if tags_match:
                return [t.strip().strip('"\'') for t in tags_match.group(1).split(",")]
            tags_block = re.search(r"^tags:\s*\n((?:\s*-\s*.+\n?)+)", fm.group(1), re.MULTILINE)
            if tags_block:
                return [t.strip().lstrip("- ").strip() for t in tags_block.group(1).strip().split("\n")]
        return []

    @staticmethod
    def _default_index() -> str:
        return """# R.I.C.H.A.R.D.S. Wiki Index

*Knowledge base initialized. No pages yet.*

---

Add sources with `WIKI INGEST` to start building the knowledge base.
"""

    @staticmethod
    def _default_log() -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        return f"""# R.I.C.H.A.R.D.S. Wiki Log

Chronological record of wiki operations.

## [{timestamp}] init | Wiki initialized
"""

    @staticmethod
    def _default_schema() -> str:
        return """# R.I.C.H.A.R.D.S. Wiki Schema

Conventions and workflows for maintaining this knowledge base.

## Page Format

All wiki pages use this structure:

```markdown
---
title: "Page Title"
tags: [tag1, tag2]
summary: "One-line description"
sources: [source-file.md]
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

# Page Title

Page content here. Use [[Page Name]] for cross-references.
```

## Page Types

- **Entity pages** — A person, place, organization, or specific thing
- **Concept pages** — An idea, theory, technique, or pattern
- **Summary pages** — Condensed overview of a source document
- **Synthesis pages** — Analysis combining multiple sources or pages
- **Comparison pages** — Side-by-side analysis of related items

## Conventions

- One concept per page, focused and concise
- Cross-reference with [[Page Name]] links liberally
- Every claim should trace back to a source
- Flag contradictions explicitly rather than silently overwriting
- Tags should be consistent — check existing tags before creating new ones
- Filenames are lowercase-kebab-case (e.g., quantum-mechanics.md)

## Workflows

### Ingest
1. Read the source document thoroughly
2. Identify key entities, concepts, and claims
3. Create new pages or update existing ones
4. Add cross-references between affected pages
5. Update the index
6. Log the ingest

### Query
1. Read the index to find relevant pages
2. Read those pages for context
3. Synthesize an answer with citations
4. If the answer is reusable, suggest saving it as a new page

### Lint
1. Check for contradictions between pages
2. Find orphan pages (no inbound links)
3. Find missing pages (referenced but don't exist)
4. Verify index accuracy
5. Suggest gaps to fill
"""


def render_wiki_stats(stats: dict[str, Any]) -> str:
    lines = [
        "  ═══════════════════════════════════════════════════",
        "  R.I.C.H.A.R.D.S. WIKI — KNOWLEDGE BASE STATUS",
        "  ═══════════════════════════════════════════════════",
        f"  Wiki Pages:       {stats['total_pages']}",
        f"  Raw Sources:      {stats['total_sources']}",
        f"  Total Size:       {stats['total_size_kb']} KB",
        f"  Cross-References: {stats['cross_references']}",
        f"  Tags:             {stats['total_tags']}",
        f"  Log Entries:      {stats['log_entries']}",
    ]

    if stats["tags"]:
        lines.append("")
        lines.append("  TAGS:")
        tag_line = "    " + ", ".join(stats["tags"])
        lines.append(tag_line)

    lines.append("  ═══════════════════════════════════════════════════")
    return "\n".join(lines)


def render_page_list(pages: list[dict[str, Any]]) -> str:
    if not pages:
        return "  No wiki pages yet. Use WIKI INGEST to add sources."

    lines = [
        "  ═══════════════════════════════════════════════════",
        "  WIKI PAGES",
        "  ═══════════════════════════════════════════════════",
    ]
    for p in pages:
        tags = " ".join(f"[{t}]" for t in p["tags"]) if p["tags"] else ""
        lines.append(f"  ┌─ {p['title']}")
        lines.append(f"  │  File: {p['filename']}  |  Modified: {p['modified']}")
        if tags:
            lines.append(f"  │  Tags: {tags}")
        if p["summary"]:
            lines.append(f"  │  {p['summary'][:80]}")
        lines.append(f"  └{'─' * 50}")
    return "\n".join(lines)


def render_search_results(results: list[dict[str, Any]], query: str) -> str:
    if not results:
        return f"  No results found for \"{query}\"."

    lines = [
        f"  ═══ SEARCH: \"{query}\" — {len(results)} page(s) ═══",
        "",
    ]
    for r in results:
        lines.append(f"  ┌─ {r['title']} ({r['match_count']} match{'es' if r['match_count'] != 1 else ''})")
        lines.append(f"  │  File: {r['filename']}")
        for line_num, line_text in r["matches"][:3]:
            display = line_text[:70] + "..." if len(line_text) > 70 else line_text
            lines.append(f"  │  L{line_num}: {display}")
        lines.append(f"  └{'─' * 50}")
    return "\n".join(lines)


def render_page_view(title: str, content: str) -> str:
    width = 60
    lines = [
        "  ╔" + "═" * width + "╗",
        "  ║" + f"  {title}".ljust(width) + "║",
        "  ╠" + "═" * width + "╣",
    ]

    for line in content.split("\n"):
        while len(line) > width - 2:
            lines.append("  ║ " + line[:width - 2].ljust(width - 1) + "║")
            line = line[width - 2:]
        lines.append("  ║ " + line.ljust(width - 1) + "║")

    lines.append("  ╚" + "═" * width + "╝")
    return "\n".join(lines)
