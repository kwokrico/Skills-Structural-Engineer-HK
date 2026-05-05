import os
import json
import sys

from typing import Any, Dict, List, Optional, Tuple


def _err(message: str, **extra: Any) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"status": "error", "error": message}
    payload.update(extra)
    return payload


def _as_sections(sections: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"format": "sections", "sections": sections}


def _professional_disclaimer() -> str:
    return (
        "Professional guidance only for Hong Kong structural engineering. "
        "Not a statutory submission and not a substitute for project-specific "
        "design verification against the latest Buildings Department requirements "
        "and applicable Codes of Practice."
    )


def _prompt_echo(prompt: str) -> str:
    p = (prompt or "").strip()
    return p if p else "—"


def _facts_section(context: Dict[str, Any]) -> Dict[str, Any]:
    keys: List[Tuple[str, str]] = [
        ("Project type", "project_type"),
        ("Storeys", "storeys"),
        ("Structural system", "structural_system"),
        ("Site constraints", "site_constraints"),
        ("Foundation type", "foundation_type"),
        ("Geotech notes", "geotech_notes"),
        ("Wind", "wind"),
        ("Seismic", "seismic"),
        ("Materials", "materials"),
        ("BIM", "bim"),
    ]

    bullets: List[str] = []
    for label, key in keys:
        if key in context and context.get(key) is not None:
            bullets.append(f"{label}: {context.get(key)}")
    return {"title": "Project facts (from context, if provided)", "bullets": bullets}


def _parse_markdown_sections(md: str) -> List[Dict[str, Any]]:
    """
    Parse a simple markdown subskill into structured sections.

    Supported format:
      - section headings start with: '### '
      - bullets start with: '- '
      - optional notes lines start with: 'Notes:'

    Anything before the first '### ' is ignored.
    """
    sections: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for raw_line in (md or "").splitlines():
        line = raw_line.rstrip("\n")
        if line.startswith("### "):
            if current:
                sections.append(current)
            current = {"title": line[4:].strip(), "bullets": []}
            continue

        if current is None:
            continue

        stripped = line.strip()
        if stripped.startswith("- "):
            current.setdefault("bullets", []).append(stripped[2:].strip())
        elif stripped.startswith("Notes:"):
            current["notes"] = stripped[len("Notes:") :].strip()
        elif stripped:
            # Non-empty line inside a section: treat as notes continuation.
            existing = current.get("notes")
            current["notes"] = f"{existing}\n{stripped}" if existing else stripped

    if current:
        sections.append(current)

    # Remove empty bullets key for cleaner output
    for s in sections:
        if isinstance(s.get("bullets"), list) and not s["bullets"]:
            s.pop("bullets", None)
    return sections


class HKStructuralEngineerDispatcher:
    def __init__(self):
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.sub_skills_base = os.path.join(self.base_path, "sub_skills")

        # Subskills are implemented as markdown files in ./sub_skills (no extra SKILL.md files).
        self.subskills = {
            "statutory_regulatory": "statutory_regulatory.md",
            "lateral_loads": "lateral_loads.md",
            "foundation_engineering": "foundation_engineering.md",
            "structural_modeling": "structural_modeling.md",
            "submission_procedures": "submission_procedures.md",
            "site_supervision_tcp": "site_supervision_tcp.md",
            "buildability_assessment": "buildability_assessment.md",
            "materials_technology": "materials_technology.md",
            "bim_coordination": "bim_coordination.md",
            "project_management_hk": "project_management_hk.md",
            "professional_ethics": "professional_ethics.md",
            "geotechnical_interface": "geotechnical_interface.md",
            "existing_building_works": "existing_building_works.md",
            "mic_design_logistics": "mic_design_logistics.md",
        }

    def list_subskills(self) -> Dict[str, Any]:
        return {"status": "success", "subskills": sorted(self.subskills.keys())}

    def route(self, subskill: str, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Routes the request to a markdown-implemented subskill.

        Contract:
          - subskill: one of list_subskills()
          - prompt: user request, question, or task instruction
          - context: optional structured project facts (materials, scheme, site constraints, etc.)
        """
        if subskill not in self.subskills:
            return _err("Subskill not recognized.", subskill=subskill, known_subskills=sorted(self.subskills.keys()))

        rel_path = self.subskills[subskill]
        file_path = os.path.join(self.sub_skills_base, rel_path)
        try:
            if not os.path.isfile(file_path):
                return _err("Subskill file not found.", subskill=subskill, file=file_path)

            with open(file_path, "r", encoding="utf-8") as f:
                md = f.read()

            sections = _parse_markdown_sections(md)
            ctx = context or {}

            # Standard wrapper sections.
            header = {
                "title": "Scope",
                "bullets": [
                    f"Prompt received: {_prompt_echo(prompt)}",
                    "This output provides HK-specific professional guidance (workflow, checklists, risks) and does not quote proprietary code text verbatim.",
                ],
            }

            sections_out = [header] + sections + [_facts_section(ctx), {"title": "Professional note", "notes": _professional_disclaimer()}]
            return {"status": "success", "subskill": subskill, "result": _as_sections(sections_out)}
        except Exception as e:
            return _err("Dispatcher file/parse error.", subskill=subskill, file=file_path, details=str(e))


def main():
    try:
        # Standard input for Claude Desktop Skills
        raw_input = sys.stdin.read()
        if not raw_input:
            return

        input_data = json.loads(raw_input)
        tool_name = input_data.get("tool")
        arguments = input_data.get("arguments", {})

        dispatcher = HKStructuralEngineerDispatcher()

        if tool_name == "list_subskills":
            result = dispatcher.list_subskills()
        elif tool_name == "route":
            subskill = arguments.get("subskill")
            prompt = arguments.get("prompt")
            context = arguments.get("context")
            if not isinstance(subskill, str) or not subskill.strip():
                result = _err("Missing required string argument: subskill")
            elif not isinstance(prompt, str) or not prompt.strip():
                result = _err("Missing required string argument: prompt")
            elif context is not None and not isinstance(context, dict):
                result = _err("If provided, context must be an object/dict.")
            else:
                result = dispatcher.route(subskill=subskill.strip(), prompt=prompt, context=context)
        else:
            result = _err(f"Unknown tool: {tool_name}", known_tools=["list_subskills", "route"])

        sys.stdout.write(json.dumps(result))

    except Exception as e:
        sys.stdout.write(json.dumps(_err(f"Dispatcher Error: {str(e)}")))


if __name__ == "__main__":
    main()