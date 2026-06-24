
from __future__ import annotations

import math
import random
import os
import sys
import time
from typing import Any, Sequence

try:
    import drawille
    HAS_DRAWILLE = True
except ImportError:
    HAS_DRAWILLE = False


def get_terminal_size() -> tuple[int, int]:
    try:
        cols, rows = os.get_terminal_size()
        return cols, rows
    except OSError:
        return 80, 24



class NeuralNet:

    def __init__(self, layers: Sequence[int] = (2, 4, 1)) -> None:
        self.layers = layers
        self.weights: list[list[list[float]]] = []
        self.biases: list[list[float]] = []
        self.activations: list[list[float]] = []
        self.learning_rate = 0.5
        self.epoch = 0
        self.loss_history: list[float] = []

        for i in range(len(layers) - 1):
            w = [[random.gauss(0, 0.5) for _ in range(layers[i])] for _ in range(layers[i + 1])]
            b = [random.gauss(0, 0.1) for _ in range(layers[i + 1])]
            self.weights.append(w)
            self.biases.append(b)

    def sigmoid(self, x: float) -> float:
        try:
            return 1.0 / (1.0 + math.exp(-max(-500, min(500, x))))
        except OverflowError:
            return 0.0 if x < 0 else 1.0

    def sigmoid_deriv(self, x: float) -> float:
        s = self.sigmoid(x)
        return s * (1 - s)

    def forward(self, inputs: Sequence[float]) -> list[float]:
        self.activations = [list(inputs)]
        current = list(inputs)
        for w, b in zip(self.weights, self.biases):
            next_layer = []
            for j in range(len(w)):
                total = b[j]
                for k in range(len(current)):
                    total += w[j][k] * current[k]
                next_layer.append(self.sigmoid(total))
            self.activations.append(next_layer)
            current = next_layer
        return current

    def train_step(self, inputs: Sequence[float], targets: Sequence[float]) -> float:
        output = self.forward(inputs)

        output_errors = [targets[i] - output[i] for i in range(len(output))]
        loss = sum(e ** 2 for e in output_errors) / len(output_errors)

        layer_errors: list[list[float]] = [output_errors]
        for l in range(len(self.weights) - 1, 0, -1):
            errors: list[float] = []
            for j in range(len(self.weights[l][0])):
                error = 0.0
                for k in range(len(self.weights[l])):
                    error += layer_errors[-1][k] * self.weights[l][k][j]
                errors.append(error)
            layer_errors.append(errors)
        layer_errors.reverse()

        for l in range(len(self.weights)):
            for j in range(len(self.weights[l])):
                for k in range(len(self.weights[l][j])):
                    activation = self.activations[l][k]
                    output_val = self.activations[l + 1][j]
                    gradient = layer_errors[l][j] * output_val * (1 - output_val) * activation
                    self.weights[l][j][k] += self.learning_rate * gradient
                output_val = self.activations[l + 1][j]
                self.biases[l][j] += self.learning_rate * layer_errors[l][j] * output_val * (1 - output_val)

        return loss

    def train_xor(self, epochs: int = 1) -> float:
        xor_data = [
            ([0, 0], [0]),
            ([0, 1], [1]),
            ([1, 0], [1]),
            ([1, 1], [0]),
        ]
        total_loss = 0.0
        for _ in range(epochs):
            epoch_loss = 0.0
            random.shuffle(xor_data)
            for inputs, targets in xor_data:
                loss = self.train_step(inputs, targets)
                epoch_loss += loss
            total_loss = epoch_loss / len(xor_data)
            self.loss_history.append(total_loss)
            self.epoch += 1
        return total_loss

    def train_classification(
        self,
        data: list[tuple[list[float], list[float]]],
        epochs: int = 1,
    ) -> float:
        total_loss = 0.0
        for _ in range(epochs):
            epoch_loss = 0.0
            random.shuffle(data)
            for inputs, targets in data:
                loss = self.train_step(inputs, targets)
                epoch_loss += loss
            total_loss = epoch_loss / len(data)
            self.loss_history.append(total_loss)
            self.epoch += 1
        return total_loss

    def predict(self, inputs: Sequence[float]) -> list[float]:
        return self.forward(inputs)

    def render_network(self) -> str:
        max_neurons = max(self.layers)
        layer_strs = []

        for li, n_neurons in enumerate(self.layers):
            col = []
            padding = (max_neurons - n_neurons) // 2
            for _ in range(padding):
                col.append("      ")
            for ni in range(n_neurons):
                if self.activations and li < len(self.activations):
                    val = self.activations[li][ni]
                    if val > 0.8:
                        col.append(f" [██{val:.2f}]")
                    elif val > 0.5:
                        col.append(f" [▓▓{val:.2f}]")
                    elif val > 0.2:
                        col.append(f" [░░{val:.2f}]")
                    else:
                        col.append(f" [  {val:.2f}]")
                else:
                    col.append(" [  ○  ]")
            layer_strs.append(col)

        lines = []
        labels = []
        for li in range(len(self.layers)):
            if li == 0:
                labels.append("Input")
            elif li == len(self.layers) - 1:
                labels.append("Output")
            else:
                labels.append(f"Hidden {li}")

        lines.append("  " + "    →    ".join(f"{labels[i]:^10}" for i in range(len(self.layers))))
        lines.append("  " + "    →    ".join(f"  n={self.layers[i]:<4}  " for i in range(len(self.layers))))
        lines.append("")

        max_rows = max(len(col) for col in layer_strs)
        for row in range(max_rows):
            parts = []
            for col in layer_strs:
                if row < len(col):
                    parts.append(col[row])
                else:
                    parts.append("        ")
            lines.append("  " + "  →  ".join(parts))

        return '\n'.join(lines)

    def render_loss_curve(self, width: int = 120, height: int = 30) -> str:
        if not self.loss_history:
            return "  No training data yet."

        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            n = len(self.loss_history)
            max_loss = max(self.loss_history) if self.loss_history else 1
            min_loss = min(self.loss_history)
            if max_loss == min_loss:
                max_loss = min_loss + 1

            for i, loss in enumerate(self.loss_history):
                px = int(i / max(n - 1, 1) * (width - 1))
                py = int((loss - min_loss) / (max_loss - min_loss) * (height - 1))
                py = height - 1 - py
                canvas.set(px, py)
                if py + 1 < height:
                    canvas.set(px, py + 1)

            frame: str = canvas.frame()
            info = f"  Epoch: {self.epoch}  Loss: {self.loss_history[-1]:.6f}  Min: {min_loss:.6f}"
            return info + "\n" + frame
        else:
            lines = [f"  Epoch: {self.epoch}  Loss: {self.loss_history[-1]:.6f}"]
            n = len(self.loss_history)
            max_loss = max(self.loss_history)
            min_loss = min(self.loss_history)
            if max_loss == min_loss:
                max_loss = min_loss + 1
            spark_chars = '▁▂▃▄▅▆▇█'
            step = max(1, n // 60)
            sparkline = ""
            for i in range(0, n, step):
                ratio = (self.loss_history[i] - min_loss) / (max_loss - min_loss)
                ci = int(ratio * (len(spark_chars) - 1))
                sparkline += spark_chars[ci]
            lines.append("  " + sparkline)
            return '\n'.join(lines)

    def render_decision_boundary(
        self,
        width: int = 120,
        height: int = 60,
        data: list[tuple[list[float], list[float]]] | None = None,
    ) -> str:
        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            for px in range(width):
                for py in range(height):
                    x = px / width * 2 - 0.5
                    y = py / height * 2 - 0.5
                    out = self.forward([x, y])
                    if 0.4 < out[0] < 0.6:
                        canvas.set(px, py)

            if data:
                for inputs, targets in data:
                    px = int((inputs[0] + 0.5) / 2 * width)
                    py = int((inputs[1] + 0.5) / 2 * height)
                    if 0 <= px < width and 0 <= py < height:
                        r = 3 if targets[0] > 0.5 else 2
                        for dx in range(-r, r + 1):
                            for dy in range(-r, r + 1):
                                if dx * dx + dy * dy <= r * r:
                                    canvas.set(max(0, px + dx), max(0, py + dy))

            frame: str = canvas.frame()
            return frame
        else:
            return "  Decision boundary requires drawille. Install: pip install drawille"

    def get_status(self) -> dict[str, Any]:
        return {
            "architecture": " → ".join(str(n) for n in self.layers),
            "epoch": self.epoch,
            "loss": f"{self.loss_history[-1]:.6f}" if self.loss_history else "N/A",
            "learning_rate": self.learning_rate,
            "parameters": sum(
                len(w) * len(w[0]) + len(b)
                for w, b in zip(self.weights, self.biases)
            ),
        }



class KMeansClustering:

    def __init__(self, width: int = 160, height: int = 80, k: int = 3, n_points: int = 150) -> None:
        self.width = width
        self.height = height
        self.k = k
        self.points: list[tuple[float, float]] = []
        self.centroids: list[list[float]] = []
        self.assignments: list[int] = []
        self.iteration = 0
        self.converged = False
        self._generate_data(n_points)
        self._init_centroids()

    def _generate_data(self, n: int) -> None:
        self.points = []
        centers = [(random.uniform(0.2, 0.8), random.uniform(0.2, 0.8)) for _ in range(self.k)]
        for _ in range(n):
            c = random.choice(centers)
            self.points.append((
                c[0] + random.gauss(0, 0.08),
                c[1] + random.gauss(0, 0.08),
            ))

    def _init_centroids(self) -> None:
        sampled = random.sample(self.points, min(self.k, len(self.points)))
        self.centroids = [list(c) for c in sampled]
        self.assignments = [0] * len(self.points)
        self.iteration = 0
        self.converged = False

    def step(self) -> None:
        if self.converged:
            return

        old_assignments = list(self.assignments)
        for i, (px, py) in enumerate(self.points):
            min_dist = float('inf')
            min_k = 0
            for ki, (cx, cy) in enumerate(self.centroids):
                d = (px - cx) ** 2 + (py - cy) ** 2
                if d < min_dist:
                    min_dist = d
                    min_k = ki
            self.assignments[i] = min_k

        for ki in range(self.k):
            members = [(px, py) for (px, py), a in zip(self.points, self.assignments) if a == ki]
            if members:
                self.centroids[ki][0] = sum(x for x, y in members) / len(members)
                self.centroids[ki][1] = sum(y for x, y in members) / len(members)

        self.iteration += 1
        if self.assignments == old_assignments:
            self.converged = True

    def render(self) -> str:
        if HAS_DRAWILLE:
            canvas = drawille.Canvas()
            cluster_chars = '●◆■▲★'

            for (px, py), a in zip(self.points, self.assignments):
                ix = int(px * self.width)
                iy = int(py * self.height)
                if 0 <= ix < self.width and 0 <= iy < self.height:
                    canvas.set(ix, iy)

            for ki, (cx, cy) in enumerate(self.centroids):
                ix = int(cx * self.width)
                iy = int(cy * self.height)
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        if abs(dx) + abs(dy) <= 4:
                            canvas.set(max(0, ix + dx), max(0, iy + dy))
                for d in range(-4, 5):
                    canvas.set(max(0, ix + d), max(0, iy))
                    canvas.set(max(0, ix), max(0, iy + d))

            frame: str = canvas.frame()
            info = (f"  K={self.k}  Iteration: {self.iteration}  "
                    f"Points: {len(self.points)}  "
                    f"{'CONVERGED' if self.converged else 'ITERATING'}")
            return info + "\n" + frame
        else:
            grid_w = self.width // 2
            grid_h = self.height // 4
            grid = [[' '] * grid_w for _ in range(grid_h)]
            chars = '·∘•●◉'
            for (px, py), a in zip(self.points, self.assignments):
                gx = int(px * grid_w)
                gy = int(py * grid_h)
                if 0 <= gx < grid_w and 0 <= gy < grid_h:
                    grid[gy][gx] = chars[a % len(chars)]
            for ki, (cx, cy) in enumerate(self.centroids):
                gx = int(cx * grid_w)
                gy = int(cy * grid_h)
                if 0 <= gx < grid_w and 0 <= gy < grid_h:
                    grid[gy][gx] = '⊕'
            return '\n'.join(''.join(row) for row in grid)

    def reset(self) -> None:
        self._init_centroids()

    def get_status(self) -> dict[str, Any]:
        return {
            "k": self.k,
            "iteration": self.iteration,
            "points": len(self.points),
            "converged": self.converged,
        }



class Perceptron:

    def __init__(self, width: int = 160, height: int = 80) -> None:
        self.width = width
        self.height = height
        self.w1 = random.gauss(0, 0.5)
        self.w2 = random.gauss(0, 0.5)
        self.bias = random.gauss(0, 0.1)
        self.learning_rate = 0.1
        self.epoch = 0
        self.accuracy_history: list[float] = []
        self.data: list[tuple[list[float], int]] = []
        self._generate_data()

    def _generate_data(self, n: int = 80) -> None:
        self.data = []
        for _ in range(n):
            x1 = random.uniform(-1, 1)
            x2 = random.uniform(-1, 1)
            label = 1 if (x1 + x2 > 0.1) else 0
            if random.random() < 0.05:
                label = 1 - label
            self.data.append(([x1, x2], label))

    def predict(self, x1: float, x2: float) -> int:
        total = self.w1 * x1 + self.w2 * x2 + self.bias
        return 1 if total > 0 else 0

    def train_epoch(self) -> float:
        correct = 0
        random.shuffle(self.data)
        for inputs, label in self.data:
            prediction = self.predict(inputs[0], inputs[1])
            error = label - prediction
            self.w1 += self.learning_rate * error * inputs[0]
            self.w2 += self.learning_rate * error * inputs[1]
            self.bias += self.learning_rate * error
            if prediction == label:
                correct += 1
        accuracy = correct / len(self.data)
        self.accuracy_history.append(accuracy)
        self.epoch += 1
        return accuracy

    def render(self) -> str:
        if HAS_DRAWILLE:
            canvas = drawille.Canvas()

            for px in range(self.width):
                x1 = (px / self.width) * 2 - 1
                if abs(self.w2) > 1e-6:
                    x2 = -(self.w1 * x1 + self.bias) / self.w2
                    py = int((x2 + 1) / 2 * self.height)
                    if 0 <= py < self.height:
                        canvas.set(px, py)

            for inputs, label in self.data:
                px = int((inputs[0] + 1) / 2 * self.width)
                py = int((inputs[1] + 1) / 2 * self.height)
                r = 2 if label == 1 else 1
                if 0 <= px < self.width and 0 <= py < self.height:
                    for dx in range(-r, r + 1):
                        for dy in range(-r, r + 1):
                            if dx * dx + dy * dy <= r * r:
                                canvas.set(max(0, px + dx), max(0, py + dy))

            frame: str = canvas.frame()
            acc = self.accuracy_history[-1] if self.accuracy_history else 0
            info = (f"  Epoch: {self.epoch}  Accuracy: {acc:.1%}  "
                    f"w1={self.w1:.3f}  w2={self.w2:.3f}  b={self.bias:.3f}")
            return info + "\n" + frame
        else:
            acc = self.accuracy_history[-1] if self.accuracy_history else 0
            return f"  Perceptron — Epoch: {self.epoch}  Accuracy: {acc:.1%}"

    def get_status(self) -> dict[str, Any]:
        return {
            "epoch": self.epoch,
            "accuracy": f"{self.accuracy_history[-1]:.1%}" if self.accuracy_history else "N/A",
            "weights": f"[{self.w1:.4f}, {self.w2:.4f}]",
            "bias": f"{self.bias:.4f}",
        }



ML_SIMULATIONS = {
    "neuralnet": {
        "name": "Neural Network Trainer",
        "description": "Train a feedforward net on XOR — watch it learn in real-time",
        "class": NeuralNet,
    },
    "perceptron": {
        "name": "Perceptron",
        "description": "Single neuron learning a decision boundary",
        "class": Perceptron,
    },
    "kmeans": {
        "name": "K-Means Clustering",
        "description": "Watch centroids converge on clusters step by step",
        "class": KMeansClustering,
    },
}
