# Project Bootstrap Workflow

## Purpose
Create the baseline repository structure required by `AGENTS.md` so future tasks can be executed through explicit workflows and deterministic tools.

## Inputs
- Repository root path

## Required Tools
- `tools/validate_workflow.py`

## Output
- Initialized repository with `workflows/`, `tools/`, and `.tmp/`
- Validated starter workflow documents

## Steps
1. Confirm the repository root is available and writable.
2. Ensure the directories `workflows/`, `tools/`, and `.tmp/` exist.
3. Create starter workflow documents for bootstrap and workflow creation.
4. Create deterministic helper tools for workflow validation and scaffolding.
5. Run `tools/validate_workflow.py` against each workflow file.
6. Record any validation errors in `.tmp/` and fix them before finishing.
7. Return a concise summary of created artifacts.
