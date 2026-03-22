# Methodology

## Why This Repo Is Structured This Way

The starting point for this project was an Excel model, not a Python package. Rather than pretending the spreadsheet never existed, this repo keeps it in `data/raw/` and treats it as the first source of truth for the numbers that were already part of the project.

The decision to stay workbook-first in v1 was deliberate:

- most insurer-specific fields in the model were already entered manually
- the goal here was to make the existing analysis auditable before trying to automate everything
- a smaller but honest repo is better than a broader pipeline built on shaky assumptions

## Coverage

This repository only covers listed Indian life insurers: LIC, SBI Life, and HDFC Life. The latest historical year in the workbook is FY2025, and that year is what the code currently treats as the latest observation for most comparisons.

## What Was Moved Into Code

- workbook ingestion, so each company is mapped into a named data object
- ratio extraction, so the peer comparison is not trapped in worksheet layout
- CAPM, bottom-up beta, and WACC helpers
- two-stage FCFF and FCFE logic
- scenario shifts and sensitivity grids
- report generation for CSV, Markdown, and SVG outputs

## Choices That Matter

- The code standardizes DCF formulas instead of reproducing every spreadsheet cell exactly.
- Relative valuation uses only the other listed peers in this repo, which keeps the logic simple but also makes the result unstable.
- Bull and bear cases are stress tests, not forecast claims.

## Known Caveats

- The LIC FCFF block in the source workbook appears to contain at least one formula inconsistency. The code keeps the workbook output for reference, but does not copy that exact cell logic into the main valuation function.
- Some projected inputs in the workbook are manual estimates from reports and presentations rather than fresh filings pulled by code.
- The peer set is intentionally small, so relative valuation should be read as triangulation rather than a final target price.
- Insurers are awkward candidates for generic corporate-DCF treatment. FCFF is kept here because it was part of the original project, not because it is always the cleanest method for this sector.
