from fastapi.testclient import TestClient

from app.main import app
from app.schemas.invoice import Invoice

client = TestClient(app)


def test_rejects_unsupported_type():
    response = client.post(
        "/documents/extract",
        files={"file": ("program.exe", b"x", "application/octet-stream")},
    )
    assert response.status_code == 415


def test_extracts_pdf(monkeypatch):
    fake = Invoice(
        supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
        net_total=100, vat=20, total=120,
    )
    monkeypatch.setattr("app.api.routes.documents.extract_invoice", lambda text: fake)

    with open("data/samples/invoice_01.pdf", "rb") as f:
        response = client.post(
            "/documents/extract",
            files={"file": ("invoice_01.pdf", f, "application/pdf")},
        )

    assert response.status_code == 200
    assert response.json()["supplier"] == "Acme Ltd"