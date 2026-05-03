# Configure MCP Server

## Purpose
Set up MCP server configuration using placeholder-based secrets, local environment files, and deterministic validation.

## Inputs
- MCP server name
- MCP package command and args
- Required secret environment variables

## Required Tools
- `tools/validate_mcp_config.py`
- `tools/validate_workflow.py`

## Output
- A repository-safe `mcp.json` that contains placeholders instead of live secrets
- A `.env.example` file documenting required secret variables
- Validation results for MCP configuration and workflow structure

## Steps
1. Inspect the existing `mcp.json` and identify any inline secrets that must be removed.
2. Replace inline secret values with placeholder references in the repository-safe configuration.
3. Create or update `.env.example` with the required secret variable names and comments.
4. Validate that `mcp.json` contains no live secret values and includes the required MCP server structure.
5. Validate this workflow file structure with `tools/validate_workflow.py`.
6. Return the updated file paths and validation status.
