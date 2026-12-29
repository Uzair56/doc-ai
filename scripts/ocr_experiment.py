# Experiment: tries many image sizes, black/white thresholds and Tesseract page modes on
# one photo to find the best OCR settings.
# Run with: python scripts/ocr_experiment.py [path to image]

import sys
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps

# Use the image given on the command line, or a default sample.
path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/photos_rough/invoice_02.jpg")
# Fix the camera rotation and convert to grayscale.
base = ImageOps.exif_transpose(Image.open(path)).convert("L")


# Resize to the given width, keeping the proportions.
def scaled(image, width):
    return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)


# Make every pixel pure white or pure black, depending on the threshold.
def binarize(image, threshold):
    return image.point(lambda pixel: 255 if pixel > threshold else 0)


# Build all the image versions to test: 3 widths x (gray, threshold 160, threshold 200).
variants = {}
for width in (1500, 2500, 3500):
    big = ImageOps.autocontrast(scaled(base, width))
    variants[f"w{width}"] = big
    variants[f"w{width} bin160"] = binarize(big, 160)
    variants[f"w{width} bin200"] = binarize(big, 200)

for name, image in variants.items():
    # Page modes: 3 = automatic layout, 6 = one block of text, 11 = scattered text.
    for psm in (3, 6, 11):
        text = pytesseract.image_to_string(image, config=f"--psm {psm}").strip()
        # More characters usually means more text was found; the start of it is shown too.
        print(f"{name:14} psm{psm:<2} chars={len(text):4}  {text[:50]!r}")