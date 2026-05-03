# Create Generic Workflow

## Purpose
Generate a new workflow markdown file that follows the repository standard and can be validated automatically.

## Inputs
- Workflow name
- Workflow purpose
- Required inputs
- Required tools
- Output description

## Required Tools
- `tools/scaffold_workflow.py`
- `tools/validate_workflow.py`

## Output
- A new markdown workflow in `workflows/`
- Validation result for the new workflow

## Steps
1. Normalize the requested workflow name into a filesystem-safe filename.
2. Generate the workflow markdown with all required sections.
3. Validate the generated workflow structure.
4. If validation fails, correct the workflow file and validate once more.
5. Return the workflow path and validation status.
