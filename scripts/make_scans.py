import random
from pathlib import Path

import pdfplumber
from PIL import ImageEnhance, ImageFilter

random.seed(42)

SOURCE = Path("data/samples")
LEVELS = {
    "scans_light": {"angle": 1.0, "blur": 0.0, "contrast": 1.0, "dpi": 150, "quality": 85},
    "photos_rough": {"angle": 3.0, "blur": 1.2, "contrast": 0.7, "dpi": 100, "quality": 40},
    "photos_phone": {"angle": 3.0, "blur": 0.8, "contrast": 0.8, "dpi": 200, "quality": 60},
}

for name, level in LEVELS.items():
    out_dir = Path("data") / name
    out_dir.mkdir(parents=True, exist_ok=True)

    for pdf_path in sorted(SOURCE.glob("*.pdf")):
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[0].to_image(resolution=level["dpi"]).original.convert("RGB")

        angle = random.uniform(-level["angle"], level["angle"])
        page = page.rotate(angle, expand=True, fillcolor="white")
        if level["blur"]:
            page = page.filter(ImageFilter.GaussianBlur(level["blur"]))
        page = ImageEnhance.Contrast(page).enhance(level["contrast"])
        page.save(out_dir / f"{pdf_path.stem}.jpg", quality=level["quality"])

    print(f"Created {len(list(out_dir.glob('*.jpg')))} images in {out_dir}")