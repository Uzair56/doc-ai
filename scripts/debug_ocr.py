import io

import pdfplumber
import pytesseract

from app.services import document_reader as dr
from tests.test_document_reader import make_text_image

buffer = io.BytesIO()
make_text_image().save(buffer, format="PDF")

with pdfplumber.open(io.BytesIO(buffer.getvalue())) as pdf:
    page_image = pdf.pages[0].to_image(resolution=200).original

print("size / mode:  ", page_image.size, page_image.mode)
print("raw OCR:      ", repr(pytesseract.image_to_string(page_image)))
print("prepared OCR: ", repr(pytesseract.image_to_string(dr._prepare_for_ocr(page_image))))
page_image.save("debug_page.png")