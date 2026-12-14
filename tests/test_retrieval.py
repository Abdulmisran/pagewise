from app.index import VectorIndex
from app.llm import extractive_answer

ROWS = [
    dict(chunk_id=1, doc_id=1, document="hr.pdf", page=1, embedding=None,
         text="Employees may work remotely up to three days per week with manager approval."),
    dict(chunk_id=2, doc_id=1, document="hr.pdf", page=2, embedding=None,
         text="Full-time employees receive 25 days of paid vacation per year."),
    dict(chunk_id=3, doc_id=2, document="cooking.pdf", page=1, embedding=None,
         text="Simmer the tomato sauce for forty minutes and add fresh basil at the end."),
]


def make_index():
    idx = VectorIndex("tfidf")
    idx.rebuild(ROWS)
    return idx


def test_finds_the_right_page():
    hits = make_index().search("how many vacation days", k=3)
    assert hits[0].page == 2 and hits[0].document == "hr.pdf"


def test_filters_by_document():
    hits = make_index().search("sauce basil", k=3, doc_ids=[1])
    assert all(h.doc_id == 1 for h in hits)


def test_unrelated_query_returns_nothing():
    assert make_index().search("quantum chromodynamics") == []


def test_empty_index_is_safe():
    idx = VectorIndex("tfidf")
    idx.rebuild([])
    assert idx.search("anything") == []


def test_extractive_answer_cites_the_best_sentence():
    idx = make_index()
    hits = idx.search("how many vacation days", k=3)
    answer = extractive_answer("how many vacation days", hits)
    assert "25 days" in answer and "[1]" in answer
