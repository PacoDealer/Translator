import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.api import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def glossary_db(tmp_path):
    db = tmp_path / "glossary.db"
    with patch("backend.glossary.DB_PATH", db):
        yield db
