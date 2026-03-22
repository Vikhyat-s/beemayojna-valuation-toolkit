# BeemaYojna Valuation Toolkit

This repo started as a BAV project on Indian life insurers. The original submission was a slide deck plus an Excel model. This version keeps those files, but moves the main analysis into code so the study is easier to audit, rerun, and explain.

## What Is In This Repo

- the original workbook and presentation under `data/raw/`
- a Python package that reads the workbook and rebuilds the main ratio and valuation logic
- tests that lock key numbers back to the source model
- generated CSV, Markdown, and SVG outputs for quick review on GitHub
- research notes on the parts of the analysis that are still judgment-heavy

## Why I Reworked It

- the spreadsheet was fine for the class project, but hard to review line by line
- keeping the logic in code makes it easier to catch formula mistakes and rerun the model
- the repo now separates raw inputs, math, narrative notes, and generated outputs
- it still feels like the original project instead of a generic finance template

## Current Scope

- companies covered: LIC, SBI Life, HDFC Life
- time period: FY2023 to FY2025 inputs carried over from the workbook
- models included: ratios, CAPM/WACC, FCFF, FCFE, and a small relative valuation layer using `P/B` and `P/EV`
- scenario work: simple base, bull, and bear shifts plus sensitivity grids

## What Is Still Manual

- some FY25 and market-reference inputs are whatever was already baked into the workbook
- this repo does not pull Bloomberg or annual-report data automatically
- the accounting-quality notes are research notes, not hard-coded scores
- relative valuation is only a sense check because the peer set is very small

## Repository Layout

```text
.
├── data/raw/                 # original workbook and presentation
├── data/processed/           # normalized JSON output from `bav ingest`
├── docs/research/            # methodology, caveats, and disclosure notes
├── notebooks/                # optional walkthrough notebook
├── results/latest/           # generated report artifacts
├── src/bav/                  # package source
├── tests/                    # unit, regression, and CLI smoke tests
└── .github/workflows/ci.yml  # lint, type-check, and test automation
```

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .[dev]
```

Run the main commands:

```bash
bav --workbook data/raw/BAV\ Project\ Sheet\ BeemaYojna.xlsx ingest
bav value --company LIC --model fcff
bav sensitivity --company SBILIFE --scenario-set base
bav report --all-companies --output-dir results/latest
```

Or use the convenience targets:

```bash
make test
make report
```

## Main Files To Read

- `src/bav/ingest.py` for workbook parsing
- `src/bav/valuation.py` for the valuation math
- `docs/research/methodology.md` for the modeling choices
- `docs/research/limitations.md` for the parts that still need work
- `results/latest/report.md` for the fastest way to review the current run

## Sample Outputs

- [Generated report](results/latest/report.md)
- [Peer metrics CSV](results/latest/peer_metrics.csv)
- [Valuation summary CSV](results/latest/valuation_summary.csv)
- [Scenario summary CSV](results/latest/scenario_summary.csv)

![Valuation comparison](results/latest/valuation_comparison.svg)

![Peer multiples](results/latest/peer_multiples.svg)

## Notes On Interpretation

- LIC's FCFF block in the original workbook appears to have at least one inconsistency, so the code version standardizes the formula instead of copying that exact cell logic.
- For insurers, FCFE and EV-based comparisons are usually more intuitive than raw FCFF. Both are kept here because the original project used both.
- The point of the scenario and sensitivity work is to show how assumption-heavy the output is, not to suggest false precision.
- The repo is intentionally narrow. It is better to be explicit about three companies than to pretend this is already a finished sector-wide platform.


