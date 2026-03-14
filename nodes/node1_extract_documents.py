"""
Node 1 — extract_documents
===========================
Reads inspection + thermal documents and extracts raw text.
Falls back to built-in sample data if no file paths are provided.
"""

import sys
import time
import os
from pathlib import Path

# Add nodes/ folder to sys.path at import time using os.path — never fails
_NODES_DIR = os.path.dirname(os.path.abspath(__file__))
if _NODES_DIR not in sys.path:
    sys.path.insert(0, _NODES_DIR)

from document_extractor import extract_document_text, extract_images_from_pdf

# Sample data and outputs sit two levels up from nodes/
_ROOT = Path(_NODES_DIR).parent


def extract_documents(state: dict) -> dict:
    logs             = _log(state, "Node 1 · extract_documents: starting")
    sample_dir       = _ROOT / "sample_data"
    inspection_path  = state.get("inspection_path")
    thermal_path     = state.get("thermal_path")
    extracted_images = []

    if inspection_path and Path(inspection_path).exists():
        inspection_text = extract_document_text(inspection_path)
        logs.append(f"  Inspection loaded: {inspection_path} ({len(inspection_text)} chars)")
    else:
        inspection_text = (sample_dir / "mock_inspection_report.txt").read_text(encoding="utf-8")
        logs.append("  Inspection: using built-in sample data")

    if thermal_path and Path(thermal_path).exists():
        thermal_text = extract_document_text(thermal_path)
        logs.append(f"  Thermal loaded: {thermal_path} ({len(thermal_text)} chars)")
        if str(thermal_path).lower().endswith(".pdf"):
            img_dir = str(_ROOT / "outputs" / "thermal_images")
            extracted_images = extract_images_from_pdf(thermal_path, img_dir)
            logs.append(f"  Extracted {len(extracted_images)} image(s) from thermal PDF")
    else:
        thermal_text = (sample_dir / "mock_thermal_report.txt").read_text(encoding="utf-8")
        logs.append("  Thermal: using built-in sample data")

    logs.append("Node 1 · extract_documents: complete")
    return {**state, "inspection_text": inspection_text,
            "thermal_text": thermal_text, "extracted_images": extracted_images,
            "node_log": logs}


def _log(state, message):
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
