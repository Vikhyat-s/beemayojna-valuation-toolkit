from __future__ import annotations


def unlever_beta(levered_beta: float, tax_rate: float, debt_to_equity: float) -> float:
    return levered_beta / (1 + (1 - tax_rate) * debt_to_equity)


def relever_beta(unlevered_beta_value: float, tax_rate: float, debt_to_equity: float) -> float:
    return unlevered_beta_value * (1 + (1 - tax_rate) * debt_to_equity)


def cost_of_equity(risk_free_rate: float, equity_risk_premium: float, beta: float) -> float:
    return risk_free_rate + beta * equity_risk_premium


def weighted_average_cost_of_capital(
    cost_of_equity_value: float,
    cost_of_debt: float,
    weight_of_equity: float,
    weight_of_debt: float,
    tax_rate: float,
) -> float:
    return (weight_of_equity * cost_of_equity_value) + (
        weight_of_debt * cost_of_debt * (1 - tax_rate)
    )
