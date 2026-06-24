from richards import fsrs


def _new(rating: int) -> dict[str, float]:
    return fsrs.schedule(None, rating, 0.0)


def test_new_card_interval_monotone_in_rating() -> None:
    again = _new(1)["interval_days"]
    hard = _new(2)["interval_days"]
    good = _new(3)["interval_days"]
    easy = _new(4)["interval_days"]
    assert easy >= good >= hard >= again


def test_new_card_difficulty_monotone_in_rating() -> None:
    d1 = _new(1)["difficulty"]
    d4 = _new(4)["difficulty"]
    assert d4 < d1


def test_first_review_sets_reps_and_lapses() -> None:
    good = _new(3)
    assert good["reps"] == 1
    assert good["lapses"] == 0
    again = _new(1)
    assert again["reps"] == 1
    assert again["lapses"] == 1


def test_interval_never_below_one() -> None:
    for rating in (1, 2, 3, 4):
        assert _new(rating)["interval_days"] >= 1
    again = _new(1)
    follow = fsrs.schedule(again, 1, 0.1)
    assert follow["interval_days"] >= 1


def test_difficulty_always_clamped() -> None:
    state: dict[str, float] | None = None
    for _ in range(30):
        state = fsrs.schedule(state, 1, 5.0)
        assert 1.0 <= state["difficulty"] <= 10.0
    for _ in range(30):
        state = fsrs.schedule(state, 4, 5.0)
        assert 1.0 <= state["difficulty"] <= 10.0


def test_lapse_reduces_stability_and_interval_vs_good() -> None:
    s = fsrs.schedule(None, 3, 0.0)
    s = fsrs.schedule(s, 3, float(s["interval_days"]))
    good_again = fsrs.schedule(s, 3, float(s["interval_days"]))
    lapsed = fsrs.schedule(s, 1, float(s["interval_days"]))
    assert lapsed["lapses"] == good_again["lapses"] + 1
    assert lapsed["stability"] < good_again["stability"]
    assert lapsed["interval_days"] < good_again["interval_days"]


def test_repeated_good_grows_stability_and_interval_monotone() -> None:
    s = fsrs.schedule(None, 3, 0.0)
    prev_stability = s["stability"]
    prev_interval = s["interval_days"]
    for _ in range(8):
        s = fsrs.schedule(s, 3, float(s["interval_days"]))
        assert s["stability"] > prev_stability
        assert s["interval_days"] >= prev_interval
        prev_stability = s["stability"]
        prev_interval = s["interval_days"]


def test_repeated_easy_grows_stability_monotone() -> None:
    s = fsrs.schedule(None, 4, 0.0)
    prev = s["stability"]
    for _ in range(8):
        s = fsrs.schedule(s, 4, float(s["interval_days"]))
        assert s["stability"] > prev
        prev = s["stability"]


def test_retrievability_decreases_with_elapsed_days() -> None:
    stability = 10.0
    r0 = fsrs.retrievability(stability, 0.0)
    r_mid = fsrs.retrievability(stability, 10.0)
    r_late = fsrs.retrievability(stability, 100.0)
    assert r0 == 1.0
    assert r0 > r_mid > r_late
    assert 0.0 < r_late < 1.0


def test_retrievability_matches_request_retention_at_interval() -> None:
    rr = 0.9
    s = fsrs.schedule(None, 3, 0.0, request_retention=rr)
    r_at_interval = fsrs.retrievability(s["stability"], float(s["interval_days"]))
    assert abs(r_at_interval - rr) < 0.06


def test_higher_request_retention_shortens_interval() -> None:
    lo = fsrs.schedule(None, 3, 0.0, request_retention=0.80)
    hi = fsrs.schedule(None, 3, 0.0, request_retention=0.97)
    assert hi["interval_days"] <= lo["interval_days"]


def test_schedule_is_deterministic_and_pure() -> None:
    state = {"stability": 12.3, "difficulty": 5.0, "reps": 4, "lapses": 1}
    a = fsrs.schedule(state, 3, 7.0)
    b = fsrs.schedule(state, 3, 7.0)
    assert a == b
    assert state == {"stability": 12.3, "difficulty": 5.0, "reps": 4, "lapses": 1}
    assert a is not b


def test_returns_expected_keys_and_types() -> None:
    out = fsrs.schedule(None, 3, 0.0)
    assert set(out) == {"stability", "difficulty", "reps", "lapses", "interval_days"}
    assert isinstance(out["reps"], int)
    assert isinstance(out["lapses"], int)
    assert isinstance(out["interval_days"], int)
