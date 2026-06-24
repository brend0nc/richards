from richards import context


def test_includes_relevant_wiki_chunk_for_topic():
    pages = [
        {"name": "photosynthesis", "content": "Plants convert sunlight into chemical energy using chlorophyll in chloroplasts."},
        {"name": "taxation", "content": "Capital gains tax applies to the sale of assets and investment income."},
    ]
    ctx = context.build_lesson_context("how do plants make energy from sunlight", pages=pages, k=1)
    assert "photosynthesis" in ctx
    assert "taxation" not in ctx


def test_includes_memory_and_journal():
    ctx = context.build_lesson_context(
        "calculus",
        memory_prompt="MEMORY: returning user, focus on analysis",
        journal_notes=["confused about limits", "  ", "epsilon-delta clicked"],
    )
    assert "returning user" in ctx
    assert "confused about limits" in ctx
    assert "epsilon-delta clicked" in ctx


def test_empty_when_nothing_to_add():
    assert context.build_lesson_context("anything") == ""
