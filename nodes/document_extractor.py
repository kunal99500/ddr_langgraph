"""
Document extraction utilities for the DDR pipeline.
Handles PDF and TXT files.
"""

import os
import subprocess
from pathlib import Path


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF using pdfplumber (primary) or pypdf (fallback)."""
    try:
        import pdfplumber
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
        return text
    except Exception:
        pass

    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return ""


def extract_text_from_txt(file_path: str) -> str:
    """Read plain text or UTF-8 file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def extract_document_text(file_path: str) -> str:
    """Auto-detect format and extract text."""
    ext = Path(file_path).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    return extract_text_from_txt(file_path)


def extract_images_from_pdf(file_path: str, output_dir: str) -> list:
    """
    Extract embedded images from PDF using pdfimages (poppler-utils).
    Returns sorted list of extracted image file paths.
    """
    os.makedirs(output_dir, exist_ok=True)
    prefix = os.path.join(output_dir, "img")
    try:
        subprocess.run(
            ["pdfimages", "-j", file_path, prefix],
            capture_output=True, text=True, timeout=30
        )
        return sorted([
            os.path.join(output_dir, f)
            for f in os.listdir(output_dir)
            if f.startswith("img") and f.lower().endswith((".jpg", ".jpeg", ".png", ".ppm"))
        ])
    except Exception:
        return []
