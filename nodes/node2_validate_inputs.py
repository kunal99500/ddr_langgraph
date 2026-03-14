"""
Node 2 — validate_inputs
=========================
Checks that the extracted documents contain enough content to generate a DDR.

- Fatal errors   → pipeline routes to handle_error (empty documents)
- Warnings       → noted in state but pipeline continues
"""

import time
from typing import Literal


def validate_inputs(state: dict) -> dict:
    """
    LangGraph Node 2: Validate extracted document content.

    Reads:   state.inspection_text, state.thermal_text
    Writes:  state.validation_passed, state.validation_errors,
             state.validation_issues, state.node_log
    """
    logs   = _log(state, "Node 2 · validate_inputs: starting")
    errors = []   # Fatal — will halt pipeline
    issues = []   # Non-fatal warnings

    inspection_text = state.get("inspection_text", "")
    thermal_text    = state.get("thermal_text",    "")

    # ── Fatal checks (empty / too short) ──────────────────────────────────────
    if len(inspection_text.strip()) < 100:
        errors.append("Inspection report is empty or too short to process.")
    if len(thermal_text.strip()) < 100:
        errors.append("Thermal report is empty or too short to process.")

    # ── Content quality warnings ───────────────────────────────────────────────
    if "temperature" not in thermal_text.lower() and "thermal" not in thermal_text.lower():
        issues.append("Thermal report may not contain temperature data.")
    if "inspection" not in inspection_text.lower() and "observation" not in inspection_text.lower():
        issues.append("Inspection report may lack structured observations.")
    if len(inspection_text) < 500:
        issues.append("Inspection report is short — DDR detail may be limited.")
    if len(thermal_text) < 500:
        issues.append("Thermal report is short — thermal findings may be limited.")

    passed = len(errors) == 0

    for w in issues:
        logs.append(f"  WARNING: {w}")
    for e in errors:
        logs.append(f"  ERROR:   {e}")

    logs.append(f"Node 2 · validate_inputs: {'PASSED' if passed else 'FAILED'}")

    return {
        **state,
        "validation_passed": passed,
        "validation_errors": errors,
        "validation_issues": issues,
        "node_log":          logs,
    }


def route_after_validation(state: dict) -> Literal["cross_reference", "handle_error"]:
    """
    Conditional edge function for LangGraph.
    Routes to cross_reference on pass, handle_error on fatal failure.
    """
    return "cross_reference" if state["validation_passed"] else "handle_error"


# ── Helper ─────────────────────────────────────────────────────────────────────
def _log(state: dict, message: str) -> list:
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
