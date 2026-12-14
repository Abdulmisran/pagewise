from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

MIN_SCORE = {"tfidf": 0.05, "semantic": 0.25}


@dataclass
class Hit:
    chunk_id: int
    doc_id: int
    document: str
    page: int
    text: str
    score: float


class VectorIndex:
    """In-memory vector index over all chunks. Cosine similarity on L2-normalised vectors."""

    def __init__(self, mode: str = "tfidf", semantic_model: str | None = None):
        if mode not in MIN_SCORE:
            raise ValueError("mode must be 'tfidf' or 'semantic'")
        self.mode = mode
        self.min_score = MIN_SCORE[mode]
        self._embedder = None
        if mode == "semantic":
            from .embeddings import SemanticEmbedder
            self._embedder = SemanticEmbedder(semantic_model or "sentence-transformers/all-MiniLM-L6-v2")
        self._rows: list[dict] = []
        self._doc_ids = np.array([], dtype=int)
        self._matrix = None
        self._vectorizer = None

    def rebuild(self, rows: list[dict], persist=None) -> None:
        self._rows = [dict(r) for r in rows]
        self._doc_ids = np.array([r["doc_id"] for r in self._rows], dtype=int)
        self._matrix = None
        self._vectorizer = None
        if not self._rows:
            return
        if self.mode == "tfidf":
            try:
                self._vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2))
                self._matrix = self._vectorizer.fit_transform([r["text"] for r in self._rows])
            except ValueError:  # nothing but stop words / empty vocabulary
                self._vectorizer, self._matrix = None, None
        else:
            missing = [i for i, r in enumerate(self._rows) if r.get("embedding") is None]
            if missing:
                vecs = self._embedder.encode([self._rows[i]["text"] for i in missing])
                pairs = []
                for i, v in zip(missing, vecs):
                    self._rows[i]["embedding"] = v.tobytes()
                    pairs.append((self._rows[i]["chunk_id"], v.tobytes()))
                if persist:
                    persist(pairs)  # cache so restarts don't re-embed everything
            self._matrix = np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in self._rows])

    def search(self, query: str, k: int = 5, doc_ids: list[int] | None = None) -> list[Hit]:
        if self._matrix is None or not self._rows:
            return []
        if self.mode == "tfidf":
            q = self._vectorizer.transform([query])
            if q.nnz == 0:
                return []
            scores = self._matrix.dot(q.T).toarray().ravel()
        else:
            scores = self._matrix @ self._embedder.encode([query])[0]
        if doc_ids:
            scores = np.where(np.isin(self._doc_ids, list(doc_ids)), scores, -1.0)
        hits: list[Hit] = []
        for i in np.argsort(-scores)[:k]:
            if scores[i] < self.min_score:
                break
            r = self._rows[i]
            hits.append(Hit(r["chunk_id"], r["doc_id"], r["document"], r["page"], r["text"], float(scores[i])))
        return hits
