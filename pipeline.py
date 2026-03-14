"""
DDR LangGraph Pipeline — Graph Assembly
========================================
Each node is imported directly by file path using importlib,
avoiding any package-name conflicts on Windows with LangGraph's own internals.
"""

import sys
import importlib.util
from pathlib import Path
from typing import List, Dict, Any
from typing_extensions import TypedDict

# ── Resolve project root ───────────────────────────────────────────────────────
ROOT       = Path(__file__).resolve().parent
NODES_DIR  = ROOT / "nodes"
UTILS_DIR  = ROOT / "utils"

for p in [str(ROOT), str(UTILS_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

# ── Import langgraph ───────────────────────────────────────────────────────────
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver


# ── Load each node directly by file path ──────────────────────────────────────
def _load_node(filename: str):
    path = NODES_DIR / filename
    spec = importlib.util.spec_from_file_location(filename[:-3], path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_n1 = _load_node("node1_extract_documents.py")
_n2 = _load_node("node2_validate_inputs.py")
_n3 = _load_node("node3_cross_reference.py")
_n4 = _load_node("node4_generate_ddr.py")
_n5 = _load_node("node5_quality_check.py")
_n6 = _load_node("node6_export_reports.py")
_ne = _load_node("handle_error.py")

extract_documents      = _n1.extract_documents
validate_inputs        = _n2.validate_inputs
route_after_validation = _n2.route_after_validation
cross_reference        = _n3.cross_reference
generate_ddr           = _n4.generate_ddr
quality_check          = _n5.quality_check
route_after_quality    = _n5.route_after_quality
export_reports         = _n6.export_reports
handle_error           = _ne.handle_error


# ──────────────────────────────────────────────────────────────────────────────
# SHARED STATE
# ──────────────────────────────────────────────────────────────────────────────

class DDRState(TypedDict, total=False):
    inspection_path:   str
    thermal_path:      str
    api_key:           str
    inspection_text:   str
    thermal_text:      str
    extracted_images:  list
    validation_passed: bool
    validation_errors: list
    validation_issues: list
    conflicts:         list
    aligned_areas:     list
    missing_areas:     list
    ddr:               dict
    retry_count:       int
    quality_passed:    bool
    quality_issues:    list
    output_pdf:        str
    output_docx:       str
    output_json:       str
    node_log:          list
    error:             str


# ──────────────────────────────────────────────────────────────────────────────
# GRAPH ASSEMBLY
# ──────────────────────────────────────────────────────────────────────────────

def build_graph():
    """
    Assemble and compile the DDR LangGraph pipeline.

    Flow:
        extract_documents
              ↓
        validate_inputs ──(fail)──→ handle_error → END
              ↓ (pass)
        cross_reference
              ↓
        generate_ddr ←─────────────────────────┐
              ↓                                 │ retry (up to 2x)
        quality_check ──(fail + retries left)──┘
              ↓ (pass or retries exhausted)
        export_reports → END
    """
    graph = StateGraph(DDRState)

    graph.add_node("extract_documents", extract_documents)
    graph.add_node("validate_inputs",   validate_inputs)
    graph.add_node("cross_reference",   cross_reference)
    graph.add_node("generate_ddr",      generate_ddr)
    graph.add_node("quality_check",     quality_check)
    graph.add_node("export_reports",    export_reports)
    graph.add_node("handle_error",      handle_error)

    graph.set_entry_point("extract_documents")

    graph.add_edge("extract_documents", "validate_inputs")
    graph.add_edge("cross_reference",   "generate_ddr")
    graph.add_edge("generate_ddr",      "quality_check")
    graph.add_edge("export_reports",    END)
    graph.add_edge("handle_error",      END)

    graph.add_conditional_edges(
        "validate_inputs", route_after_validation,
        {"cross_reference": "cross_reference", "handle_error": "handle_error"},
    )
    graph.add_conditional_edges(
        "quality_check", route_after_quality,
        {"export_reports": "export_reports", "generate_ddr": "generate_ddr"},
    )

    return graph.compile(checkpointer=MemorySaver())


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def make_initial_state(
    inspection_path: str = None,
    thermal_path:    str = None,
    api_key:         str = None,
) -> DDRState:
    return DDRState(
        inspection_path  = inspection_path,
        thermal_path     = thermal_path,
        api_key          = api_key,
        inspection_text  = "",
        thermal_text     = "",
        extracted_images = [],
        validation_passed  = False,
        validation_errors  = [],
        validation_issues  = [],
        conflicts          = [],
        aligned_areas      = [],
        missing_areas      = [],
        ddr                = None,
        retry_count        = 0,
        quality_passed     = False,
        quality_issues     = [],
        output_pdf         = None,
        output_docx        = None,
        output_json        = None,
        node_log           = [],
        error              = None,
    )


def run_pipeline(
    inspection_path: str  = None,
    thermal_path:    str  = None,
    api_key:         str  = None,
    thread_id:       str  = "ddr-run-1",
    verbose:         bool = True,
) -> DDRState:
    graph  = build_graph()
    state  = make_initial_state(inspection_path, thermal_path, api_key)
    config = {"configurable": {"thread_id": thread_id}}
    final  = graph.invoke(state, config=config)

    if verbose:
        print("\n" + "="*60 + "\nDDR PIPELINE — EXECUTION LOG\n" + "="*60)
        for line in final.get("node_log", []):
            print(line)
        print("="*60)
        if final.get("error"):
            print(f"\n❌  FAILED : {final['error']}")
        else:
            print(f"\n✅  SUCCESS")
            print(f"    PDF  → {final.get('output_pdf')}")
            print(f"    DOCX → {final.get('output_docx')}")
            print(f"    JSON → {final.get('output_json')}")
        print("="*60 + "\n")

    return final


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Run DDR LangGraph pipeline")
    p.add_argument("--inspection", help="Path to inspection report (PDF/TXT)")
    p.add_argument("--thermal",    help="Path to thermal report (PDF/TXT)")
    p.add_argument("--api-key",    default=None, help="Groq API key")
    a = p.parse_args()
    run_pipeline(a.inspection, a.thermal, a.api_key)