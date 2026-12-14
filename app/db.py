import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL, n_pages INTEGER NOT NULL, n_chunks INTEGER NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  page INTEGER NOT NULL, idx INTEGER NOT NULL, text TEXT NOT NULL, embedding BLOB
);
CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id);
"""


class Database:
    def __init__(self, path):
        self.path = str(path)
        with self.conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def conn(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def add_document(self, name: str, n_pages: int, chunks: list[tuple[int, int, str]]) -> int:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.conn() as c:
            cur = c.execute(
                "INSERT INTO documents(name, n_pages, n_chunks, created_at) VALUES (?,?,?,?)",
                (name, n_pages, len(chunks), now),
            )
            doc_id = cur.lastrowid
            c.executemany(
                "INSERT INTO chunks(doc_id, page, idx, text) VALUES (?,?,?,?)",
                [(doc_id, page, idx, text) for page, idx, text in chunks],
            )
        return doc_id

    def list_documents(self) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM documents ORDER BY id")]

    def delete_document(self, doc_id: int) -> bool:
        with self.conn() as c:
            return c.execute("DELETE FROM documents WHERE id=?", (doc_id,)).rowcount > 0

    def all_chunks(self) -> list[dict]:
        with self.conn() as c:
            rows = c.execute(
                """SELECT c.id AS chunk_id, c.doc_id, d.name AS document, c.page, c.text, c.embedding
                   FROM chunks c JOIN documents d ON d.id = c.doc_id
                   ORDER BY c.doc_id, c.page, c.idx"""
            )
            return [dict(r) for r in rows]

    def set_embeddings(self, pairs: list[tuple[int, bytes]]) -> None:
        with self.conn() as c:
            c.executemany("UPDATE chunks SET embedding=? WHERE id=?", [(blob, cid) for cid, blob in pairs])
