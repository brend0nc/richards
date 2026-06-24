
from __future__ import annotations

import math
import time
import os
import sys
import random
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


class Particle:

    def __init__(self, x: float, y: float, vx: float = 0, vy: float = 0, mass: float = 1.0, hue: int = 0) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.mass = mass
        self.hue = hue
        self.trail: list[tuple[float, float]] = []
        self.alive = True


class NBodySimulation:

    def __init__(self, width: int = 160, height: int = 80, particle_count: int = 40) -> None:
        self.width = width
        self.height = height
        self.particles: list[Particle] = []
        self.gravity = 1.0
        self.dark_energy = 0.3
        self.speed = 1.0
        self.show_trails = True
        self.paused = False
        self.age: float = 0
        self.frame = 0
        self._init_particles(particle_count)

    def _init_particles(self, count: int) -> None:
        cx, cy = self.width / 2, self.height / 2
        self.particles = []
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            dist = random.uniform(10, min(cx, cy) * 0.8)
            mass = random.uniform(0.5, 3.0)
            speed = random.uniform(0.1, 0.5)
            self.particles.append(Particle(
                x=cx + math.cos(angle) * dist,
                y=cy + math.sin(angle) * dist,
                vx=math.sin(angle) * speed,
                vy=-math.cos(angle) * speed,
                mass=mass,
            ))

    def step(self) -> None:
        if self.paused:
            return
        cx, cy = self.width / 2, self.height / 2
        particles = self.particles
        for i, p in enumerate(particles):
            dx = cx - p.x
            dy = cy - p.y
            dist = math.sqrt(dx * dx + dy * dy) + 1
            g_force = (self.gravity * 0.4 * p.mass) / (dist * 0.5 + 10)
            p.vx += (dx / dist) * g_force * self.speed
            p.vy += (dy / dist) * g_force * self.speed
            de_force = (self.dark_energy * 0.15) / (dist * 0.01 + 1)
            p.vx -= (dx / dist) * de_force * self.speed
            p.vy -= (dy / dist) * de_force * self.speed
            for j in range(i + 1, len(particles)):
                q = particles[j]
                ddx = q.x - p.x
                ddy = q.y - p.y
                d2 = ddx * ddx + ddy * ddy + 50
                if d2 < 10000:
                    f = (self.gravity * 0.02 * p.mass * q.mass) / d2
                    d = math.sqrt(d2)
                    p.vx += (ddx / d) * f * self.speed
                    p.vy += (ddy / d) * f * self.speed
                    q.vx -= (ddx / d) * f * self.speed
                    q.vy -= (ddy / d) * f * self.speed
            p.vx *= 0.999
            p.vy *= 0.999
            p.x += p.vx * self.speed
            p.y += p.vy * self.speed
            if p.x < 0: p.x = self.width
            if p.x > self.width: p.x = 0
            if p.y < 0: p.y = self.height
            if p.y > self.height: p.y = 0
            p.trail.append((p.x, p.y))
            if len(p.trail) > 15:
                p.trail.pop(0)

        self.age += 0.001 * self.speed
        self.frame += 1

    def render(self) -> str:
        if HAS_DRAWILLE:
            return self._render_drawille()
        else:
            return self._render_ascii()

    def _render_drawille(self) -> str:
        canvas = drawille.Canvas()
        if self.show_trails:
            for p in self.particles:
                for tx, ty in p.trail:
                    ix, iy = int(tx), int(ty)
                    if 0 <= ix < self.width and 0 <= iy < self.height:
                        canvas.set(ix, iy)
        for p in self.particles:
            ix, iy = int(p.x), int(p.y)
            r = max(1, int(p.mass))
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r:
                        px, py = ix + dx, iy + dy
                        if 0 <= px < self.width and 0 <= py < self.height:
                            canvas.set(px, py)
        return canvas.frame()  # type: ignore[no-any-return]

    def _render_ascii(self) -> str:
        grid_w = self.width // 2
        grid_h = self.height // 4
        grid = [[' '] * grid_w for _ in range(grid_h)]
        chars = ['.', '·', '•', '●', '◉']
        for p in self.particles:
            gx = int(p.x / 2)
            gy = int(p.y / 4)
            if 0 <= gx < grid_w and 0 <= gy < grid_h:
                ci = min(len(chars) - 1, int(p.mass))
                grid[gy][gx] = chars[ci]
        return '\n'.join(''.join(row) for row in grid)

    def get_status(self) -> dict[str, Any]:
        age = self.age
        if age < 1:
            age_str = f"{age * 1000:.0f} Million Years"
        else:
            age_str = f"{age:.2f} Billion Years"
        return {
            "age": age_str,
            "particles": len(self.particles),
            "gravity": f"{self.gravity:.2f}",
            "dark_energy": f"{self.dark_energy:.2f}",
            "speed": f"×{self.speed:.1f}",
            "paused": self.paused,
        }


class DoubleSlit:

    def __init__(self, width: int = 160, height: int = 60) -> None:
        self.width = width
        self.height = height
        self.detecting = False
        self.screen_hits: list[tuple[float, int]] = []
        self.slit_x = width // 2
        self.slit_y1 = height // 2 - 6
        self.slit_y2 = height // 2 + 6
        self.screen_x = width - 10
        self.particle_count = 0

    def fire_particles(self, count: int = 50) -> None:
        for _ in range(count):
            if self.detecting:
                slit = random.choice([1, 2])
                center = self.slit_y1 if slit == 1 else self.slit_y2
                y = center + random.gauss(0, 4)
            else:
                y = self._interference_y()
            y = max(2, min(self.height - 2, y))
            self.screen_hits.append((y, 1 if y < self.height / 2 else 2))
            self.particle_count += 1

    def _interference_y(self) -> float:
        wavelength = 12
        while True:
            y = random.uniform(2, self.height - 2)
            dy1 = y - self.slit_y1
            dy2 = y - self.slit_y2
            dist1 = math.sqrt((self.screen_x - self.slit_x) ** 2 + dy1 ** 2)
            dist2 = math.sqrt((self.screen_x - self.slit_x) ** 2 + dy2 ** 2)
            phase = ((dist1 - dist2) / wavelength) * math.pi * 2
            intensity = math.cos(phase / 2) ** 2
            if random.random() < intensity:
                return y + random.gauss(0, 0.5)

    def render(self) -> str:
        if HAS_DRAWILLE:
            return self._render_drawille()
        return self._render_ascii()

    def _render_drawille(self) -> str:
        canvas = drawille.Canvas()
        for y in range(self.height):
            if not (self.slit_y1 - 2 <= y <= self.slit_y1 + 2) and \
               not (self.slit_y2 - 2 <= y <= self.slit_y2 + 2):
                canvas.set(self.slit_x, y)
                canvas.set(self.slit_x + 1, y)
        for y in range(self.height):
            canvas.set(self.screen_x, y)
        for hy, _ in self.screen_hits:
            iy = int(hy)
            if 0 <= iy < self.height:
                canvas.set(self.screen_x + 2, iy)
                canvas.set(self.screen_x + 3, iy)
        cy = self.height // 2
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dx * dx + dy * dy <= 4:
                    canvas.set(4 + dx, cy + dy)
        return canvas.frame()  # type: ignore[no-any-return]

    def _render_ascii(self) -> str:
        grid_w = self.width // 2
        grid_h = self.height // 4
        grid = [[' '] * grid_w for _ in range(grid_h)]
        bx = self.slit_x // 2
        sy1 = self.slit_y1 // 4
        sy2 = self.slit_y2 // 4
        for gy in range(grid_h):
            if abs(gy - sy1) > 1 and abs(gy - sy2) > 1:
                if 0 <= bx < grid_w:
                    grid[gy][bx] = '│'
        sx = self.screen_x // 2
        for gy in range(grid_h):
            if 0 <= sx < grid_w:
                grid[gy][sx] = '│'
        bins = [0] * grid_h
        for hy, _ in self.screen_hits:
            b = int(hy / 4)
            if 0 <= b < grid_h:
                bins[b] += 1
        max_bin = max(bins) if bins else 1
        for gy in range(grid_h):
            bar_len = int((bins[gy] / max(max_bin, 1)) * 8)
            for dx in range(bar_len):
                x = sx + 1 + dx
                if 0 <= x < grid_w:
                    grid[gy][x] = '█'
        cy = grid_h // 2
        if 0 <= cy < grid_h:
            grid[cy][1] = '◉'
        return '\n'.join(''.join(row) for row in grid)

    def get_status(self) -> dict[str, Any]:
        return {
            "detecting": self.detecting,
            "particles": self.particle_count,
            "mode": "PARTICLE (classical)" if self.detecting else "WAVE (quantum)",
        }

    def reset(self) -> None:
        self.screen_hits = []
        self.particle_count = 0


class WaveSimulation:

    def __init__(self, width: int = 160, height: int = 40, points: int = 200) -> None:
        self.width = width
        self.height = height
        self.n = points
        self.y = [0.0] * self.n
        self.vy = [0.0] * self.n
        self.damping = 0.999
        self.wave_speed = 0.5
        self.paused = False
        mid = self.n // 2
        for i in range(self.n):
            dist = abs(i - mid)
            if dist < 15:
                self.y[i] = math.cos(dist / 15 * math.pi / 2) * (height / 3)

    def step(self) -> None:
        if self.paused:
            return
        new_y = [0.0] * self.n
        for i in range(1, self.n - 1):
            force = self.wave_speed * (self.y[i - 1] + self.y[i + 1] - 2 * self.y[i])
            self.vy[i] += force
            self.vy[i] *= self.damping
        for i in range(self.n):
            new_y[i] = self.y[i] + self.vy[i]
        self.y = new_y

    def add_pulse(self, position: int | None = None, amplitude: float | None = None) -> None:
        if position is None:
            position = random.randint(10, self.n - 10)
        if amplitude is None:
            amplitude = self.height / 3
        for i in range(self.n):
            dist = abs(i - position)
            if dist < 10:
                self.y[i] += math.cos(dist / 10 * math.pi / 2) * amplitude

    def render(self) -> str:
        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            cy = self.height / 2
            for i in range(self.n):
                x = int(i * self.width / self.n)
                y = int(cy - self.y[i])
                y = max(0, min(self.height - 1, y))
                canvas.set(x, y)
                if 0 <= y - 1:
                    canvas.set(x, y - 1)
            for x in range(0, self.width, 4):
                canvas.set(x, int(cy))
            return canvas.frame()  # type: ignore[no-any-return]
        else:
            grid_w = self.width // 2
            grid_h = self.height // 4
            grid = [[' '] * grid_w for _ in range(grid_h)]
            cy = grid_h / 2
            for i in range(self.n):
                gx = int(i * grid_w / self.n)
                gy = int(cy - self.y[i] / 4)
                gy = max(0, min(grid_h - 1, gy))
                if 0 <= gx < grid_w:
                    grid[gy][gx] = '~'
            return '\n'.join(''.join(row) for row in grid)


SIMULATIONS = {
    "nbody": {
        "name": "N-Body Gravitational Simulation",
        "description": "Cosmic particle dynamics with gravity and dark energy",
        "class": NBodySimulation,
    },
    "doubleslit": {
        "name": "Double-Slit Experiment",
        "description": "Wave-particle duality demonstration",
        "class": DoubleSlit,
    },
    "wave": {
        "name": "Wave Propagation",
        "description": "1D wave equation with interference",
        "class": WaveSimulation,
    },
}
