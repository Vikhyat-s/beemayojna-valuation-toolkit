from __future__ import annotations

import json
from pathlib import Path

from bav.cli import main


WORKBOOK = Path("data/raw/BAV Project Sheet BeemaYojna.xlsx")


def test_ingest_command_writes_json(tmp_path: Path) -> None:
    output = tmp_path / "analysis.json"
    exit_code = main(["--workbook", str(WORKBOOK), "ingest", "--output", str(output)])
    assert exit_code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert sorted(payload["companies"]) == ["HDFCLIFE", "LIC", "SBILIFE"]


def test_report_command_generates_artifacts(tmp_path: Path) -> None:
    exit_code = main(
        [
            "--workbook",
            str(WORKBOOK),
            "report",
            "--all-companies",
            "--output-dir",
            str(tmp_path),
        ]
    )
    assert exit_code == 0
    assert (tmp_path / "report.md").exists()
    assert (tmp_path / "valuation_summary.csv").exists()
    assert (tmp_path / "valuation_comparison.svg").exists()
