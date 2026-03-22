from __future__ import annotations

from pathlib import Path

from bav import load_workbook


WORKBOOK = Path("data/raw/BAV Project Sheet BeemaYojna.xlsx")


def test_load_workbook_extracts_all_companies() -> None:
    dataset = load_workbook(WORKBOOK)
    assert set(dataset.companies) == {"LIC", "SBILIFE", "HDFCLIFE"}
    assert dataset.sector_context["risk_free_rate"] == 0.0631


def test_ingest_extracts_known_reference_values() -> None:
    dataset = load_workbook(WORKBOOK)
    lic = dataset.companies["LIC"]
    assert lic.latest_financial("Net Profit (₹ Cr)") == 48320.33
    assert lic.market_inputs.cost_of_equity == 0.1230654153
    assert lic.valuations["fcfe"].workbook_calculated_value == 994705.4413


def test_ingest_parses_percentage_strings() -> None:
    dataset = load_workbook(WORKBOOK)
    lic = dataset.companies["LIC"]
    assert lic.latest_ratio("Expense Ratio*") == 0.0742
