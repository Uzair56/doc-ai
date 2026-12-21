from app.services.extractor import extract_invoice
from app.services.pdf_parser import extract_text

text = extract_text("data/samples/invoice_01.pdf")
invoice = extract_invoice(text)
print(invoice.model_dump_json(indent=2))