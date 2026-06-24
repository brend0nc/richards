
from __future__ import annotations

import sys
import os
import time
import signal
import textwrap
from pathlib import Path
from types import FrameType
from typing import TYPE_CHECKING, Any, Iterable, Sequence, cast

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.live import Live
    from rich.align import Align
    from rich.columns import Columns
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from .config import load_config, save_config, get_provider_config, CONFIG_DIR
from .ai_provider import create_provider
from .tracker import LearningTracker, parse_quiz_result
from .simulator import SIMULATIONS, NBodySimulation, DoubleSlit, WaveSimulation
from .math_sim import MATH_SIMULATIONS, FunctionPlotter, GradientDescent, MandelbrotRenderer, DistributionVisualizer
from .ml_sim import ML_SIMULATIONS, NeuralNet, Perceptron, KMeansClustering
from .journal import Journal, render_entry_terminal, render_stats_terminal
from .wiki import Wiki, render_wiki_stats, render_page_list, render_search_results, render_page_view
from .wiki_review import WikiReviewer, render_review_stats
from .memory import SessionMemory, render_memory_stats
from .context import build_lesson_context

console: Console = cast("Console", Console() if HAS_RICH else None)
config: dict[str, Any] = {}
provider: Any = None
tracker: LearningTracker = cast("LearningTracker", None)
journal: Journal = cast("Journal", None)
wiki: Wiki = cast("Wiki", None)
reviewer: WikiReviewer = cast("WikiReviewer", None)
memory: SessionMemory = cast("SessionMemory", None)
_active_quiz_topic: str | None = None
running = True

console = cast("Console", Console() if HAS_RICH else None)
config = {}
provider = None
tracker = cast("LearningTracker", None)
running = True


def signal_handler(sig: int, frame: FrameType | None) -> None:
    global running
    running = False
    if tracker:
        tracker.end_session()
    print_styled("\n\n  R.I.C.H.A.R.D.S. > Mainframe shutting down. Stay safe.\n")
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)



def print_styled(text: str, style: str = "cyan", end: str = "\n") -> None:
    if HAS_RICH:
        console.print(text, style=style, end=end, highlight=False)
    else:
        print(text, end=end)


def print_box(title: str, content: str, border_style: str = "cyan") -> None:
    if HAS_RICH:
        panel = Panel(
            content,
            title=f"[bold]{title}[/bold]",
            border_style=border_style,
            padding=(1, 2),
            box=box.DOUBLE,
        )
        console.print(panel)
    else:
        width = 62
        print(f"╔{'═' * width}╗")
        print(f"║  {title:<{width - 2}}║")
        print(f"╠{'═' * width}╣")
        for line in content.split('\n'):
            print(f"║  {line:<{width - 2}}║")
        print(f"╚{'═' * width}╝")


def print_divider() -> None:
    if HAS_RICH:
        console.rule(style="dim cyan")
    else:
        print("─" * 62)


def print_table(title: str, rows: Iterable[Sequence[Any]], columns: Iterable[str]) -> None:
    if HAS_RICH:
        table = Table(title=title, border_style="cyan", box=box.SIMPLE_HEAVY)
        for col in columns:
            table.add_column(col, style="cyan")
        for row in rows:
            table.add_row(*[str(c) for c in row])
        console.print(table)
    else:
        print(f"\n  {title}")
        print("  " + "─" * 50)
        for row in rows:
            print("  " + "  ".join(str(c) for c in row))


def stream_text(text: str, delay: float = 0.008) -> None:
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        if char in '.!?\n':
            time.sleep(delay * 3)
        elif char == ' ':
            time.sleep(delay * 0.5)
        else:
            time.sleep(delay)
    print()



def boot_sequence() -> None:
    if HAS_RICH:
        console.clear()

    boot_art = """
    ██████╗  ██╗ ██████╗██╗  ██╗ █████╗ ██████╗ ██████╗ ███████╗
    ██╔══██╗ ██║██╔════╝██║  ██║██╔══██╗██╔══██╗██╔══██╗██╔════╝
    ██████╔╝ ██║██║     ███████║███████║██████╔╝██║  ██║███████╗
    ██╔══██╗ ██║██║     ██╔══██║██╔══██║██╔══██╗██║  ██║╚════██║
    ██║  ██║ ██║╚██████╗██║  ██║██║  ██║██║  ██║██████╔╝███████║
    ╚═╝  ╚═╝ ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝"""

    print_styled(boot_art, "bold cyan")
    print()
    print_styled("    Recursive Intelligence for Computational Heuristics,", "dim cyan")
    print_styled("    Analysis, Research & Data Synthesis", "dim cyan")
    print()
    print_styled("    ADVANCED LEARNING & RESEARCH MAINFRAME", "dim white")
    print()

    checks = [
        ("Processing Cores [47/47]", 0.3),
        ("Memory Subsystem", 0.2),
        ("Data Pipeline Array", 0.2),
        ("Module Integrity Check", 0.15),
        ("Sensor Array", 0.25),
        ("Knowledge Database", 0.2),
        ("Learning Engine", 0.15),
        ("Simulation Subsystem", 0.2),
        (f"AI Provider [{config.get('provider', 'offline').upper()}]", 0.3),
    ]

    if HAS_RICH:
        with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]{task.description}"),
            BarColumn(bar_width=20, complete_style="cyan", finished_style="green"),
            TextColumn("[green]{task.fields[status]}"),
            console=console,
        ) as progress:
            for desc, duration in checks:
                task = progress.add_task(desc, total=100, status="...")
                for i in range(100):
                    time.sleep(duration / 100)
                    progress.update(task, advance=1)
                progress.update(task, status="ONLINE")
    else:
        for desc, duration in checks:
            print(f"  Initializing {desc}...", end=" ", flush=True)
            time.sleep(duration)
            print("ONLINE")

    print()
    print_divider()

    prov = config.get("provider", "offline")
    if provider and provider.available:
        print_styled(f"  AI Backend: {prov.upper()} ● CONNECTED", "green")
    else:
        print_styled(f"  AI Backend: {prov.upper()} ○ OFFLINE", "yellow")
        print_styled("  Run SET PROVIDER to configure AI conversation.", "dim yellow")

    boot_summary = memory.get_boot_summary()
    if boot_summary:
        print_styled("\n  MEMORY RECALL:", "dim cyan")
        print_styled(boot_summary, "dim white")

    reviews = tracker.get_topics_needing_review()
    if reviews:
        print_styled(f"\n  ⚠ {len(reviews)} topic(s) due for review:", "yellow")
        for r in reviews[:3]:
            print_styled(f"    └─ {r['topic']} (overdue {r['overdue_days']}d)", "dim yellow")

    due_cards = reviewer.get_due_count()
    if due_cards > 0:
        print_styled(f"\n  ⚠ {due_cards} wiki review card(s) due — type REVIEW to start", "yellow")

    wiki_stats = wiki.get_stats()
    if wiki_stats["total_pages"] > 0:
        print_styled(f"\n  Wiki: {wiki_stats['total_pages']} pages, {wiki_stats['cross_references']} cross-refs", "dim cyan")

    print_divider()
    print()



def cmd_help() -> None:
    commands = """
  CORE COMMANDS:
  ─────────────────────────────────────────────────
  TEACH <topic>     Learn any subject with structured
                    modules, pacing, and quizzes.

  SIMULATE          List all available simulations.
  RUN <sim>         Run a simulation. Options:
                    Physics:  nbody, doubleslit, wave
                    Math:     plot, gradient, mandelbrot,
                              distribution
                    ML:       neuralnet, perceptron, kmeans

  LAB               Guided experiments — hypothesize,
                    simulate, observe, analyze.

  JOURNAL           Personal learning log. Sub-commands:
                    new, list, today, search, stats,
                    reflect, export

  WIKI              Persistent knowledge base. Sub-commands:
                    ingest, query, lint, list, view,
                    edit, search, delete, sources, log,
                    index, stats, schema, rebuild

  REVIEW            Spaced repetition for wiki knowledge.
                    start, generate, due, list, stats

  MEMORY            Cross-session intelligence. Sub-commands:
                    stats, topics, insights, history,
                    profile, context, clear

  ARCHIVE           Browse the knowledge database.

  QUIZ <topic>      Test your knowledge on a topic.

  DIAGNOSE          View learning progress, stats,
                    knowledge map, and review schedule.

  SYSTEM COMMANDS:
  ─────────────────────────────────────────────────
  SET PROVIDER <x>  Switch AI: claude, openai, gemini,
                    ollama, lmstudio, custom
  SET MODEL <x>     Change model for current provider.
  SET KEY <x>       Set API key for current provider.
  STATUS            System status and diagnostics.
  CLEAR             Clear terminal.
  EXIT              Shutdown R.I.C.H.A.R.D.S.

  Or just type naturally — I understand conversation."""
    print_box("R.I.C.H.A.R.D.S. COMMAND REFERENCE", commands)


def cmd_status() -> None:
    stats = tracker.get_stats()
    prov = config.get("provider", "offline")
    model = get_provider_config(config).get("model", "N/A")

    status_text = f"""
  SYSTEM:
  ────────────────────────────────────
  AI Provider    {prov.upper()}
  Model          {model}
  Connected      {"● YES" if (provider and provider.available) else "○ NO"}
  Config Dir     {CONFIG_DIR}

  SESSION:
  ────────────────────────────────────
  Session Time   {stats['session_minutes']} min
  Total Time     {stats['total_minutes']} min

  LEARNING:
  ────────────────────────────────────
  Topics Studied {stats['topics_studied']}
  Modules Done   {stats['total_modules']}
  Quizzes Taken  {stats['quizzes_taken']}
  Avg Quiz Score {stats['average_quiz_score']:.0%}
  Sims Run       {stats['simulations_run']}
  Reviews Due    {stats['review_due']}"""

    print_box("SYSTEM STATUS", status_text)


def cmd_diagnose() -> None:
    stats = tracker.get_stats()

    print_box("LEARNING DIAGNOSTICS", f"""
  ═══════════════════════════════════════════
  KNOWLEDGE MAP:
  ═══════════════════════════════════════════

{tracker.render_knowledge_map_terminal()}

  ═══════════════════════════════════════════
  STATISTICS:
  ═══════════════════════════════════════════
  Topics Studied:  {stats['topics_studied']}
  Modules Done:    {stats['total_modules']}
  Quizzes Taken:   {stats['quizzes_taken']}
  Avg Score:       {stats['average_quiz_score']:.0%}
  Simulations:     {stats['simulations_run']}
  Total Time:      {stats['total_minutes']} min""")

    reviews = tracker.get_topics_needing_review()
    if reviews:
        print_styled("\n  TOPICS DUE FOR REVIEW:", "yellow")
        for r in reviews:
            print_styled(f"    ⚠ {r['topic']} — overdue {r['overdue_days']} day(s)", "yellow")
        print_styled("\n  Use TEACH <topic> to review.\n", "dim cyan")
    else:
        print_styled("\n  ✓ No topics overdue for review.\n", "green")


def cmd_set_provider(args: list[str]) -> None:
    if not args:
        print_styled("  Available providers: claude, openai, gemini, ollama, lmstudio, custom", "cyan")
        print_styled("  Usage: SET PROVIDER <name>", "dim cyan")
        return

    name = args[0].lower()
    valid = ["claude", "openai", "gemini", "ollama", "lmstudio", "custom"]
    if name not in valid:
        print_styled(f"  Unknown provider '{name}'. Valid: {', '.join(valid)}", "red")
        return

    config["provider"] = name
    save_config(config)
    _reload_provider()
    print_styled(f"  Provider set to {name.upper()}.", "green")
    if provider and provider.available:
        print_styled("  ● Connected and ready.", "green")
    else:
        print_styled("  ○ Not connected. You may need to SET KEY <api_key>.", "yellow")


def cmd_set_model(args: list[str]) -> None:
    if not args:
        print_styled("  Usage: SET MODEL <model_name>", "dim cyan")
        return
    model = args[0]
    prov_name = config.get("provider", "claude")
    config["providers"][prov_name]["model"] = model
    save_config(config)
    _reload_provider()
    print_styled(f"  Model set to {model} for {prov_name.upper()}.", "green")


def cmd_set_key(args: list[str]) -> None:
    if not args:
        print_styled("  Usage: SET KEY <api_key>", "dim cyan")
        return
    key = args[0]
    prov_name = config.get("provider", "claude")
    config["providers"][prov_name]["api_key"] = key
    save_config(config)
    _reload_provider()
    print_styled(f"  API key set for {prov_name.upper()}.", "green")
    if provider and provider.available:
        print_styled("  ● Connected and ready.", "green")
    else:
        print_styled("  ○ Connection failed. Check your key.", "yellow")


def cmd_simulate() -> None:
    phys_text = ""
    for key, sim in SIMULATIONS.items():
        phys_text += f"\n  [{key.upper():<14}]  {sim['name']}\n"
        phys_text += f"  {'':14}   {sim['description']}\n"

    math_text = ""
    for key, sim in MATH_SIMULATIONS.items():
        math_text += f"\n  [{key.upper():<14}]  {sim['name']}\n"
        math_text += f"  {'':14}   {sim['description']}\n"

    ml_text = ""
    for key, sim in ML_SIMULATIONS.items():
        ml_text += f"\n  [{key.upper():<14}]  {sim['name']}\n"
        ml_text += f"  {'':14}   {sim['description']}\n"

    print_box("SIMULATION ENGINE", f"""
  ═══════════════════════════════════════════
  PHYSICS:
  ═══════════════════════════════════════════{phys_text}
  ═══════════════════════════════════════════
  MATHEMATICS:
  ═══════════════════════════════════════════{math_text}
  ═══════════════════════════════════════════
  MACHINE LEARNING:
  ═══════════════════════════════════════════{ml_text}
  Usage: RUN <simulation_name>
  Examples: RUN NBODY
            RUN GRADIENT
            RUN NEURALNET
            RUN MANDELBROT
            RUN KMEANS""")


def cmd_run_simulation(sim_name: str) -> None:
    sim_name = sim_name.lower()
    all_sims = {**SIMULATIONS, **MATH_SIMULATIONS, **ML_SIMULATIONS}
    if sim_name not in all_sims:
        print_styled(f"  Unknown simulation '{sim_name}'. Use SIMULATE to list.", "red")
        return

    sim_info = all_sims[sim_name]
    print_styled(f"\n  Loading {sim_info['name']}...", "cyan")

    if sim_name == "nbody":
        _run_nbody()
    elif sim_name == "doubleslit":
        _run_doubleslit()
    elif sim_name == "wave":
        _run_wave()
    elif sim_name == "plot":
        _run_plotter()
    elif sim_name == "gradient":
        _run_gradient_descent()
    elif sim_name == "mandelbrot":
        _run_mandelbrot()
    elif sim_name == "distribution":
        _run_distribution()
    elif sim_name == "neuralnet":
        _run_neuralnet()
    elif sim_name == "perceptron":
        _run_perceptron()
    elif sim_name == "kmeans":
        _run_kmeans()

    tracker.log_simulation(sim_name)


def _run_nbody() -> None:
    cols, rows = os.get_terminal_size()
    sim = NBodySimulation(width=min(cols * 2, 200), height=min(rows * 3, 80), particle_count=40)

    print_styled("""
  ═══════════════════════════════════════════
  N-BODY GRAVITATIONAL SIMULATION
  ═══════════════════════════════════════════
  Controls:
    g/G  — Decrease/Increase gravity
    d/D  — Decrease/Increase dark energy
    s/S  — Decrease/Increase speed
    t    — Toggle trails
    p    — Pause/Resume
    r    — Reset
    q    — Quit simulation
  ═══════════════════════════════════════════
  Press ENTER to start...""", "cyan")
    input()

    import select
    import termios
    import tty

    old_settings = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        running_sim = True
        while running_sim:
            if select.select([sys.stdin], [], [], 0)[0]:
                ch = sys.stdin.read(1)
                if ch == 'q':
                    running_sim = False
                elif ch == 'g':
                    sim.gravity = max(0, sim.gravity - 0.1)
                elif ch == 'G':
                    sim.gravity = min(5, sim.gravity + 0.1)
                elif ch == 'd':
                    sim.dark_energy = max(0, sim.dark_energy - 0.1)
                elif ch == 'D':
                    sim.dark_energy = min(3, sim.dark_energy + 0.1)
                elif ch == 's':
                    sim.speed = max(0.1, sim.speed - 0.1)
                elif ch == 'S':
                    sim.speed = min(5, sim.speed + 0.1)
                elif ch == 't':
                    sim.show_trails = not sim.show_trails
                elif ch == 'p':
                    sim.paused = not sim.paused
                elif ch == 'r':
                    sim.__init__(sim.width, sim.height, len(sim.particles))  # type: ignore[misc]

            sim.step()
            frame = sim.render()
            status = sim.get_status()

            sys.stdout.write('\033[H\033[J')
            sys.stdout.write(f"  R.I.C.H.A.R.D.S. SIMULATION — N-BODY DYNAMICS\n")
            sys.stdout.write(f"  Age: {status['age']}  G={status['gravity']}  Λ={status['dark_energy']}  "
                             f"Speed={status['speed']}  N={status['particles']}  "
                             f"{'⏸ PAUSED' if status['paused'] else '● RUNNING'}\n")
            sys.stdout.write(f"  [q]uit [g/G]ravity [d/D]ark energy [s/S]peed [t]rails [p]ause [r]eset\n")
            sys.stdout.write("─" * min(cols, 80) + "\n")
            sys.stdout.write(frame + "\n")
            sys.stdout.flush()
            time.sleep(0.05)

    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    print_styled("\n  Simulation ended.\n", "cyan")


def _run_doubleslit() -> None:
    cols, rows = os.get_terminal_size()
    sim = DoubleSlit(width=min(cols * 2, 160), height=min(rows * 3, 60))

    print_styled("""
  ═══════════════════════════════════════════
  DOUBLE-SLIT EXPERIMENT
  ═══════════════════════════════════════════
  Controls:
    SPACE — Fire 50 particles
    d     — Toggle slit detector (on/off)
    r     — Reset experiment
    q     — Quit
  ═══════════════════════════════════════════
  Press ENTER to start...""", "cyan")
    input()

    import select
    import termios
    import tty

    old_settings = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        running_sim = True
        while running_sim:
            if select.select([sys.stdin], [], [], 0.1)[0]:
                ch = sys.stdin.read(1)
                if ch == 'q':
                    running_sim = False
                elif ch == ' ':
                    sim.fire_particles(50)
                elif ch == 'd':
                    sim.detecting = not sim.detecting
                    sim.reset()
                elif ch == 'r':
                    sim.reset()

            frame = sim.render()
            status = sim.get_status()

            sys.stdout.write('\033[H\033[J')
            sys.stdout.write(f"  R.I.C.H.A.R.D.S. SIMULATION — DOUBLE-SLIT EXPERIMENT\n")
            sys.stdout.write(f"  Mode: {status['mode']}  Particles: {status['particles']}  "
                             f"Detector: {'ON' if status['detecting'] else 'OFF'}\n")
            sys.stdout.write(f"  [SPACE]fire [d]etector [r]eset [q]uit\n")
            sys.stdout.write("─" * min(cols, 80) + "\n")
            sys.stdout.write(frame + "\n")
            sys.stdout.flush()

    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    print_styled("\n  Experiment ended.\n", "cyan")


def _run_wave() -> None:
    cols, rows = os.get_terminal_size()
    sim = WaveSimulation(width=min(cols * 2, 160), height=min(rows * 2, 40))

    print_styled("""
  ═══════════════════════════════════════════
  WAVE PROPAGATION SIMULATION
  ═══════════════════════════════════════════
  Controls:
    SPACE — Add wave pulse
    p     — Pause/Resume
    r     — Reset
    q     — Quit
  ═══════════════════════════════════════════
  Press ENTER to start...""", "cyan")
    input()

    import select
    import termios
    import tty

    old_settings = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        running_sim = True
        while running_sim:
            if select.select([sys.stdin], [], [], 0)[0]:
                ch = sys.stdin.read(1)
                if ch == 'q':
                    running_sim = False
                elif ch == ' ':
                    sim.add_pulse()
                elif ch == 'p':
                    sim.paused = not sim.paused
                elif ch == 'r':
                    sim.__init__(sim.width, sim.height)  # type: ignore[misc]

            sim.step()
            frame = sim.render()

            sys.stdout.write('\033[H\033[J')
            sys.stdout.write(f"  R.I.C.H.A.R.D.S. SIMULATION — WAVE PROPAGATION\n")
            sys.stdout.write(f"  {'⏸ PAUSED' if sim.paused else '● RUNNING'}\n")
            sys.stdout.write(f"  [SPACE]pulse [p]ause [r]eset [q]uit\n")
            sys.stdout.write("─" * min(cols, 80) + "\n")
            sys.stdout.write(frame + "\n")
            sys.stdout.flush()
            time.sleep(0.04)

    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    print_styled("\n  Simulation ended.\n", "cyan")



def _run_plotter() -> None:
    cols, _ = os.get_terminal_size()
    plotter = FunctionPlotter(width=min(cols * 2, 160), height=60)

    print_styled("""
  ═══════════════════════════════════════════
  FUNCTION PLOTTER
  ═══════════════════════════════════════════
  Enter a function of x to plot. Examples:
    sin(x)
    x**2 - 3*x + 1
    exp(-x**2) * cos(5*x)
    log(abs(x) + 1)

  Commands:
    ADD <expr>  — Add a function
    CLEAR       — Clear all functions
    RANGE <xmin> <xmax> — Set x range
    DONE        — Exit plotter
  ═══════════════════════════════════════════""", "cyan")

    while True:
        user = input("  PLOT > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper == "CLEAR":
            plotter.clear_functions()
            print_styled("  Functions cleared.", "cyan")
        elif upper.startswith("RANGE"):
            parts = user.split()
            if len(parts) == 3:
                try:
                    plotter.x_min = float(parts[1])
                    plotter.x_max = float(parts[2])
                    print_styled(f"  Range set: [{plotter.x_min}, {plotter.x_max}]", "cyan")
                except ValueError:
                    print_styled("  Usage: RANGE <xmin> <xmax>", "red")
            else:
                print_styled("  Usage: RANGE <xmin> <xmax>", "red")
        else:
            expr = user.replace("ADD ", "").replace("add ", "").strip()
            plotter.add_function(expr)
            frame = plotter.render()
            print(frame)

    print_styled("\n  Plotter closed.\n", "cyan")


def _run_gradient_descent() -> None:
    cols, _ = os.get_terminal_size()
    gd = GradientDescent(width=min(cols * 2, 160), height=60)

    print_styled(f"""
  ═══════════════════════════════════════════
  GRADIENT DESCENT OPTIMIZER
  ═══════════════════════════════════════════
  Default loss: {gd.loss_expr}

  Commands:
    STEP [n]       — Take n gradient steps (default 10)
    LR <value>     — Set learning rate
    LOSS <expr>    — Set custom loss function
    RESET [x]      — Reset to position x
    SHOW           — Render current state
    DONE           — Exit
  ═══════════════════════════════════════════""", "cyan")

    print(gd.render())

    while True:
        user = input("  GD > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper.startswith("STEP"):
            parts = user.split()
            n = int(parts[1]) if len(parts) > 1 else 10
            gd.step_n(n)
            print(gd.render())
        elif upper.startswith("LR"):
            parts = user.split()
            if len(parts) > 1:
                gd.learning_rate = float(parts[1])
                print_styled(f"  Learning rate: {gd.learning_rate}", "cyan")
        elif upper.startswith("LOSS"):
            expr = user.split(maxsplit=1)[1] if len(user.split()) > 1 else ""
            if expr:
                gd.set_loss(expr)
                print(gd.render())
        elif upper.startswith("RESET"):
            parts = user.split()
            x = float(parts[1]) if len(parts) > 1 else None
            gd.reset(x)
            print(gd.render())
        elif upper == "SHOW":
            print(gd.render())

    print_styled("\n  Optimizer closed.\n", "cyan")


def _run_mandelbrot() -> None:
    cols, rows = os.get_terminal_size()
    mb = MandelbrotRenderer(width=min(cols * 2, 160), height=min(rows * 3, 80))

    print_styled("""
  ═══════════════════════════════════════════
  MANDELBROT FRACTAL EXPLORER
  ═══════════════════════════════════════════
  Controls:
    i     — Zoom in
    o     — Zoom out
    w/a/s/d — Pan up/left/down/right
    +/-   — Increase/decrease iterations
    r     — Reset view
    q     — Quit
  ═══════════════════════════════════════════
  Press ENTER to render...""", "cyan")
    input()

    import select, termios, tty
    old_settings = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        running_sim = True
        needs_render = True
        while running_sim:
            if needs_render:
                sys.stdout.write('\033[H\033[J')
                status = mb.get_status()
                sys.stdout.write(f"  R.I.C.H.A.R.D.S. — MANDELBROT SET\n")
                sys.stdout.write(f"  Center: {status['center']}  Zoom: {status['zoom']}  Iter: {status['max_iter']}\n")
                sys.stdout.write(f"  [i]n [o]ut [wasd]pan [+/-]iter [r]eset [q]uit\n")
                sys.stdout.write("─" * min(cols, 80) + "\n")
                sys.stdout.write(mb.render() + "\n")
                sys.stdout.flush()
                needs_render = False

            if select.select([sys.stdin], [], [], 0.1)[0]:
                ch = sys.stdin.read(1)
                if ch == 'q':
                    running_sim = False
                elif ch == 'i':
                    mb.zoom_in()
                    needs_render = True
                elif ch == 'o':
                    mb.zoom_out()
                    needs_render = True
                elif ch == 'w':
                    mb.move(0, -1)
                    needs_render = True
                elif ch == 's':
                    mb.move(0, 1)
                    needs_render = True
                elif ch == 'a':
                    mb.move(-1, 0)
                    needs_render = True
                elif ch == 'd':
                    mb.move(1, 0)
                    needs_render = True
                elif ch == '+':
                    mb.max_iter = min(1000, mb.max_iter + 20)
                    needs_render = True
                elif ch == '-':
                    mb.max_iter = max(10, mb.max_iter - 20)
                    needs_render = True
                elif ch == 'r':
                    mb.__init__(mb.width, mb.height)  # type: ignore[misc]
                    needs_render = True
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    print_styled("\n  Fractal explorer closed.\n", "cyan")


def _run_distribution() -> None:
    sim = DistributionVisualizer(width=120, height=40)

    print_styled("""
  ═══════════════════════════════════════════
  PROBABILITY DISTRIBUTION VISUALIZER
  ═══════════════════════════════════════════
  Commands:
    DIST normal [mean] [std]     — Normal distribution
    DIST uniform [low] [high]    — Uniform distribution
    DIST exponential [mean]      — Exponential distribution
    DIST poisson [lambda]        — Poisson distribution
    DIST binomial [n] [p]        — Binomial distribution
    SAMPLE [n]                   — Generate n samples (default 500)
    RESET                        — Clear samples
    DONE                         — Exit
  ═══════════════════════════════════════════""", "cyan")

    while True:
        user = input("  DIST > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper.startswith("DIST"):
            parts = user.split()
            if len(parts) < 2:
                print_styled("  Specify distribution type.", "red")
                continue
            dtype = parts[1].lower()
            if dtype == "normal":
                mean = float(parts[2]) if len(parts) > 2 else 0
                std = float(parts[3]) if len(parts) > 3 else 1
                sim.set_distribution("normal", mean=mean, std=std)
            elif dtype == "uniform":
                low = float(parts[2]) if len(parts) > 2 else 0
                high = float(parts[3]) if len(parts) > 3 else 1
                sim.set_distribution("uniform", low=low, high=high)
            elif dtype == "exponential":
                mean = float(parts[2]) if len(parts) > 2 else 1
                sim.set_distribution("exponential", mean=mean)
            elif dtype == "poisson":
                lam = float(parts[2]) if len(parts) > 2 else 5
                sim.set_distribution("poisson", **{"lambda": lam})
            elif dtype == "binomial":
                n = int(parts[2]) if len(parts) > 2 else 10
                p = float(parts[3]) if len(parts) > 3 else 0.5
                sim.set_distribution("binomial", n=n, p=p)
            else:
                print_styled(f"  Unknown distribution: {dtype}", "red")
                continue
            print_styled(f"  Distribution set: {dtype}", "cyan")
        elif upper.startswith("SAMPLE"):
            parts = user.split()
            n = int(parts[1]) if len(parts) > 1 else 500
            sim.sample(n)
            print(sim.render())
        elif upper == "RESET":
            sim.reset()
            print_styled("  Samples cleared.", "cyan")

    print_styled("\n  Distribution visualizer closed.\n", "cyan")



def _run_neuralnet() -> None:
    net = NeuralNet(layers=(2, 4, 1))

    print_styled("""
  ═══════════════════════════════════════════
  NEURAL NETWORK TRAINER
  ═══════════════════════════════════════════
  Default: 2→4→1 network learning XOR

  Commands:
    TRAIN [epochs]    — Train for n epochs (default 100)
    ARCH <l1 l2 ...>  — Set architecture (e.g., ARCH 2 8 4 1)
    LR <value>        — Set learning rate
    PREDICT <x1> <x2> — Test prediction
    NETWORK           — Show network visualization
    LOSS              — Show loss curve
    BOUNDARY          — Show decision boundary
    RESET             — Reset weights
    DONE              — Exit
  ═══════════════════════════════════════════""", "cyan")

    while True:
        user = input("  NN > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper.startswith("TRAIN"):
            parts = user.split()
            epochs = int(parts[1]) if len(parts) > 1 else 100
            print_styled(f"  Training {epochs} epochs...", "cyan")
            for i in range(epochs):
                loss = net.train_xor()
                if (i + 1) % max(1, epochs // 10) == 0:
                    print_styled(f"    Epoch {net.epoch}: loss = {loss:.6f}", "dim cyan")
            print_styled(f"  Training complete. Final loss: {loss:.6f}", "green")
        elif upper.startswith("ARCH"):
            parts = user.split()
            if len(parts) > 1:
                layers = tuple(int(x) for x in parts[1:])
                net = NeuralNet(layers=layers)
                print_styled(f"  Architecture: {' → '.join(str(l) for l in layers)}", "cyan")
        elif upper.startswith("LR"):
            parts = user.split()
            if len(parts) > 1:
                net.learning_rate = float(parts[1])
                print_styled(f"  Learning rate: {net.learning_rate}", "cyan")
        elif upper.startswith("PREDICT"):
            parts = user.split()
            if len(parts) >= 3:
                x1, x2 = float(parts[1]), float(parts[2])
                result = net.predict([x1, x2])
                print_styled(f"  Input: [{x1}, {x2}] → Output: {result[0]:.4f}", "cyan")
        elif upper == "NETWORK":
            print(net.render_network())
        elif upper == "LOSS":
            print(net.render_loss_curve())
        elif upper == "BOUNDARY":
            print(net.render_decision_boundary())
        elif upper == "RESET":
            arch = net.layers
            net = NeuralNet(layers=arch)
            print_styled("  Network reset.", "cyan")

    print_styled("\n  Neural network trainer closed.\n", "cyan")


def _run_perceptron() -> None:
    cols, _ = os.get_terminal_size()
    perc = Perceptron(width=min(cols * 2, 160), height=60)

    print_styled("""
  ═══════════════════════════════════════════
  PERCEPTRON — SINGLE NEURON CLASSIFIER
  ═══════════════════════════════════════════
  Commands:
    TRAIN [epochs]  — Train for n epochs (default 10)
    LR <value>      — Set learning rate
    SHOW            — Render decision boundary
    RESET           — Reset weights and data
    DONE            — Exit
  ═══════════════════════════════════════════""", "cyan")

    print(perc.render())

    while True:
        user = input("  PERC > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper.startswith("TRAIN"):
            parts = user.split()
            epochs = int(parts[1]) if len(parts) > 1 else 10
            for _ in range(epochs):
                acc = perc.train_epoch()
            print(perc.render())
        elif upper.startswith("LR"):
            parts = user.split()
            if len(parts) > 1:
                perc.learning_rate = float(parts[1])
                print_styled(f"  Learning rate: {perc.learning_rate}", "cyan")
        elif upper == "SHOW":
            print(perc.render())
        elif upper == "RESET":
            perc = Perceptron(width=perc.width, height=perc.height)
            print(perc.render())

    print_styled("\n  Perceptron closed.\n", "cyan")


def _run_kmeans() -> None:
    cols, _ = os.get_terminal_size()
    km = KMeansClustering(width=min(cols * 2, 160), height=60, k=3, n_points=120)

    print_styled("""
  ═══════════════════════════════════════════
  K-MEANS CLUSTERING
  ═══════════════════════════════════════════
  Commands:
    STEP [n]        — Run n iterations (default 1)
    K <value>       — Change k and regenerate
    POINTS <n>      — Change point count
    SHOW            — Render current state
    RESET           — Re-initialize centroids
    DONE            — Exit
  ═══════════════════════════════════════════""", "cyan")

    print(km.render())

    while True:
        user = input("  KM > ").strip()
        if not user:
            continue
        upper = user.upper()
        if upper in ("DONE", "QUIT", "EXIT", "Q"):
            break
        elif upper.startswith("STEP"):
            parts = user.split()
            n = int(parts[1]) if len(parts) > 1 else 1
            for _ in range(n):
                km.step()
            print(km.render())
        elif upper.startswith("K "):
            parts = user.split()
            if len(parts) > 1:
                new_k = int(parts[1])
                km = KMeansClustering(width=km.width, height=km.height, k=new_k, n_points=len(km.points))
                print(km.render())
        elif upper.startswith("POINTS"):
            parts = user.split()
            if len(parts) > 1:
                n = int(parts[1])
                km = KMeansClustering(width=km.width, height=km.height, k=km.k, n_points=n)
                print(km.render())
        elif upper == "SHOW":
            print(km.render())
        elif upper == "RESET":
            km.reset()
            print(km.render())

    print_styled("\n  K-means closed.\n", "cyan")



def cmd_journal(args: str = "") -> None:
    if not args:
        _journal_menu()
        return

    upper = args.upper()
    parts = args.split(maxsplit=1)
    subcmd = parts[0].upper()
    subargs = parts[1] if len(parts) > 1 else ""

    if subcmd == "NEW" or subcmd == "WRITE":
        _journal_new_entry()
    elif subcmd == "LIST" or subcmd == "RECENT":
        _journal_list(subargs)
    elif subcmd == "TODAY":
        _journal_today()
    elif subcmd == "SEARCH":
        _journal_search(subargs)
    elif subcmd == "STATS":
        _journal_stats()
    elif subcmd == "REFLECT":
        _journal_reflect()
    elif subcmd == "EXPORT":
        _journal_export()
    elif subcmd == "DELETE":
        if subargs:
            _journal_delete(int(subargs))
    else:
        _journal_quick_note(args)


def _journal_menu() -> None:
    print_box("R.I.C.H.A.R.D.S. LEARNING JOURNAL", """
  Your personal learning log. Track insights,
  questions, breakthroughs, and experiments.

  COMMANDS:
  ─────────────────────────────────────────────
  JOURNAL NEW           Write a new entry
  JOURNAL <text>        Quick note (auto-saved)
  JOURNAL TODAY         View today's entries
  JOURNAL LIST [n]      View recent n entries
  JOURNAL SEARCH <q>    Search entries
  JOURNAL STATS         Journal statistics
  JOURNAL REFLECT       AI reflects on your entries
  JOURNAL EXPORT        Export to markdown
  JOURNAL DELETE <id>   Delete an entry""")


def _journal_new_entry() -> None:
    print_styled("\n  ═══════════════════════════════════════", "cyan")
    print_styled("  NEW JOURNAL ENTRY", "cyan")
    print_styled("  ═══════════════════════════════════════\n", "cyan")

    print_styled("  Type: [n]ote [r]eflection [q]uestion [b]reakthrough [e]xperiment", "dim cyan")
    type_input = input("  Type (default: note): ").strip().lower()
    type_map = {"n": "note", "r": "reflection", "q": "question", "b": "breakthrough", "e": "experiment"}
    entry_type = type_map.get(type_input, type_input if type_input in type_map.values() else "note")

    tags_input = input("  Tags (comma-separated, e.g., physics,quantum): ").strip()
    tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

    print_styled("  Mood: focused, curious, confused, frustrated, excited, breakthrough, calm", "dim cyan")
    mood = input("  Mood (optional): ").strip() or None

    conf_input = input("  Confidence 1-10 (optional): ").strip()
    confidence = int(conf_input) if conf_input.isdigit() and 1 <= int(conf_input) <= 10 else None

    print_styled("\n  Write your entry (type END on a new line to finish):", "cyan")
    content_lines = []
    while True:
        line = input("  │ ")
        if line.strip().upper() == "END":
            break
        content_lines.append(line)
    content = "\n".join(content_lines)

    if content.strip():
        entry = journal.add_entry(content, tags=tags, mood=mood,
                                  confidence=confidence, entry_type=entry_type)
        print_styled(f"\n  ✓ Entry #{entry['id']} saved.", "green")
        print(render_entry_terminal(entry))
    else:
        print_styled("  Entry discarded (empty content).", "yellow")


def _journal_quick_note(text: str) -> None:
    entry = journal.add_entry(text, entry_type="note")
    print_styled(f"\n  ✓ Quick note #{entry['id']} saved.", "green")


def _journal_list(args: str = "") -> None:
    n = int(args) if args.strip().isdigit() else 10
    entries = journal.get_entries(n=n)
    if not entries:
        print_styled("  No journal entries yet. Use JOURNAL NEW to start.", "dim cyan")
        return
    print_styled(f"\n  Showing {len(entries)} most recent entries:\n", "cyan")
    for entry in entries:
        print(render_entry_terminal(entry))
        print()


def _journal_today() -> None:
    entries = journal.get_today()
    if not entries:
        print_styled("  No entries today. Start writing with JOURNAL NEW.", "dim cyan")
        return
    print_styled(f"\n  Today's entries ({len(entries)}):\n", "cyan")
    for entry in entries:
        print(render_entry_terminal(entry))
        print()


def _journal_search(query: str) -> None:
    if not query:
        print_styled("  Usage: JOURNAL SEARCH <query>", "dim cyan")
        return
    results = journal.search(query)
    if not results:
        print_styled(f"  No entries matching '{query}'.", "dim cyan")
        return
    print_styled(f"\n  Found {len(results)} entries matching '{query}':\n", "cyan")
    for entry in results[-10:]:
        print(render_entry_terminal(entry))
        print()


def _journal_stats() -> None:
    stats = journal.get_stats()
    print(render_stats_terminal(stats))


def _journal_reflect() -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider required for reflection.", "yellow")
        return
    prompt = journal.get_reflection_prompt()
    if prompt.startswith("No journal"):
        print_styled(f"  {prompt}", "dim cyan")
        return
    print_styled("\n  R.I.C.H.A.R.D.S. is analyzing your journal...\n", "cyan")
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
    print()


def _journal_export() -> None:
    filepath = journal.export_markdown()
    print_styled(f"\n  ✓ Journal exported to: {filepath}", "green")


def _journal_delete(entry_id: int) -> None:
    if journal.delete_entry(entry_id):
        print_styled(f"  ✓ Entry #{entry_id} deleted.", "green")
    else:
        print_styled(f"  Entry #{entry_id} not found.", "red")


def cmd_teach(topic: str) -> None:
    _clear_quiz()
    if not topic:
        print_styled("  Usage: TEACH <topic>", "dim cyan")
        print_styled("  Example: TEACH quantum mechanics", "dim cyan")
        print_styled("           TEACH linear algebra", "dim cyan")
        print_styled("           TEACH organic chemistry", "dim cyan")
        return

    if not provider or not provider.available:
        print_styled("  ⚠ AI provider not connected. Teaching requires an AI backend.", "yellow")
        print_styled("  Run SET PROVIDER to configure.", "dim yellow")
        return

    progress_info = tracker.render_knowledge_map_terminal()
    reviews = tracker.get_topics_needing_review()
    review_info = ", ".join(r["topic"] for r in reviews) if reviews else "None"
    grounding = build_lesson_context(
        topic,
        memory_prompt=memory.get_context_prompt(),
        pages=wiki.pages_for_retrieval(),
        journal_notes=[e.get("content", "") for e in journal.get_entries(n=3)],
    )

    context = f"""The user wants to learn about: {topic}

Current knowledge map:
{progress_info}

Topics due for review: {review_info}

Deliver a structured teaching module. Break into timed sections (5 min each).
Use terminal formatting with ═ ─ ║ ╔ ╗ ╚ ╝ and progress bars.
After each module, offer NEXT, CLARIFY, or QUIZ options.
Start with MODULE 1 now."""
    if grounding:
        context += "\n\n" + grounding

    provider.add_context(context)

    prompt = f"TEACH {topic}"
    print_styled(f"\n  Loading learning protocol for: {topic.upper()}\n", "cyan")

    response = ""
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    tracker.log_topic(topic)
    memory.log_topic(topic, depth="studied")


def cmd_quiz(topic: str) -> None:
    if not topic:
        print_styled("  Usage: QUIZ <topic>", "dim cyan")
        return
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider not connected.", "yellow")
        print_styled("  Run SET PROVIDER to configure.", "dim yellow")
        return

    global _active_quiz_topic
    _active_quiz_topic = topic
    tracker.log_topic(topic)
    memory.log_topic(topic, depth="studied")

    cmd_chat(
        f"Quiz me on {topic}. Give me 5 multiple-choice questions, wait for my answer "
        f"after each one, then score me at the end. When you give the final score, end your "
        f"message with exactly this line: [[QUIZ_RESULT correct=X total=Y]] "
        f"(replace X and Y with the actual numbers)."
    )


def _maybe_record_quiz(response: str) -> None:
    global _active_quiz_topic
    if not _active_quiz_topic:
        return
    result = parse_quiz_result(response)
    if result is None:
        return
    correct, total = result
    score = correct / total if total else 0.0
    tracker.log_quiz(_active_quiz_topic, score, total, correct)
    tracker.record_quiz_score(_active_quiz_topic, score)
    memory.log_topic(_active_quiz_topic, depth="mastered" if score >= 0.8 else "studied")
    print_styled(f"\n  ✓ Quiz recorded: {correct}/{total} on {_active_quiz_topic}.", "green")
    _active_quiz_topic = None


def _clear_quiz() -> None:
    global _active_quiz_topic
    _active_quiz_topic = None


def cmd_chat(message: str) -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider not connected.", "yellow")
        print_styled("  Run SET PROVIDER to configure, or use TEACH/SIMULATE/QUIZ.", "dim yellow")
        return

    memory.log_query(message, source="chat")

    response = ""
    for chunk in provider.stream(message):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    _maybe_record_quiz(response)



def _reload_provider() -> None:
    global provider
    provider = create_provider(config)



def first_run_setup() -> None:
    print_styled("""
  ═══════════════════════════════════════════════════════
  FIRST RUN — R.I.C.H.A.R.D.S. INITIALIZATION
  ═══════════════════════════════════════════════════════

  Welcome. I need to configure your AI backend.
  You can change this anytime with SET PROVIDER.

  Available providers:
    1. claude     — Anthropic Claude (API key)
    2. openai     — OpenAI GPT (API key)
    3. gemini     — Google Gemini (API key)
    4. ollama     — Local Ollama (free, no key)
    5. lmstudio   — LM Studio (free, no key)
    6. offline    — No AI (sims & quizzes only)
""", "cyan")

    choice = input("  Select provider [1-6] (default: 6): ").strip()
    providers = {"1": "claude", "2": "openai", "3": "gemini", "4": "ollama", "5": "lmstudio", "6": "offline"}
    prov = providers.get(choice, "offline")
    config["provider"] = prov

    if prov in ("claude", "openai", "gemini"):
        env_keys = {"claude": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GOOGLE_API_KEY"}
        env_key = os.environ.get(env_keys.get(prov, ""), "")
        if env_key:
            print_styled(f"  Found {env_keys[prov]} in environment. Using it.", "green")
            config["providers"][prov]["api_key"] = env_key
        else:
            key = input(f"  Enter {prov.upper()} API key (or press ENTER to skip): ").strip()
            if key:
                config["providers"][prov]["api_key"] = key

    if prov in ("ollama", "lmstudio"):
        model = input(f"  Enter model name (default: {config['providers'][prov]['model']}): ").strip()
        if model:
            config["providers"][prov]["model"] = model

    save_config(config)
    print_styled(f"\n  ✓ Configuration saved to {CONFIG_DIR}/config.yaml\n", "green")



def parse_command(user_input: str) -> None:
    stripped = user_input.strip()
    if not stripped:
        return

    upper = stripped.upper()
    parts = stripped.split(maxsplit=1)
    cmd = parts[0].upper()
    args = parts[1] if len(parts) > 1 else ""

    if upper in ("HELP", "?", "COMMANDS"):
        cmd_help()
    elif upper in ("STATUS", "SYS"):
        cmd_status()
    elif upper in ("DIAGNOSE", "DIAG", "PROGRESS"):
        cmd_diagnose()
    elif upper in ("SIMULATE", "SIM", "SIMULATIONS"):
        cmd_simulate()
    elif upper in ("EXIT", "QUIT", "SHUTDOWN"):
        tracker.end_session()
        print_styled("\n  R.I.C.H.A.R.D.S. > Mainframe entering standby. Until next time.\n", "cyan")
        sys.exit(0)
    elif upper == "CLEAR":
        os.system('clear' if os.name != 'nt' else 'cls')
    elif cmd == "TEACH":
        cmd_teach(args)
    elif cmd == "RUN" and args:
        cmd_run_simulation(args)
    elif cmd == "QUIZ":
        cmd_quiz(args)
    elif cmd == "LAB":
        _clear_quiz()
        cmd_chat("Guide me through a hands-on experiment. Let me choose the domain, form a hypothesis, design the experiment, predict the outcome, then walk me through the results and analysis.")
    elif cmd == "ARCHIVE":
        cmd_archive()
    elif cmd == "JOURNAL" or cmd == "J":
        cmd_journal(args)
    elif cmd == "WIKI" or cmd == "W":
        cmd_wiki(args)
    elif cmd == "REVIEW" or cmd == "REV":
        cmd_review(args)
    elif cmd == "MEMORY" or cmd == "MEM":
        cmd_memory(args)
    elif upper.startswith("SET PROVIDER"):
        cmd_set_provider(stripped.split()[2:] if len(stripped.split()) > 2 else [])
    elif upper.startswith("SET MODEL"):
        cmd_set_model(stripped.split()[2:] if len(stripped.split()) > 2 else [])
    elif upper.startswith("SET KEY"):
        cmd_set_key(stripped.split()[2:] if len(stripped.split()) > 2 else [])
    else:
        cmd_chat(stripped)



def cmd_wiki(args: str = "") -> None:
    if not args:
        _wiki_menu()
        return

    parts = args.split(maxsplit=1)
    subcmd = parts[0].upper()
    subargs = parts[1] if len(parts) > 1 else ""

    if subcmd == "INGEST" or subcmd == "ADD":
        _wiki_ingest(subargs)
    elif subcmd == "VIEW" or subcmd == "READ":
        _wiki_view(subargs)
    elif subcmd == "LIST" or subcmd == "PAGES":
        _wiki_list()
    elif subcmd == "SEARCH" or subcmd == "FIND":
        _wiki_search(subargs)
    elif subcmd == "QUERY" or subcmd == "ASK":
        _wiki_query(subargs)
    elif subcmd == "LINT" or subcmd == "CHECK":
        _wiki_lint()
    elif subcmd == "EDIT":
        _wiki_edit(subargs)
    elif subcmd == "DELETE" or subcmd == "RM":
        _wiki_delete(subargs)
    elif subcmd == "LOG":
        _wiki_log()
    elif subcmd == "INDEX":
        _wiki_index()
    elif subcmd == "SOURCES" or subcmd == "RAW":
        _wiki_sources()
    elif subcmd == "STATS":
        _wiki_stats()
    elif subcmd == "SCHEMA":
        _wiki_schema()
    elif subcmd == "REBUILD":
        wiki.rebuild_index()
        print_styled("  ✓ Index rebuilt.", "green")
    else:
        print_styled(f"  Unknown wiki command: {subcmd}", "yellow")
        _wiki_menu()


def _wiki_menu() -> None:
    print_box("R.I.C.H.A.R.D.S. KNOWLEDGE WIKI", """
  Persistent, compounding knowledge base.
  The LLM builds and maintains it — you curate and explore.

  COMMANDS:
  ─────────────────────────────────────────────
  WIKI INGEST [file]   Ingest a source into the wiki
  WIKI QUERY <q>       Ask a question against the wiki
  WIKI LINT            Health-check the wiki

  WIKI LIST            List all wiki pages
  WIKI VIEW <page>     View a wiki page
  WIKI EDIT <page>     Edit a wiki page
  WIKI SEARCH <q>      Search across all pages
  WIKI DELETE <page>   Delete a wiki page

  WIKI SOURCES         List raw source files
  WIKI INDEX           View the wiki index
  WIKI LOG             View operation log
  WIKI STATS           Wiki statistics
  WIKI SCHEMA          View/edit wiki conventions
  WIKI REBUILD         Rebuild index from pages""")


def _wiki_ingest(subargs: str) -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider required for ingest. Run SET PROVIDER.", "yellow")
        return

    source_name = ""
    source_content = ""

    if subargs:
        path = Path(subargs).expanduser()
        if path.exists() and path.is_file():
            source_name = path.name
            source_content = path.read_text()
            print_styled(f"  Reading source: {path.name} ({len(source_content)} chars)", "cyan")
        else:
            print_styled(f"  File not found: {subargs}", "yellow")
            print_styled("  Paste content instead? (type END on a new line to finish)", "dim cyan")
            source_name = subargs.strip()
            lines = []
            while True:
                line = input("  │ ")
                if line.strip().upper() == "END":
                    break
                lines.append(line)
            source_content = "\n".join(lines)
    else:
        source_name = input("  Source name (e.g., article-title.md): ").strip()
        if not source_name:
            print_styled("  Cancelled.", "yellow")
            return

        print_styled("\n  Paste source content (type END on a new line to finish):", "cyan")
        lines = []
        while True:
            line = input("  │ ")
            if line.strip().upper() == "END":
                break
            lines.append(line)
        source_content = "\n".join(lines)

    if not source_content.strip():
        print_styled("  Empty source — nothing to ingest.", "yellow")
        return

    wiki.add_source(source_name, source_content)
    print_styled(f"  ✓ Source saved to raw/{source_name}", "green")

    print_styled("\n  Processing source through R.I.C.H.A.R.D.S. wiki engine...\n", "cyan")
    prompt = wiki.get_ingest_prompt(source_name, source_content)

    response = ""
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    pages_written = wiki.apply_ingest_response(response, source_name)

    if pages_written:
        print_styled(f"\n  ✓ Wiki updated: {len(pages_written)} page(s) created/updated.", "green")
        for p in pages_written:
            print_styled(f"    └─ {p}", "dim cyan")
    else:
        print_styled("\n  ⚠ No structured pages extracted. The LLM response may need manual review.", "yellow")
        print_styled("  You can manually create pages with WIKI EDIT <name>.", "dim yellow")


def _wiki_view(name: str) -> None:
    if not name:
        print_styled("  Usage: WIKI VIEW <page-name>", "dim cyan")
        return

    content = wiki.read_page(name)
    if content:
        title = name.replace(".md", "").replace("-", " ").title()
        print()
        print(render_page_view(title, content))
        print()
    else:
        print_styled(f"  Page not found: {name}", "yellow")
        pages = wiki.list_pages()
        if pages:
            print_styled("  Available pages:", "dim cyan")
            for p in pages[:10]:
                print_styled(f"    └─ {p['filename']}", "dim cyan")


def _wiki_list() -> None:
    pages = wiki.list_pages()
    print()
    print(render_page_list(pages))
    print()


def _wiki_search(query: str) -> None:
    if not query:
        query = input("  Search query: ").strip()
    if not query:
        return

    results = wiki.search_pages(query)
    print()
    print(render_search_results(results, query))
    print()


def _wiki_query(question: str) -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider required for queries. Run SET PROVIDER.", "yellow")
        return

    if not question:
        question = input("  Question: ").strip()
    if not question:
        return

    pages = wiki.list_pages()
    if not pages:
        print_styled("  Wiki is empty. Use WIKI INGEST to add sources first.", "yellow")
        return

    if len(pages) > 30:
        prompt = wiki.get_query_prompt_targeted(question)
    else:
        prompt = wiki.get_query_prompt(question)

    print()
    response = ""
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    print_styled("\n  Save this answer as a wiki page? (enter name, or press ENTER to skip)", "dim cyan")
    save_name = input("  Page name: ").strip()
    if save_name:
        wiki.write_page(save_name, f"# {save_name.replace('-', ' ').title()}\n\n{response}")
        wiki.rebuild_index()
        wiki.append_log("query-saved", f"Q: {question[:60]} → {save_name}")
        print_styled(f"  ✓ Saved as wiki page: {save_name}", "green")


def _wiki_lint() -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider required for lint. Run SET PROVIDER.", "yellow")
        return

    pages = wiki.list_pages()
    if not pages:
        print_styled("  Wiki is empty — nothing to lint.", "yellow")
        return

    print_styled("\n  Running wiki health check...\n", "cyan")
    prompt = wiki.get_lint_prompt()

    response = ""
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    wiki.append_log("lint", f"Health check — {len(pages)} pages reviewed")


def _wiki_edit(name: str) -> None:
    if not name:
        name = input("  Page name (new or existing): ").strip()
    if not name:
        return

    existing = wiki.read_page(name)

    if existing:
        print_styled(f"\n  Editing: {name}", "cyan")
        print_styled("  Current content:", "dim cyan")
        for line in existing.split("\n")[:10]:
            print_styled(f"  │ {line}", "dim white")
        if existing.count("\n") > 10:
            print_styled(f"  │ ... ({existing.count(chr(10)) - 10} more lines)", "dim white")
        print()
        print_styled("  Options:", "cyan")
        print_styled("  [A]ppend  [R]eplace  [C]ancel", "dim cyan")
        choice = input("  Choice: ").strip().upper()

        if choice == "A":
            print_styled("  Type content to append (END to finish):", "cyan")
            lines = []
            while True:
                line = input("  │ ")
                if line.strip().upper() == "END":
                    break
                lines.append(line)
            if lines:
                new_content = existing + "\n" + "\n".join(lines)
                wiki.write_page(name, new_content)
                wiki.append_log("edit", f"Appended to {name}")
                print_styled(f"  ✓ Updated: {name}", "green")
        elif choice == "R":
            print_styled("  Type new content (END to finish):", "cyan")
            lines = []
            while True:
                line = input("  │ ")
                if line.strip().upper() == "END":
                    break
                lines.append(line)
            if lines:
                wiki.write_page(name, "\n".join(lines))
                wiki.append_log("edit", f"Replaced {name}")
                print_styled(f"  ✓ Replaced: {name}", "green")
        else:
            print_styled("  Cancelled.", "yellow")
    else:
        print_styled(f"\n  Creating new page: {name}", "cyan")
        print_styled("  Type content (END to finish):", "cyan")
        lines = []
        while True:
            line = input("  │ ")
            if line.strip().upper() == "END":
                break
            lines.append(line)
        if lines:
            wiki.write_page(name, "\n".join(lines))
            wiki.rebuild_index()
            wiki.append_log("create", f"Created {name}")
            print_styled(f"  ✓ Created: {name}", "green")
        else:
            print_styled("  Empty page — not created.", "yellow")


def _wiki_delete(name: str) -> None:
    if not name:
        name = input("  Page to delete: ").strip()
    if not name:
        return

    content = wiki.read_page(name)
    if not content:
        print_styled(f"  Page not found: {name}", "yellow")
        return

    confirm = input(f"  Delete {name}? [y/N]: ").strip().upper()
    if confirm == "Y":
        wiki.delete_page(name)
        reviewer.remove_cards_for_page(name.replace(".md", ""))
        wiki.rebuild_index()
        wiki.append_log("delete", f"Deleted {name}")
        print_styled(f"  ✓ Deleted: {name}", "green")
    else:
        print_styled("  Cancelled.", "yellow")


def _wiki_log() -> None:
    entries = wiki.read_log(n=20)
    if not entries:
        print_styled("  No log entries yet.", "dim cyan")
        return

    print_styled("\n  ═══ WIKI OPERATION LOG (recent) ═══\n", "cyan")
    for entry in entries:
        print_styled(f"  {entry}", "dim white")
    print()


def _wiki_index() -> None:
    content = wiki.read_index()
    print()
    print(render_page_view("WIKI INDEX", content))
    print()


def _wiki_sources() -> None:
    sources = wiki.list_sources()
    if not sources:
        print_styled("  No raw sources yet. Use WIKI INGEST to add.", "dim cyan")
        return

    print_styled("\n  ═══ RAW SOURCES ═══\n", "cyan")
    for s in sources:
        size_kb = round(s["size"] / 1024, 1)
        print_styled(f"  ┌─ {s['filename']}", "white")
        print_styled(f"  └─ {size_kb} KB  |  {s['modified']}", "dim white")
    print()


def _wiki_stats() -> None:
    stats = wiki.get_stats()
    print()
    print(render_wiki_stats(stats))
    print()


def _wiki_schema() -> None:
    content = wiki.read_schema()
    print()
    print(render_page_view("WIKI SCHEMA", content))
    print()
    print_styled("  Edit schema? [y/N]: ", "dim cyan", end="")
    if input().strip().upper() == "Y":
        print_styled("  Type new schema (END to finish):", "cyan")
        lines = []
        while True:
            line = input("  │ ")
            if line.strip().upper() == "END":
                break
            lines.append(line)
        if lines:
            wiki.write_schema("\n".join(lines))
            print_styled("  ✓ Schema updated.", "green")



def cmd_review(args: str = "") -> None:
    if not args:
        _review_menu()
        return

    parts = args.split(maxsplit=1)
    subcmd = parts[0].upper()
    subargs = parts[1] if len(parts) > 1 else ""

    if subcmd == "START" or subcmd == "GO":
        _review_session()
    elif subcmd == "GENERATE" or subcmd == "GEN":
        _review_generate(subargs)
    elif subcmd == "STATS":
        _review_stats()
    elif subcmd == "LIST":
        _review_list()
    elif subcmd == "DUE":
        _review_due()
    else:
        _review_session()


def _review_menu() -> None:
    due = reviewer.get_due_count()
    stats = reviewer.get_stats()
    print_box("R.I.C.H.A.R.D.S. WIKI REVIEW", f"""
  Spaced repetition for wiki knowledge.
  Cards due: {due}  |  Total cards: {stats['total_cards']}
  Retention: {stats['retention_rate']}%

  COMMANDS:
  ─────────────────────────────────────────────
  REVIEW START          Start a review session
  REVIEW GENERATE [pg]  Generate cards from a wiki page
  REVIEW DUE            Show due cards
  REVIEW LIST           List all cards
  REVIEW STATS          Review statistics""")


def _review_session() -> None:
    due = reviewer.get_due_cards(limit=10)
    if not due:
        print_styled("  No cards due for review. You're all caught up!", "green")
        return

    print_styled(f"\n  ═══ REVIEW SESSION — {len(due)} card(s) ═══\n", "cyan")

    correct = 0
    total = 0

    for i, card in enumerate(due, 1):
        print_styled(f"  ┌─ Card {i}/{len(due)} ─ from: {card['page']}", "cyan")
        if card["tags"]:
            print_styled(f"  │ Tags: {', '.join(card['tags'])}", "dim cyan")
        print_styled(f"  │", "cyan")
        print_styled(f"  │ {card['question']}", "white")
        print_styled(f"  │", "cyan")

        input("  │ [Press ENTER to reveal answer] ")

        print_styled(f"  │", "cyan")
        print_styled(f"  │ Answer: {card['answer']}", "green")
        print_styled(f"  └{'─' * 50}", "cyan")

        print_styled("\n  Rate your recall:", "dim cyan")
        print_styled("  [1] Blackout  [2] Wrong  [3] Hard  [4] Okay  [5] Easy", "dim cyan")
        rating = input("  Rating [1-5]: ").strip()

        quality_map = {"1": 0, "2": 1, "3": 3, "4": 4, "5": 5}
        quality = quality_map.get(rating, 3)

        reviewer.review_card(card["id"], quality)

        if quality >= 3:
            correct += 1
        total += 1

        memory.log_query(card["question"], source="review", topics=card.get("tags", []))

        print()

    print_styled(f"  ═══ SESSION COMPLETE: {correct}/{total} correct ═══\n", "green" if correct == total else "cyan")


def _review_generate(page_name: str) -> None:
    if not provider or not provider.available:
        print_styled("  ⚠ AI provider required. Run SET PROVIDER.", "yellow")
        return

    if not page_name:
        pages = wiki.list_pages()
        if not pages:
            print_styled("  No wiki pages. Use WIKI INGEST first.", "yellow")
            return
        print_styled("\n  Available pages:", "cyan")
        for i, p in enumerate(pages, 1):
            existing = len(reviewer.get_cards_for_page(p["filename"].replace(".md", "")))
            print_styled(f"    {i}. {p['title']} ({existing} cards)", "dim white")
        choice = input("\n  Select page number: ").strip()
        if not choice.isdigit() or int(choice) < 1 or int(choice) > len(pages):
            return
        page_name = pages[int(choice) - 1]["filename"].replace(".md", "")

    content = wiki.read_page(page_name)
    if not content:
        print_styled(f"  Page not found: {page_name}", "yellow")
        return

    existing_cards = reviewer.get_cards_for_page(page_name)
    existing_questions = [c["question"] for c in existing_cards]

    print_styled(f"\n  Generating review cards for: {page_name}...\n", "cyan")

    prompt = reviewer.get_generate_prompt(page_name, content, existing_questions)
    response = ""
    for chunk in provider.stream(prompt):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        response += chunk
    print()

    cards = reviewer.parse_generated_cards(response, page_name)
    if cards:
        added = reviewer.add_cards_bulk(cards)
        print_styled(f"\n  ✓ {len(added)} review card(s) created for {page_name}.", "green")
        for card in cards:
            print_styled(f"    └─ Q: {card['question'][:60]}", "dim cyan")
    else:
        print_styled("  ⚠ Could not parse cards from response.", "yellow")


def _review_stats() -> None:
    stats = reviewer.get_stats()
    print()
    print(render_review_stats(stats))
    print()


def _review_list() -> None:
    cards = reviewer.data["cards"]
    if not cards:
        print_styled("  No review cards yet. Use REVIEW GENERATE to create some.", "dim cyan")
        return

    print_styled(f"\n  ═══ ALL REVIEW CARDS ({len(cards)}) ═══\n", "cyan")
    for cid, card in cards.items():
        reps = card["repetitions"]
        ease = card["easiness"]
        next_r = card["next_review"][:10]
        print_styled(f"  ┌─ {card['page']}", "cyan")
        print_styled(f"  │ Q: {card['question'][:65]}", "white")
        print_styled(f"  │ Reps: {reps}  Ease: {ease:.1f}  Next: {next_r}", "dim white")
        print_styled(f"  └{'─' * 50}", "cyan")
    print()


def _review_due() -> None:
    due = reviewer.get_due_cards(limit=20)
    if not due:
        print_styled("  No cards due. You're all caught up!", "green")
        return

    print_styled(f"\n  ═══ DUE FOR REVIEW ({len(due)}) ═══\n", "yellow")
    for card in due:
        overdue = f"overdue {card['overdue_days']}d" if card["overdue_days"] > 0 else "due today"
        print_styled(f"  ┌─ {card['page']} ({overdue})", "yellow")
        print_styled(f"  │ Q: {card['question'][:65]}", "white")
        print_styled(f"  └{'─' * 50}", "yellow")
    print()



def cmd_memory(args: str = "") -> None:
    if not args:
        _memory_menu()
        return

    parts = args.split(maxsplit=1)
    subcmd = parts[0].upper()
    subargs = parts[1] if len(parts) > 1 else ""

    if subcmd == "STATS":
        _memory_stats()
    elif subcmd == "TOPICS":
        _memory_topics()
    elif subcmd == "INSIGHTS":
        _memory_insights()
    elif subcmd == "HISTORY":
        _memory_history()
    elif subcmd == "PROFILE":
        _memory_profile(subargs)
    elif subcmd == "CONTEXT":
        _memory_context(subargs)
    elif subcmd == "CLEAR":
        _memory_clear(subargs)
    elif subcmd == "INSIGHT":
        if subargs:
            memory.add_insight(subargs)
            print_styled("  ✓ Insight recorded.", "green")
        else:
            print_styled("  Usage: MEMORY INSIGHT <text>", "dim cyan")
    else:
        print_styled(f"  Unknown memory command: {subcmd}", "yellow")


def _memory_menu() -> None:
    stats = memory.get_stats()
    print_box("R.I.C.H.A.R.D.S. SESSION MEMORY", f"""
  Cross-session intelligence. R.I.C.H.A.R.D.S. remembers
  what you've explored, learned, and where you left off.

  Sessions: {stats['total_sessions']}  |  Topics: {stats['topics_tracked']}
  Queries: {stats['total_queries']}  |  Insights: {stats['insights_recorded']}

  COMMANDS:
  ─────────────────────────────────────────────
  MEMORY STATS           Memory statistics
  MEMORY TOPICS          Your explored topics
  MEMORY INSIGHTS        Recorded insights
  MEMORY HISTORY         Recent query history
  MEMORY INSIGHT <text>  Record an insight
  MEMORY PROFILE <k>=<v> Set profile (role, expertise...)
  MEMORY CONTEXT <k>=<v> Set project context
  MEMORY CLEAR [context] Clear memory data""")


def _memory_stats() -> None:
    stats = memory.get_stats()
    print()
    print(render_memory_stats(stats))
    print()


def _memory_topics() -> None:
    top = memory.get_top_topics(15)
    if not top:
        print_styled("  No topics tracked yet.", "dim cyan")
        return

    print_styled("\n  ═══ EXPLORED TOPICS ═══\n", "cyan")
    depth_colors = {"mentioned": "dim white", "explored": "white", "studied": "cyan", "mastered": "green"}
    for t in top:
        depth = t.get("depth", "mentioned")
        color = depth_colors.get(depth, "white")
        bar = "█" * min(t["times_referenced"], 20)
        print_styled(f"  {t['topic']:<25} {bar} ×{t['times_referenced']}  [{depth}]", color)
    print()


def _memory_insights() -> None:
    insights = memory.get_recent_insights(10)
    if not insights:
        print_styled("  No insights recorded yet. Use MEMORY INSIGHT <text>.", "dim cyan")
        return

    print_styled("\n  ═══ RECENT INSIGHTS ═══\n", "cyan")
    for i in insights:
        date = i["timestamp"][:10]
        print_styled(f"  [{date}] {i['insight']}", "white")
        if i.get("tags"):
            print_styled(f"           Tags: {', '.join(i['tags'])}", "dim cyan")
    print()


def _memory_history() -> None:
    queries = memory.get_recent_queries(15)
    if not queries:
        print_styled("  No query history yet.", "dim cyan")
        return

    print_styled("\n  ═══ RECENT QUERIES ═══\n", "cyan")
    for q in queries:
        time = q["timestamp"][11:16]
        date = q["timestamp"][:10]
        source = q.get("source", "chat")
        print_styled(f"  [{date} {time}] ({source}) {q['query'][:70]}", "dim white")
    print()


def _memory_profile(subargs: str) -> None:
    if not subargs or "=" not in subargs:
        profile = memory.get_profile()
        if profile:
            print_styled("\n  ═══ USER PROFILE ═══\n", "cyan")
            for k, v in profile.items():
                print_styled(f"  {k}: {v}", "white")
            print()
        else:
            print_styled("  No profile set. Use: MEMORY PROFILE role=researcher", "dim cyan")
        return

    key, value = subargs.split("=", 1)
    memory.set_profile(key.strip(), value.strip())
    print_styled(f"  ✓ Profile updated: {key.strip()} = {value.strip()}", "green")


def _memory_context(subargs: str) -> None:
    if not subargs or "=" not in subargs:
        ctx = memory.get_context()
        if ctx:
            print_styled("\n  ═══ PROJECT CONTEXT ═══\n", "cyan")
            for k, v in ctx.items():
                print_styled(f"  {k}: {v}", "white")
            print()
        else:
            print_styled("  No context set. Use: MEMORY CONTEXT focus=quantum-computing", "dim cyan")
        return

    key, value = subargs.split("=", 1)
    memory.set_context(key.strip(), value.strip())
    print_styled(f"  ✓ Context updated: {key.strip()} = {value.strip()}", "green")


def _memory_clear(subargs: str) -> None:
    if subargs.upper() == "CONTEXT":
        memory.clear_context()
        print_styled("  ✓ Project context cleared.", "green")
    else:
        confirm = input("  Clear all memory data? [y/N]: ").strip().upper()
        if confirm == "Y":
            memory.data = {"user_profile": {}, "project_context": {}, "query_history": [],
                           "topics_explored": {}, "insights": [], "preferences": {}, "sessions": []}
            memory._save()
            print_styled("  ✓ Memory cleared.", "green")
        else:
            print_styled("  Cancelled.", "yellow")


def cmd_archive() -> None:
    print_box("R.I.C.H.A.R.D.S. RESEARCH ARCHIVE", """
  Browse knowledge by category:

  [1]  PHYSICS & QUANTUM MECHANICS
  [2]  MATHEMATICS & COMPUTATION
  [3]  MACHINE LEARNING & AI
  [4]  BIOLOGY & CHEMISTRY
  [5]  ENGINEERING & TECHNOLOGY
  [6]  RESEARCH PROJECTS
  [7]  ADVANCED TOPICS
  [8]  EXPERIMENT LOGS

  Type a number to explore, or SEARCH <query>
  to search the full archive.

  Note: Full archive exploration requires AI backend.
  Use SET PROVIDER to configure.""")


def main() -> None:
    global config, provider, tracker, journal, wiki, reviewer, memory

    config = load_config()

    if not (CONFIG_DIR / "config.yaml").exists() or not config.get("providers", {}).get(config.get("provider", ""), {}).get("api_key"):
        if config.get("provider", "offline") not in ("ollama", "lmstudio", "offline"):
            first_run_setup()
            config = load_config()

    provider = create_provider(config)
    tracker = LearningTracker()
    journal = Journal()
    wiki = Wiki()
    reviewer = WikiReviewer()
    memory = SessionMemory()

    memory_context = memory.get_context_prompt()
    if memory_context and provider and provider.available:
        provider.add_context(memory_context)

    memory.start_session()

    boot_sequence()

    while running:
        try:
            if HAS_RICH:
                user_input = console.input("[bold cyan]R.I.C.H.A.R.D.S. > [/bold cyan]")
            else:
                user_input = input("R.I.C.H.A.R.D.S. > ")
            parse_command(user_input)
        except EOFError:
            break
        except KeyboardInterrupt:
            break

    tracker.end_session()
    memory.end_session()
    print_styled("\n  R.I.C.H.A.R.D.S. > Mainframe entering standby.\n", "cyan")


if __name__ == "__main__":
    main()
