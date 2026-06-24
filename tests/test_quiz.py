import richards.richards as R
from richards.tracker import parse_quiz_result



def test_parse_quiz_result_valid():
    assert parse_quiz_result("Nice work! [[QUIZ_RESULT correct=4 total=5]]") == (4, 5)


def test_parse_quiz_result_case_and_space_insensitive():
    assert parse_quiz_result("[[quiz_result   correct = 3   total = 3 ]]") == (3, 3)


def test_parse_quiz_result_absent():
    assert parse_quiz_result("no score line here") is None


def test_parse_quiz_result_rejects_impossible():
    assert parse_quiz_result("[[QUIZ_RESULT correct=6 total=5]]") is None
    assert parse_quiz_result("[[QUIZ_RESULT correct=1 total=0]]") is None



class FakeProvider:
    available = True

    def __init__(self, response: str):
        self._r = response

    def add_context(self, ctx: str) -> None:
        pass

    def stream(self, msg: str):
        yield self._r


class FakeTracker:
    def __init__(self):
        self.topics = []
        self.quizzes = []

    def log_topic(self, topic, subtopics=None, score=None):
        self.topics.append((topic, score))

    def log_quiz(self, topic, score, total, correct):
        self.quizzes.append((topic, score, total, correct))

    def record_quiz_score(self, topic, score):
        self.scores = getattr(self, "scores", [])
        self.scores.append((topic, score))

    def render_knowledge_map_terminal(self):
        return ""

    def get_topics_needing_review(self):
        return []


class FakeMemory:
    def __init__(self):
        self.topic_calls = []
        self.queries = []

    def log_topic(self, topic, depth="mentioned"):
        self.topic_calls.append((topic, depth))

    def log_query(self, message, source="chat", topics=None):
        self.queries.append((message, source))

    def get_context_prompt(self):
        return ""


class FakeWiki:
    def pages_for_retrieval(self):
        return []


class FakeJournal:
    def get_entries(self, n=10):
        return []


def _wire(monkeypatch, response=""):
    fp, ft, fm = FakeProvider(response), FakeTracker(), FakeMemory()
    monkeypatch.setattr(R, "provider", fp)
    monkeypatch.setattr(R, "tracker", ft)
    monkeypatch.setattr(R, "memory", fm)
    monkeypatch.setattr(R, "wiki", FakeWiki())
    monkeypatch.setattr(R, "journal", FakeJournal())
    monkeypatch.setattr(R, "_active_quiz_topic", None, raising=False)
    return fp, ft, fm


def test_teach_logs_topic_to_tracker_and_memory(monkeypatch):
    _, ft, fm = _wire(monkeypatch, response="lesson text")
    R.cmd_teach("calculus")
    assert ("calculus", None) in ft.topics
    assert ("calculus", "studied") in fm.topic_calls


def test_quiz_records_score_and_marks_mastered(monkeypatch):
    _, ft, fm = _wire(monkeypatch, response="final [[QUIZ_RESULT correct=4 total=5]]")
    R.cmd_quiz("linear algebra")
    assert any(t[0] == "linear algebra" for t in ft.topics)
    assert ft.quizzes == [("linear algebra", 0.8, 5, 4)]
    assert ("linear algebra", "mastered") in fm.topic_calls


def test_quiz_without_sentinel_records_no_score(monkeypatch):
    _, ft, fm = _wire(monkeypatch, response="Here is question 1 ...")
    R.cmd_quiz("topology")
    assert ft.quizzes == []
    assert any(t[0] == "topology" for t in ft.topics)


def test_starting_teach_clears_stale_quiz(monkeypatch):
    fp, ft, fm = _wire(monkeypatch, response="question 1, no sentinel")
    R.cmd_quiz("topology")
    assert ft.quizzes == []
    R.cmd_teach("calculus")
    fp._r = "lab result [[QUIZ_RESULT correct=5 total=5]]"
    R.cmd_chat("anything")
    assert ft.quizzes == []


def test_tui_chatscreen_records_quiz():
    from richards.tui import AIChatScreen
    s = AIChatScreen.__new__(AIChatScreen)
    s.quiz_topic = "graphs"
    s.tracker = FakeTracker()
    s.memory = FakeMemory()
    s._maybe_record_quiz("all done [[QUIZ_RESULT correct=3 total=5]]")
    assert s.tracker.quizzes == [("graphs", 0.6, 5, 3)]
    assert ("graphs", "studied") in s.memory.topic_calls
    assert s.quiz_topic is None
