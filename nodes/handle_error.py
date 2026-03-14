"""
handle_error — Terminal error node
====================================
Called when validation fails fatally (empty documents, unreadable files).
Logs the error and halts the pipeline by routing to END.
"""

import time


def handle_error(state: dict) -> dict:
    """
    LangGraph error terminal node.

    Reads:   state.validation_errors
    Writes:  state.error, state.node_log
    """
    logs   = _log(state, "handle_error: pipeline halted due to fatal error")
    errors = state.get("validation_errors", ["Unknown error"])

    for e in errors:
        logs.append(f"  FATAL: {e}")

    error_msg = "Pipeline failed: " + "; ".join(errors)
    logs.append(f"  → {error_msg}")

    return {**state, "error": error_msg, "node_log": logs}


# ── Helper ─────────────────────────────────────────────────────────────────────
def _log(state: dict, message: str) -> list:
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
