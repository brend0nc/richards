import datetime as dt

import pytest

from richards import wiki_review as WR


@pytest.fixture
def reviewer(tmp_path, monkeypatch):
    monkeypatch.setattr(WR, "REVIEW_FILE", tmp_path / "wiki_reviews.json")
    monkeypatch.setattr(WR, "CONFIG_DIR", tmp_path)
    return WR.WikiReviewer()


def test_good_review_sets_memory_state_and_future_due(reviewer):
    cid = reviewer.add_card("page", "Q?", "A.")
    reviewer.review_card(cid, 5)
    c = reviewer.data["cards"][cid]
    assert c["stability"] > 0
    assert 1 <= c["difficulty"] <= 10
    assert c["interval"] >= 1
    assert c["repetitions"] == 1


def test_easy_schedules_further_out_than_again(reviewer):
    easy = reviewer.add_card("p", "Qe", "Ae")
    again = reviewer.add_card("p", "Qa", "Aa")
    reviewer.review_card(easy, 5)
    reviewer.review_card(again, 0)
    assert reviewer.data["cards"][easy]["interval"] > reviewer.data["cards"][again]["interval"]
    assert reviewer.data["cards"][again]["lapses"] >= 1


def test_repeated_success_grows_interval(reviewer):
    cid = reviewer.add_card("p", "Q", "A")
    reviewer.review_card(cid, 4)
    i1 = reviewer.data["cards"][cid]["interval"]
    reviewer.data["cards"][cid]["last_reviewed"] = (
        dt.datetime.now() - dt.timedelta(days=i1)).isoformat()
    reviewer.review_card(cid, 4)
    assert reviewer.data["cards"][cid]["interval"] >= i1


def test_easiness_proxy_never_below_floor(reviewer):
    cid = reviewer.add_card("p", "Q", "A")
    for _ in range(5):
        reviewer.review_card(cid, 0)
    assert reviewer.data["cards"][cid]["easiness"] >= 1.3
