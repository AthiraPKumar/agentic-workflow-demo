from __future__ import annotations

import json
import re
import sys
from pathlib import Path


SECRET_PREFIXES = ("fc-", "sk-", "api_", "key_")
PLACEHOLDER_PATTERN = re.compile(r"^\$\{[A-Z0-9_]+\}$")


def validate_mcp_config(path: Path) -> dict[str, object]:
    errors: list[str] = []

    if not path.exists():
        return {"path": str(path), "valid": False, "errors": ["File does not exist"]}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"path": str(path), "valid": False, "errors": [f"Invalid JSON: {exc}"]}

    servers = data.get("mcpServers")
    if not isinstance(servers, dict) or not servers:
        errors.append("mcpServers must be a non-empty object")
        return {"path": str(path), "valid": False, "errors": errors}

    for server_name, config in servers.items():
        if not isinstance(config, dict):
            errors.append(f"{server_name}: config must be an object")
            continue

        if "command" not in config:
            errors.append(f"{server_name}: missing command")

        env = config.get("env", {})
        if env and not isinstance(env, dict):
            errors.append(f"{server_name}: env must be an object")
            continue

        for key, value in env.items():
            if not isinstance(value, str):
                errors.append(f"{server_name}: env value for {key} must be a string")
                continue

            if value.startswith(SECRET_PREFIXES):
                errors.append(f"{server_name}: {key} appears to contain a live secret")
            elif not PLACEHOLDER_PATTERN.match(value):
                errors.append(
                    f"{server_name}: {key} must use placeholder format like ${{{key}}}"
                )

    return {"path": str(path), "valid": not errors, "errors": errors}


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python tools/validate_mcp_config.py <mcp_json_path>")
        return 1

    result = validate_mcp_config(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
