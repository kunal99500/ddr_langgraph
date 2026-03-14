"""
utils/ddr_generator.py
=======================
Standalone DDR generation utility.

Responsibilities:
  - Holds the MOCK_DDR for demo / fallback use
  - Provides a direct generate_ddr() function for use outside LangGraph
    (e.g. scripts, tests, or the original single-node app)
  - Direct Groq API call via urllib (no LangChain dependency needed here)

Get a free Groq API key at: https://console.groq.com
The LangGraph pipeline (node4_generate_ddr.py) uses LangChain + these prompts.
This module is the fallback / standalone path.
"""

import json
import re
import urllib.request
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────────
# MOCK DDR  (used in demo mode when no API key is provided)
# ──────────────────────────────────────────────────────────────────────────────

MOCK_DDR = {
    "property_info": {
        "name":               "Green Valley Residential Complex, Block C",
        "address":            "Green Valley Residential Complex, Block C",
        "inspection_date":    "March 5, 2025",
        "report_id":          "DDR-2025-0305-GV",
        "inspector":          "Rajesh Mehta",
        "thermal_technician": "Priya Subramaniam",
    },

    "property_issue_summary": (
        "The property is a 12-year-old 4-storey residential building (~3200 sq ft inspected). "
        "Multiple active moisture-related issues have been identified across the roof, external walls, "
        "internal corridor, and two residential units. Thermal imaging confirms and strengthens most "
        "visual observations, particularly in the eastern roof section, east and north facades, "
        "Unit 3B ceiling, Unit 4B bathroom, and the basement electrical room. "
        "The primary driver is likely waterproofing membrane failure on the roof combined with "
        "inadequate surface drainage, allowing moisture to permeate multiple building elements. "
        "One area (Unit 5A) was flagged by thermal scan but not visually inspected."
    ),

    "area_observations": [
        {
            "area": "Roof / Terrace",
            "observations": [
                "Waterproofing membrane deteriorating across the eastern section (~30 sq ft).",
                "Standing water near the parapet wall due to a blocked drainage outlet.",
                "Two hairline cracks along the concrete slab near the water tank base.",
                "Plaster peeling on the underside of the roof slab in Stairwell B.",
            ],
            "thermal_findings": (
                "Thermal scan (THERM-001) shows +7°C temperature differential on the eastern roof "
                "vs adjacent areas, confirming trapped moisture beneath the waterproofing membrane. "
                "Parapet wall shows an irregular warm band (35–39°C) indicating moisture ingress. "
                "Water tank base area is thermally normal."
            ),
            "image_refs": ["THERM-001", "THERM-002"],
        },
        {
            "area": "External Walls – North Facade",
            "observations": [
                "Extensive salt deposits (efflorescence) between 2nd and 3rd floor windows.",
                "No structural cracks observed on the north facade.",
            ],
            "thermal_findings": (
                "THERM-003 shows cooler patches (29–31°C vs 33°C expected) coinciding with "
                "efflorescence zones, confirming active moisture movement through the wall."
            ),
            "image_refs": ["THERM-003"],
        },
        {
            "area": "External Walls – East Facade",
            "observations": [
                "Multiple diagonal cracks (3–5mm width) near window corners on the 3rd floor.",
                "Paint blistering and flaking on ~60% of the east facade surface.",
                "Visible dampness at the base of the east wall – likely rising damp.",
            ],
            "thermal_findings": (
                "THERM-004 confirms cool zones at crack locations (30°C vs 33–34°C surroundings). "
                "Base of wall reads 27–29°C, significantly below ambient, confirming capillary moisture rise."
            ),
            "image_refs": ["THERM-004"],
        },
        {
            "area": "Internal Corridor – Ground Floor",
            "observations": [
                "Damp patches on the ceiling near Entry Gate 2.",
                "Plaster bulging (~0.5m x 0.4m) near the electrical conduit on the corridor ceiling.",
                "Minor surface cracks in floor tiles at the corridor centre.",
            ],
            "thermal_findings": (
                "THERM-005 shows the bulging plaster zone at 31°C vs 34°C average — trapped moisture "
                "confirmed. Electrical conduit area is thermally normal (34°C)."
            ),
            "image_refs": ["THERM-005"],
        },
        {
            "area": "Unit 3B – 2nd Floor",
            "observations": [
                "Water stains on the bedroom ceiling – likely seepage from Unit 4B above.",
                "Grout failure and mild efflorescence on bathroom wall tiles.",
                "Dampness near the window sill on the north wall.",
                "No structural cracks inside the unit.",
            ],
            "thermal_findings": (
                "THERM-006 confirms active moisture at the water stain zone (30°C vs 34°C ceiling). "
                "4°C delta indicates moderate seepage rate."
            ),
            "image_refs": ["THERM-006"],
        },
        {
            "area": "Unit 4B – 3rd Floor",
            "observations": [
                "Bathroom drain overflow reported – partial blockage suspected.",
                "Water seepage at the bathroom wall-floor junction.",
                "Ceiling in the living room is intact with no visible issues.",
            ],
            "thermal_findings": (
                "THERM-007 shows 28°C at the floor-wall junction vs 33°C on surrounding tiles "
                "(5°C delta) — significant moisture confirmed. No electrical hot spots found."
            ),
            "image_refs": ["THERM-007"],
        },
        {
            "area": "Electrical Room – Basement",
            "observations": [
                "Cable entry points not properly sealed – moisture intrusion risk.",
                "Minor water accumulation near the south wall.",
                "No active electrical faults observed, but moisture near DB board is a concern.",
            ],
            "thermal_findings": (
                "THERM-008 shows south wall at 26–28°C vs expected 30–31°C — continuous moisture. "
                "DB board surface is thermally normal (31°C). Floor shows 25°C consistent with standing water."
            ),
            "image_refs": ["THERM-008"],
        },
        {
            "area": "Unit 5A (Thermal Only – Not Visually Inspected)",
            "observations": [
                "Resident reported unusual wall coolness during evenings. Not visually inspected.",
            ],
            "thermal_findings": (
                "Exterior scan of Unit 5A north wall shows significant cool patch (27°C vs 33°C), "
                "consistent with active moisture. Full inspection strongly recommended."
            ),
            "image_refs": ["Image Not Available – Unit not accessed during inspection"],
        },
    ],

    "probable_root_causes": [
        {
            "issue": "Roof moisture ingress and waterproofing failure",
            "root_cause": (
                "Aged waterproofing membrane (12+ years) has reached end of service life. "
                "Blocked drainage is causing water ponding, accelerating deterioration and "
                "pushing moisture into the slab."
            ),
        },
        {
            "issue": "Rising damp on east and north facades",
            "root_cause": (
                "Absence or failure of a damp-proof course (DPC) at the wall base, combined "
                "with poor site drainage, allows groundwater to wick upward through masonry."
            ),
        },
        {
            "issue": "Unit 4B bathroom seepage affecting Unit 3B ceiling",
            "root_cause": (
                "Probable blockage in Unit 4B's bathroom drain causing recurring overflow. "
                "Coupled with failed waterproofing at the floor-wall junction, water percolates "
                "through the floor slab to Unit 3B below."
            ),
        },
        {
            "issue": "Facade cracks and paint failure",
            "root_cause": (
                "Thermal expansion and contraction over 12 years, combined with ongoing moisture "
                "exposure, has caused structural micro-cracking. Paint failure is secondary — "
                "driven by moisture behind the surface."
            ),
        },
        {
            "issue": "Basement moisture ingress",
            "root_cause": (
                "Unsealed cable entry points and absence of a waterproof membrane on the south "
                "wall allow groundwater and surface runoff to enter the electrical room."
            ),
        },
    ],

    "severity_assessment": [
        {
            "area":      "Roof / Terrace – Eastern Section",
            "severity":  "Critical",
            "reasoning": (
                "Active waterproofing failure with confirmed trapped moisture (ΔT +7°C). "
                "Standing water is accelerating structural slab deterioration. "
                "If unaddressed, seepage will worsen across multiple floors."
            ),
        },
        {
            "area":      "Basement Electrical Room",
            "severity":  "Critical",
            "reasoning": (
                "Moisture accumulation near the DB board is a safety hazard. "
                "Although no active fault is detected, continued ingress could cause "
                "short circuits or equipment failure."
            ),
        },
        {
            "area":      "Unit 4B – Bathroom Junction",
            "severity":  "High",
            "reasoning": (
                "Confirmed moisture seepage (ΔT 5°C) directly affecting Unit 3B below. "
                "Risk of structural slab degradation if unresolved."
            ),
        },
        {
            "area":      "East Facade – Cracks and Rising Damp",
            "severity":  "High",
            "reasoning": (
                "Active capillary moisture rise (ΔT 4–6°C below ambient) combined with diagonal "
                "cracks can lead to rebar corrosion and structural weakening over time."
            ),
        },
        {
            "area":      "North Facade – Efflorescence",
            "severity":  "Medium",
            "reasoning": (
                "Active moisture movement confirmed but no structural cracking observed. "
                "Primarily affects aesthetics and surface integrity for now."
            ),
        },
        {
            "area":      "Ground Floor Corridor",
            "severity":  "Medium",
            "reasoning": (
                "Bulging plaster with trapped moisture could fall and cause injury. "
                "Not structurally critical but poses a safety concern."
            ),
        },
        {
            "area":      "Unit 3B – Bedroom Ceiling",
            "severity":  "Medium",
            "reasoning": (
                "Moderate active seepage (ΔT 4°C). Will worsen if Unit 4B is not resolved. "
                "No structural damage observed yet."
            ),
        },
        {
            "area":      "Unit 5A (Unconfirmed)",
            "severity":  "Medium",
            "reasoning": (
                "Thermal anomaly suggests moisture but visual inspection is pending. "
                "Severity may be upgraded after inspection."
            ),
        },
    ],

    "recommended_actions": [
        {
            "priority": "Immediate",
            "area":     "Roof / Terrace",
            "action": (
                "Engage a licensed waterproofing contractor to clear the blocked roof drain, "
                "remove standing water, and apply emergency patching to the deteriorated eastern membrane."
            ),
        },
        {
            "priority": "Immediate",
            "area":     "Basement Electrical Room",
            "action": (
                "Seal all cable entry points with fire-rated waterproof sealant. "
                "Install a temporary drainage channel to divert floor water away from the DB board."
            ),
        },
        {
            "priority": "Immediate",
            "area":     "Unit 4B / Unit 3B",
            "action": (
                "Clear the bathroom drain blockage in Unit 4B. Apply waterproof membrane at the "
                "bathroom floor-wall junction after drying. Monitor Unit 3B ceiling for 2 weeks post-repair."
            ),
        },
        {
            "priority": "Short-term",
            "area":     "Roof / Terrace",
            "action": (
                "Commission a full waterproofing membrane replacement for the entire roof terrace. "
                "Include slope correction to ensure proper drainage toward outlets."
            ),
        },
        {
            "priority": "Short-term",
            "area":     "East and North Facades",
            "action": (
                "Treat rising damp with a chemical damp-proof course (DPC) injection. "
                "Re-plaster affected areas with salt-resistant render after treatment."
            ),
        },
        {
            "priority": "Short-term",
            "area":     "East Facade – Cracks",
            "action": (
                "Fill diagonal cracks using polymer-modified mortar. Apply anti-carbonation "
                "coating on repaired areas before repainting."
            ),
        },
        {
            "priority": "Short-term",
            "area":     "Unit 5A",
            "action": (
                "Schedule a detailed visual and thermal inspection within 30 days. "
                "Thermal anomaly suggests active moisture — do not delay."
            ),
        },
        {
            "priority": "Long-term",
            "area":     "North and East Facades",
            "action": (
                "Apply full external facade waterproofing coating (elastomeric paint system) "
                "after all repairs and surfaces are fully dry (minimum 28 days post-repair)."
            ),
        },
        {
            "priority": "Long-term",
            "area":     "Basement",
            "action": (
                "Install a sump pump or French drain system to permanently address "
                "groundwater ingress."
            ),
        },
    ],

    "additional_notes": [
        "All thermal readings were taken in late afternoon to maximise temperature differential (ΔT). "
        "Results are indicative — destructive testing is recommended in Critical zones before major repairs.",
        "The visual inspection was non-invasive. Final repair scope may change after opening affected areas.",
        "Unit 5A resident's complaint is corroborated by thermal findings. Prioritise for next inspection visit.",
        "All repair works should be carried out by licensed contractors. "
        "Post-repair thermal verification is recommended to confirm resolution.",
    ],

    "missing_or_unclear": [
        "Unit 5A: Visual inspection not conducted. Thermal data suggests moisture but scope is unknown.",
        "Roof drainage system: Full extent of blockage not determined during this inspection.",
        "Unit 4B plumbing pipe age and condition: Not Available — would clarify seepage source.",
        "Stairwell B plaster peeling: Extent of moisture behind plaster not assessed. No thermal image captured.",
        "Basement south wall waterproofing history: Not Available — no records provided.",
    ],
}


# ──────────────────────────────────────────────────────────────────────────────
# DIRECT API CALL  (no LangChain — plain urllib)
# ──────────────────────────────────────────────────────────────────────────────

_DDR_SYSTEM = """You are an expert building diagnostics report writer.
Generate a professional, client-friendly Detailed Diagnostic Report (DDR) as a JSON object.

Rules:
1. Do NOT invent facts not present in the source documents.
2. If information conflicts → mention the conflict with a "CONFLICT:" prefix.
3. If information is missing → write "Not Available".
4. Use simple, client-friendly language. Avoid technical jargon.
5. Avoid duplicate observations — merge overlapping findings from both documents.
6. Assign severity: Critical / High / Medium / Low with brief reasoning.
7. Return ONLY a valid JSON object — no markdown, no extra text.

Required JSON structure:
{
  "property_info": { "name":"","address":"","inspection_date":"","report_id":"","inspector":"","thermal_technician":"" },
  "property_issue_summary": "...",
  "area_observations": [{ "area":"","observations":[],"thermal_findings":"","image_refs":[] }],
  "probable_root_causes": [{ "issue":"","root_cause":"" }],
  "severity_assessment": [{ "area":"","severity":"Critical|High|Medium|Low","reasoning":"" }],
  "recommended_actions": [{ "priority":"Immediate|Short-term|Long-term","action":"","area":"" }],
  "additional_notes": [],
  "missing_or_unclear": []
}"""


def generate_ddr(
    inspection_text: str,
    thermal_text:    str,
    api_key:         str | None = None,
) -> dict:
    """
    Generate a DDR from inspection + thermal text.

    Uses the Anthropic API when api_key is provided.
    Falls back to MOCK_DDR when api_key is None (demo / offline mode).

    Args:
        inspection_text: Raw text from the inspection report.
        thermal_text:    Raw text from the thermal imaging report.
        api_key:         Anthropic API key (sk-ant-...).

    Returns:
        Structured DDR dictionary with all 7 sections.
    """
    if not api_key:
        return MOCK_DDR

    try:
        return _call_api(inspection_text, thermal_text, api_key)
    except Exception as e:
        print(f"[ddr_generator] API call failed: {e}. Returning mock DDR.")
        return MOCK_DDR


def _call_api(inspection_text: str, thermal_text: str, api_key: str) -> dict:
    """Make a direct POST to the Groq Chat Completions API and parse the DDR JSON."""
    user_prompt = (
        f"=== INSPECTION REPORT ===\n{inspection_text}\n\n"
        f"=== THERMAL IMAGING REPORT ===\n{thermal_text}\n\n"
        "Generate the DDR JSON as specified."
    )

    payload = json.dumps({
        "model":       "llama-3.3-70b-versatile",
        "max_tokens":  4096,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": _DDR_SYSTEM},
            {"role": "user",   "content": user_prompt},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type":  "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())

    raw = data["choices"][0]["message"]["content"]
    raw = re.sub(r"```json|```", "", raw).strip()
    return json.loads(raw)
