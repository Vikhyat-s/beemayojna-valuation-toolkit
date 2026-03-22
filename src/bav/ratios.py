from __future__ import annotations

from bav.models import AnalysisDataset, PeerMetricRow, PeerMetricsTable


def compute_peer_metrics(dataset: AnalysisDataset) -> PeerMetricsTable:
    rows: list[PeerMetricRow] = []
    for company in dataset.companies.values():
        latest_year = company.latest_year()
        for metric, history in company.ratio_history.items():
            if latest_year in history:
                rows.append(
                    PeerMetricRow(
                        company_slug=company.slug,
                        company_name=company.name,
                        category=company.ratio_categories.get(metric, "Other"),
                        metric=metric,
                        year=latest_year,
                        value=history[latest_year],
                    )
                )
        latest_price = company.latest_financial("Market Price per Share (₹)")
        latest_book_value = company.latest_financial("Book Value/Share ")
        latest_embedded_value = company.latest_financial("Embedded Value (₹ Cr)")
        rows.append(
            PeerMetricRow(
                company_slug=company.slug,
                company_name=company.name,
                category="Relative Valuation",
                metric="Price to Book",
                year=latest_year,
                value=latest_price / latest_book_value,
            )
        )
        rows.append(
            PeerMetricRow(
                company_slug=company.slug,
                company_name=company.name,
                category="Relative Valuation",
                metric="Price to Embedded Value",
                year=latest_year,
                value=company.capital_structure.market_value_equity / latest_embedded_value,
            )
        )
    return PeerMetricsTable(rows=rows)
