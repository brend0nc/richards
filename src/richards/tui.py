
from __future__ import annotations

import re
from pathlib import Path
from datetime import datetime
from typing import Any, cast

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import TextArea, Markdown, Input, Label, RichLog
from rich.text import Text

from .config import load_config, save_config, get_provider_config, CONFIG_DIR
from .ai_provider import create_provider
from .tracker import LearningTracker, parse_quiz_result
from .journal import Journal
from .wiki import Wiki
from .wiki_review import WikiReviewer
from .memory import SessionMemory
from .context import build_lesson_context
from .simulator import SIMULATIONS
from .math_sim import MATH_SIMULATIONS
from .ml_sim import ML_SIMULATIONS



APP_CSS = """
Screen {
    background: #080c15;
}

/* ── Shell (RichardsApp) ── */

#shell-output {
    height: 1fr;
}

#shell-status {
    dock: bottom;
    height: 1;
    background: #0a1628;
    color: #5eaab5;
    padding: 0 1;
}

#shell-input {
    dock: bottom;
    background: #080c15;
    border: none;
}

#shell-input:focus {
    border: none;
}

/* ── PanelScreen ── */

PanelScreen {
    background: #080c15;
}

#panel-wrap {
    width: 100%;
    height: 100%;
    border: solid #0a4a5a;
    background: #080c15;
}

#panel-header {
    dock: top;
    height: 1;
    background: #0a1a2a;
    color: #00d4ff;
    padding: 0 1;
}

#panel-content {
    height: 1fr;
    align-horizontal: center;
}

#panel-markdown {
    max-width: 100;
    padding: 1 4;
}

#panel-footer {
    dock: bottom;
    height: 1;
    background: #0a1a2a;
    color: #3a5a6a;
    padding: 0 1;
}

/* ── AIChatScreen ── */

AIChatScreen {
    background: #080c15;
}

#chat-wrap {
    width: 100%;
    height: 100%;
    border: solid #0a4a5a;
    background: #080c15;
}

#chat-header {
    dock: top;
    height: 1;
    background: #0a1a2a;
    color: #00d4ff;
    padding: 0 1;
}

#chat-log {
    height: 1fr;
    padding: 1 4;
}

#chat-input {
    dock: bottom;
    background: #0a1225;
    border: tall #0a4a5a;
    margin: 0 4;
    padding: 0 1;
}

#chat-input:focus {
    border: tall #00d4ff;
}

#chat-footer {
    dock: bottom;
    height: 1;
    background: #0a1a2a;
    color: #3a5a6a;
    padding: 0 1;
}

/* ── EditorScreen ── */

EditorScreen {
    background: #080c15;
}

#editor-wrap {
    width: 100%;
    height: 100%;
    border: solid #0a4a5a;
    background: #080c15;
}

#editor-bar {
    dock: top;
    height: 1;
    background: #0a1a2a;
    color: #00d4ff;
    padding: 0 1;
}

#editor-area {
    height: 1fr;
}

#editor-status {
    dock: bottom;
    height: 1;
    background: #0a1a2a;
    color: #3a5a6a;
    padding: 0 1;
}

/* ── ReviewScreen ── */

ReviewScreen {
    background: #080c15;
}

#review-wrap {
    width: 100%;
    height: 100%;
    border: solid #0a4a5a;
    background: #080c15;
}

#review-header {
    dock: top;
    height: 1;
    background: #0a1a2a;
    color: #00d4ff;
    padding: 0 1;
}

#review-body {
    height: 1fr;
    padding: 2 4;
}

#review-answer-block {
    height: auto;
    padding: 1 4;
    display: none;
}

#review-status {
    dock: bottom;
    height: 1;
    background: #0a1a2a;
    color: #3a5a6a;
    padding: 0 1;
}
"""



class EditorScreen(ModalScreen[str | None]):

    BINDINGS = [
        Binding("ctrl+s", "save", "Save", priority=True),
        Binding("escape", "cancel", "Back"),
    ]

    def __init__(self, filename: str, content: str = "", **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.filename = filename
        self.initial_content = content

    def compose(self) -> ComposeResult:
        with Vertical(id="editor-wrap"):
            yield Label(f" EDITING · {self.filename}", id="editor-bar")
            yield TextArea(
                self.initial_content,
                language="markdown",
                id="editor-area",
                show_line_numbers=True,
                theme="monokai",
            )
            yield Label(" ^S save · ESC cancel", id="editor-status")

    def action_save(self) -> None:
        self.dismiss(self.query_one("#editor-area", TextArea).text)

    def action_cancel(self) -> None:
        self.dismiss(None)



class ReviewScreen(ModalScreen[None]):

    BINDINGS = [
        Binding("space", "reveal", "Reveal", priority=True),
        Binding("1", "rate_1", "1"),
        Binding("2", "rate_2", "2"),
        Binding("3", "rate_3", "3"),
        Binding("4", "rate_4", "4"),
        Binding("5", "rate_5", "5"),
        Binding("escape", "done", "Back"),
        Binding("q", "done", "Back"),
    ]

    def __init__(self, reviewer: WikiReviewer, memory: SessionMemory, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.reviewer = reviewer
        self.memory = memory
        self.cards = reviewer.get_due_cards(20)
        self.idx = 0
        self.correct = 0
        self.total = 0
        self.revealed = False

    def compose(self) -> ComposeResult:
        with Vertical(id="review-wrap"):
            yield Label("", id="review-header")
            with VerticalScroll(id="review-body"):
                yield Markdown("", id="review-question")
            with VerticalScroll(id="review-answer-block"):
                yield Markdown("", id="review-answer")
            yield Label("", id="review-status")

    def on_mount(self) -> None:
        self._show()

    def _show(self) -> None:
        if self.idx >= len(self.cards):
            self.query_one("#review-question", Markdown).update(
                f"## Done\n\n**{self.correct}/{self.total}** correct\n\nPress Esc to return."
            )
            self.query_one("#review-answer-block").styles.display = "none"
            self.query_one("#review-header", Label).update(" Complete")
            self.query_one("#review-status", Label).update(" Esc back")
            return
        c = self.cards[self.idx]
        self.revealed = False
        self.query_one("#review-header", Label).update(
            f" [{self.idx + 1}/{len(self.cards)}]  {c['page']}"
        )
        self.query_one("#review-question", Markdown).update(
            f"## Question\n\n{c['question']}"
        )
        self.query_one("#review-answer-block").styles.display = "none"
        self.query_one("#review-status", Label).update(" Space → reveal answer")

    def action_reveal(self) -> None:
        if self.revealed or self.idx >= len(self.cards):
            return
        self.revealed = True
        c = self.cards[self.idx]
        self.query_one("#review-answer", Markdown).update(
            f"## Answer\n\n{c['answer']}"
        )
        self.query_one("#review-answer-block").styles.display = "block"
        self.query_one("#review-status", Label).update(
            " 1 blackout  2 wrong  3 hard  4 okay  5 easy"
        )

    def _rate(self, q: int) -> None:
        if not self.revealed:
            return
        c = self.cards[self.idx]
        self.reviewer.review_card(c["id"], {1: 0, 2: 1, 3: 3, 4: 4, 5: 5}[q])
        if q >= 3:
            self.correct += 1
        self.total += 1
        self.memory.log_query(c["question"], source="review", topics=c.get("tags", []))
        self.idx += 1
        self._show()

    def action_rate_1(self) -> None: self._rate(1)
    def action_rate_2(self) -> None: self._rate(2)
    def action_rate_3(self) -> None: self._rate(3)
    def action_rate_4(self) -> None: self._rate(4)
    def action_rate_5(self) -> None: self._rate(5)
    def action_done(self) -> None: self.dismiss(None)



class PanelScreen(ModalScreen[str | None]):

    BINDINGS = [
        Binding("escape", "dismiss_panel", "Back", priority=True),
        Binding("e", "edit_action", "Edit", show=False),
        Binding("slash", "search_action", "Search", show=False),
    ]

    def __init__(
        self,
        category: str,
        title: str,
        content: str,
        footer_keys: str = "ESC back",
        enable_edit: bool = False,
        enable_search: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.category = category
        self.panel_title = title
        self.panel_content = content
        self.footer_keys = footer_keys
        self.enable_edit = enable_edit
        self.enable_search = enable_search

    def compose(self) -> ComposeResult:
        with Vertical(id="panel-wrap"):
            yield Label(f" {self.category} · {self.panel_title}", id="panel-header")
            with VerticalScroll(id="panel-content"):
                yield Markdown(self.panel_content, id="panel-markdown")
            yield Label(f" {self.footer_keys}", id="panel-footer")

    def action_dismiss_panel(self) -> None:
        self.dismiss(None)

    def action_edit_action(self) -> None:
        if self.enable_edit:
            self.dismiss("edit")

    def action_search_action(self) -> None:
        if self.enable_search:
            self.dismiss("search")



class AIChatScreen(ModalScreen[None]):

    BINDINGS = [Binding("escape", "dismiss_chat", "Back", priority=True)]

    def __init__(self, provider: Any, memory: SessionMemory, initial_text: str = "",
                 quiz_topic: str | None = None, tracker: Any = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.provider = provider
        self.memory = memory
        self.initial_text = initial_text
        self.quiz_topic = quiz_topic
        self.tracker = tracker
        self._streaming = False

    def compose(self) -> ComposeResult:
        with Vertical(id="chat-wrap"):
            yield Label(" AI · R.I.C.H.A.R.D.S.", id="chat-header")
            yield RichLog(id="chat-log", wrap=True, markup=False)
            yield Input(placeholder="Ask anything...", id="chat-input")
            yield Label(" ESC back", id="chat-footer")

    def _write_user(self, msg: str) -> None:
        log = self.query_one("#chat-log", RichLog)
        log.write(Text(""))
        log.write(Text("  ▸ You", style="bold #aab5c0"))
        for line in msg.split("\n"):
            log.write(Text(f"    {line}", style="#aab5c0"))
        log.write(Text("  " + "─" * 60, style="#0a3a4a"))

    def _write_ai(self, response: str) -> None:
        log = self.query_one("#chat-log", RichLog)
        log.write(Text(""))
        log.write(Text("  ◆ R.I.C.H.A.R.D.S.", style="bold #00d4ff"))
        for line in response.split("\n"):
            log.write(Text(f"    {line}", style="#00d4ff"))
        log.write(Text("  " + "─" * 60, style="#0a3a4a"))

    def on_mount(self) -> None:
        log = self.query_one("#chat-log", RichLog)
        log.write(Text(""))
        log.write(Text("  ┌────────────────────────────────────────────┐", style="#0a4a5a"))
        log.write(Text("  │  R.I.C.H.A.R.D.S. AI                      │", style="#0a4a5a"))
        log.write(Text("  │  Ask anything. I'll teach, explain,        │", style="#0a4a5a"))
        log.write(Text("  │  quiz, or explore any topic with you.      │", style="#0a4a5a"))
        log.write(Text("  └────────────────────────────────────────────┘", style="#0a4a5a"))
        log.write(Text(""))
        if self.initial_text:
            self._write_ai(self.initial_text)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "chat-input":
            return
        msg = event.value.strip()
        event.input.value = ""
        if not msg or self._streaming:
            return
        self._write_user(msg)
        self.memory.log_query(msg, source="chat")
        self._streaming = True
        self.query_one("#chat-footer", Label).update(" ◆ thinking...")
        self._stream(msg)

    @work(thread=True)
    def _stream(self, message: str) -> None:
        if not self.provider or not self.provider.available:
            self.app.call_from_thread(self._write_ai, "AI provider not connected.")
            self.app.call_from_thread(self._done_streaming)
            return
        response = ""
        for chunk in self.provider.stream(message):
            response += chunk
        self.app.call_from_thread(self._write_ai, response)
        self._maybe_record_quiz(response)
        self.app.call_from_thread(self._done_streaming)

    def _maybe_record_quiz(self, response: str) -> None:
        if not self.quiz_topic or self.tracker is None:
            return
        result = parse_quiz_result(response)
        if result is None:
            return
        correct, total = result
        score = correct / total if total else 0.0
        self.tracker.log_quiz(self.quiz_topic, score, total, correct)
        self.tracker.record_quiz_score(self.quiz_topic, score)
        self.memory.log_topic(self.quiz_topic, depth="mastered" if score >= 0.8 else "studied")
        self.quiz_topic = None

    def _done_streaming(self) -> None:
        self._streaming = False
        self.query_one("#chat-footer", Label).update(" ESC back")

    def action_dismiss_chat(self) -> None:
        self.dismiss(None)



HELP_TEXT = """# R.I.C.H.A.R.D.S. Command Reference

## Wiki
- `wiki list` — list all pages
- `wiki <page>` — open a page
- `wiki new <name>` — create new page
- `wiki search <query>` — search pages
- `wiki query <question>` — ask the AI, grounded in your wiki
- `wiki ingest [file]` — ingest a source
- `wiki lint` — AI health check
- `edit` — edit last opened page

## Simulations
- `sim list` — list all simulations
- `sim <name>` — run a simulation (nbody, plot, mandelbrot, etc.)

## Review
- `review` — start review session
- `review gen <page>` — generate cards from a page
- `review stats` — review statistics

## Journal
- `journal` — today's entries
- `journal new` — write an entry
- `journal list` — recent entries
- `journal search <query>` — search entries
- `journal stats` — statistics
- `journal <text>` — quick note

## Memory
- `memory` — view profile, topics, insights
- `memory insight <text>` — record an insight
- `memory profile <k>=<v>` — set profile
- `memory context <k>=<v>` — set context

## AI
- `teach <topic>` — structured lesson
- `quiz <topic>` — knowledge quiz
- `lab` — guided experiment
- *(any text)* — chat with R.I.C.H.A.R.D.S.

## System
- `set provider <name>` — claude, openai, gemini, ollama, lmstudio, offline
- `set key <key>` — API key for the current provider
- `set model <name>` — model for the current provider
- `status` — system dashboard
- `help` — this reference
- `quit` — exit
"""



class RichardsApp(App[None]):

    TITLE = "R.I.C.H.A.R.D.S."
    CSS = APP_CSS
    BINDINGS = [Binding("ctrl+q", "quit", "Quit")]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.config = load_config()
        self.provider: Any = cast(Any, create_provider(self.config))
        self.tracker = LearningTracker()
        self.journal_db = Journal()
        self.wiki = Wiki()
        self.reviewer = WikiReviewer()
        self.memory = SessionMemory()
        self.last_wiki_page: str | None = None
        self._pending_action: str | None = None
        ctx = self.memory.get_context_prompt()
        if ctx and self.provider and self.provider.available:
            self.provider.add_context(ctx)
        self.memory.start_session()

    def compose(self) -> ComposeResult:
        yield RichLog(id="shell-output", wrap=True, markup=False)
        yield Label("", id="shell-status")
        yield Input(placeholder="R.I.C.H.A.R.D.S. >", id="shell-input")

    def on_mount(self) -> None:
        self._boot()
        self._update_status()
        self.query_one("#shell-input").focus()

    def _boot(self) -> None:
        out = self.query_one("#shell-output", RichLog)
        banner = r"""
 ██████╗  ██╗ ██████╗██╗  ██╗ █████╗ ██████╗ ██████╗ ███████╗
 ██╔══██╗ ██║██╔════╝██║  ██║██╔══██╗██╔══██╗██╔══██╗██╔════╝
 ██████╔╝ ██║██║     ███████║███████║██████╔╝██║  ██║███████╗
 ██╔══██╗ ██║██║     ██╔══██║██╔══██║██╔══██╗██║  ██║╚════██║
 ██║  ██║ ██║╚██████╗██║  ██║██║  ██║██║  ██║██████╔╝███████║
 ╚═╝  ╚═╝ ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝"""
        out.write(Text(banner, style="bold #00d4ff"))
        out.write(Text("  Advanced Learning & Research Mainframe\n", style="#0a5a6a"))

        prov = self.config.get("provider", "offline").upper()
        prov_ok = self.provider and self.provider.available
        ws = self.wiki.get_stats()
        session_n = self.memory.get_session_count()
        due = self.reviewer.get_due_count()

        out.write(Text("  \u2713 Processing cores [47/47]             ONLINE", style="#0a8a3a"))
        if prov_ok:
            out.write(Text(f"  \u2713 AI Backend: {prov:<20}    CONNECTED", style="#0a8a3a"))
        else:
            out.write(Text(f"  \u26a0 AI Backend: {prov:<20}    OFFLINE", style="#aa8a20"))
            out.write(Text("    \u2514\u2500 set provider <name>  then  set key <key>  to connect", style="#3a5a6a"))
        out.write(Text(f"  \u2713 Knowledge base: {ws['total_pages']} pages           LOADED", style="#0a8a3a"))
        out.write(Text(f"  \u2713 Memory: session #{session_n:<16}  RECALLED", style="#0a8a3a"))
        if due > 0:
            out.write(Text(f"  \u26a0 {due} review card(s) due", style="#aa8a20"))

        boot_summary = self.memory.get_boot_summary()
        if boot_summary:
            out.write(Text(""))
            out.write(Text(boot_summary, style="#3a5a6a"))

        out.write(Text(""))

    def _update_status(self) -> None:
        prov = self.config.get("provider", "offline").upper()
        dot = "\u25cf" if (self.provider and self.provider.available) else "\u25cb"
        wiki_n = self.wiki.get_stats()["total_pages"]
        due = self.reviewer.get_due_count()
        session_n = self.memory.get_session_count()
        parts = [f" {dot} {prov}", f"wiki:{wiki_n}"]
        if due > 0:
            parts.append(f"review:{due} due")
        parts.append(f"session #{session_n}")
        self.query_one("#shell-status", Label).update("  ".join(parts))

    def _inline(self, text: str, style: str = "#aab5c0") -> None:
        self.query_one("#shell-output", RichLog).write(Text(text, style=style))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "shell-input":
            return
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return
        self._dispatch(text)


    def _dispatch(self, text: str) -> None:
        if self._pending_action:
            action = self._pending_action
            self._pending_action = None
            if action == "wiki_search":
                self._wiki_search(text)
                return

        parts = text.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd == "wiki":
            self._cmd_wiki(args)
        elif cmd == "edit":
            self._cmd_edit()
        elif cmd == "sim":
            self._cmd_sim(args)
        elif cmd == "review":
            self._cmd_review(args)
        elif cmd == "journal":
            self._cmd_journal(args)
        elif cmd in ("memory", "mem"):
            self._cmd_memory(args)
        elif cmd == "set":
            self._cmd_set(args)
        elif cmd == "status":
            self._cmd_status()
        elif cmd == "help":
            self._cmd_help()
        elif cmd in ("quit", "exit"):
            self.exit()
        elif cmd == "teach":
            self._cmd_teach(args)
        elif cmd == "quiz":
            self._cmd_quiz(args)
        elif cmd == "lab":
            self._cmd_lab()
        else:
            self._cmd_ai(text)


    def _cmd_wiki(self, args: str) -> None:
        if not args or args.lower() == "list":
            pages = self.wiki.list_pages()
            md = "# Wiki Pages\n\n"
            if pages:
                for p in pages:
                    tags = " ".join(f"`{t}`" for t in p["tags"]) if p["tags"] else ""
                    md += f"- **{p['title']}** \u2014 `{p['filename']}` {tags}\n"
                md += f"\n*{len(pages)} page(s)*"
            else:
                md += "*No pages yet. Use `wiki new <name>` to create one.*"
            self.push_screen(PanelScreen("WIKI", "pages", md))
        elif args.lower().startswith("new "):
            name = args[4:].strip()
            if not name:
                self._inline("  usage: wiki new <name>", "#aa8a20")
                return
            fname = name.replace(" ", "-").lower()
            if not fname.endswith(".md"):
                fname += ".md"
            template = (f"---\ntitle: \"{name.title()}\"\ntags: []\nsummary: \"\"\n"
                        f"created: {datetime.now().strftime('%Y-%m-%d')}\n---\n\n# {name.title()}\n\n")
            self.push_screen(EditorScreen(fname, template), callback=lambda r: self._on_wiki_new(r, fname))
        elif args.lower().startswith("search "):
            query = args[7:].strip()
            self._wiki_search(query)
        elif args.lower().startswith("query ") or args.lower().startswith("ask "):
            self._wiki_query(args.split(maxsplit=1)[1].strip())
        elif args.lower().startswith("ingest"):
            file_arg = args[6:].strip() if len(args) > 6 else ""
            self._cmd_ingest(file_arg)
        elif args.lower() == "lint":
            self._cmd_lint()
        else:
            content = self.wiki.read_page(args)
            if content:
                self.last_wiki_page = args
                self.push_screen(
                    PanelScreen("WIKI", args, content,
                                footer_keys="ESC back \u00b7 e edit \u00b7 / search",
                                enable_edit=True, enable_search=True),
                    callback=self._on_wiki_panel_dismiss)
            else:
                self._inline(f"  page not found: {args}", "#8a2a2a")

    def _on_wiki_new(self, result: str | None, fname: str) -> None:
        if result is None:
            return
        self.wiki.write_page(fname.replace(".md", ""), result)
        self.wiki.rebuild_index()
        self.wiki.append_log("create", fname)
        self._inline(f"  \u2713 created: {fname}", "#0a8a3a")
        self._update_status()

    def _on_wiki_panel_dismiss(self, result: str | None) -> None:
        if result == "edit":
            self._cmd_edit()
        elif result == "search":
            self._wiki_search_prompt()

    def _wiki_search(self, query: str) -> None:
        results = self.wiki.search_pages(query)
        md = f"# Search: \"{query}\"\n\n"
        if results:
            for r in results:
                md += f"### {r['title']}\n*{r['match_count']} match(es) in `{r['filename']}`*\n\n"
                for ln, line in r["matches"][:3]:
                    md += f"- L{ln}: {line}\n"
                md += "\n"
        else:
            md += "No results."
        self.push_screen(PanelScreen("WIKI", f"search: {query}", md))

    def _wiki_search_prompt(self) -> None:
        self._inline("  search> ", "#00d4ff")
        self._pending_action = "wiki_search"

    @work(thread=True)
    def _wiki_query(self, question: str) -> None:
        if not question:
            self.call_from_thread(self._inline, "  usage: wiki query <question>", "#3a5a6a")
            return
        if not self.provider or not self.provider.available:
            self.call_from_thread(self._inline, "  ⚠ AI provider not connected", "#aa8a20")
            return
        pages = self.wiki.list_pages()
        if not pages:
            self.call_from_thread(self._inline, "  wiki is empty — ingest a source first", "#aa8a20")
            return
        self.call_from_thread(self._inline, f"  querying wiki: {question}...", "#00d4ff")
        prompt = (self.wiki.get_query_prompt_targeted(question) if len(pages) > 30
                  else self.wiki.get_query_prompt(question))
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        self.call_from_thread(lambda: self.push_screen(PanelScreen("WIKI", f"query: {question}", f"# {question}\n\n{response}")))  # type: ignore[arg-type, return-value]


    def _cmd_edit(self) -> None:
        if not self.last_wiki_page:
            self._inline("  no page to edit \u2014 open one first with wiki <page>", "#aa8a20")
            return
        content = self.wiki.read_page(self.last_wiki_page) or ""
        fname = self.last_wiki_page if self.last_wiki_page.endswith(".md") else self.last_wiki_page + ".md"
        self.push_screen(EditorScreen(fname, content), callback=lambda r: self._on_wiki_edit(r, fname))

    def _on_wiki_edit(self, result: str | None, fname: str) -> None:
        if result is None:
            return
        self.wiki.write_page(fname.replace(".md", ""), result)
        self.wiki.rebuild_index()
        self.wiki.append_log("edit", fname)
        self._inline(f"  \u2713 saved: {fname}", "#0a8a3a")


    def _cmd_sim(self, args: str) -> None:
        if not args or args.lower() == "list":
            all_sims = {**SIMULATIONS, **MATH_SIMULATIONS, **ML_SIMULATIONS}
            md = "# Simulations\n\n"
            md += "## Physics\n\n"
            for key, sim in SIMULATIONS.items():
                md += f"- **{sim['name']}** (`sim {key}`) \u2014 {sim['description']}\n"
            md += "\n## Mathematics\n\n"
            for key, sim in MATH_SIMULATIONS.items():
                md += f"- **{sim['name']}** (`sim {key}`) \u2014 {sim['description']}\n"
            md += "\n## Machine Learning\n\n"
            for key, sim in ML_SIMULATIONS.items():
                md += f"- **{sim['name']}** (`sim {key}`) \u2014 {sim['description']}\n"
            self.push_screen(PanelScreen("SIM", "simulations", md))
        else:
            sim_name = args.lower().strip()
            all_sims = {**SIMULATIONS, **MATH_SIMULATIONS, **ML_SIMULATIONS}
            if sim_name not in all_sims:
                self._inline(f"  unknown simulation: {sim_name}", "#8a2a2a")
                return
            sim_info = all_sims[sim_name]
            self._inline(f"  launching {sim_info['name']}...", "#00d4ff")
            self._run_simulation(sim_name)

    def _run_simulation(self, sim_name: str) -> None:
        from . import richards as r
        if r.console is None:
            try:
                from rich.console import Console
                r.console = Console()
            except ImportError:
                pass
        runner = {
            "nbody": r._run_nbody, "doubleslit": r._run_doubleslit,
            "wave": r._run_wave, "plot": r._run_plotter,
            "gradient": r._run_gradient_descent, "mandelbrot": r._run_mandelbrot,
            "distribution": r._run_distribution, "neuralnet": r._run_neuralnet,
            "perceptron": r._run_perceptron, "kmeans": r._run_kmeans,
        }.get(sim_name)
        if runner:
            with self.suspend():
                try:
                    runner()
                except Exception:
                    pass
            self.tracker.log_simulation(sim_name)
            self._inline(f"  sim {sim_name} complete", "#0a8a3a")
            self._update_status()


    def _cmd_review(self, args: str) -> None:
        if not args or args.lower() == "start":
            due = self.reviewer.get_due_cards(20)
            if not due:
                self._inline("  no cards due \u2014 all caught up", "#0a8a3a")
                return
            self.push_screen(ReviewScreen(self.reviewer, self.memory), callback=lambda _: self._update_status())
        elif args.lower().startswith("gen "):
            page = args[4:].strip()
            self._generate_cards(page)
        elif args.lower() == "stats":
            s = self.reviewer.get_stats()
            md = (f"# Review Statistics\n\n"
                  f"- **Cards:** {s['total_cards']}\n- **Due:** {s['due_now']}\n"
                  f"- **Mature:** {s['mature']}\n- **Learning:** {s['learning']}\n"
                  f"- **Retention:** {s['retention_rate']}%\n- **Reviews:** {s['total_reviews']}\n")
            if s["page_breakdown"]:
                md += "\n## Cards per Page\n\n"
                for page, count in s["page_breakdown"]:
                    md += f"- **{page}**: {count}\n"
            self.push_screen(PanelScreen("REVIEW", "statistics", md))
        else:
            self._inline("  usage: review | review gen <page> | review stats", "#3a5a6a")

    @work(thread=True)
    def _generate_cards(self, page_name: str) -> None:
        if not self.provider or not self.provider.available:
            self.call_from_thread(self._inline, "  \u26a0 AI provider not connected", "#aa8a20")
            return
        content = self.wiki.read_page(page_name)
        if not content:
            self.call_from_thread(self._inline, f"  page not found: {page_name}", "#8a2a2a")
            return
        self.call_from_thread(self._inline, f"  generating cards for {page_name}...", "#00d4ff")
        existing = [c["question"] for c in self.reviewer.get_cards_for_page(page_name)]
        prompt = self.reviewer.get_generate_prompt(page_name, content, existing)
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        cards = self.reviewer.parse_generated_cards(response, page_name)
        if cards:
            self.reviewer.add_cards_bulk(cards)
            self.call_from_thread(self._inline, f"  \u2713 {len(cards)} card(s) created", "#0a8a3a")
        else:
            self.call_from_thread(self._inline, "  could not parse cards from response", "#aa8a20")
        self.call_from_thread(self._update_status)


    def _cmd_journal(self, args: str) -> None:
        if not args:
            entries = self.journal_db.get_today()
            md = "# Journal \u2014 Today\n\n" + self._render_journal_entries(entries)
            self.push_screen(PanelScreen("JOURNAL", "today", md, footer_keys="ESC back \u00b7 n new"))
        else:
            parts = args.split(maxsplit=1)
            sub = parts[0].lower()
            subargs = parts[1] if len(parts) > 1 else ""
            if sub == "new":
                self.push_screen(EditorScreen("journal-entry", ""), callback=self._on_journal_new)
            elif sub == "list":
                entries = self.journal_db.get_entries(n=15)
                md = "# Journal \u2014 Recent\n\n" + self._render_journal_entries(entries)
                self.push_screen(PanelScreen("JOURNAL", "recent", md))
            elif sub == "search" and subargs:
                entries = self.journal_db.search(subargs)
                md = f"# Journal Search: \"{subargs}\"\n\n" + self._render_journal_entries(entries)
                self.push_screen(PanelScreen("JOURNAL", f"search: {subargs}", md))
            elif sub == "stats":
                s = self.journal_db.get_stats()
                md = (f"# Journal Statistics\n\n- **Entries:** {s['total_entries']}\n"
                      f"- **Days active:** {s['days_active']}\n- **Streak:** {s['streak']}\n"
                      f"- **Avg confidence:** {s['avg_confidence']}/10\n")
                if s.get("top_tags"):
                    md += "\n## Top Tags\n\n"
                    for tag, count in s["top_tags"]:
                        md += f"- **{tag}**: {count}\n"
                self.push_screen(PanelScreen("JOURNAL", "statistics", md))
            else:
                self.journal_db.add_entry(args, entry_type="note")
                self._inline("  \u2713 journal note saved", "#0a8a3a")

    def _on_journal_new(self, result: str | None) -> None:
        if result and result.strip():
            self.journal_db.add_entry(result, entry_type="note")
            self._inline("  \u2713 journal entry saved", "#0a8a3a")

    def _render_journal_entries(self, entries: list[dict[str, Any]]) -> str:
        if not entries:
            return "*No entries.*\n"
        md = ""
        for e in entries:
            tags = ", ".join(e.get("tags", []))
            md += f"### [{e.get('time', '')}] {e.get('type', 'note').upper()}\n"
            if tags:
                md += f"*{tags}*\n\n"
            if e.get("mood"):
                md += f"*Mood: {e['mood']}*\n\n"
            md += f"{e.get('content', '')}\n\n---\n\n"
        return md


    def _cmd_memory(self, args: str) -> None:
        if not args:
            s = self.memory.get_stats()
            profile = self.memory.get_profile()
            context = self.memory.get_context()
            topics = self.memory.get_top_topics(10)
            insights = self.memory.get_recent_insights(5)
            md = f"# Memory\n\n**{s['total_sessions']}** sessions \u00b7 **{s['total_queries']}** queries \u00b7 **{s['topics_tracked']}** topics\n\n"
            if profile:
                md += "## Profile\n\n"
                for k, v in profile.items():
                    md += f"- **{k}:** {v}\n"
                md += "\n"
            if context:
                md += "## Context\n\n"
                for k, v in context.items():
                    md += f"- **{k}:** {v}\n"
                md += "\n"
            if topics:
                md += "## Top Topics\n\n| Topic | Depth | Refs |\n|---|---|---|\n"
                for t in topics:
                    md += f"| {t['topic']} | {t.get('depth', 'mentioned')} | {t['times_referenced']}x |\n"
                md += "\n"
            if insights:
                md += "## Recent Insights\n\n"
                for i in insights:
                    md += f"- **{i['timestamp'][:10]}** \u2014 {i['insight']}\n"
            self.push_screen(PanelScreen("MEMORY", "overview", md))
        else:
            parts = args.split(maxsplit=1)
            sub = parts[0].lower()
            subargs = parts[1] if len(parts) > 1 else ""
            if sub == "insight" and subargs:
                self.memory.add_insight(subargs)
                self._inline("  \u2713 insight recorded", "#0a8a3a")
            elif sub == "profile" and "=" in subargs:
                k, v = subargs.split("=", 1)
                self.memory.set_profile(k.strip(), v.strip())
                self._inline(f"  \u2713 profile: {k.strip()} = {v.strip()}", "#0a8a3a")
            elif sub == "context" and "=" in subargs:
                k, v = subargs.split("=", 1)
                self.memory.set_context(k.strip(), v.strip())
                self._inline(f"  \u2713 context: {k.strip()} = {v.strip()}", "#0a8a3a")
            else:
                self._inline("  usage: memory | memory insight <text> | memory profile k=v | memory context k=v", "#3a5a6a")


    def _cmd_set(self, args: str) -> None:
        parts = args.split()
        if len(parts) < 2:
            self._inline("  usage: set provider <name> | set model <name> | set key <key>", "#3a5a6a")
            return
        what, value = parts[0].lower(), " ".join(parts[1:])
        prov = self.config.get("provider", "claude")
        if what == "provider":
            value = value.lower()
            valid = ["claude", "openai", "gemini", "ollama", "lmstudio", "custom", "offline"]
            if value not in valid:
                self._inline(f"  unknown provider: {value} (valid: {', '.join(valid)})", "#8a2a2a")
                return
            self.config["provider"] = value
        elif what == "model":
            self.config.setdefault("providers", {}).setdefault(prov, {})["model"] = value
        elif what == "key":
            self.config.setdefault("providers", {}).setdefault(prov, {})["api_key"] = value
        else:
            self._inline("  usage: set provider|model|key <value>", "#3a5a6a")
            return
        save_config(self.config)
        self.provider = cast(Any, create_provider(self.config))
        ctx = self.memory.get_context_prompt()
        if ctx and self.provider and self.provider.available:
            self.provider.add_context(ctx)
        ok = bool(self.provider and self.provider.available)
        self._inline(f"  ✓ {what} set" + ("  ● connected" if ok else "  ○ not connected yet"),
                     "#0a8a3a" if ok else "#aa8a20")
        self._update_status()

    def _cmd_status(self) -> None:
        ws = self.wiki.get_stats()
        rs = self.reviewer.get_stats()
        ms = self.memory.get_stats()
        prov = self.config.get("provider", "offline").upper()
        connected = "connected" if (self.provider and self.provider.available) else "offline"
        md = (f"# R.I.C.H.A.R.D.S. Status\n\n"
              f"## System\n- **AI:** {prov} ({connected})\n- **Session:** #{ms['total_sessions']}\n\n"
              f"## Wiki\n- Pages: **{ws['total_pages']}**\n- Sources: **{ws['total_sources']}**\n"
              f"- Size: **{ws['total_size_kb']} KB**\n- Cross-refs: **{ws['cross_references']}**\n\n"
              f"## Review\n- Cards: **{rs['total_cards']}**\n- Due: **{rs['due_now']}**\n"
              f"- Retention: **{rs['retention_rate']}%**\n\n"
              f"## Memory\n- Queries: **{ms['total_queries']}**\n- Topics: **{ms['topics_tracked']}**\n"
              f"- Insights: **{ms['insights_recorded']}**\n")
        self.push_screen(PanelScreen("SYSTEM", "status", md))

    def _cmd_help(self) -> None:
        self.push_screen(PanelScreen("SYSTEM", "help", HELP_TEXT))

    def _cmd_teach(self, topic: str) -> None:
        if not topic:
            self._inline("  usage: teach <topic>", "#3a5a6a")
            return
        if not self.provider or not self.provider.available:
            self._inline("  \u26a0 AI provider not connected", "#aa8a20")
            return
        self.tracker.log_topic(topic)
        self.memory.log_topic(topic, depth="studied")
        self.provider.reset_history()
        grounding = build_lesson_context(
            topic,
            memory_prompt=self.memory.get_context_prompt(),
            pages=self.wiki.pages_for_retrieval(),
            journal_notes=[e.get("content", "") for e in self.journal_db.get_entries(n=3)],
        )
        if grounding:
            self.provider.add_context(grounding)
        self.push_screen(AIChatScreen(self.provider, self.memory, initial_text=f"Starting structured lesson on: {topic}"))
        self._stream_teach(topic)

    @work(thread=True)
    def _stream_teach(self, topic: str) -> None:
        prompt = f"Teach me about {topic} in a structured lesson with modules, examples, and quizzes."
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        try:
            chat_log = self.query_one("#chat-log", RichLog)
            self.call_from_thread(chat_log.write, Text(f"R.I.C.H.A.R.D.S.: {response}", style="#00d4ff"))
        except Exception:
            pass

    def _cmd_quiz(self, topic: str) -> None:
        if not topic:
            self._inline("  usage: quiz <topic>", "#3a5a6a")
            return
        if not self.provider or not self.provider.available:
            self._inline("  \u26a0 AI provider not connected", "#aa8a20")
            return
        self.tracker.log_topic(topic)
        self.memory.log_topic(topic, depth="studied")
        self.provider.reset_history()
        prompt = (f"Quiz me on {topic}. Give me 5 multiple-choice questions, wait for my answer "
                  f"after each one, then score me at the end. When you give the final score, end your "
                  f"message with exactly this line: [[QUIZ_RESULT correct=X total=Y]]")
        self.push_screen(AIChatScreen(self.provider, self.memory, initial_text=f"Starting quiz on: {topic}",
                                      quiz_topic=topic, tracker=self.tracker))
        self._stream_chat_initial(prompt)

    def _cmd_lab(self) -> None:
        if not self.provider or not self.provider.available:
            self._inline("  \u26a0 AI provider not connected", "#aa8a20")
            return
        self.provider.reset_history()
        prompt = "Guide me through a hands-on experiment. Let me choose the domain, form a hypothesis, design the experiment, predict the outcome, then walk me through the results and analysis."
        self.push_screen(AIChatScreen(self.provider, self.memory, initial_text="Starting lab experiment"))
        self._stream_chat_initial(prompt)

    @work(thread=True)
    def _stream_chat_initial(self, prompt: str) -> None:
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        try:
            chat_log = self.query_one("#chat-log", RichLog)
            self.call_from_thread(chat_log.write, Text(f"R.I.C.H.A.R.D.S.: {response}", style="#00d4ff"))
        except Exception:
            pass


    def _cmd_ai(self, text: str) -> None:
        if not self.provider or not self.provider.available:
            self._inline("  \u26a0 AI provider not connected. Run: set provider <name>  then  set key <key>", "#aa8a20")
            return
        self.memory.log_query(text, source="chat")
        self._inline("")
        self._inline(f"  ▸ You: {text}", "bold #aab5c0")
        self._inline("  ◆ thinking...", "#0a6a8a")
        self._stream_ai(text)

    @work(thread=True)
    def _stream_ai(self, text: str) -> None:
        response = ""
        for chunk in self.provider.stream(text):
            response += chunk
        lines = response.count("\n") + 1
        if lines <= 5:
            self.call_from_thread(self._inline, f"  ◆ R.I.C.H.A.R.D.S.: {response}", "#00d4ff")
            self.call_from_thread(self._inline, "  " + "\u2500" * 40, "#0a3a4a")
        else:
            self.call_from_thread(self._promote_to_chat, response)

    def _promote_to_chat(self, response: str) -> None:
        self.push_screen(AIChatScreen(self.provider, self.memory, initial_text=response))


    def _cmd_ingest(self, file_arg: str) -> None:
        if not self.provider or not self.provider.available:
            if file_arg:
                path = Path(file_arg).expanduser()
                if path.exists():
                    content = path.read_text()
                    self.wiki.add_source(path.name, content)
                    self._inline(f"  \u2713 source saved: {path.name}. AI required to process into wiki pages.", "#aa8a20")
                    return
            self._inline("  \u26a0 AI provider not connected", "#aa8a20")
            return

        if file_arg:
            path = Path(file_arg).expanduser()
            if path.exists():
                content = path.read_text()
                self.wiki.add_source(path.name, content)
                self._inline(f"  \u2713 source saved: {path.name}", "#0a8a3a")
                self._do_ingest(path.name, content)
            else:
                self._inline(f"  file not found: {file_arg}", "#8a2a2a")
        else:
            self.push_screen(
                EditorScreen("new-source.md", "# Source Title\n\nPaste content here.\n"),
                callback=self._on_ingest_editor)

    def _on_ingest_editor(self, result: str | None) -> None:
        if not result or not result.strip():
            return
        title_match = re.search(r'^#\s+(.+)$', result, re.MULTILINE)
        name = title_match.group(1).strip().lower().replace(" ", "-") if title_match else f"source-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        if not name.endswith(".md"):
            name += ".md"
        self.wiki.add_source(name, result)
        self._inline(f"  \u2713 source saved: {name}", "#0a8a3a")
        if self.provider and self.provider.available:
            self._do_ingest(name, result)
        else:
            self._inline("  source saved. AI required to process into wiki pages.", "#aa8a20")

    @work(thread=True)
    def _do_ingest(self, name: str, content: str) -> None:
        self.call_from_thread(self._inline, f"  ingesting {name}...", "#00d4ff")
        prompt = self.wiki.get_ingest_prompt(name, content)
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        pages = self.wiki.apply_ingest_response(response, name)
        if pages:
            self.call_from_thread(self._inline, f"  \u2713 {len(pages)} page(s) created/updated", "#0a8a3a")
            for p in pages:
                self.call_from_thread(self._inline, f"    \u2514\u2500 {p}", "#3a5a6a")
        else:
            self.call_from_thread(self._inline, "  no structured pages extracted", "#aa8a20")
        self.call_from_thread(self._update_status)

    @work(thread=True)
    def _cmd_lint(self) -> None:
        if not self.provider or not self.provider.available:
            self.call_from_thread(self._inline, "  \u26a0 AI provider not connected", "#aa8a20")
            return
        pages = self.wiki.list_pages()
        if not pages:
            self.call_from_thread(self._inline, "  wiki is empty", "#3a5a6a")
            return
        self.call_from_thread(self._inline, "  running lint...", "#00d4ff")
        prompt = self.wiki.get_lint_prompt()
        response = ""
        for chunk in self.provider.stream(prompt):
            response += chunk
        self.wiki.append_log("lint", f"{len(pages)} pages")
        self.call_from_thread(lambda: self.push_screen(PanelScreen("WIKI", "lint report", f"# Lint Report\n\n{response}")))  # type: ignore[arg-type, return-value]

    def on_unmount(self) -> None:
        self.tracker.end_session()
        self.memory.end_session()


def run_tui() -> None:
    RichardsApp().run()
