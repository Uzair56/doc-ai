# Tests for the upload endpoint. The pipeline is faked, so no LLM is called.

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.extraction import ExtractionResult
from app.schemas.invoice import Invoice

# Sends requests to the app directly, without starting a real server.
client = TestClient(app)


# An unsupported file type must give HTTP 415.
def test_rejects_unsupported_type():
    response = client.post("/documents/extract", files={"file": ("program.exe", b"x")})
    assert response.status_code == 415


# A normal upload must return the pipeline's result as JSON.
def test_extracts_pdf(monkeypatch):
    fake = ExtractionResult(
        invoice=Invoice(
            supplier="Acme Ltd", invoice_number="INV-1", date="2026-01-05",
            net_total=100, vat=20, total=120,
        ),
        method="text",
    )
    # Replace the real pipeline with one that returns the fake result (undone after the test).
    monkeypatch.setattr("app.api.routes.documents.process_upload", lambda data, name: fake)
    with open("data/samples/invoice_01.pdf", "rb") as handle:
        response = client.post("/documents/extract", files={"file": ("invoice_01.pdf", handle)})
    assert response.status_code == 200
    assert response.json()["invoice"]["supplier"] == "Acme Ltd"
    assert response.json()["method"] == "text"