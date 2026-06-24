# R.I.C.H.A.R.D.S. — Context

The canonical name and the domain vocabulary for this project. When code, docs,
or a refactor names a concept, use the term defined here. New architectural
seams that introduce a concept should add it to this file.

## Product

**R.I.C.H.A.R.D.S.** — *Recursive Intelligence for Computational Heuristics,
Analysis, Research & Data Synthesis*. A single-user, terminal-based AI learning
system. It runs as a Textual TUI by default and a classic Rich REPL with
`--classic`. State lives in `~/.richards/` as plain files.

> The acronym must be expanded exactly this one way everywhere (`README`,
> `pyproject`, `__init__`). Earlier copies disagreed ("Cosmic Heuristics…
> Dimensional Simulation"); that wording is retired.

## Domain vocabulary

- **Provider** — an AI backend behind one uniform interface (`chat`, `stream`,
  `add_context`, `available`). Concrete adapters: Claude, OpenAI, Gemini,
  Ollama, LM Studio, custom, and an offline fallback. Created by
  `ai_provider.create_provider`.
- **Knowledge map** — the per-topic learning record in `progress.json`
  (`times_studied`, `last_studied`, `best_score`, …). Owned by `LearningTracker`.
- **Topic** — a subject the user studies (`TEACH <topic>`). Logged into the
  knowledge map.
- **Review schedule / spaced repetition** — the rule deciding when something is
  due again. The pure math lives in `scheduling.py`
  (`topics_due`, `current_streak`, `study_minutes`); it takes the current time
  as an argument so it is deterministic and testable. `LearningTracker` schedules
  *topics*; `WikiReviewer` schedules *review cards* with SM-2.
- **Review card** — a question/answer pair generated from a wiki page and
  scheduled with the **SM-2** algorithm (`easiness`, `interval`, `repetitions`).
  Owned by `WikiReviewer` in `wiki_reviews.json`.
- **Streak** — consecutive days with at least one journal entry, ending today.
- **Wiki page** — a persistent Markdown knowledge note under the wiki. **Source**
  — the raw ingested material a page is distilled from. Owned by `Wiki`.
- **Journal entry** — a timestamped learning log item (note / reflection /
  question / breakthrough / experiment) with tags, mood, confidence.
- **Session memory** — cross-session intelligence (profile, explored topics,
  query history, insights) that primes the AI context at boot. Owned by
  `SessionMemory`.
- **Simulation** — an interactive physics / math / ML visualization rendered in
  terminal braille (`simulator.py`, `math_sim.py`, `ml_sim.py`), driven by
  `RUN <name>`.

## Architecture notes

- The runtime is **Python** by deliberate choice: the vendor AI SDKs, `numpy`,
  and Textual/rich are all first-class in Python. The identified liabilities are
  missing types and missing test seams, not the language.
- The scheduling, streak, and study-time math were extracted into the pure
  `scheduling.py` module so they can be unit-tested with the clock frozen — the
  first **clock seam** in the codebase.
