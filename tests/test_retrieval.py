from richards import retrieval
from richards.retrieval import BM25, chunk_text, search_pages, tokenize


def test_tokenize_lowercases_and_strips_punctuation():
    assert tokenize("Hello, World! It's BM25.") == ["hello", "world", "it", "s", "bm25"]


def test_tokenize_empty():
    assert tokenize("   ...!!!  ") == []


def test_chunk_text_short_stays_one_chunk():
    chunks = chunk_text("A short sentence about cats.")
    assert chunks == ["A short sentence about cats."]


def test_chunk_text_long_splits_into_multiple():
    long_text = ". ".join(f"word{i} filler text here is some content" for i in range(60))
    chunks = chunk_text(long_text, max_tokens=40)
    assert len(chunks) > 1
    assert all(chunk.strip() for chunk in chunks)


def test_chunk_text_never_empty_for_nonempty_input():
    assert chunk_text("x") == ["x"]
    assert chunk_text("a " * 500, max_tokens=10)


def test_chunk_text_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_bm25_doc_with_terms_ranks_above_doc_without():
    docs = [
        "the cat sat on the mat",
        "an ocean liner crossed the atlantic sea",
    ]
    bm = BM25(docs)
    results = bm.search("cat mat", k=5)
    assert results, "expected at least one match"
    assert results[0][0] == 0
    assert all(idx != 1 for idx, _ in results)


def test_bm25_rare_term_outranks_common_term():
    docs = [
        "common apple banana",
        "common apple cherry",
        "common apple durian",
        "common apple zebra",
    ]
    bm = BM25(docs)
    results = bm.search("common zebra", k=4)
    assert results[0][0] == 3

    common_only = dict(bm.search("common", k=4))
    zebra_only = dict(bm.search("zebra", k=4))
    assert max(zebra_only.values()) > max(common_only.values())


def test_bm25_only_positive_scores_and_k_limit():
    docs = ["alpha beta", "gamma delta", "alpha gamma"]
    bm = BM25(docs)
    results = bm.search("alpha", k=1)
    assert len(results) == 1
    assert all(score > 0 for _, score in results)
    full = bm.search("alpha gamma", k=10)
    scores = [s for _, s in full]
    assert scores == sorted(scores, reverse=True)


def test_bm25_empty_query_or_empty_docs():
    assert BM25([]).search("anything") == []
    assert BM25(["some content here"]).search("") == []
    assert BM25(["some content here"]).search("   ") == []


def test_search_pages_attributes_chunks_to_correct_page():
    pages = [
        {"name": "Cats", "content": "Cats are small carnivorous mammals that purr."},
        {"name": "Oceans", "content": "The ocean is a vast body of saltwater on Earth."},
    ]
    results = search_pages("ocean saltwater", pages, k=3)
    assert results
    assert results[0]["name"] == "Oceans"
    assert "saltwater" in results[0]["chunk"].lower()
    assert isinstance(results[0]["score"], float)


def test_search_pages_respects_k():
    pages = [
        {"name": f"P{i}", "content": f"topic keyword document number {i} content"}
        for i in range(10)
    ]
    results = search_pages("keyword", pages, k=3)
    assert len(results) == 3


def test_search_pages_empty_query_or_no_pages():
    assert search_pages("", [{"name": "A", "content": "hello"}]) == []
    assert search_pages("hello", []) == []


def test_search_pages_results_sorted_descending():
    pages = [
        {"name": "Lots", "content": "neuron neuron neuron neuron synapse"},
        {"name": "Few", "content": "a single neuron mention and other words entirely"},
    ]
    results = search_pages("neuron", pages, k=5)
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_module_has_expected_public_api():
    assert hasattr(retrieval, "tokenize")
    assert hasattr(retrieval, "chunk_text")
    assert hasattr(retrieval, "BM25")
    assert hasattr(retrieval, "search_pages")
