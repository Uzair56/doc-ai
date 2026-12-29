# Doc AI

Extracts structured data from invoices (PDFs, scans and phone photos) with an LLM, validates it, flags the fields a human should check, and measures accuracy against labelled documents.

> Status: work in progress. Tested on synthetic invoices only.

## Problem
Small businesses type invoice details (supplier, date, totals, VAT) into accounting software by hand. It is slow and error-prone. This project automates it, says which fields it is unsure about, and reports how accurate it is.

## How it works
1. Upload a PDF, photo, scan, Word file or text file to `POST /documents/extract`
2. Text PDFs are parsed directly (pdfplumber). Photos, scans and image-only PDFs go through OCR (Tesseract)
3. An LLM returns the fields as JSON
4. Pydantic validates the result (types, plausible date, and net + VAT = total)
5. If validation fails, the model is shown the error and retried once
6. For photos, a vision model also reads the image directly. Fields where the two readings disagree are flagged for human review

Fields: supplier, invoice number, date, net total, VAT, total.

## Image handling modes

Set `IMAGE_MODE` in `.env`. It only affects images. PDFs and other files always use the text path.

| Mode | Behaviour | Use when |
|---|---|---|
| `text` | OCR + LLM only | Privacy first, or a local model without vision |
| `fallback` | OCR + LLM, vision only if that fails | Cheapest. Cannot catch a misread digit that still looks valid |
| `vision` | Vision model only | Accuracy on poor photos |
| `verify` (default) | Both readers, flag disagreements | Most trustworthy for photos |

Related settings: `VISION_MODEL` (optional separate model for images), `TESSERACT_CMD` (path to Tesseract if it is not on PATH).

## API response

```json
{
  "invoice": {
    "supplier": "Millstone Office Supplies",
    "invoice_number": "INV-1434",
    "date": "2026-10-15",
    "net_total": 30,
    "vat": 6,
    "total": 36
  },
  "method": "both",
  "needs_review": ["net_total", "vat", "total"],
  "alternatives": {"net_total": "40.0", "vat": "8.0", "total": "48.0"}
}
```

- `method`: `text`, `vision`, or `both` (cross-checked).
- `needs_review`: fields where the two readers disagreed. If the second reader could not produce a valid result, every field is flagged, because nothing was confirmed.
- `alternatives`: what the second reader saw for each flagged field, so a reviewer sees both candidates, not just a warning.

The example is a real case: OCR misread a £15.00 unit price as £20.00, so its totals (40 + 8 = 48) were wrong but still added up. The arithmetic check cannot catch that. The disagreement between readers did.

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
5. **A fallback cannot catch a confident wrong answer.** Falling back to
   vision only when OCR fails misses misread digits that still look valid.
   Reading photos twice and comparing the readings catches them.

### Review flag evaluation

`python -m evals.check_flags --folder data/photos_rough` measures how useful the flags are: of the fields that were wrong, how many were flagged, and how many correct fields were flagged for nothing.

| Set | Fields | Wrong | Flagged | Missed | False alarms |
|---|---|---|---|---|---|
| photos_rough (stress test) | 120 | 5 | 5 | 0 | 33 (29% of correct fields) |
| photos_phone (realistic) | 120 | 0 | n/a | 0 | 1 (1%) |

- Every wrong field on the rough set was flagged, but that is only 5 errors, so the true catch rate could be much lower. Treat it as encouraging, not proven.
- On poor photos most documents need a quick review. On realistic phone photos almost none do.
- Both readers see the same image. An ambiguous digit can fool both, so flags reduce errors but cannot remove them.

### Known limitations

- Misread digits in the date and invoice number are the main remaining risk
  on very poor photos. Arithmetic checks (net + VAT = total) catch wrong
  amounts but cannot catch a wrong date or invoice number. The cross-check
  flags most of them, but a human review step is still required before the
  data is used.
- Vision sends the document to a third-party API. For privacy-sensitive
  customers, the OCR + local model path (`IMAGE_MODE=text`) stays available.
- 20 synthetic invoices is a small sample. Real invoices will be messier.

## Limitations
- Synthetic invoices only. Real documents will score lower.
- 20 documents per set is a small sample.
- Exact-match scoring is strict (for example, "Ltd" missing counts as wrong).
- No line items yet, and no review screen: flags are returned by the API only.

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate_samples.py
python scripts/make_scans.py
```
Install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) for scans and photos. If it is not on your PATH, set `TESSERACT_CMD` in `.env`.

Copy `.env.example` to `.env` and set `LLM_MODEL`, `LLM_API_KEY` and, for Ollama, `LLM_BASE_URL=http://localhost:11434/v1`. For photos, also set `IMAGE_MODE` and optionally `VISION_MODEL`. A local text-only model such as `qwen2.5:7b` cannot read images, so use `IMAGE_MODE=text` with it.

## Run
```
uvicorn app.main:app --reload                    # API docs at http://127.0.0.1:8000/docs
pytest                                           # tests
python -m evals.run_eval                         # accuracy on the clean PDFs
python -m evals.run_eval --folder data/photos_rough --vision   # a photo set, vision only
python -m evals.check_flags --folder data/photos_rough         # review flag quality
python -m evals.compare                          # comparison table
docker build -t doc-ai .                         # container image
```

## Roadmap
- [x] FastAPI app, tests, Docker image
- [x] Synthetic invoices and labels
- [x] PDF text extraction
- [x] LLM extraction with validation and retry
- [x] Upload endpoint (PDF, photos, scans, Word, text)
- [x] Evaluation script, Ollama and OpenAI comparison
- [x] OCR for scans and photos
- [x] Scan and photo test sets, vision extraction
- [x] Confidence flags (cross-check of two readers)
- [ ] Tesseract in the Docker image
- [ ] Harder test set (messy layouts, credit notes, missing VAT)
- [ ] Line items
- [ ] Review screen
- [ ] Database, accounts, background processing
- [ ] Export (CSV, accounting software)

## Tech
Python, FastAPI, Pydantic, pdfplumber, Tesseract (pytesseract), Pillow, OpenAI-compatible API (OpenAI or Ollama), pytest, Docker