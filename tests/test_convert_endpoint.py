import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_root_serves_html(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_convert_invalid_url(client):
    resp = client.post("/api/convert", json={"url": "https://example.com"})
    assert resp.status_code == 422  # Pydantic validation


def test_convert_missing_url(client):
    resp = client.post("/api/convert", json={})
    assert resp.status_code == 422


def test_search_missing_query(client):
    resp = client.get("/api/search")
    assert resp.status_code == 422
