# Pagewise: ask your documents, get answers with page citations

Upload PDFs, ask a question in plain English, and get an answer plus the exact pages it came from.
Works with no API key (shows the best matching sentences). Add a Claude API key and it writes proper
answers using only the retrieved passages.

```
 Streamlit UI ──HTTP──▶ FastAPI ──▶ SQLite (documents + chunks)
                           │
                           ├─ pypdf: extract text per page
                           ├─ chunking: ~900 chars, overlapping, sentence-aware
                           ├─ vector index: TF-IDF (default) or sentence-transformers
                           └─ answer: Claude API (optional) or extractive fallback
```

## Run it (Windows, Mac or Linux)
You need Python 3.12 or 3.13.
```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```
Your browser opens at http://localhost:8501. Click **Load the sample handbook**, then ask
*"How many vacation days do new employees get?"* The API docs are at http://localhost:8000/docs.

### Better answers with Claude (optional)
Copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY=...`, and restart. Answers are then written by
Claude from the retrieved passages and cite sources like [1], [2]. If the call fails, Pagewise falls back
to extracted sentences and shows a warning.

### Semantic search (optional)
`pip install sentence-transformers`, then set `PAGEWISE_EMBEDDINGS=semantic` in `.env`. This finds matches by
meaning ("time off" finds "vacation"). Embeddings are cached in SQLite. Delete the `data/` folder if you
change the model.

## Tests
```bash
pip install -r requirements-dev.txt
pytest
```

## Design decisions
- **Retrieval is separate from generation.** Search quality can be tested without any LLM, and the app
  degrades gracefully when no key is set or the API is down.
- **Citations come from retrieval, not from the model.** Every source shown is a chunk that was really
  retrieved, with its true page number, so an answer can't cite a page that doesn't exist.
- **Grounded prompting.** Claude is told to answer only from numbered sources, say when the answer isn't
  there, and treat document text as untrusted data (prompt-injection defence).
- **Relevance threshold.** Weak matches are dropped, so unrelated questions get "nothing relevant found"
  instead of a confident wrong answer.
- **TF-IDF by default.** Zero downloads and instant start. It matches on words, so it is weaker than
  dense embeddings on paraphrases, which is why semantic mode is available.

## Limitations and roadmap
- Scanned PDFs (images of text) are not supported yet. OCR would be the next step.
- The index lives in memory and is rebuilt after each upload, which is fine for hundreds of pages. For
  large libraries, swap in FAISS or pgvector and index incrementally.
- Hybrid search (TF-IDF + embeddings) and a re-ranking step.
- Answer-quality evaluation set (question → expected page) to measure retrieval accuracy.
- Streaming answers and per-user libraries with login.
