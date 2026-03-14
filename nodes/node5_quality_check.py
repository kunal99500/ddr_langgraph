"""
Node 5 — quality_check
=======================
Validates the generated DDR JSON to ensure all 7 required sections
are present and contain meaningful content.

Routing logic:
  - pass                     → export_reports
  - fail + retry_count < 2   → generate_ddr  (retry loop)
  - fail + retry_count >= 2  → export_reports (best-effort, no infinite loop)
"""

import time
from typing import Literal

REQUIRED_SECTIONS = [
    "property_info",
    "property_issue_summary",
    "area_observations",
    "probable_root_causes",
    "severity_assessment",
    "recommended_actions",
    "missing_or_unclear",
]

MAX_RETRIES = 2


def quality_check(state: dict) -> dict:
    """
    LangGraph Node 5: Validate all 7 DDR sections for completeness.

    Reads:   state.ddr, state.retry_count
    Writes:  state.quality_passed, state.quality_issues,
             state.retry_count, state.node_log
    """
    logs   = _log(state, "Node 5 · quality_check: starting")
    ddr    = state.get("ddr", {})
    issues = []

    # ── Check all 7 required sections exist and are non-empty ─────────────────
    for section in REQUIRED_SECTIONS:
        val = ddr.get(section)
        if not val:
            issues.append(f"Section '{section}' is missing or empty.")
        elif isinstance(val, list) and len(val) == 0:
            issues.append(f"Section '{section}' is an empty list.")
        elif isinstance(val, str) and val.strip() in ("", "Not Available", "N/A"):
            issues.append(f"Section '{section}' contains only a placeholder value.")

    # ── Check area_observations have actual observations ───────────────────────
    areas = ddr.get("area_observations", [])
    empty_areas = [a.get("area", "?") for a in areas if not a.get("observations")]
    if empty_areas:
        issues.append(f"Areas with no observations: {empty_areas}")

    # ── Check at least one severity is Critical or High ───────────────────────
    severity_items = ddr.get("severity_assessment", [])
    if severity_items:
        has_high = any(
            item.get("severity") in ("Critical", "High")
            for item in severity_items
        )
        if not has_high:
            issues.append("No Critical or High severity items — assessment may be incomplete.")

    # ── Check recommended_actions cover immediate priorities ──────────────────
    actions = ddr.get("recommended_actions", [])
    if actions:
        has_immediate = any(a.get("priority") == "Immediate" for a in actions)
        if not has_immediate:
            issues.append("No Immediate priority actions found — check if critical issues are addressed.")

    passed = len(issues) == 0

    # ── Update retry count if we're going to retry ────────────────────────────
    retry_count = state.get("retry_count", 0)
    if not passed and retry_count < MAX_RETRIES:
        retry_count += 1
        logs.append(f"  QC failed — incrementing retry_count to {retry_count}")

    for issue in issues:
        logs.append(f"  QC issue: {issue}")
    logs.append(f"Node 5 · quality_check: {'PASSED' if passed else f'FAILED ({len(issues)} issues)'}")

    return {
        **state,
        "quality_passed": passed,
        "quality_issues": issues,
        "retry_count":    retry_count,
        "node_log":       logs,
    }


def route_after_quality(state: dict) -> Literal["export_reports", "generate_ddr"]:
    """
    Conditional edge function for LangGraph.

    - pass                           → export_reports
    - fail + retries remaining       → generate_ddr (retry)
    - fail + retries exhausted       → export_reports (best-effort)
    """
    if state["quality_passed"]:
        return "export_reports"
    if state.get("retry_count", 0) < MAX_RETRIES:
        return "generate_ddr"
    return "export_reports"


# ── Helper ─────────────────────────────────────────────────────────────────────
def _log(state: dict, message: str) -> list:
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
