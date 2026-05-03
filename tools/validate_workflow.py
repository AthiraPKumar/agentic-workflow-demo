from __future__ import annotations

import json
import sys
from pathlib import Path


REQUIRED_HEADINGS = [
    "# ",
    "## Purpose",
    "## Inputs",
    "## Required Tools",
    "## Output",
    "## Steps",
]


def validate_workflow(path: Path) -> dict[str, object]:
    errors: list[str] = []

    if not path.exists():
        return {"path": str(path), "valid": False, "errors": ["File does not exist"]}

    content = path.read_text(encoding="utf-8")

    for heading in REQUIRED_HEADINGS:
        if heading not in content:
            errors.append(f"Missing heading: {heading}")

    lines = content.splitlines()
    if not lines or not lines[0].startswith("# "):
        errors.append("First line must be a level-1 title")

    return {"path": str(path), "valid": not errors, "errors": errors}


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python tools/validate_workflow.py <workflow_path>")
        return 1

    target = Path(sys.argv[1])
    result = validate_workflow(target)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
