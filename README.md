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


## Handling bad photos

Clean PDFs are easy. Phone photos are not, so I built test sets to measure how
the pipeline degrades, instead of trusting a perfect score on clean files.

### Test sets

All sets are generated from the same 20 synthetic invoices, so one set of
correct answers (`data/labels.json`) scores every set.

| Set | Simulates |
|---|---|
| `samples` | Clean digital PDFs |
| `scans_light` | Tidy scanner: 150 dpi, tilt up to 1 degree |
| `photos_phone` | Realistic phone photo: 200 dpi, mild blur, tilt up to 3 degrees |
| `photos_rough` | Stress test: 100 dpi (about 850 px wide), blur, low contrast, heavy JPEG |

Generate them with `python scripts/make_scans.py`.

### Results (gpt-6-luna unless stated, 20 documents per set)

| Set | Method | Invoice no. | Date | Net / VAT / Total | Sec/doc |
|---|---|---|---|---|---|
| samples | OCR/text | 100% | 100% | 100% | TBD |
| scans_light | OCR/text | 100% | 100% | 100% | TBD |
| photos_phone | OCR/text | TBD | TBD | TBD | TBD |
| photos_phone | Vision | TBD | TBD | TBD | TBD |
| photos_rough | OCR/text | 65% | 45% | 65 / 75 / 65% | 4.6 |
| photos_rough | Vision (luna) | 75-80% | 50-55% | 100% | 2.0 |
| photos_rough | Vision (gpt-6.1-terra) | 95% | 70% | 100% | 3.3 |

Two runs of the same luna vision test gave slightly different numbers, so
differences of one or two documents are noise at this sample size.

### What went wrong, and what fixed it

1. **Tesseract's default page mode returned nothing** on tilted, small-text
   photos. Switching to `--psm 6` (treat the page as one block of text) fixed
   this: failed documents went from 16 to 0.
2. **Preprocessing can hurt.** Sharpening and an aggressive contrast cutoff
   erased text in a test case. I found this by applying each step separately
   and checking the OCR output after each, then removed both.
3. **Silent wrong answers.** Early on, empty extractions (`total = 0`,
   date `0001-01-01`) passed validation because 0 + 0 = 0. I tightened the
   schema so impossible values are rejected and retried instead of accepted.
4. **OCR errors can't be repaired downstream.** On blurry photos Tesseract
   misread digits (for example `1520` as `1620`), and the LLM only sees OCR's
   text, so no prompt fixes that. Sending the image straight to a vision
   model raised the amount fields to 100%.

### Known limitations

- Misread digits in the date and invoice number are the main remaining error
  on very poor photos. Arithmetic checks (net + VAT = total) catch wrong
  amounts but cannot catch a wrong date or invoice number, so these fields
  need human review in the product.
- Vision sends the document to a third-party API. For privacy-sensitive
  customers, the OCR + local model path stays available.
- 20 synthetic invoices is a small sample. Real invoices will be messier.

### Planned approach

OCR + text by default (cheaper, can stay on-device), with fallback to vision
when OCR finds no text or validation fails, and a review screen highlighting
the date and invoice number.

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
- [x] OCR for scans and photos
- [ ] Line items
- [ ] Confidence flags and review screen
- [ ] Export (CSV, accounting software)

## Tech
Python, FastAPI, Pydantic, pdfplumber, OpenAI-compatible API (OpenAI or Ollama), pytest, Docker