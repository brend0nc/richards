from __future__ import annotations

import math

REQUEST_RETENTION: float = 0.9

DEFAULT_PARAMS: tuple[float, ...] = (
    0.4072, 1.1829, 3.1262, 15.4722,
    7.2102, 0.5316, 1.0651, 0.0234,
    1.616, 0.1544, 1.0824, 1.9813,
    0.0953, 0.2975, 2.2042, 0.2407,
    2.9466,
)

_DECAY: float = -0.5
_FACTOR: float = 19.0 / 81.0

_MIN_DIFFICULTY: float = 1.0
_MAX_DIFFICULTY: float = 10.0
_MIN_STABILITY: float = 0.01


def retrievability(stability: float, elapsed_days: float) -> float:
    t = max(0.0, elapsed_days)
    return float((1.0 + _FACTOR * t / stability) ** _DECAY)


def _interval(stability: float, request_retention: float) -> int:
    raw = (stability / _FACTOR) * (request_retention ** (1.0 / _DECAY) - 1.0)
    return max(1, int(round(raw)))


def _clamp_difficulty(difficulty: float) -> float:
    return min(max(difficulty, _MIN_DIFFICULTY), _MAX_DIFFICULTY)


def _initial_difficulty(rating: int, params: tuple[float, ...]) -> float:
    return _clamp_difficulty(params[4] - math.exp(params[5] * (rating - 1)) + 1.0)


def _next_difficulty(difficulty: float, rating: int, params: tuple[float, ...]) -> float:
    delta = -params[6] * (rating - 3)
    damped = difficulty + delta * (10.0 - difficulty) / 9.0
    target = _initial_difficulty(4, params)
    reverted = params[7] * target + (1.0 - params[7]) * damped
    return _clamp_difficulty(reverted)


def _stability_after_recall(
    difficulty: float,
    stability: float,
    recall: float,
    rating: int,
    params: tuple[float, ...],
) -> float:
    hard_penalty = params[15] if rating == 2 else 1.0
    easy_bonus = params[16] if rating == 4 else 1.0
    growth = (
        math.exp(params[8])
        * (11.0 - difficulty)
        * (stability ** -params[9])
        * (math.exp((1.0 - recall) * params[10]) - 1.0)
        * hard_penalty
        * easy_bonus
    )
    return float(stability * (1.0 + growth))


def _stability_after_lapse(
    difficulty: float,
    stability: float,
    recall: float,
    params: tuple[float, ...],
) -> float:
    return float(
        params[11]
        * (difficulty ** -params[12])
        * ((stability + 1.0) ** params[13] - 1.0)
        * math.exp((1.0 - recall) * params[14])
    )


def schedule(
    state: dict[str, float] | None,
    rating: int,
    elapsed_days: float,
    *,
    request_retention: float = REQUEST_RETENTION,
    params: tuple[float, ...] = DEFAULT_PARAMS,
) -> dict[str, float]:
    if state is None:
        difficulty = _initial_difficulty(rating, params)
        stability = max(_MIN_STABILITY, params[rating - 1])
        reps = 1
        lapses = 1 if rating == 1 else 0
    else:
        prev_stability = state["stability"]
        recall = retrievability(prev_stability, elapsed_days)
        difficulty = _next_difficulty(state["difficulty"], rating, params)
        if rating == 1:
            stability = _stability_after_lapse(
                difficulty, prev_stability, recall, params
            )
        else:
            stability = _stability_after_recall(
                difficulty, prev_stability, recall, rating, params
            )
        stability = max(_MIN_STABILITY, stability)
        reps = int(state["reps"]) + 1
        lapses = int(state["lapses"]) + (1 if rating == 1 else 0)

    return {
        "stability": stability,
        "difficulty": difficulty,
        "reps": reps,
        "lapses": lapses,
        "interval_days": _interval(stability, request_retention),
    }
