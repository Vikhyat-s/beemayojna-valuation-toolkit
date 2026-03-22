from __future__ import annotations

import pytest

from bav.risk import cost_of_equity, relever_beta, unlever_beta, weighted_average_cost_of_capital


def test_unlever_and_relever_beta_are_consistent() -> None:
    unlevered = unlever_beta(0.71, 0.257, 0.1735295138)
    relevered = relever_beta(unlevered, 0.257, 0.1735295138)
    assert unlevered == pytest.approx(0.6289127515, rel=1e-9)
    assert relevered == pytest.approx(0.71, rel=1e-9)


def test_capm_and_wacc_helpers_match_workbook_style_math() -> None:
    ke = cost_of_equity(0.0631, 0.1168, 0.513402528)
    wacc = weighted_average_cost_of_capital(0.1307969019, 0.068, 0.85, 0.15, 0.257)
    assert ke == pytest.approx(0.1230654153, rel=1e-9)
    assert wacc == pytest.approx(0.118755966615, rel=1e-9)
