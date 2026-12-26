import sys
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps

path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/photos_rough/invoice_02.jpg")
base = ImageOps.exif_transpose(Image.open(path)).convert("L")


def scaled(image, width):
    return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)


def binarize(image, threshold):
    return image.point(lambda pixel: 255 if pixel > threshold else 0)


variants = {}
for width in (1500, 2500, 3500):
    big = ImageOps.autocontrast(scaled(base, width))
    variants[f"w{width}"] = big
    variants[f"w{width} bin160"] = binarize(big, 160)
    variants[f"w{width} bin200"] = binarize(big, 200)

for name, image in variants.items():
    for psm in (3, 6, 11):
        text = pytesseract.image_to_string(image, config=f"--psm {psm}").strip()
        print(f"{name:14} psm{psm:<2} chars={len(text):4}  {text[:50]!r}")