"""Automated validation for Streamlit UI, filter updates, empty filters, and synthetic QA parity."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_manifest_vs_dq_log() -> None:
    manifest = pd.read_csv(PROJECT_ROOT / "reports" / "injected_issues_manifest.csv")
    dq_log = pd.read_csv(PROJECT_ROOT / "reports" / "data_quality_log.csv")
    merged = manifest.merge(dq_log, on="issue", how="left")
    assert merged["rows_affected"].isna().sum() == 0, "Missing issue in data_quality_log.csv!"
    mismatches = merged[merged["rows_injected"] != merged["rows_affected"]]
    assert mismatches.empty, f"Manifest vs DQ log mismatch:\n{mismatches}"
    print("QA Manifest vs Data Quality Log: 10/10 EXACT MATCH")


def test_kpis_and_charts() -> None:
    with open(PROJECT_ROOT / "reports" / "kpis.json", encoding="utf-8") as f:
        kpis = json.load(f)
    assert kpis["total_valid_orders"] == 14755
    assert kpis["total_net_sales"] == 4800282.7
    assert len(kpis["monthly_trend"]) == 24
    charts = list((PROJECT_ROOT / "reports" / "charts").glob("*.png"))
    assert len(charts) >= 6, f"Expected >= 6 charts, found {len(charts)}"
    print(f"Synthetic KPIs (24 months) & Charts verified: {len(charts)} PNG charts found")


def test_streamlit_app() -> None:
    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=30)
    at.run()
    assert not at.exception, f"Streamlit initial load error: {at.exception}"
    assert len(at.metric) == 5, f"Expected 5 KPI metrics, got {len(at.metric)}"
    assert at.metric[0].value == "$4,800,282.70"
    assert at.metric[2].value == "14,755"

    # Filter Region to ['North'] and verify dynamic update
    at.multiselect[0].set_value(["North"]).run()
    assert not at.exception, f"Streamlit filter error: {at.exception}"
    assert at.metric[0].value != "$4,800,282.70"
    assert at.metric[2].value != "14,755"

    # Switch sections and verify no crashes
    for section_name in ["Performance & Drivers", "Segments & Geography", "Data & Quality"]:
        at.radio[0].set_value(section_name).run()
        assert not at.exception, f"Streamlit section '{section_name}' error: {at.exception}"

    # Empty filter edge case
    at.multiselect[0].set_value([]).run()
    assert not at.exception, f"Streamlit empty-filter crash: {at.exception}"
    assert len(at.warning) >= 1, "Expected graceful warning on empty filter!"
    print("Streamlit AppTest (initial, filter update, all 4 sections, empty filter): PASSED")


if __name__ == "__main__":
    test_manifest_vs_dq_log()
    test_kpis_and_charts()
    test_streamlit_app()
    print("ALL SYNTHETIC EXTENDED VALIDATION CHECKS PASSED!")
