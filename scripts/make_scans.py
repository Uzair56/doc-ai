# Turns the clean sample PDFs into fake scans and phone photos of different quality.
# Run generate_samples.py first, then: python scripts/make_scans.py

import random
from pathlib import Path

import pdfplumber
from PIL import ImageEnhance, ImageFilter

# A fixed seed gives the same tilt angles on every run.
random.seed(42)

SOURCE = Path("data/samples")
# Settings for each image set:
#   angle    = maximum tilt in degrees
#   blur     = blur radius (0 = none)
#   contrast = 1.0 is unchanged, lower is more washed out
#   dpi      = resolution of the page image
#   quality  = JPEG quality, lower means more compression damage
LEVELS = {
    "scans_light": {"angle": 1.0, "blur": 0.0, "contrast": 1.0, "dpi": 150, "quality": 85},
    "photos_rough": {"angle": 3.0, "blur": 1.2, "contrast": 0.7, "dpi": 100, "quality": 40},
    "photos_phone": {"angle": 3.0, "blur": 0.8, "contrast": 0.8, "dpi": 200, "quality": 60},
}

# Create one output folder per quality level.
for name, level in LEVELS.items():
    out_dir = Path("data") / name
    out_dir.mkdir(parents=True, exist_ok=True)

    for pdf_path in sorted(SOURCE.glob("*.pdf")):
        with pdfplumber.open(pdf_path) as pdf:
            # Render the first page as an image (the sample invoices are one page long).
            page = pdf.pages[0].to_image(resolution=level["dpi"]).original.convert("RGB")

        # Tilt by a random angle. expand=True enlarges the canvas so no corner is cut off,
        # and the new empty areas are filled with white.
        angle = random.uniform(-level["angle"], level["angle"])
        page = page.rotate(angle, expand=True, fillcolor="white")
        if level["blur"]:
            page = page.filter(ImageFilter.GaussianBlur(level["blur"]))
        # Lower the contrast to imitate poor lighting.
        page = ImageEnhance.Contrast(page).enhance(level["contrast"])
        # Same name as the PDF but .jpg, so the same labels still match.
        page.save(out_dir / f"{pdf_path.stem}.jpg", quality=level["quality"])

    print(f"Created {len(list(out_dir.glob('*.jpg')))} images in {out_dir}")