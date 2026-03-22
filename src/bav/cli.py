from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from bav.ingest import DEFAULT_WORKBOOK_PATH, load_workbook
from bav.models import AnalysisDataset, CompanyFinancials
from bav.ratios import compute_peer_metrics
from bav.reporting import build_report
from bav.scenarios import get_scenario, scenario_set
from bav.valuation import run_sensitivity, run_valuation


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _company_from_dataset(dataset: AnalysisDataset, company_slug: str) -> CompanyFinancials:
    slug = company_slug.strip().upper()
    if slug not in dataset.companies:
        raise KeyError(f"Unknown company: {company_slug}")
    return dataset.companies[slug]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bav", description="BeemaYojna valuation toolkit")
    parser.add_argument(
        "--workbook",
        default=str(DEFAULT_WORKBOOK_PATH),
        help="Path to the BeemaYojna workbook.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser("ingest", help="Normalize the workbook into JSON.")
    ingest_parser.add_argument(
        "--output",
        default="data/processed/analysis_dataset.json",
        help="Where to write the normalized dataset JSON.",
    )

    value_parser = subparsers.add_parser("value", help="Run a valuation model for one company.")
    value_parser.add_argument("--company", required=True, help="Company slug: LIC, SBILIFE, or HDFCLIFE.")
    value_parser.add_argument(
        "--model",
        required=True,
        choices=["fcff", "fcfe", "relative"],
        help="Valuation model to run.",
    )
    value_parser.add_argument(
        "--scenario",
        default="base",
        choices=["base", "bull", "bear"],
        help="Scenario shock to apply.",
    )

    sensitivity_parser = subparsers.add_parser("sensitivity", help="Run a valuation sensitivity grid.")
    sensitivity_parser.add_argument("--company", required=True, help="Company slug: LIC, SBILIFE, or HDFCLIFE.")
    sensitivity_parser.add_argument(
        "--model",
        default="fcfe",
        choices=["fcff", "fcfe"],
        help="DCF model to use for the sensitivity grid.",
    )
    sensitivity_parser.add_argument(
        "--scenario-set",
        default="base",
        choices=["base", "bull", "bear"],
        help="Named scenario anchor for documentation; the grid itself always spans shocks around the selected base case.",
    )

    report_parser = subparsers.add_parser("report", help="Generate CSV, Markdown, and SVG report artifacts.")
    report_parser.add_argument("--company", help="Optional single company slug.")
    report_parser.add_argument("--all-companies", action="store_true", help="Generate a full peer report.")
    report_parser.add_argument(
        "--output-dir",
        default="results/latest",
        help="Directory for generated report artifacts.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    dataset = load_workbook(args.workbook)

    if args.command == "ingest":
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "workbook_path": str(dataset.workbook_path),
            "sector_context": dataset.sector_context,
            "research_notes": dataset.research_notes,
            "companies": {slug: asdict(company) for slug, company in dataset.companies.items()},
        }
        output.write_text(json.dumps(payload, indent=2, default=_json_default), encoding="utf-8")
        print(output)
        return 0

    if args.command == "value":
        company = _company_from_dataset(dataset, args.company)
        scenario = get_scenario(args.scenario)
        assumptions = (
            company.valuations["fcfe"]
            if args.model == "relative"
            else company.valuations[args.model]
        )
        valuation_result = run_valuation(
            company,
            assumptions,
            args.model,
            dataset=dataset,
            scenario=scenario,
        )
        print(json.dumps(asdict(valuation_result), indent=2))
        return 0

    if args.command == "sensitivity":
        company = _company_from_dataset(dataset, args.company)
        scenario = get_scenario(args.scenario_set)
        base_case = company.valuations[args.model]
        if scenario.name != "base":
            adjusted = run_valuation(company, base_case, args.model, scenario=scenario)
            base_case = adjusted.assumptions
        sensitivity_result = run_sensitivity(company, base_case)
        print(json.dumps(asdict(sensitivity_result), indent=2))
        return 0

    if args.command == "report":
        selected_dataset = dataset
        if args.company and not args.all_companies:
            company = _company_from_dataset(dataset, args.company)
            selected_dataset = load_workbook(args.workbook)
            selected_dataset.companies = {company.slug: company}
        artifacts = build_report(selected_dataset, args.output_dir, scenario_set())
        print(json.dumps(asdict(artifacts), indent=2, default=_json_default))
        return 0

    peer_metrics = compute_peer_metrics(dataset)
    print(json.dumps(asdict(peer_metrics), indent=2))
    return 0
