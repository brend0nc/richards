import pytest

from richards import journal as J


@pytest.fixture
def jrnl(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "JOURNAL_FILE", tmp_path / "journal.json")
    monkeypatch.setattr(J, "CONFIG_DIR", tmp_path)
    return J.Journal()


def test_ids_unique_after_delete(jrnl):
    jrnl.add_entry("one")
    b = jrnl.add_entry("two")
    jrnl.add_entry("three")
    jrnl.delete_entry(b["id"])
    jrnl.add_entry("four")
    ids = [e["id"] for e in jrnl.entries]
    assert len(ids) == len(set(ids))


def test_delete_removes_the_right_entry(jrnl):
    jrnl.add_entry("keep")
    b = jrnl.add_entry("remove")
    jrnl.delete_entry(b["id"])
    assert [e["content"] for e in jrnl.entries] == ["keep"]
