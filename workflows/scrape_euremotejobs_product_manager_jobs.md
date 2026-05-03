# Scrape Euremotejobs Product Manager Jobs

## Purpose
Scrape up to 200 Euremotejobs listings matching English language and product manager filters, enrich each job from its detail page, deduplicate results, and export CSV and XLSX outputs with scrape metadata.

## Inputs
- Source site root URL
- Keyword filter: `product manager`
- Language filter: `english`
- Maximum number of jobs to export
- Output directory path

## Required Tools
- `tools/scrape_euremotejobs_jobs.py`
- `tools/export_jobs_spreadsheet.py`
- `tools/validate_jobs_dataset.py`
- `tools/validate_workflow.py`

## Output
- A JSON dataset of deduplicated enriched job listings
- A CSV export containing the requested columns
- An XLSX export containing the requested columns
- Validation results confirming required columns, row limits, and duplicate status

## Steps
1. Validate this workflow file structure with `tools/validate_workflow.py`.
2. Scrape the source site and collect candidate job URLs from sitemap and listing pages.
3. Open each job detail page, extract structured fields, and keep only jobs matching the English language and product manager filters.
4. Deduplicate the collected jobs by canonical job URL and stop after collecting the first 200 matching jobs.
5. Export the final dataset to JSON, CSV, and XLSX files in the target output directory.
6. Validate the exported dataset for required columns, row count, and duplicate-free output.
7. Return the output file paths and validation status.
