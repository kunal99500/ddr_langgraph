"""
Node 3 — cross_reference
=========================
Compares inspection vs thermal report to find aligned areas, missing areas, conflicts.
Uses Groq LLM when api_key provided, otherwise uses heuristics.
Get a free key at: https://console.groq.com
"""

import json
import re
import sys
import time
import os
from pathlib import Path

_NODES_DIR = os.path.dirname(os.path.abspath(__file__))
if _NODES_DIR not in sys.path:
    sys.path.insert(0, _NODES_DIR)

from prompts import CROSS_REFERENCE_SYSTEM, CROSS_REFERENCE_USER


def cross_reference(state: dict) -> dict:
    logs    = _log(state, "Node 3 · cross_reference: starting")
    api_key = state.get("api_key")

    if not api_key:
        return _heuristic(state, logs)

    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage, SystemMessage

        llm  = ChatGroq(model="llama-3.3-70b-versatile", api_key=api_key,
                        max_tokens=1500, temperature=0)
        user = CROSS_REFERENCE_USER.format(
            inspection_text=state["inspection_text"][:3000],
            thermal_text=state["thermal_text"][:3000],
        )
        resp   = llm.invoke([SystemMessage(content=CROSS_REFERENCE_SYSTEM),
                             HumanMessage(content=user)])
        raw    = re.sub(r"```json|```", "", resp.content).strip()
        result = json.loads(raw)

        aligned   = result.get("aligned_areas",  [])
        missing   = result.get("missing_areas",  [])
        conflicts = result.get("conflicts",      [])
        logs.append(f"  LLM: {len(aligned)} aligned, {len(missing)} missing, {len(conflicts)} conflicts")
        logs.append("Node 3 · cross_reference: complete (LLM)")
        return {**state, "aligned_areas": aligned, "missing_areas": missing,
                "conflicts": conflicts, "node_log": logs}
    except Exception as e:
        logs.append(f"  LLM failed: {e} — using heuristic")
        return _heuristic(state, logs)


def _heuristic(state, logs):
    logs.append("  Using heuristic cross-reference (no API key)")
    keywords    = ["roof","terrace","corridor","basement","facade","unit",
                   "bathroom","electrical","stairwell","parapet"]
    insp_lower  = state["inspection_text"].lower()
    therm_lower = state["thermal_text"].lower()
    aligned   = [k for k in keywords if k in insp_lower and k in therm_lower]
    missing   = [k for k in keywords if k in insp_lower and k not in therm_lower]
    conflicts = []
    if "no structural" in insp_lower and "crack" in therm_lower:
        conflicts.append({"area": "Unknown",
                          "inspection_says": "No structural cracks noted",
                          "thermal_says": "Thermal anomaly at crack zones detected"})
    logs.append(f"  Heuristic: {len(aligned)} aligned, {len(missing)} missing, {len(conflicts)} conflicts")
    logs.append("Node 3 · cross_reference: complete (heuristic)")
    return {**state, "aligned_areas": aligned, "missing_areas": missing,
            "conflicts": conflicts, "node_log": logs}


def _log(state, message):
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
