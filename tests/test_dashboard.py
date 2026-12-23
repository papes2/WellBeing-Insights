import pandas as pd
import pytest
from wellbeing_insights.dashboard import build, main


def write(tmp_path, rows):
    p = tmp_path / "survey.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return str(p)


def row(score=3, **extra):
    return {
        "team": "A",
        "work_mode": "Hybrid",
        **{f"who5_{i}": score for i in range(1, 6)},
        **extra,
    }


def test_dashboard_shows_escaped_data_label(tmp_path):
    csv = write(tmp_path, [row() for _ in range(6)])
    out = build(
        csv,
        str(tmp_path / "dashboard.html"),
        data_label="Synthetic <demo> data & not real responses",
    )
    html = out.read_text(encoding="utf-8")
    assert "Synthetic &lt;demo&gt; data &amp; not real responses" in html
    assert "<demo>" not in html


def test_cli_writes_dashboard_and_pdf(tmp_path, capsys):
    rows = [row(3, wave="Wave 1", comments="Workload is heavy") for _ in range(6)] + [
        row(4, wave="Wave 2", comments="") for _ in range(6)
    ]
    html_path = tmp_path / "dashboard.html"
    pdf_path = tmp_path / "report.pdf"
    main(
        [
            write(tmp_path, rows),
            "--output",
            str(html_path),
            "--pdf",
            str(pdf_path),
            "--data-label",
            "Synthetic demo data — not real survey responses",
        ]
    )
    assert html_path.exists()
    assert pdf_path.read_bytes().startswith(b"%PDF")
    out = capsys.readouterr().out
    assert "PDF report written to" in out
    assert "Dashboard written to" in out


def test_cli_rejects_non_pdf_report_path_before_writing(tmp_path):
    html_path = tmp_path / "dashboard.html"
    with pytest.raises(SystemExit):
        main(
            [
                write(tmp_path, [row() for _ in range(6)]),
                "--output",
                str(html_path),
                "--pdf",
                str(tmp_path / "report.html"),
            ]
        )
    assert not html_path.exists()
