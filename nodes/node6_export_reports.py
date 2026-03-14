"""
Node 6 — export_reports
========================
Generates PDF, DOCX, and JSON outputs from the final DDR data.
"""

import json
import os
import sys
import time
from pathlib import Path

_NODES_DIR = os.path.dirname(os.path.abspath(__file__))
if _NODES_DIR not in sys.path:
    sys.path.insert(0, _NODES_DIR)

from pdf_exporter import export_pdf

_ROOT = Path(_NODES_DIR).parent


def export_reports(state: dict) -> dict:
    logs   = _log(state, "Node 6 · export_reports: starting")
    ddr    = state.get("ddr", {})
    outdir = _ROOT / "outputs"
    outdir.mkdir(exist_ok=True)

    rid = ddr.get("property_info", {}).get("report_id", "DDR-Report")

    # ── JSON ──────────────────────────────────────────────────────────────────
    json_path = str(outdir / f"{rid}.json")
    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(ddr, f, indent=2)
        logs.append(f"  JSON saved: {json_path}")
    except Exception as e:
        json_path = None
        logs.append(f"  JSON failed: {e}")

    # ── PDF ────────────────────────────────────────────────────────────────────
    pdf_path  = str(outdir / f"{rid}.pdf")
    image_map = {f"THERM-{str(i+1).zfill(3)}": p
                 for i, p in enumerate(state.get("extracted_images", []))}
    try:
        export_pdf(ddr, pdf_path, image_map=image_map)
        logs.append(f"  PDF saved: {pdf_path}")
    except Exception as e:
        pdf_path = None
        logs.append(f"  PDF failed: {e}")

    # ── DOCX ───────────────────────────────────────────────────────────────────
    docx_path   = str(outdir / f"{rid}.docx")
    js_exporter = _ROOT / "utils" / "docx_exporter.js"
    try:
        if json_path and js_exporter.exists():
            ret = os.system(f'node "{js_exporter}" "{json_path}" "{docx_path}"')
            if ret != 0:
                raise RuntimeError(f"node exited with code {ret}")
            logs.append(f"  DOCX saved: {docx_path}")
        else:
            raise RuntimeError("docx_exporter.js not found")
    except Exception as e:
        docx_path = None
        logs.append(f"  DOCX failed: {e}")

    logs.append("Node 6 · export_reports: complete")
    return {**state, "output_pdf": pdf_path, "output_docx": docx_path,
            "output_json": json_path, "node_log": logs}


def _log(state, message):
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
