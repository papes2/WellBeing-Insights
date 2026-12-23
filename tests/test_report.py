import pandas as pd
import pytest
from wellbeing_insights.report import _fmt, build_pdf_report


def write(tmp_path, rows):
    p = tmp_path / "survey.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return str(p)


def row(team="A", score=3, **extra):
    return {
        "team": team,
        "work_mode": "Hybrid",
        **{f"who5_{i}": score for i in range(1, 6)},
        **extra,
    }


def test_pdf_report_created_with_optional_sections(tmp_path):
    rows = (
        [
            row("Big", 3, wave="Wave 1", comments="Workload is heavy")
            for _ in range(8)
        ]
        + [row("Big", 4, wave="Wave 2", comments="") for _ in range(8)]
        + [row("Tiny", 5, wave="Wave 2", comments="Pay feels low")]  # suppressed group
    )
    out = build_pdf_report(
        write(tmp_path, rows),
        str(tmp_path / "nested" / "report.pdf"),
        data_label="Synthetic demo data — not real survey responses",
    )
    data = out.read_bytes()
    assert data.startswith(b"%PDF")
    assert len(data) > 10_000  # multi-page report, not an empty shell
    assert b"Workload is heavy" not in data  # no verbatim comments


def test_pdf_report_without_optional_columns(tmp_path):
    rows = [row(score=s) for s in (2, 3, 3, 4, 4, 5)]
    out = build_pdf_report(write(tmp_path, rows), str(tmp_path / "report.pdf"))
    assert out.read_bytes().startswith(b"%PDF")


def test_pdf_report_rejects_non_pdf_path_and_empty_survey(tmp_path):
    csv = write(tmp_path, [row() for _ in range(6)])
    with pytest.raises(ValueError, match=r"\.pdf"):
        build_pdf_report(csv, str(tmp_path / "report.html"))
    empty = write(tmp_path, [])
    # Header-only CSV: required columns present, no respondents.
    pd.DataFrame(columns=["team", "work_mode"] + [f"who5_{i}" for i in range(1, 6)]).to_csv(
        empty, index=False
    )
    with pytest.raises(ValueError, match="No complete"):
        build_pdf_report(empty, str(tmp_path / "report.pdf"))


def test_fmt_distinguishes_suppressed_from_absent():
    assert _fmt(pd.NA) == "suppressed (n<5)"
    assert _fmt(float("nan")) == "—"  # e.g. first wave has no previous wave
    assert _fmt(60.0) == "60.0"
    assert _fmt(240) == "240"
