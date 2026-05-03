from __future__ import annotations

import sys
from pathlib import Path


TEMPLATE = """# {title}

## Purpose
{purpose}

## Inputs
- Add required inputs

## Required Tools
- Add required tools

## Output
- Add expected outputs

## Steps
1. Describe the first action.
2. Describe the second action.
3. Describe the validation action.
"""


def slugify(name: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in name.strip())
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned.strip("_") or "new_workflow"


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python tools/scaffold_workflow.py <workflow_name> <purpose>")
        return 1

    workflow_name, purpose = sys.argv[1], sys.argv[2]
    filename = f"{slugify(workflow_name)}.md"
    target = Path("workflows") / filename

    if target.exists():
        print(f"Workflow already exists: {target}")
        return 2

    target.write_text(
        TEMPLATE.format(title=workflow_name.strip(), purpose=purpose.strip()),
        encoding="utf-8",
    )
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
