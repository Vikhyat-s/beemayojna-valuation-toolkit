from __future__ import annotations

from dataclasses import replace
from statistics import median

from bav.models import (
    AnalysisDataset,
    CompanyFinancials,
    ScenarioDefinition,
    SensitivityPoint,
    SensitivityTable,
    ValuationAssumptions,
    ValuationResult,
)


def _validate_rates(discount_rate: float, stable_growth_rate: float) -> None:
    if discount_rate <= stable_growth_rate:
        raise ValueError("Discount rate must be greater than stable growth rate.")


def _enforce_terminal_spread(
    assumptions: ValuationAssumptions,
    minimum_spread: float = 0.005,
) -> ValuationAssumptions:
    max_stable_growth = assumptions.discount_rate - minimum_spread
    if assumptions.discount_rate <= minimum_spread:
        raise ValueError("Discount rate is too low to support a stable-growth terminal value.")
    if assumptions.stable_growth_rate < max_stable_growth:
        return assumptions
    return replace(assumptions, stable_growth_rate=max_stable_growth)


def _project_two_stage_valuation(assumptions: ValuationAssumptions) -> tuple[list[float], list[float], float, float]:
    _validate_rates(assumptions.discount_rate, assumptions.stable_growth_rate)
    projected: list[float] = []
    discounted: list[float] = []
    for year in range(1, assumptions.horizon_years + 1):
        cash_flow = assumptions.initial_cash_flow * ((1 + assumptions.high_growth_rate) ** year)
        projected.append(cash_flow)
        discounted.append(cash_flow / ((1 + assumptions.discount_rate) ** year))
    terminal_value = (
        projected[-1] * (1 + assumptions.stable_growth_rate)
    ) / (assumptions.discount_rate - assumptions.stable_growth_rate)
    pv_terminal_value = terminal_value / ((1 + assumptions.discount_rate) ** assumptions.horizon_years)
    return projected, discounted, terminal_value, pv_terminal_value


def _valuation_from_assumptions(
    company: CompanyFinancials,
    assumptions: ValuationAssumptions,
    scenario_name: str,
) -> ValuationResult:
    projected, discounted, terminal_value, pv_terminal_value = _project_two_stage_valuation(assumptions)
    implied_value = sum(discounted) + pv_terminal_value
    upside_pct = (implied_value / assumptions.actual_market_value) - 1
    return ValuationResult(
        company_slug=company.slug,
        company_name=company.name,
        model=assumptions.model,
        scenario=scenario_name,
        implied_value=implied_value,
        actual_market_value=assumptions.actual_market_value,
        upside_pct=upside_pct,
        currency_unit="INR Cr",
        components={
            "present_value_of_stage_one": sum(discounted),
            "terminal_value": terminal_value,
            "present_value_of_terminal_value": pv_terminal_value,
            "year_1_cash_flow": projected[0],
            "year_5_cash_flow": projected[-1],
        },
        assumptions=assumptions,
    )


def apply_scenario(
    assumptions: ValuationAssumptions,
    scenario: ScenarioDefinition,
) -> ValuationAssumptions:
    adjusted = replace(
        assumptions,
        high_growth_rate=assumptions.high_growth_rate + scenario.growth_shift,
        stable_growth_rate=assumptions.stable_growth_rate + scenario.stable_growth_shift,
        discount_rate=assumptions.discount_rate + scenario.discount_shift,
    )
    return _enforce_terminal_spread(adjusted)


def _relative_valuation(
    dataset: AnalysisDataset,
    company: CompanyFinancials,
    scenario: ScenarioDefinition | None = None,
) -> ValuationResult:
    peers = [peer for peer in dataset.companies.values() if peer.slug != company.slug]
    if not peers:
        raise ValueError("Relative valuation requires at least one peer.")
    multiple_shift = scenario.multiple_shift if scenario else 0.0
    peer_pb = median(
        peer.latest_financial("Market Price per Share (₹)") / peer.latest_financial("Book Value/Share ")
        for peer in peers
    )
    peer_pev = median(
        peer.capital_structure.market_value_equity / peer.latest_financial("Embedded Value (₹ Cr)")
        for peer in peers
    )
    adjusted_pb = peer_pb * (1 + multiple_shift)
    adjusted_pev = peer_pev * (1 + multiple_shift)
    pb_value = adjusted_pb * company.latest_financial("Total Shareholder's Equity")
    pev_value = adjusted_pev * company.latest_financial("Embedded Value (₹ Cr)")
    implied_value = (pb_value + pev_value) / 2
    actual_market_value = company.capital_structure.market_value_equity
    upside_pct = (implied_value / actual_market_value) - 1
    assumptions = ValuationAssumptions(
        model="relative",
        initial_cash_flow=0.0,
        high_growth_rate=0.0,
        stable_growth_rate=0.0,
        discount_rate=0.0,
        horizon_years=0,
        actual_market_value=actual_market_value,
        narrative="Median peer multiples across the other listed insurers.",
    )
    return ValuationResult(
        company_slug=company.slug,
        company_name=company.name,
        model="relative",
        scenario=scenario.name if scenario else "base",
        implied_value=implied_value,
        actual_market_value=actual_market_value,
        upside_pct=upside_pct,
        currency_unit="INR Cr",
        components={
            "peer_price_to_book": adjusted_pb,
            "peer_price_to_embedded_value": adjusted_pev,
            "pb_valuation": pb_value,
            "pev_valuation": pev_value,
        },
        assumptions=assumptions,
    )


def run_valuation(
    company: CompanyFinancials,
    assumptions: ValuationAssumptions,
    model: str,
    dataset: AnalysisDataset | None = None,
    scenario: ScenarioDefinition | None = None,
) -> ValuationResult:
    model_key = model.strip().lower()
    if model_key == "relative":
        if dataset is None:
            raise ValueError("Dataset is required for relative valuation.")
        return _relative_valuation(dataset, company, scenario)
    if model_key not in {"fcff", "fcfe"}:
        raise ValueError(f"Unsupported model: {model}")
    scenario_name = scenario.name if scenario else "base"
    effective_assumptions = apply_scenario(assumptions, scenario) if scenario else assumptions
    return _valuation_from_assumptions(company, effective_assumptions, scenario_name)


def run_sensitivity(
    company: CompanyFinancials,
    base_case: ValuationAssumptions,
    shocks: dict[str, list[float]] | None = None,
) -> SensitivityTable:
    growth_shifts = shocks.get("growth", [-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03]) if shocks else [
        -0.03,
        -0.02,
        -0.01,
        0.0,
        0.01,
        0.02,
        0.03,
    ]
    discount_shifts = shocks.get(
        "discount",
        [-0.02, -0.01, 0.0, 0.01, 0.02],
    ) if shocks else [-0.02, -0.01, 0.0, 0.01, 0.02]
    points: list[SensitivityPoint] = []
    for growth_shift in growth_shifts:
        for discount_shift in discount_shifts:
            assumptions = replace(
                base_case,
                high_growth_rate=base_case.high_growth_rate + growth_shift,
                stable_growth_rate=base_case.stable_growth_rate + (growth_shift / 2),
                discount_rate=base_case.discount_rate + discount_shift,
            )
            assumptions = _enforce_terminal_spread(assumptions)
            result = _valuation_from_assumptions(company, assumptions, "sensitivity")
            points.append(
                SensitivityPoint(
                    growth_shift=growth_shift,
                    discount_shift=discount_shift,
                    implied_value=result.implied_value,
                    upside_pct=result.upside_pct,
                )
            )
    return SensitivityTable(
        company_slug=company.slug,
        company_name=company.name,
        model=base_case.model,
        scenario_name="base",
        base_actual_market_value=base_case.actual_market_value,
        points=points,
    )
