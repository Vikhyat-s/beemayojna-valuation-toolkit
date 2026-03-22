from __future__ import annotations

from bav.models import ScenarioDefinition


DEFAULT_SCENARIOS: dict[str, ScenarioDefinition] = {
    "base": ScenarioDefinition(
        name="base",
        description="Workbook assumptions without scenario shocks.",
    ),
    "bull": ScenarioDefinition(
        name="bull",
        description="Higher growth, slightly lower discount rates, richer peer multiples.",
        growth_shift=0.02,
        stable_growth_shift=0.01,
        discount_shift=-0.01,
        multiple_shift=0.10,
    ),
    "bear": ScenarioDefinition(
        name="bear",
        description="Lower growth, higher discount rates, and lower peer multiples.",
        growth_shift=-0.02,
        stable_growth_shift=-0.01,
        discount_shift=0.01,
        multiple_shift=-0.10,
    ),
}


def get_scenario(name: str) -> ScenarioDefinition:
    key = name.strip().lower()
    if key not in DEFAULT_SCENARIOS:
        raise KeyError(f"Unknown scenario: {name}")
    return DEFAULT_SCENARIOS[key]


def scenario_set(names: list[str] | None = None) -> list[ScenarioDefinition]:
    if not names:
        return [DEFAULT_SCENARIOS["base"], DEFAULT_SCENARIOS["bull"], DEFAULT_SCENARIOS["bear"]]
    return [get_scenario(name) for name in names]
