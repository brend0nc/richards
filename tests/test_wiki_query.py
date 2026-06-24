from richards import wiki as W


def test_query_prompt_retrieves_relevant_page(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "WIKI_PAGES_DIR", tmp_path / "pages")
    monkeypatch.setattr(W, "WIKI_INDEX", tmp_path / "index.md")
    (tmp_path / "pages").mkdir()
    (tmp_path / "pages" / "photosynthesis.md").write_text(
        "Plants convert sunlight into chemical energy using chlorophyll in chloroplasts.")
    (tmp_path / "pages" / "taxation.md").write_text(
        "Capital gains tax applies to the sale of assets and investment income.")
    (tmp_path / "index.md").write_text("# Index")

    w = W.Wiki.__new__(W.Wiki)
    prompt = w.get_query_prompt("how do plants get energy from sunlight")

    assert "photosynthesis" in prompt
    assert "chlorophyll" in prompt
