# Debug helper: compares OCR on a raw image with OCR after our image preparation.
# Run from the project root with: python -m scripts.debug_ocr

import io

import pdfplumber
import pytesseract

from app.services import document_reader as dr
from tests.test_document_reader import make_text_image

# Make a test image containing text and save it as an image-only PDF in memory.
buffer = io.BytesIO()
make_text_image().save(buffer, format="PDF")

# Render the PDF page back to an image, exactly as document_reader does.
with pdfplumber.open(io.BytesIO(buffer.getvalue())) as pdf:
    page_image = pdf.pages[0].to_image(resolution=200).original

print("size / mode:  ", page_image.size, page_image.mode)
# repr() makes empty results and hidden characters such as \n visible.
print("raw OCR:      ", repr(pytesseract.image_to_string(page_image)))
print("prepared OCR: ", repr(pytesseract.image_to_string(dr._prepare_for_ocr(page_image))))
# Save the image so it can be checked by eye.
page_image.save("debug_page.png")