"""
nodes/__init__.py
-----------------
Loads every node by absolute file path using importlib.
No relative imports — avoids all conflicts with LangGraph's own 'nodes' namespace.
"""

import importlib.util
import sys
from pathlib import Path

_DIR = Path(__file__).resolve().parent   # always points to the nodes/ folder


def _load(filename: str):
    path = _DIR / filename
    name = filename.replace(".py", "").replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod  = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod          # register so internal imports resolve
    spec.loader.exec_module(mod)
    return mod


_n1 = _load("node1_extract_documents.py")
_n2 = _load("node2_validate_inputs.py")
_n3 = _load("node3_cross_reference.py")
_n4 = _load("node4_generate_ddr.py")
_n5 = _load("node5_quality_check.py")
_n6 = _load("node6_export_reports.py")
_ne = _load("handle_error.py")

extract_documents      = _n1.extract_documents
validate_inputs        = _n2.validate_inputs
route_after_validation = _n2.route_after_validation
cross_reference        = _n3.cross_reference
generate_ddr           = _n4.generate_ddr
quality_check          = _n5.quality_check
route_after_quality    = _n5.route_after_quality
export_reports         = _n6.export_reports
handle_error           = _ne.handle_error

__all__ = [
    "extract_documents",
    "validate_inputs",   "route_after_validation",
    "cross_reference",
    "generate_ddr",
    "quality_check",     "route_after_quality",
    "export_reports",
    "handle_error",
]
