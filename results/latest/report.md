# BeemaYojna Working Report

Source workbook: `data/raw/BAV Project Sheet BeemaYojna.xlsx`

This file is the quick read. The raw workbook is still the starting point, but the numbers here come from the Python implementation in this repo.

## What This Covers

The current pass only covers LIC, SBI Life, and HDFC Life. It keeps the original project scope on Indian life insurers instead of pretending this is already a generic valuation engine.

## Short Read On Each Company

### LIC
LIC is the scale outlier in this set. The solvency position and earnings base are hard to ignore, but comparing it directly with private peers gets messy because disclosure on embedded-value assumptions is thinner and the business mix is less agile.

What matters for interpretation:
- The presentation flags LIC's embedded-value assumptions as less comparable with the private peers, especially around discount-rate choices.
- Sensitivity disclosure is much lighter than what SBI Life and HDFC Life provide in their investor materials.

### SBI Life
SBI Life looks like the cleanest middle ground in the peer set: strong bank distribution, good operating discipline, and fewer disclosure headaches than LIC.

What matters for interpretation:
- Sensitivity tables are detailed enough to make assumption changes easier to reason about.
- The company is a useful benchmark in this repo because its growth, profitability, and disclosure quality are relatively balanced.

### HDFC Life
HDFC Life reads as the growth case in the group. Margins are not the headline story, but disclosures are stronger and the business mix is easier to underwrite than LIC.

What matters for interpretation:
- Actuarial sensitivity disclosure is stronger here than in LIC, which makes the valuation assumptions easier to challenge.
- Expense intensity should be read together with channel investment and persistency trends, not in isolation.

## Base-Case Numbers

| Company | FCFF | FCFE | Relative | Market |
| --- | ---: | ---: | ---: | ---: |
| LIC | ₹1,430,890.08 Cr | ₹1,459,582.61 Cr | ₹1,704,468.36 Cr | ₹603,120.16 Cr |
| SBI Life | ₹168,462.35 Cr | ₹144,192.56 Cr | ₹104,560.19 Cr | ₹180,398.00 Cr |
| HDFC Life | ₹136,892.53 Cr | ₹157,270.71 Cr | ₹117,703.96 Cr | ₹169,176.00 Cr |

## How To Read These Numbers

- FCFE is usually the cleaner signal for insurers here. FCFF is included because it was part of the original project, not because it is automatically the best lens for this sector.
- Relative valuation is only a triangulation tool in this repo. With three companies, the peer set is too small to treat those multiples as a final answer.
- The scenario and sensitivity outputs are there to show model dependence, especially around terminal growth and discount rates.

## Workbook Mismatches Worth Checking

- LIC: Python FCFF and workbook FCFF differ by more than 5%, so that block should be read with extra caution.