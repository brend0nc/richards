# R.I.C.H.A.R.D.S.

**Recursive Intelligence for Computational Heuristics, Analysis, Research & Data Synthesis**

A terminal-based AI learning system with a mainframe aesthetic. Learn any subject through structured modules, run physics/math/ML simulations, keep a learning journal, build a persistent knowledge wiki, and interact with an AI tutor — all from your terminal.

---

## Quick Start

```bash
cd richards
pip install .          # or: pipx install .  (isolated)  /  pip install -e .  (dev)
richards               # launch the full Textual TUI
```

On first run, R.I.C.H.A.R.D.S. guides you through provider setup. For free local AI, use Ollama.

`richards` launches the full TUI. For the classic REPL, run `richards --classic`. Both are also reachable via `python -m richards [--classic]`.

---

## Features

### Learning Engine
- **TEACH** — Structured modules on any topic with adaptive pacing and quizzes
- **QUIZ** — AI-generated knowledge tests
- **LAB** — Guided experiments: hypothesize, simulate, observe, analyze
- **Spaced repetition** — Automatic review scheduling

### Simulations

| Command | Category | What it does |
|---------|----------|-------------|
| `RUN NBODY` | Physics | N-body gravitational dynamics with dark energy |
| `RUN DOUBLESLIT` | Physics | Wave-particle duality demonstration |
| `RUN WAVE` | Physics | Wave propagation with interference |
| `RUN PLOT` | Math | Plot any f(x) in terminal braille |
| `RUN GRADIENT` | Math | Gradient descent on a loss surface |
| `RUN MANDELBROT` | Math | Fractal explorer with zoom/pan |
| `RUN DISTRIBUTION` | Math | Normal, uniform, exponential, Poisson, binomial |
| `RUN NEURALNET` | ML | Train a feedforward net, view loss/boundary |
| `RUN PERCEPTRON` | ML | Single neuron decision boundary |
| `RUN KMEANS` | ML | K-means clustering step by step |

### Learning Journal
- Log notes, reflections, questions, breakthroughs, experiments
- Tag entries by topic, track mood and confidence
- AI reflection — R.I.C.H.A.R.D.S. spots patterns and suggests connections
- Full-text search, statistics, markdown export

### AI Providers

| Provider | Key Required | Local |
|----------|-------------|-------|
| Claude | Yes (`ANTHROPIC_API_KEY`) | No |
| OpenAI | Yes (`OPENAI_API_KEY`) | No |
| Gemini | Yes (`GOOGLE_API_KEY`) | No |
| Ollama | No | Yes |
| LM Studio | No | Yes |
| Custom | Configurable | — |

---

## All Commands

```
TEACH <topic>       Learn any subject
RUN <sim>           Run a simulation
SIMULATE            List all simulations
LAB                 Guided experiment
QUIZ <topic>        Knowledge test
JOURNAL             Learning journal (new/list/today/search/stats/reflect/export)
JOURNAL <text>      Quick note
ARCHIVE             Knowledge database
DIAGNOSE            Progress & knowledge map
SET PROVIDER <x>    Switch AI backend
SET MODEL <x>       Change model
SET KEY <x>         Set API key
STATUS              System diagnostics
HELP                Command reference
EXIT                Shutdown
```

Or just type naturally — R.I.C.H.A.R.D.S. understands conversation.

---

## Project Structure

```
richards/
├── pyproject.toml         Build config, dependencies, `richards` entry point
├── README.md
└── src/richards/
    ├── __main__.py        Entry point — TUI by default, --classic for the REPL
    ├── tui.py             Textual TUI
    ├── richards.py        Classic Rich REPL & command handlers
    ├── config.py          Multi-provider configuration
    ├── ai_provider.py     Claude/OpenAI/Gemini/Ollama/custom backends
    ├── simulator.py       Physics simulations
    ├── math_sim.py        Math simulations
    ├── ml_sim.py          ML simulations
    ├── journal.py         Learning journal
    ├── tracker.py         Progress & spaced repetition
    ├── wiki.py            Persistent knowledge wiki
    ├── wiki_review.py     Wiki spaced-repetition review
    └── memory.py          Cross-session memory
```

Data stored in `~/.richards/` (config, progress, journal, wiki, memory).
