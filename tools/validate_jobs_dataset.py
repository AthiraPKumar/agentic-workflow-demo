from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


REQUIRED_COLUMNS = [
    "title",
    "company",
    "location",
    "remote_scope",
    "language",
    "keyword_match",
    "salary",
    "job_type",
    "seniority",
    "posted_date",
    "tags",
    "summary",
    "job_url",
    "apply_url",
    "source_site",
    "scraped_at",
]


def validate_dataset(csv_path: Path, json_path: Path, max_rows: int) -> dict[str, object]:
    errors: list[str] = []
    if not csv_path.exists():
        errors.append(f"Missing CSV file: {csv_path}")
    if not json_path.exists():
        errors.append(f"Missing JSON file: {json_path}")
        return {"valid": False, "errors": errors}

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    jobs = payload.get("jobs", [])
    if len(jobs) > max_rows:
        errors.append(f"Row count {len(jobs)} exceeds max_rows {max_rows}")

    job_urls = [job.get("job_url", "") for job in jobs]
    if len(job_urls) != len(set(job_urls)):
        errors.append("Duplicate job_url values found in JSON dataset")

    for job in jobs:
        missing = [column for column in REQUIRED_COLUMNS if column not in job]
        if missing:
            errors.append(f"Missing columns in job record: {', '.join(missing)}")
            break

    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            rows = list(reader)
        if not rows:
            errors.append("CSV file is empty")
        else:
            header = rows[0]
            if header != REQUIRED_COLUMNS:
                errors.append("CSV header does not match required columns")

    return {
        "valid": not errors,
        "errors": errors,
        "row_count": len(jobs),
        "columns": REQUIRED_COLUMNS,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--json", required=True)
    parser.add_argument("--max-rows", type=int, default=200)
    args = parser.parse_args()

    result = validate_dataset(Path(args.csv), Path(args.json), args.max_rows)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
