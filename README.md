# Doc AI

Extracts structured data from invoices (PDF) with an LLM, validates it, and measures accuracy against labelled documents.

> Status: work in progress. Tested on synthetic invoices only.

## Problem
Small businesses type invoice details (supplier, date, totals, VAT) into accounting software by hand. It is slow and error-prone. This project automates it and reports how accurate it is.

## How it works
1. Upload a PDF to `POST /documents/extract`
2. Text is extracted from the PDF (pdfplumber)
3. An LLM returns the fields as JSON
4. Pydantic validates the result (types, dates, and net + VAT = total)
5. If validation fails, the model is shown the error and retried once

Fields: supplier, invoice number, date, net total, VAT, total.

## Evaluation
`evals/run_eval.py` scores each field against `data/labels.json` (20 synthetic invoices, 3 layouts and 3 date formats).

| Model | Docs | Failed | Sec/doc | Supplier | Number | Date | Net | VAT | Total |
|---|---|---|---|---|---|---|---|---|---|
| qwen2.5:7b (local, Ollama) | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| gpt-6-luna (OpenAI) | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

Generate it with `python -m evals.compare`.

## Limitations
- Synthetic, clean invoices only. Real documents will score lower.
- Text PDFs only. Scans and photos (OCR) are not supported yet.
- 20 documents is a small sample.
- Exact-match scoring is strict (for example, "Ltd" missing counts as wrong).

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate_samples.py
```
Copy `.env.example` to `.env` and set `LLM_MODEL`, `LLM_API_KEY` and, for Ollama, `LLM_BASE_URL=http://localhost:11434/v1`.

## Run
```
uvicorn app.main:app --reload     # API docs at http://127.0.0.1:8000/docs
pytest                            # tests
python -m evals.run_eval          # accuracy on all 20 invoices
python -m evals.compare           # comparison table
docker build -t doc-ai .          # container image
```

## Roadmap
- [x] FastAPI app, tests, Docker image
- [x] Synthetic invoices and labels
- [x] PDF text extraction
- [x] LLM extraction with validation and retry
- [x] Upload endpoint
- [x] Evaluation script, Ollama and OpenAI comparison
- [ ] Harder test set (messy layouts, credit notes, missing VAT)
- [ ] OCR for scans and photos
- [ ] Line items
- [ ] Confidence flags and review screen
- [ ] Export (CSV, accounting software)

## Tech
Python, FastAPI, Pydantic, pdfplumber, OpenAI-compatible API (OpenAI or Ollama), pytest, Docker