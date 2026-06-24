from richards import wiki as W


def test_fuzzy_resolves_but_exact_does_not(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "WIKI_PAGES_DIR", tmp_path)
    (tmp_path / "unit-testing.md").write_text("# Unit Testing")
    assert W.Wiki._resolve_page("test", fuzzy=True).name == "unit-testing.md"
    assert W.Wiki._resolve_page("test", fuzzy=False) is None


def test_delete_requires_exact_name(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "WIKI_PAGES_DIR", tmp_path)
    page = tmp_path / "unit-testing.md"
    page.write_text("# Unit Testing")
    w = W.Wiki.__new__(W.Wiki)

    assert w.delete_page("test") is False
    assert page.exists()
    assert w.delete_page("unit-testing") is True
    assert not page.exists()
