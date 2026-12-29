import pytest
from pydantic import ValidationError

from app.schemas.invoice import Invoice
from app.services import pipeline


def make_invoice(**changes):
    values = dict(
        supplier="Acme Ltd", invoice_number="INV-1", date="2026-01-05",
        net_total=100, vat=20, total=120,
    )
    values.update(changes)
    return Invoice(**values)


def validation_error():
    try:
        Invoice.model_validate({})
    except ValidationError as error:
        return error


@pytest.fixture
def calls(monkeypatch):
    log = []

    def fake_text(text):
        log.append("text")
        return make_invoice()

    def fake_vision(data, mime):
        log.append("vision")
        return make_invoice()

    monkeypatch.setattr(pipeline, "read_document", lambda data, name: "some text")
    monkeypatch.setattr(pipeline, "extract_invoice", fake_text)
    monkeypatch.setattr(pipeline, "extract_invoice_from_image", fake_vision)
    monkeypatch.setattr(pipeline.config, "IMAGE_MODE", "fallback")
    return log


def failing_text(log):
    def fail(text):
        log.append("text")
        raise validation_error()
    return fail


def test_text_path_is_used_when_it_works(calls):
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "text"
    assert calls == ["text"]


def test_falls_back_to_vision_when_validation_fails(calls, monkeypatch):
    monkeypatch.setattr(pipeline, "extract_invoice", failing_text(calls))
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "vision"
    assert calls == ["text", "vision"]


def test_falls_back_to_vision_when_no_text(calls, monkeypatch):
    monkeypatch.setattr(pipeline, "read_document", lambda data, name: "")
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "vision"
    assert calls == ["vision"]


def test_pdf_never_uses_vision(calls, monkeypatch):
    monkeypatch.setattr(pipeline, "extract_invoice", failing_text(calls))
    with pytest.raises(ValidationError):
        pipeline.process_upload(b"x", "invoice.pdf")
    assert "vision" not in calls


def test_vision_mode_skips_ocr(calls, monkeypatch):
    def must_not_run(data, name):
        raise AssertionError("OCR should not run in vision mode")

    monkeypatch.setattr(pipeline, "read_document", must_not_run)
    monkeypatch.setattr(pipeline.config, "IMAGE_MODE", "vision")
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "vision"
    assert calls == ["vision"]

def test_verify_agreement_has_no_flags(calls, monkeypatch):
    monkeypatch.setattr(pipeline.config, "IMAGE_MODE", "verify")
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "both"
    assert result.needs_review == []


def test_verify_flags_disagreement_and_keeps_vision_value(calls, monkeypatch):
    monkeypatch.setattr(pipeline.config, "IMAGE_MODE", "verify")
    monkeypatch.setattr(pipeline, "extract_invoice", lambda text: make_invoice(invoice_number="INV-2"))
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.needs_review == ["invoice_number"]
    assert result.invoice.invoice_number == "INV-1"
    assert result.alternatives == {"invoice_number": "INV-2"}


def test_verify_flags_everything_when_text_path_fails(calls, monkeypatch):
    monkeypatch.setattr(pipeline.config, "IMAGE_MODE", "verify")
    monkeypatch.setattr(pipeline, "extract_invoice", failing_text(calls))
    result = pipeline.process_upload(b"x", "photo.jpg")
    assert result.method == "vision"
    assert set(result.needs_review) == set(pipeline.REVIEW_FIELDS)