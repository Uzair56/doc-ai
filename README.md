# Doc AI

Extracts structured data from invoices and receipts (PDFs, scans, photos) and measures how accurate it is.

> Status: work in progress.

## Problem
Small businesses manually type invoice details (supplier, date, total, VAT) into accounting software. This is slow and error-prone. This project automates it with OCR and an LLM, scores accuracy against labelled documents, and flags low-confidence values for human review.

## Goals
- Extract supplier, invoice number, date, total, and VAT into validated JSON
- Handle both text PDFs and scanned images
- Evaluate accuracy per field against a labelled set of 20 documents
- Compare hosted and local models on accuracy, cost, and speed
- Review screen for low-confidence fields (later)

## Progress
- [x] FastAPI skeleton with `/health` endpoint
- [x] Project structure and first test
- [x] Docker
- [ ] Sample documents and labels
- [ ] PDF text extraction
- [ ] OCR for scans
- [ ] LLM extraction with Pydantic validation
- [ ] Evaluation script and first accuracy results

## Tech
Python, FastAPI, Pydantic, pytest, Docker

## Run locally
```python -m venv .venv
.venv\Scripts\activate```
```pip install -r requirements.txt```
```uvicorn app.main:app --reload```

## Run tests
```pytest```