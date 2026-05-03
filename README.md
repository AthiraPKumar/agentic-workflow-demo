# Agentic Workflows Demo

This project demonstrates a small, workflow-driven automation system. Markdown files in `workflows/` define the exact steps to run, Python scripts in `tools/` perform deterministic work, and generated data is written to `outputs/`.

The included example workflow scrapes Product Manager jobs from Euremotejobs, filters for English-language listings, enriches each result from the job detail page, deduplicates by canonical job URL, and exports the result as JSON, CSV, and XLSX.

## Screenshots

![Project structure](docs/screenshots/project-structure.png)

![Workflow and tools](docs/screenshots/workflow-tools.png)

![Excel sheet output](docs/screenshots/excel-sheet-output.png)

![Output preview](docs/screenshots/output-preview.png)

## What This Project Does

- Stores repeatable automation instructions as Markdown workflows.
- Runs only purpose-built Python tools for scraping, exporting, validation, scaffolding, and MCP configuration checks.
- Produces externally usable job datasets in `outputs/euremotejobs_product_manager_english/`.
- Validates workflows, MCP configuration, required dataset columns, row limits, and duplicate-free job URLs.
- Keeps live secrets out of source code by using `.env` locally and placeholder references in `mcp.json`.

## Project Structure

```text
.
|-- AGENTS.md
|-- README.md
|-- mcp.json
|-- .env.example
|-- tools/
|   |-- scrape_euremotejobs_jobs.py
|   |-- export_jobs_spreadsheet.py
|   |-- validate_jobs_dataset.py
|   |-- validate_workflow.py
|   |-- validate_mcp_config.py
|   `-- scaffold_workflow.py
|-- workflows/
|   |-- scrape_euremotejobs_product_manager_jobs.md
|   |-- create_generic_workflow.md
|   |-- configure_mcp_server.md
|   |-- bootstrap_project.md
|   `-- workflow_template.md
`-- outputs/
    `-- euremotejobs_product_manager_english/
        |-- jobs.json
        |-- jobs.csv
        `-- jobs.xlsx
```

## Requirements

- Python 3.11 or newer
- Network access when running the live scraper
- Optional Firecrawl API key if you use the MCP server configuration

The current tools use Python standard library modules only.

## Setup

1. Clone the repository.
2. Copy `.env.example` to `.env`.
3. Replace placeholder values in `.env` with real local credentials.
4. Do not commit `.env`.

```powershell
Copy-Item .env.example .env
```

## Main Workflow

The Euremotejobs scraping workflow is documented in:

```text
workflows/scrape_euremotejobs_product_manager_jobs.md
```

It expects these outputs:

- `outputs/euremotejobs_product_manager_english/jobs.json`
- `outputs/euremotejobs_product_manager_english/jobs.csv`
- `outputs/euremotejobs_product_manager_english/jobs.xlsx`

## Run The Scrape

```powershell
python tools\validate_workflow.py workflows\scrape_euremotejobs_product_manager_jobs.md

python tools\scrape_euremotejobs_jobs.py `
  --base-url https://euremotejobs.com/ `
  --keyword "product manager" `
  --language english `
  --limit 200 `
  --output-json outputs\euremotejobs_product_manager_english\jobs.json

python tools\export_jobs_spreadsheet.py `
  --input-json outputs\euremotejobs_product_manager_english\jobs.json `
  --output-csv outputs\euremotejobs_product_manager_english\jobs.csv `
  --output-xlsx outputs\euremotejobs_product_manager_english\jobs.xlsx

python tools\validate_jobs_dataset.py `
  --csv outputs\euremotejobs_product_manager_english\jobs.csv `
  --json outputs\euremotejobs_product_manager_english\jobs.json `
  --max-rows 200
```

## Validate MCP Configuration

```powershell
python tools\validate_mcp_config.py mcp.json
```

The committed `mcp.json` uses `${FIRECRAWL_API_KEY}` instead of a live secret. Keep the real value in `.env`.

## Current Sample Output

The checked-in sample output contains 140 deduplicated Product Manager job records with these columns:

```text
title, company, location, remote_scope, language, keyword_match, salary,
job_type, seniority, posted_date, tags, summary, job_url, apply_url,
source_site, scraped_at
```

## Import To GitHub

After creating an empty repository on GitHub, connect and push this local project:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git branch -M main
git add .
git commit -m "Initial project import"
git push -u origin main
```

If the remote already exists, use:

```powershell
git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
```
