from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


def as_sections(sections: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Standard payload for Claude Desktop rendering.

    Each item in `sections` should be:
      - title: str
      - bullets: list[str] (optional)
      - notes: str (optional)
    """

    return {"format": "sections", "sections": sections}


def professional_disclaimer() -> str:
    return (
        "Professional guidance only for Hong Kong structural engineering. "
        "Not a statutory submission and not a substitute for project-specific "
        "design verification against the latest Buildings Department requirements "
        "and applicable Codes of Practice."
    )


def _get(context: Dict[str, Any], key: str, default: Any = None) -> Any:
    val = context.get(key, default)
    return default if val is None else val


@dataclass(frozen=True)
class ProjectFacts:
    project_type: Optional[str] = None
    storeys: Optional[int] = None
    structural_system: Optional[str] = None
    site_constraints: Optional[str] = None
    foundation_type: Optional[str] = None
    geotech_notes: Optional[str] = None
    wind: Optional[str] = None
    seismic: Optional[str] = None
    materials: Optional[str] = None
    bim: Optional[bool] = None


def parse_project_facts(context: Dict[str, Any]) -> ProjectFacts:
    # NOTE: We keep keys aligned with Claude Desktop `route.context` schema in SKILL.md.
    storeys = _get(context, "storeys")
    try:
        storeys_int = int(storeys) if storeys is not None else None
    except Exception:
        storeys_int = None

    return ProjectFacts(
        project_type=_get(context, "project_type"),
        storeys=storeys_int,
        structural_system=_get(context, "structural_system"),
        site_constraints=_get(context, "site_constraints"),
        foundation_type=_get(context, "foundation_type"),
        geotech_notes=_get(context, "geotech_notes"),
        wind=_get(context, "wind"),
        seismic=_get(context, "seismic"),
        materials=_get(context, "materials"),
        bim=_get(context, "bim"),
    )


def facts_section(facts: ProjectFacts) -> Dict[str, Any]:
    # Build a compact "project facts" section (only includes keys we already have).
    bullets: List[str] = []
    mapping = [
        ("Project type", facts.project_type),
        ("Storeys", facts.storeys),
        ("Structural system", facts.structural_system),
        ("Site constraints", facts.site_constraints),
        ("Foundation type", facts.foundation_type),
        ("Geotech notes", facts.geotech_notes),
        ("Wind", facts.wind),
        ("Seismic", facts.seismic),
        ("Materials", facts.materials),
        ("BIM", facts.bim),
    ]
    for label, value in mapping:
        if value is not None:
            bullets.append(f"{label}: {value}")
    return {"title": "Project facts (from context, if provided)", "bullets": bullets}


def prompt_echo(prompt: str) -> str:
    # Prevent empty prompts from producing confusing UI output.
    p = (prompt or "").strip()
    return p if p else "—"

