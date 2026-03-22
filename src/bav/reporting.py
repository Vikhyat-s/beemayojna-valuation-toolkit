from __future__ import annotations

from collections.abc import Mapping, Sequence
from csv import DictWriter
from pathlib import Path
from typing import TypedDict

from bav.models import AnalysisDataset, PeerMetricsTable, ReportArtifacts, ScenarioDefinition
from bav.ratios import compute_peer_metrics
from bav.valuation import run_sensitivity, run_valuation


class ValuationSummaryRow(TypedDict):
    company: str
    model: str
    scenario: str
    implied_value_inr_cr: float
    actual_market_value_inr_cr: float
    upside_pct: float


class ScenarioSummaryRow(TypedDict):
    company: str
    scenario: str
    model: str
    implied_value_inr_cr: float
    upside_pct: float


class SensitivitySummaryRow(TypedDict):
    company: str
    model: str
    growth_shift: float
    discount_shift: float
    implied_value_inr_cr: float
    upside_pct: float


def _write_csv(path: Path, rows: Sequence[Mapping[str, object]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def _format_inr_cr(value: float) -> str:
    return f"₹{value:,.2f} Cr"


def _bar_chart_svg(title: str, labels: list[str], series: dict[str, list[float]]) -> str:
    width = 960
    height = 440
    margin = 60
    plot_height = height - (2 * margin)
    plot_width = width - (2 * margin)
    max_value = max(max(values) for values in series.values()) if series else 1.0
    group_width = plot_width / max(len(labels), 1)
    bar_width = max(group_width / (len(series) + 1), 18)
    colors = ["#004e64", "#00a5cf", "#9fffcb", "#25a18e"]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#f7fbfc"/>',
        f'<text x="{margin}" y="35" font-family="Georgia, serif" font-size="24" fill="#102a43">{title}</text>',
        f'<line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}" stroke="#486581" stroke-width="2"/>',
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}" stroke="#486581" stroke-width="2"/>',
    ]
    for index, label in enumerate(labels):
        base_x = margin + (index * group_width)
        svg.append(
            f'<text x="{base_x + (group_width / 2)}" y="{height - 20}" text-anchor="middle" font-family="Verdana, sans-serif" font-size="12" fill="#334e68">{label}</text>'
        )
        for series_index, (_series_name, values) in enumerate(series.items()):
            value = values[index]
            bar_height = 0 if max_value == 0 else (value / max_value) * (plot_height - 20)
            x = base_x + 10 + (series_index * bar_width)
            y = height - margin - bar_height
            color = colors[series_index % len(colors)]
            svg.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width - 6:.1f}" height="{bar_height:.1f}" fill="{color}" rx="4"/>'
            )
            svg.append(
                f'<text x="{x + (bar_width / 2) - 3:.1f}" y="{max(y - 6, margin + 10):.1f}" text-anchor="middle" font-family="Verdana, sans-serif" font-size="10" fill="#102a43">{value:,.0f}</text>'
            )
    for legend_index, series_name in enumerate(series):
        color = colors[legend_index % len(colors)]
        legend_x = margin + (legend_index * 200)
        svg.append(f'<rect x="{legend_x}" y="{height - margin + 20}" width="14" height="14" fill="{color}" rx="2"/>')
        svg.append(
            f'<text x="{legend_x + 22}" y="{height - margin + 32}" font-family="Verdana, sans-serif" font-size="12" fill="#102a43">{series_name}</text>'
        )
    svg.append("</svg>")
    return "".join(svg)


def _peer_metric_rows(table: PeerMetricsTable) -> list[dict[str, object]]:
    return [
        {
            "company_slug": row.company_slug,
            "company_name": row.company_name,
            "category": row.category,
            "metric": row.metric,
            "year": row.year,
            "value": row.value,
        }
        for row in table.rows
    ]


def build_report(
    dataset: AnalysisDataset,
    output_dir: str | Path,
    scenario_set: list[ScenarioDefinition],
) -> ReportArtifacts:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    peer_metrics = compute_peer_metrics(dataset)
    peer_metrics_path = _write_csv(output_path / "peer_metrics.csv", _peer_metric_rows(peer_metrics))

    valuation_rows: list[ValuationSummaryRow] = []
    scenario_rows: list[ScenarioSummaryRow] = []
    for company in dataset.companies.values():
        base_fcff = run_valuation(company, company.valuations["fcff"], "fcff")
        base_fcfe = run_valuation(company, company.valuations["fcfe"], "fcfe")
        base_relative = run_valuation(company, company.valuations["fcfe"], "relative", dataset=dataset)
        sensitivity = run_sensitivity(company, company.valuations["fcfe"])
        sensitivity_rows: list[SensitivitySummaryRow] = [
            {
                "company": company.slug,
                "model": sensitivity.model,
                "growth_shift": point.growth_shift,
                "discount_shift": point.discount_shift,
                "implied_value_inr_cr": round(point.implied_value, 2),
                "upside_pct": round(point.upside_pct, 4),
            }
            for point in sensitivity.points
        ]
        _write_csv(output_path / f"sensitivity_{company.slug.lower()}_{sensitivity.model}.csv", sensitivity_rows)
        triangulated = (base_fcff.implied_value + base_fcfe.implied_value + base_relative.implied_value) / 3
        valuation_rows.extend(
            [
                {
                    "company": company.slug,
                    "model": result.model,
                    "scenario": result.scenario,
                    "implied_value_inr_cr": round(result.implied_value, 2),
                    "actual_market_value_inr_cr": round(result.actual_market_value, 2),
                    "upside_pct": round(result.upside_pct, 4),
                }
                for result in [base_fcff, base_fcfe, base_relative]
            ]
        )
        valuation_rows.append(
            {
                "company": company.slug,
                "model": "triangulated",
                "scenario": "base",
                "implied_value_inr_cr": round(triangulated, 2),
                "actual_market_value_inr_cr": round(base_fcfe.actual_market_value, 2),
                "upside_pct": round((triangulated / base_fcfe.actual_market_value) - 1, 4),
            }
        )
        for scenario in scenario_set:
            fcff_result = run_valuation(
                company,
                company.valuations["fcff"],
                "fcff",
                scenario=scenario,
            )
            fcfe_result = run_valuation(
                company,
                company.valuations["fcfe"],
                "fcfe",
                scenario=scenario,
            )
            relative_result = run_valuation(
                company,
                company.valuations["fcfe"],
                "relative",
                dataset=dataset,
                scenario=scenario,
            )
            scenario_rows.extend(
                [
                    {
                        "company": company.slug,
                        "scenario": scenario.name,
                        "model": result.model,
                        "implied_value_inr_cr": round(result.implied_value, 2),
                        "upside_pct": round(result.upside_pct, 4),
                    }
                    for result in [fcff_result, fcfe_result, relative_result]
                ]
            )

    valuation_path = _write_csv(output_path / "valuation_summary.csv", valuation_rows)
    scenario_path = _write_csv(output_path / "scenario_summary.csv", scenario_rows)

    readable_names = {"LIC": "LIC", "SBILIFE": "SBI Life", "HDFCLIFE": "HDFC Life"}
    labels = list(dataset.companies.keys())
    chart_labels = [readable_names.get(slug, slug) for slug in labels]
    fcff_values = [
        next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcff"
        )
        for slug in labels
    ]
    fcfe_values = [
        next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcfe"
        )
        for slug in labels
    ]
    market_values = [
        next(
            row["actual_market_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcfe"
        )
        for slug in labels
    ]
    multiples_table = compute_peer_metrics(dataset)
    pb_values = [
        next(row.value for row in multiples_table.rows if row.company_slug == slug and row.metric == "Price to Book")
        for slug in labels
    ]
    pev_values = [
        next(
            row.value
            for row in multiples_table.rows
            if row.company_slug == slug and row.metric == "Price to Embedded Value"
        )
        for slug in labels
    ]

    valuation_chart_path = output_path / "valuation_comparison.svg"
    valuation_chart_path.write_text(
        _bar_chart_svg(
            "Base-Case Valuation Comparison",
            chart_labels,
            {
                "FCFF": fcff_values,
                "FCFE": fcfe_values,
                "Market": market_values,
            },
        ),
        encoding="utf-8",
    )
    peer_chart_path = output_path / "peer_multiples.svg"
    peer_chart_path.write_text(
        _bar_chart_svg(
            "Peer Multiples Snapshot",
            chart_labels,
            {
                "P/B": pb_values,
                "P/EV": pev_values,
            },
        ),
        encoding="utf-8",
    )

    report_lines = [
        "# BeemaYojna Working Report",
        "",
        f"Source workbook: `{dataset.workbook_path}`",
        "",
        "This file is the quick read. The raw workbook is still the starting point, but the numbers here come from the Python implementation in this repo.",
        "",
        "## What This Covers",
        "",
        "The current pass only covers LIC, SBI Life, and HDFC Life. It keeps the original project scope on Indian life insurers instead of pretending this is already a generic valuation engine.",
        "",
        "## Short Read On Each Company",
        "",
    ]
    for company in dataset.companies.values():
        report_lines.append(f"### {readable_names.get(company.slug, company.slug)}")
        report_lines.append(company.thesis)
        report_lines.append("")
        report_lines.append("What matters for interpretation:")
        for note in company.accounting_notes:
            report_lines.append(f"- {note}")
        report_lines.append("")
    report_lines.extend(
        [
            "## Base-Case Numbers",
            "",
            "| Company | FCFF | FCFE | Relative | Market |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for slug in labels:
        fcff = next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcff"
        )
        fcfe = next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcfe"
        )
        relative = next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "relative"
        )
        market = next(
            row["actual_market_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == slug and row["model"] == "fcfe"
        )
        report_lines.append(
            f"| {readable_names.get(slug, slug)} | {_format_inr_cr(float(fcff))} | {_format_inr_cr(float(fcfe))} | {_format_inr_cr(float(relative))} | {_format_inr_cr(float(market))} |"
        )
    mismatches: list[str] = []
    for company in dataset.companies.values():
        workbook_value = company.valuations["fcff"].workbook_calculated_value
        if workbook_value is None:
            continue
        fcff_value = next(
            row["implied_value_inr_cr"]
            for row in valuation_rows
            if row["company"] == company.slug and row["model"] == "fcff"
        )
        gap = abs(fcff_value - workbook_value) / workbook_value
        if gap > 0.05:
            mismatches.append(
                f"- {readable_names.get(company.slug, company.slug)}: Python FCFF and workbook FCFF differ by more than 5%, so that block should be read with extra caution."
            )
    report_lines.extend(
        [
            "",
            "## How To Read These Numbers",
            "",
            "- FCFE is usually the cleaner signal for insurers here. FCFF is included because it was part of the original project, not because it is automatically the best lens for this sector.",
            "- Relative valuation is only a triangulation tool in this repo. With three companies, the peer set is too small to treat those multiples as a final answer.",
            "- The scenario and sensitivity outputs are there to show model dependence, especially around terminal growth and discount rates.",
        ]
    )
    if mismatches:
        report_lines.extend(["", "## Workbook Mismatches Worth Checking", ""])
        report_lines.extend(mismatches)
    report_path = output_path / "report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    return ReportArtifacts(
        output_dir=output_path,
        report_path=report_path,
        table_paths=[peer_metrics_path, valuation_path, scenario_path],
        chart_paths=[valuation_chart_path, peer_chart_path],
    )
