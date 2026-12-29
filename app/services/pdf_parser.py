# Reads the text stored inside a digital PDF. No OCR happens here.

from pathlib import Path
from typing import BinaryIO

import pdfplumber


# "source" can be a file path or an open binary file (e.g. an upload in memory).
def extract_text(source: str | Path | BinaryIO) -> str:
    pages = []
    # "with" closes the PDF automatically, even if an error happens.
    with pdfplumber.open(source) as pdf:
        for page in pdf.pages:
            # Pages without text (such as scans) may give None, so use "" instead.
            pages.append(page.extract_text() or "")
    # Join all pages into one string and trim the empty space around it.
    return "\n".join(pages).strip()