# Debug helper: runs OCR after every preprocessing step, to see which one hurts.
# Run from the project root with: python -m scripts.debug_steps

import io

import pdfplumber
import pytesseract
from PIL import ImageFilter, ImageOps

from tests.test_document_reader import make_text_image

# Make a test image with text, save it as a PDF in memory, and render it back.
buffer = io.BytesIO()
make_text_image().save(buffer, format="PDF")
with pdfplumber.open(io.BytesIO(buffer.getvalue())) as pdf:
    image = pdf.pages[0].to_image(resolution=200).original


# Print the step name, the image mode (RGB or L) and the text Tesseract found.
def ocr(label, img):
    print(f"{label:14}", img.mode, repr(pytesseract.image_to_string(img)))


# Baseline: no preprocessing.
ocr("original", image)
# Step 1: apply the rotation saved by the camera.
step1 = ImageOps.exif_transpose(image)
ocr("exif_transpose", step1)
# Step 2: convert to grayscale.
step2 = step1.convert("L")
ocr("grayscale", step2)
# Step 3: stretch the contrast.
step3 = ImageOps.autocontrast(step2)
ocr("autocontrast", step3)
# Step 4: sharpen. This is no longer used in document_reader because it could erase text.
step4 = step3.filter(ImageFilter.SHARPEN)
ocr("sharpen", step4)