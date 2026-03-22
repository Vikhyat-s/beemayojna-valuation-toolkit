from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import TypedDict

from openpyxl import load_workbook as openpyxl_load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from bav.models import (
    AnalysisDataset,
    CapitalStructure,
    CompanyFinancials,
    MarketInputs,
    ValuationAssumptions,
)

DEFAULT_WORKBOOK_PATH = Path("data/raw/BAV Project Sheet BeemaYojna.xlsx")


class CompanyMeta(TypedDict):
    name: str
    financial_sheet: str
    ratio_cols: tuple[int, int, int]
    wacc_col: int
    fcff_row: int
    fcff_block: tuple[int, int]
    fcfe_row: int
    fcfe_block: tuple[int, int]
    thesis: str
    accounting_notes: list[str]


COMPANY_ORDER: list[str] = ["LIC", "SBILIFE", "HDFCLIFE"]

COMPANY_METADATA: dict[str, CompanyMeta] = {
    "LIC": {
        "name": "Life Insurance Corporation of India",
        "financial_sheet": "LIC_financials",
        "ratio_cols": (2, 3, 4),
        "wacc_col": 2,
        "fcff_row": 5,
        "fcff_block": (4, 5),
        "fcfe_row": 5,
        "fcfe_block": (4, 5),
        "thesis": (
            "LIC is the scale outlier in this set. The solvency position and earnings base are hard "
            "to ignore, but comparing it directly with private peers gets messy because disclosure on "
            "embedded-value assumptions is thinner and the business mix is less agile."
        ),
        "accounting_notes": [
            "The presentation flags LIC's embedded-value assumptions as less comparable with the private peers, especially around discount-rate choices.",
            "Sensitivity disclosure is much lighter than what SBI Life and HDFC Life provide in their investor materials.",
        ],
    },
    "SBILIFE": {
        "name": "SBI Life Insurance Company",
        "financial_sheet": "SBI Life_financials",
        "ratio_cols": (7, 8, 9),
        "wacc_col": 5,
        "fcff_row": 6,
        "fcff_block": (9, 10),
        "fcfe_row": 6,
        "fcfe_block": (9, 10),
        "thesis": (
            "SBI Life looks like the cleanest middle ground in the peer set: strong bank distribution, "
            "good operating discipline, and fewer disclosure headaches than LIC."
        ),
        "accounting_notes": [
            "Sensitivity tables are detailed enough to make assumption changes easier to reason about.",
            "The company is a useful benchmark in this repo because its growth, profitability, and disclosure quality are relatively balanced.",
        ],
    },
    "HDFCLIFE": {
        "name": "HDFC Life Insurance Company",
        "financial_sheet": "HDFC Life_financials",
        "ratio_cols": (12, 13, 14),
        "wacc_col": 8,
        "fcff_row": 7,
        "fcff_block": (15, 16),
        "fcfe_row": 7,
        "fcfe_block": (15, 16),
        "thesis": (
            "HDFC Life reads as the growth case in the group. Margins are not the headline story, but "
            "disclosures are stronger and the business mix is easier to underwrite than LIC."
        ),
        "accounting_notes": [
            "Actuarial sensitivity disclosure is stronger here than in LIC, which makes the valuation assumptions easier to challenge.",
            "Expense intensity should be read together with channel investment and persistency trends, not in isolation.",
        ],
    },
}

RESEARCH_NOTES = {
    "methodology": (
        "This repo keeps the workbook as the source of truth for raw inputs, but rewrites the core "
        "valuation logic in Python so the model can be tested and rerun without digging through cells."
    ),
    "coverage": (
        "Coverage is intentionally narrow: LIC, SBI Life, and HDFC Life, using FY2023 to FY2025 "
        "history and the forward assumptions already embedded in the workbook."
    ),
}


def _coerce_float(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, (datetime, date)):
        return float(value.year)
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned or cleaned == "-":
            return None
        cleaned = cleaned.replace(",", "").replace("^", "").replace("%", "")
        cleaned = cleaned.replace("₹", "").replace("Cr", "").strip()
        if re.fullmatch(r"-?\d+(\.\d+)?", cleaned):
            numeric = float(cleaned)
            return numeric / 100 if "%" in value else numeric
    return None


def _require_float(value: object, context: str) -> float:
    numeric = _coerce_float(value)
    if numeric is None:
        raise ValueError(f"Missing numeric value for {context}.")
    return numeric


def _require_int(value: object, context: str) -> int:
    return int(_require_float(value, context))


def _parse_ratio_history(
    ws: Worksheet,
    cols: tuple[int, int, int],
) -> tuple[dict[str, str], dict[str, dict[int, float]]]:
    years: list[int] = []
    for col in cols:
        year_value = ws.cell(3, col).value
        if not isinstance(year_value, datetime):
            raise ValueError(f"Expected a datetime year header in Financial Analysis column {col}.")
        years.append(year_value.year)
    sections = {
        range(4, 8): "Profitability",
        range(9, 13): "Efficiency",
        range(14, 19): "Liquidity & Safety",
        range(20, 23): "Growth",
    }
    ratio_categories: dict[str, str] = {}
    ratio_history: dict[str, dict[int, float]] = {}
    for row in range(4, 23):
        label = ws.cell(row, cols[0] - 1).value
        if not label or isinstance(label, datetime):
            continue
        category = next(
            (section for row_range, section in sections.items() if row in row_range),
            "Other",
        )
        values: dict[int, float] = {}
        for year, col in zip(years, cols, strict=True):
            numeric = _coerce_float(ws.cell(row, col).value)
            if numeric is not None:
                values[year] = numeric
        if values:
            ratio_categories[str(label)] = category
            ratio_history[str(label)] = values
    return ratio_categories, ratio_history


def _parse_financial_sheet(
    ws: Worksheet,
) -> tuple[list[int], dict[str, dict[int, float]], dict[str, float]]:
    years = [
        _require_int(ws.cell(1, col).value, f"{ws.title} header column {col}")
        for col in range(2, 5)
    ]
    financial_history: dict[str, dict[int, float]] = {}
    projection_inputs: dict[str, float] = {}
    for row in range(2, ws.max_row + 1):
        label = ws.cell(row, 1).value
        if not label:
            continue
        values: dict[int, float] = {}
        for year, col in zip(years, range(2, 5), strict=True):
            numeric = _coerce_float(ws.cell(row, col).value)
            if numeric is not None:
                values[year] = numeric
        if values:
            financial_history[str(label)] = values
        projected = _coerce_float(ws.cell(row, 5).value)
        if projected is not None:
            projection_inputs[str(label)] = projected
    return years, financial_history, projection_inputs


def _parse_capital_and_market_inputs(
    ws: Worksheet,
    company_slug: str,
) -> tuple[CapitalStructure, MarketInputs]:
    base_col = COMPANY_METADATA[company_slug]["wacc_col"]
    capital = CapitalStructure(
        market_value_equity=_require_float(ws.cell(8, base_col).value, f"{company_slug} market equity"),
        book_value_equity=_require_float(ws.cell(9, base_col).value, f"{company_slug} book equity"),
        market_value_debt=_require_float(ws.cell(13, base_col).value, f"{company_slug} market debt"),
        cost_of_debt=_require_float(ws.cell(14, base_col).value, f"{company_slug} cost of debt"),
        debt_to_equity=_require_float(ws.cell(16, base_col).value, f"{company_slug} debt to equity"),
        weight_of_equity=_require_float(ws.cell(20, base_col).value, f"{company_slug} equity weight"),
        weight_of_debt=_require_float(ws.cell(21, base_col).value, f"{company_slug} debt weight"),
    )
    market_inputs = MarketInputs(
        risk_free_rate=_require_float(ws.cell(44, 2).value, "risk free rate"),
        market_return=_require_float(ws.cell(42, 2).value, "market return"),
        equity_risk_premium=_require_float(ws.cell(43, 2).value, "equity risk premium"),
        tax_rate=_require_float(ws.cell(23, base_col).value, f"{company_slug} tax rate"),
        reported_levered_beta=_require_float(
            ws.cell(22, base_col).value,
            f"{company_slug} reported levered beta",
        ),
        unlevered_beta=_require_float(ws.cell(24, base_col).value, f"{company_slug} unlevered beta"),
        bottom_up_levered_beta=_require_float(
            ws.cell(37, base_col).value,
            f"{company_slug} bottom-up levered beta",
        ),
        cost_of_equity=_require_float(ws.cell(38, base_col).value, f"{company_slug} cost of equity"),
        wacc=_require_float(ws.cell(39, base_col).value, f"{company_slug} wacc"),
    )
    return capital, market_inputs


def _parse_valuation_assumptions(
    ws: Worksheet,
    company_slug: str,
    model: str,
) -> ValuationAssumptions:
    meta = COMPANY_METADATA[company_slug]
    if model == "fcff":
        row = meta["fcff_row"]
        value_col, _discount_col = meta["fcff_block"]
    elif model == "fcfe":
        row = meta["fcfe_row"]
        value_col, _discount_col = meta["fcfe_block"]
    else:
        raise ValueError(f"Unsupported valuation model: {model}")
    calc_col = value_col + 1
    high_growth = _require_float(ws.cell(row, 3).value, f"{company_slug} {model} high growth")
    stable_growth = _require_float(ws.cell(row, 4).value, f"{company_slug} {model} stable growth")
    narrative = str(ws.cell(row, 5).value)
    initial_cash_flow = _require_float(
        ws.cell(15, value_col).value,
        f"{company_slug} {model} initial cash flow",
    )
    workbook_calculated_value = _require_float(
        ws.cell(28, calc_col).value,
        f"{company_slug} {model} workbook value",
    )
    actual_market_value = _require_float(
        ws.cell(29, calc_col).value,
        f"{company_slug} {model} market value",
    )
    discount_rate = _require_float(ws.cell(row - 1, 15).value, f"{company_slug} {model} discount rate")
    return ValuationAssumptions(
        model=model,
        initial_cash_flow=initial_cash_flow,
        high_growth_rate=high_growth,
        stable_growth_rate=stable_growth,
        discount_rate=discount_rate,
        horizon_years=5,
        actual_market_value=actual_market_value,
        narrative=narrative,
        workbook_calculated_value=workbook_calculated_value,
    )


def load_workbook(path: str | Path = DEFAULT_WORKBOOK_PATH) -> AnalysisDataset:
    workbook_path = Path(path)
    wb = openpyxl_load_workbook(workbook_path, data_only=True)
    ratio_sheet = wb["Financial Analysis"]
    cost_sheet = wb["Cost of Capital and WACC"]
    companies: dict[str, CompanyFinancials] = {}
    for slug in COMPANY_ORDER:
        meta = COMPANY_METADATA[slug]
        years, financial_history, projection_inputs = _parse_financial_sheet(
            wb[meta["financial_sheet"]]
        )
        ratio_categories, ratio_history = _parse_ratio_history(ratio_sheet, meta["ratio_cols"])
        capital_structure, market_inputs = _parse_capital_and_market_inputs(cost_sheet, slug)
        valuations = {
            "fcff": _parse_valuation_assumptions(wb["FCFF_Valuation"], slug, "fcff"),
            "fcfe": _parse_valuation_assumptions(wb["FCFE_Valuation"], slug, "fcfe"),
        }
        companies[slug] = CompanyFinancials(
            slug=slug,
            name=meta["name"],
            years=years,
            ratio_categories=ratio_categories,
            ratio_history=ratio_history,
            financial_history=financial_history,
            projection_inputs=projection_inputs,
            capital_structure=capital_structure,
            market_inputs=market_inputs,
            valuations=valuations,
            thesis=meta["thesis"],
            accounting_notes=meta["accounting_notes"].copy(),
        )
    sector_context = {
        "average_unlevered_beta": _require_float(cost_sheet.cell(27, 2).value, "average unlevered beta"),
        "nifty_financial_services_return": _require_float(
            cost_sheet.cell(42, 2).value,
            "nifty financial services return",
        ),
        "equity_risk_premium": _require_float(cost_sheet.cell(43, 2).value, "equity risk premium"),
        "risk_free_rate": _require_float(cost_sheet.cell(44, 2).value, "risk free rate"),
    }
    return AnalysisDataset(
        workbook_path=workbook_path,
        companies=companies,
        sector_context=sector_context,
        research_notes=RESEARCH_NOTES.copy(),
    )
