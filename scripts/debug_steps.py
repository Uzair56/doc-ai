import io

import pdfplumber
import pytesseract
from PIL import ImageFilter, ImageOps

from tests.test_document_reader import make_text_image

buffer = io.BytesIO()
make_text_image().save(buffer, format="PDF")
with pdfplumber.open(io.BytesIO(buffer.getvalue())) as pdf:
    image = pdf.pages[0].to_image(resolution=200).original


def ocr(label, img):
    print(f"{label:14}", img.mode, repr(pytesseract.image_to_string(img)))


ocr("original", image)
step1 = ImageOps.exif_transpose(image)
ocr("exif_transpose", step1)
step2 = step1.convert("L")
ocr("grayscale", step2)
step3 = ImageOps.autocontrast(step2)
ocr("autocontrast", step3)
step4 = step3.filter(ImageFilter.SHARPEN)
ocr("sharpen", step4)