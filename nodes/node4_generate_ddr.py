"""
Node 4 — generate_ddr
======================
Calls Groq LLM to generate structured DDR JSON from both documents.
Falls back to mock DDR in demo mode (no API key).
Get a free Groq key at: https://console.groq.com
"""

import json
import re
import sys
import time
import os

_NODES_DIR = os.path.dirname(os.path.abspath(__file__))
if _NODES_DIR not in sys.path:
    sys.path.insert(0, _NODES_DIR)

from prompts import DDR_GENERATION_SYSTEM, DDR_GENERATION_USER
from ddr_generator import MOCK_DDR


def generate_ddr(state: dict) -> dict:
    logs    = _log(state, "Node 4 · generate_ddr: starting")
    api_key = state.get("api_key")
    retry   = state.get("retry_count", 0)

    if retry > 0:
        logs.append(f"  Retry attempt #{retry}")

    if not api_key:
        logs.append("  No API key — using mock DDR (demo mode)")
        logs.append("Node 4 · generate_ddr: complete (mock)")
        return {**state, "ddr": MOCK_DDR, "node_log": logs}

    conflicts_str    = _fmt_conflicts(state.get("conflicts", []))
    validation_notes = _fmt_warnings(state.get("validation_issues", []))

    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage, SystemMessage

        llm  = ChatGroq(model="llama-3.3-70b-versatile", api_key=api_key,
                        max_tokens=4096, temperature=0)
        user = DDR_GENERATION_USER.format(
            inspection_text=state["inspection_text"],
            thermal_text=state["thermal_text"],
            conflicts_str=conflicts_str,
            validation_notes=validation_notes,
        )
        resp = llm.invoke([SystemMessage(content=DDR_GENERATION_SYSTEM),
                           HumanMessage(content=user)])
        raw  = re.sub(r"```json|```", "", resp.content).strip()
        ddr  = json.loads(raw)
        logs.append(f"  DDR generated: {len(ddr.get('area_observations', []))} area(s)")
        logs.append("Node 4 · generate_ddr: complete (LLM)")
        return {**state, "ddr": ddr, "node_log": logs}

    except json.JSONDecodeError as e:
        logs.append(f"  JSON parse error: {e} — using mock DDR")
        return {**state, "ddr": MOCK_DDR, "node_log": logs}
    except Exception as e:
        logs.append(f"  LLM failed: {e} — using mock DDR")
        return {**state, "ddr": MOCK_DDR, "node_log": logs}


def _fmt_conflicts(conflicts):
    if not conflicts:
        return ""
    lines = ["\n\nCONFLICTS DETECTED:"]
    for c in conflicts:
        lines += [f"  Area: {c.get('area','?')}",
                  f"  Inspection: {c.get('inspection_says','?')}",
                  f"  Thermal:    {c.get('thermal_says','?')}\n"]
    return "\n".join(lines)


def _fmt_warnings(issues):
    if not issues:
        return ""
    return "\n\nVALIDATION WARNINGS:\n" + "\n".join(f"  - {i}" for i in issues)


def _log(state, message):
    logs = list(state.get("node_log", []))
    logs.append(f"[{time.strftime('%H:%M:%S')}] {message}")
    return logs
