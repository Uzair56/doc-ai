from pathlib import Path
from typing import BinaryIO

import pdfplumber


def extract_text(source: str | Path | BinaryIO) -> str:
    pages = []
    with pdfplumber.open(source) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n".join(pages).strip()