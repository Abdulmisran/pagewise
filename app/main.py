from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from . import config
from .extract import ExtractError
from .service import Service

app = FastAPI(title="Pagewise", description="Ask questions about your documents, with page citations.")

_service: Service | None = None


def get_service() -> Service:
    global _service
    if _service is None:
        _service = Service()
    return _service


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    doc_ids: list[int] | None = None
    k: int = Field(default=5, ge=1, le=10)


@app.get("/health")
def health(svc: Service = Depends(get_service)):
    return {
        "ok": True,
        "search": svc.index.mode,
        "answers": "claude" if config.ANTHROPIC_API_KEY else "extractive",
        "model": config.ANTHROPIC_MODEL if config.ANTHROPIC_API_KEY else None,
    }


@app.post("/documents", status_code=201)
def upload(file: UploadFile, svc: Service = Depends(get_service)):
    limit = config.MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File is larger than {config.MAX_UPLOAD_MB} MB.")
    try:
        return svc.ingest(file.filename or "upload", data)
    except ExtractError as e:
        raise HTTPException(422, str(e))


@app.get("/documents")
def list_documents(svc: Service = Depends(get_service)):
    return svc.db.list_documents()


@app.delete("/documents/{doc_id}", status_code=204)
def delete_document(doc_id: int, svc: Service = Depends(get_service)):
    if not svc.delete(doc_id):
        raise HTTPException(404, "Document not found")


@app.post("/ask")
def ask(body: AskIn, svc: Service = Depends(get_service)):
    return svc.ask(body.question, body.doc_ids, body.k)
