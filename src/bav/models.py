from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class CapitalStructure:
    market_value_equity: float
    book_value_equity: float
    market_value_debt: float
    cost_of_debt: float
    debt_to_equity: float
    weight_of_equity: float
    weight_of_debt: float


@dataclass(slots=True)
class MarketInputs:
    risk_free_rate: float
    market_return: float
    equity_risk_premium: float
    tax_rate: float
    reported_levered_beta: float
    unlevered_beta: float
    bottom_up_levered_beta: float
    cost_of_equity: float
    wacc: float


@dataclass(slots=True)
class ValuationAssumptions:
    model: str
    initial_cash_flow: float
    high_growth_rate: float
    stable_growth_rate: float
    discount_rate: float
    horizon_years: int
    actual_market_value: float
    narrative: str
    workbook_calculated_value: float | None = None


@dataclass(slots=True)
class ScenarioDefinition:
    name: str
    description: str
    growth_shift: float = 0.0
    stable_growth_shift: float = 0.0
    discount_shift: float = 0.0
    multiple_shift: float = 0.0


@dataclass(slots=True)
class ValuationResult:
    company_slug: str
    company_name: str
    model: str
    scenario: str
    implied_value: float
    actual_market_value: float
    upside_pct: float
    currency_unit: str
    components: dict[str, float]
    assumptions: ValuationAssumptions


@dataclass(slots=True)
class SensitivityPoint:
    growth_shift: float
    discount_shift: float
    implied_value: float
    upside_pct: float


@dataclass(slots=True)
class SensitivityTable:
    company_slug: str
    company_name: str
    model: str
    scenario_name: str
    base_actual_market_value: float
    points: list[SensitivityPoint]


@dataclass(slots=True)
class PeerMetricRow:
    company_slug: str
    company_name: str
    category: str
    metric: str
    year: int
    value: float


@dataclass(slots=True)
class PeerMetricsTable:
    rows: list[PeerMetricRow]


@dataclass(slots=True)
class CompanyFinancials:
    slug: str
    name: str
    years: list[int]
    ratio_categories: dict[str, str]
    ratio_history: dict[str, dict[int, float]]
    financial_history: dict[str, dict[int, float]]
    projection_inputs: dict[str, float]
    capital_structure: CapitalStructure
    market_inputs: MarketInputs
    valuations: dict[str, ValuationAssumptions]
    thesis: str
    accounting_notes: list[str] = field(default_factory=list)

    def latest_year(self) -> int:
        return max(self.years)

    def latest_financial(self, metric: str) -> float:
        return self.financial_history[metric][self.latest_year()]

    def latest_ratio(self, metric: str) -> float:
        return self.ratio_history[metric][self.latest_year()]


@dataclass(slots=True)
class AnalysisDataset:
    workbook_path: Path
    companies: dict[str, CompanyFinancials]
    sector_context: dict[str, float]
    research_notes: dict[str, str]


@dataclass(slots=True)
class ReportArtifacts:
    output_dir: Path
    report_path: Path
    table_paths: list[Path]
    chart_paths: list[Path]
