# Quick manual test: extract one sample invoice and print the result as JSON.
# It calls the real LLM. Run from the project root with: python -m scripts.try_extract

from app.services.extractor import extract_invoice
from app.services.pdf_parser import extract_text

# Step 1: read the text from the PDF.
text = extract_text("data/samples/invoice_01.pdf")
# Step 2: let the LLM turn the text into validated invoice fields.
invoice = extract_invoice(text)
print(invoice.model_dump_json(indent=2))