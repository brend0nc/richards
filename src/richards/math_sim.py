
from __future__ import annotations

import math
import random
import os
import sys
import time
from typing import Any

try:
    import drawille
    HAS_DRAWILLE = True
except ImportError:
    HAS_DRAWILLE = False

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


def get_terminal_size() -> tuple[int, int]:
    try:
        cols, rows = os.get_terminal_size()
        return cols, rows
    except OSError:
        return 80, 24



SAFE_MATH = {
    'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
    'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
    'sqrt': math.sqrt, 'abs': abs, 'log': math.log,
    'log2': math.log2, 'log10': math.log10,
    'exp': math.exp, 'pi': math.pi, 'e': math.e,
    'floor': math.floor, 'ceil': math.ceil,
    'sinh': math.sinh, 'cosh': math.cosh, 'tanh': math.tanh,
    'pow': pow,
}


def safe_eval_math(expr: str, x: float) -> float:
    try:
        namespace = {**SAFE_MATH, 'x': x, '__builtins__': {}}
        return float(eval(expr, namespace))
    except Exception:
        return float('nan')



class FunctionPlotter:

    def __init__(self, width: int = 160, height: int = 80) -> None:
        self.width = width
        self.height = height
        self.functions: list[tuple[str, str]] = []
        self.x_min: float = -10
        self.x_max: float = 10
        self.y_min: float = -5
        self.y_max: float = 5
        self.show_axes = True
        self.show_grid = False

    def add_function(self, expr: str, label: str | None = None) -> None:
        self.functions.append((expr, label or expr))

    def clear_functions(self) -> None:
        self.functions = []

    def auto_range_y(self) -> None:
        all_y: list[float] = []
        for expr, _ in self.functions:
            for i in range(200):
                x = self.x_min + (self.x_max - self.x_min) * i / 200
                y = safe_eval_math(expr, x)
                if math.isfinite(y):
                    all_y.append(y)
        if all_y:
            margin = (max(all_y) - min(all_y)) * 0.1 + 0.5
            self.y_min = min(all_y) - margin
            self.y_max = max(all_y) + margin

    def render(self) -> str:
        if not self.functions:
            return "  No functions to plot. Use ADD <expression>."

        self.auto_range_y()

        if HAS_DRAWILLE:
            return self._render_drawille()
        return self._render_ascii()

    def _render_drawille(self) -> str:
        canvas = drawille.Canvas()

        if self.show_axes:
            if self.y_min <= 0 <= self.y_max:
                ay = int((0 - self.y_min) / (self.y_max - self.y_min) * self.height)
                ay = self.height - ay
                for px in range(0, self.width, 2):
                    canvas.set(px, ay)
            if self.x_min <= 0 <= self.x_max:
                ax = int((0 - self.x_min) / (self.x_max - self.x_min) * self.width)
                for py in range(0, self.height, 2):
                    canvas.set(ax, py)

        for expr, _ in self.functions:
            prev_px, prev_py = None, None
            for i in range(self.width * 2):
                x = self.x_min + (self.x_max - self.x_min) * i / (self.width * 2)
                y = safe_eval_math(expr, x)
                if not math.isfinite(y):
                    prev_px, prev_py = None, None
                    continue
                px = int(i / 2)
                py = int((y - self.y_min) / (self.y_max - self.y_min) * self.height)
                py = self.height - py
                if 0 <= px < self.width and 0 <= py < self.height:
                    canvas.set(px, py)
                    if prev_px is not None and prev_py is not None:
                        dx = px - prev_px
                        dy = py - prev_py
                        steps = max(abs(dx), abs(dy), 1)
                        for s in range(steps):
                            ix = int(prev_px + dx * s / steps)
                            iy = int(prev_py + dy * s / steps)
                            if 0 <= ix < self.width and 0 <= iy < self.height:
                                canvas.set(ix, iy)
                    prev_px, prev_py = px, py
                else:
                    prev_px, prev_py = None, None

        frame = canvas.frame()

        lines = frame.split('\n')
        header = f"  x: [{self.x_min:.1f}, {self.x_max:.1f}]  y: [{self.y_min:.1f}, {self.y_max:.1f}]"
        legend = "  Functions: " + " | ".join(f"{l}" for _, l in self.functions)
        return header + "\n" + str(frame) + "\n" + legend

    def _render_ascii(self) -> str:
        grid_w = self.width // 2
        grid_h = self.height // 4
        grid = [[' '] * grid_w for _ in range(grid_h)]

        if self.show_axes and self.y_min <= 0 <= self.y_max:
            ay = int((0 - self.y_min) / (self.y_max - self.y_min) * grid_h)
            ay = grid_h - 1 - ay
            if 0 <= ay < grid_h:
                for gx in range(grid_w):
                    grid[ay][gx] = '─'
        if self.show_axes and self.x_min <= 0 <= self.x_max:
            ax = int((0 - self.x_min) / (self.x_max - self.x_min) * grid_w)
            if 0 <= ax < grid_w:
                for gy in range(grid_h):
                    grid[gy][ax] = '│'

        chars = '·∘●'
        for fi, (expr, _) in enumerate(self.functions):
            ch = chars[fi % len(chars)]
            for i in range(grid_w * 2):
                x = self.x_min + (self.x_max - self.x_min) * i / (grid_w * 2)
                y = safe_eval_math(expr, x)
                if not math.isfinite(y):
                    continue
                gx = int(i / 2)
                gy = int((y - self.y_min) / (self.y_max - self.y_min) * grid_h)
                gy = grid_h - 1 - gy
                if 0 <= gx < grid_w and 0 <= gy < grid_h:
                    grid[gy][gx] = ch

        header = f"  x: [{self.x_min:.1f}, {self.x_max:.1f}]  y: [{self.y_min:.1f}, {self.y_max:.1f}]"
        body = '\n'.join(''.join(row) for row in grid)
        legend = "  Functions: " + " | ".join(f"{l}" for _, l in self.functions)
        return header + "\n" + body + "\n" + legend

    def get_status(self) -> dict[str, Any]:
        return {
            "functions": len(self.functions),
            "x_range": f"[{self.x_min:.1f}, {self.x_max:.1f}]",
            "y_range": f"[{self.y_min:.1f}, {self.y_max:.1f}]",
        }



class GradientDescent:

    def __init__(self, width: int = 160, height: int = 80) -> None:
        self.width = width
        self.height = height
        self.loss_expr = "0.5*x**4 - 3*x**2 + 0.5*x + 4"
        self.learning_rate = 0.01
        self.x = 3.0
        self.history: list[tuple[float, float]] = [(self.x, safe_eval_math(self.loss_expr, self.x))]
        self.steps = 0
        self.converged = False

    def set_loss(self, expr: str) -> None:
        self.loss_expr = expr
        self.reset()

    def reset(self, start_x: float | None = None) -> None:
        self.x = start_x if start_x is not None else random.uniform(-3, 3)
        self.history = [(self.x, safe_eval_math(self.loss_expr, self.x))]
        self.steps = 0
        self.converged = False

    def step(self) -> None:
        if self.converged:
            return
        h = 1e-5
        f_x = safe_eval_math(self.loss_expr, self.x)
        f_xh = safe_eval_math(self.loss_expr, self.x + h)
        grad = (f_xh - f_x) / h
        self.x -= self.learning_rate * grad
        new_y = safe_eval_math(self.loss_expr, self.x)
        self.history.append((self.x, new_y))
        self.steps += 1
        if len(self.history) > 500:
            self.history = self.history[-500:]
        if abs(grad) < 1e-6:
            self.converged = True

    def step_n(self, n: int = 50) -> None:
        for _ in range(n):
            self.step()

    def render(self) -> str:
        plotter = FunctionPlotter(self.width, self.height)
        plotter.add_function(self.loss_expr, "Loss surface")
        plotter.x_min = -4
        plotter.x_max = 4
        plotter.auto_range_y()

        if HAS_DRAWILLE:
            canvas = drawille.Canvas()

            for i in range(plotter.width * 2):
                x = plotter.x_min + (plotter.x_max - plotter.x_min) * i / (plotter.width * 2)
                y = safe_eval_math(self.loss_expr, x)
                if not math.isfinite(y):
                    continue
                px = int(i / 2)
                py = int((y - plotter.y_min) / (plotter.y_max - plotter.y_min) * plotter.height)
                py = plotter.height - py
                if 0 <= px < plotter.width and 0 <= py < plotter.height:
                    canvas.set(px, py)

            for hx, hy in self.history:
                if not math.isfinite(hy):
                    continue
                px = int((hx - plotter.x_min) / (plotter.x_max - plotter.x_min) * plotter.width)
                py = int((hy - plotter.y_min) / (plotter.y_max - plotter.y_min) * plotter.height)
                py = plotter.height - py
                if 0 <= px < plotter.width and 0 <= py < plotter.height:
                    for dx in range(-2, 3):
                        for dy in range(-2, 3):
                            if dx * dx + dy * dy <= 4:
                                canvas.set(max(0, px + dx), max(0, py + dy))

            frame = canvas.frame()
            current_loss = safe_eval_math(self.loss_expr, self.x)
            info = (f"  Step: {self.steps}  x={self.x:.4f}  loss={current_loss:.4f}  "
                    f"lr={self.learning_rate}  {'CONVERGED' if self.converged else 'DESCENDING'}")
            return info + "\n" + str(frame)
        else:
            return plotter.render() + f"\n  Step: {self.steps}  x={self.x:.4f}"

    def get_status(self) -> dict[str, Any]:
        current_loss = safe_eval_math(self.loss_expr, self.x)
        return {
            "step": self.steps,
            "x": f"{self.x:.6f}",
            "loss": f"{current_loss:.6f}",
            "lr": self.learning_rate,
            "converged": self.converged,
        }



class MandelbrotRenderer:

    def __init__(self, width: int = 160, height: int = 80) -> None:
        self.width = width
        self.height = height
        self.cx = -0.5
        self.cy = 0.0
        self.zoom = 1.5
        self.max_iter = 100

    def render(self) -> str:
        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            for px in range(self.width):
                for py in range(self.height):
                    x0 = self.cx + (px - self.width / 2) / (self.width / 2) * self.zoom
                    y0 = self.cy + (py - self.height / 2) / (self.height / 2) * self.zoom * (self.height / self.width)
                    x, y = 0.0, 0.0
                    iteration = 0
                    while x * x + y * y <= 4 and iteration < self.max_iter:
                        x, y = x * x - y * y + x0, 2 * x * y + y0
                        iteration += 1
                    if iteration == self.max_iter:
                        canvas.set(px, py)
            frame = canvas.frame()
            info = f"  Center: ({self.cx:.4f}, {self.cy:.4f})  Zoom: {self.zoom:.4f}  Iterations: {self.max_iter}"
            return info + "\n" + str(frame)
        else:
            grid_w = self.width // 2
            grid_h = self.height // 4
            chars = ' .:-=+*#%@█'
            lines = []
            for gy in range(grid_h):
                line = []
                for gx in range(grid_w):
                    x0 = self.cx + (gx - grid_w / 2) / (grid_w / 2) * self.zoom
                    y0 = self.cy + (gy - grid_h / 2) / (grid_h / 2) * self.zoom
                    x, y = 0.0, 0.0
                    it = 0
                    while x * x + y * y <= 4 and it < self.max_iter:
                        x, y = x * x - y * y + x0, 2 * x * y + y0
                        it += 1
                    ci = int((it / self.max_iter) * (len(chars) - 1))
                    line.append(chars[ci])
                lines.append(''.join(line))
            return '\n'.join(lines)

    def zoom_in(self, factor: float = 0.5) -> None:
        self.zoom *= factor

    def zoom_out(self, factor: float = 2.0) -> None:
        self.zoom *= factor

    def move(self, dx: float, dy: float) -> None:
        self.cx += dx * self.zoom * 0.2
        self.cy += dy * self.zoom * 0.2

    def get_status(self) -> dict[str, Any]:
        return {
            "center": f"({self.cx:.6f}, {self.cy:.6f})",
            "zoom": f"{self.zoom:.6f}",
            "max_iter": self.max_iter,
        }



class DistributionVisualizer:

    def __init__(self, width: int = 160, height: int = 40) -> None:
        self.width = width
        self.height = height
        self.samples: list[float] = []
        self.dist_type = "normal"
        self.params: dict[str, Any] = {"mean": 0, "std": 1}
        self.bins = 50

    def set_distribution(self, dist_type: str, **params: Any) -> None:
        self.dist_type = dist_type
        self.params = params
        self.samples = []

    def sample(self, n: int = 500) -> None:
        for _ in range(n):
            s: float
            if self.dist_type == "normal":
                s = random.gauss(self.params.get("mean", 0), self.params.get("std", 1))
            elif self.dist_type == "uniform":
                s = random.uniform(self.params.get("low", 0), self.params.get("high", 1))
            elif self.dist_type == "exponential":
                s = random.expovariate(1.0 / self.params.get("mean", 1))
            elif self.dist_type == "poisson":
                lam = self.params.get("lambda", 5)
                L = math.exp(-lam)
                k = 0
                p: float = 1
                while p > L:
                    k += 1
                    p *= random.random()
                s = k - 1
            elif self.dist_type == "binomial":
                n_trials = self.params.get("n", 10)
                p_success = self.params.get("p", 0.5)
                s = sum(1 for _ in range(n_trials) if random.random() < p_success)
            else:
                s = random.gauss(0, 1)
            self.samples.append(s)

    def render(self) -> str:
        if not self.samples:
            return "  No samples. Use SAMPLE to generate data."

        min_s = min(self.samples)
        max_s = max(self.samples)
        if min_s == max_s:
            max_s = min_s + 1
        bin_width = (max_s - min_s) / self.bins
        counts = [0] * self.bins
        for s in self.samples:
            b = int((s - min_s) / bin_width)
            b = min(b, self.bins - 1)
            counts[b] += 1
        max_count = max(counts) if counts else 1

        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            bar_w = self.width // self.bins
            for i, c in enumerate(counts):
                bar_h = int((c / max_count) * self.height * 0.9)
                x_start = i * bar_w
                for dx in range(max(1, bar_w - 1)):
                    for dy in range(bar_h):
                        canvas.set(x_start + dx, self.height - dy)
            frame = canvas.frame()
        else:
            grid_h = self.height // 4
            lines = []
            bar_w = max(1, (self.width // 2) // self.bins)
            for row in range(grid_h):
                threshold = (grid_h - row) / grid_h
                line = []
                for i, c in enumerate(counts):
                    ratio = c / max_count
                    ch = '█' if ratio >= threshold else ' '
                    line.append(ch * bar_w)
                lines.append(''.join(line))
            frame = '\n'.join(lines)

        mean = sum(self.samples) / len(self.samples)
        var = sum((s - mean) ** 2 for s in self.samples) / len(self.samples)
        std = math.sqrt(var)

        info = (f"  Distribution: {self.dist_type}  Params: {self.params}\n"
                f"  Samples: {len(self.samples)}  Mean: {mean:.4f}  Std: {std:.4f}\n"
                f"  Range: [{min_s:.4f}, {max_s:.4f}]")
        return info + "\n" + str(frame)

    def reset(self) -> None:
        self.samples = []

    def get_status(self) -> dict[str, Any]:
        mean = sum(self.samples) / len(self.samples) if self.samples else 0
        return {
            "distribution": self.dist_type,
            "params": self.params,
            "samples": len(self.samples),
            "mean": f"{mean:.4f}",
        }



MATH_SIMULATIONS = {
    "plot": {
        "name": "Function Plotter",
        "description": "Plot any f(x) in terminal — sin, cos, polynomials, etc.",
        "class": FunctionPlotter,
    },
    "gradient": {
        "name": "Gradient Descent",
        "description": "Watch optimization descend a loss surface in real-time",
        "class": GradientDescent,
    },
    "mandelbrot": {
        "name": "Mandelbrot Set",
        "description": "Explore fractals with zoom and pan",
        "class": MandelbrotRenderer,
    },
    "distribution": {
        "name": "Probability Distributions",
        "description": "Sample and visualize normal, uniform, exponential, Poisson, binomial",
        "class": DistributionVisualizer,
    },
}
