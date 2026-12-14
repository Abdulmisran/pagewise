from app.chunking import chunk_text


def test_short_text_is_one_chunk():
    assert chunk_text("Hello world.") == ["Hello world."]


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n\n  ") == []


def test_long_text_is_split_with_overlap_and_loses_nothing():
    words = [f"word{i}" for i in range(600)]
    text = " ".join(words)
    chunks = chunk_text(text, size=500, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) <= 500 for c in chunks)
    joined = " ".join(chunks)
    assert all(w in joined for w in words)          # every word survives
    assert chunks[0].split()[-1] in chunks[1]        # neighbouring chunks overlap


def test_prefers_sentence_boundaries():
    text = ("This is the first sentence of the document. " * 8) + "Final bit."
    chunks = chunk_text(text, size=200, overlap=20)
    assert chunks[0].endswith(".")
