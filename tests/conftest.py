import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("PAGEWISE_DATA_DIR", tempfile.mkdtemp())
os.environ["ANTHROPIC_API_KEY"] = ""  # tests must never call the real API
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app, get_service
    from app.service import Service

    svc = Service(db_path=tmp_path / "test.db")
    app.dependency_overrides[get_service] = lambda: svc
    yield TestClient(app)
    app.dependency_overrides.clear()
