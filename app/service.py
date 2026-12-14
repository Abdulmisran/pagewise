import threading

from . import config, llm
from .chunking import chunk_text
from .db import Database
from .extract import extract_pages
from .index import VectorIndex

NOT_FOUND = "I couldn't find anything relevant in the selected documents."


class Service:
    def __init__(self, db_path=None, mode: str | None = None):
        self.db = Database(db_path or config.DB_PATH)
        self.index = VectorIndex(mode or config.EMBEDDINGS, config.SEMANTIC_MODEL)
        self.lock = threading.RLock()
        self.reload()

    def reload(self) -> None:
        with self.lock:
            self.index.rebuild(self.db.all_chunks(), persist=self.db.set_embeddings)

    def ingest(self, filename: str, data: bytes) -> dict:
        pages = extract_pages(filename, data)
        chunks = [
            (page_no, idx, piece)
            for page_no, text in enumerate(pages, 1)
            for idx, piece in enumerate(chunk_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP))
        ]
        doc_id = self.db.add_document(filename, len(pages), chunks)
        self.reload()
        return next(d for d in self.db.list_documents() if d["id"] == doc_id)

    def delete(self, doc_id: int) -> bool:
        ok = self.db.delete_document(doc_id)
        if ok:
            self.reload()
        return ok

    def ask(self, question: str, doc_ids: list[int] | None = None, k: int | None = None) -> dict:
        with self.lock:
            hits = self.index.search(question, k or config.TOP_K, doc_ids)
        if not hits:
            return {"answer": NOT_FOUND, "mode": "none", "warning": None, "sources": []}

        mode, warning = "extractive", None
        if config.ANTHROPIC_API_KEY:
            try:
                answer, mode = llm.claude_answer(question, hits), "claude"
            except Exception as e:  # network, auth, rate limit...
                warning = f"Claude request failed ({type(e).__name__}); showing extracted passages instead."
                answer = llm.extractive_answer(question, hits)
        else:
            answer = llm.extractive_answer(question, hits)

        sources = [
            {"n": n, "doc_id": h.doc_id, "document": h.document, "page": h.page,
             "score": round(h.score, 3), "text": h.text}
            for n, h in enumerate(hits, 1)
        ]
        return {"answer": answer, "mode": mode, "warning": warning, "sources": sources}
