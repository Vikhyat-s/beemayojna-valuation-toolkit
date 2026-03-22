from __future__ import annotations

from pathlib import Path

import pytest

from bav import load_workbook, run_sensitivity, run_valuation
from bav.scenarios import get_scenario


WORKBOOK = Path("data/raw/BAV Project Sheet BeemaYojna.xlsx")


def test_fcfe_valuation_matches_reference_for_sbi_life() -> None:
    dataset = load_workbook(WORKBOOK)
    company = dataset.companies["SBILIFE"]
    result = run_valuation(company, company.valuations["fcfe"], "fcfe")
    assert result.implied_value == pytest.approx(144192.5604, rel=1e-6)
    assert result.upside_pct == pytest.approx(-0.2006975665, rel=1e-6)


def test_relative_valuation_uses_peer_medians() -> None:
    dataset = load_workbook(WORKBOOK)
    company = dataset.companies["LIC"]
    result = run_valuation(company, company.valuations["fcfe"], "relative", dataset=dataset)
    assert result.components["peer_price_to_book"] == pytest.approx(9.0492265586, rel=1e-6)
    assert result.implied_value == pytest.approx(1704468.3603, rel=1e-6)


def test_invalid_terminal_growth_is_rejected() -> None:
    dataset = load_workbook(WORKBOOK)
    company = dataset.companies["LIC"]
    assumptions = company.valuations["fcfe"]
    bad_assumptions = assumptions.__class__(
        model=assumptions.model,
        initial_cash_flow=assumptions.initial_cash_flow,
        high_growth_rate=assumptions.high_growth_rate,
        stable_growth_rate=0.20,
        discount_rate=0.10,
        horizon_years=assumptions.horizon_years,
        actual_market_value=assumptions.actual_market_value,
        narrative=assumptions.narrative,
    )
    with pytest.raises(ValueError):
        run_valuation(company, bad_assumptions, "fcfe")


def test_sensitivity_grid_has_expected_number_of_points() -> None:
    dataset = load_workbook(WORKBOOK)
    company = dataset.companies["SBILIFE"]
    table = run_sensitivity(company, company.valuations["fcfe"])
    assert len(table.points) == 35


def test_bull_case_lifts_sbi_life_fcff_value() -> None:
    dataset = load_workbook(WORKBOOK)
    company = dataset.companies["SBILIFE"]
    base_result = run_valuation(company, company.valuations["fcff"], "fcff")
    bull_result = run_valuation(
        company,
        company.valuations["fcff"],
        "fcff",
        scenario=get_scenario("bull"),
    )
    assert bull_result.implied_value > base_result.implied_value
