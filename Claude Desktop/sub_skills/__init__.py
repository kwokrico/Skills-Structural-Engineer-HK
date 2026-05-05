"""
HK Structural Engineer (Claude Desktop) subskills package.

Each subskill module exposes:
  handle(prompt: str, context: dict) -> dict

Return value must be a structured payload, typically:
  {"format": "sections", "sections": [{"title": str, "bullets": [...], "notes": str}, ...]}
"""

