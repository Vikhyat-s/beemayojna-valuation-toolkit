# Limitations and Next Steps

This repo is much cleaner than the original spreadsheet-only project, but it is still a bounded student research tool rather than a production data platform.

## Current Limitations

- The model is still workbook-first. If the workbook has a bad assumption or a stale value, the code will carry that forward unless it is explicitly corrected.
- The peer set is only three listed life insurers, which makes relative valuation noisy.
- Some FY2025 values are workbook estimates rather than values pulled directly from fresh annual reports.
- The reporting layer is intentionally lightweight. It is good enough for GitHub review, but not a finished research product.
- FCFF is included because it was part of the original project. For insurers, FCFE and EV-based work are usually easier to defend.

## Next Steps That Would Improve It Most

- replace manual inputs with cleaned annual-report tables or CSV snapshots
- add insurer-specific metrics such as VNB and persistency in a structured way
- broaden the peer set before relying more heavily on comparables
- document source-by-source assumptions for embedded value and discount-rate choices
- add one-page company summary outputs instead of a single combined report
