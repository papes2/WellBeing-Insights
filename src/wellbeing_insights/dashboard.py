"""Generate a self-contained HTML dashboard from survey data."""
from __future__ import annotations

import argparse
import html
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .analysis import group_summary, load_survey, summarise, theme_summary, wave_trend
from .report import build_pdf_report


def _chart(df, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.hist(df["who5_scaled"], bins=range(0, 105, 10), color="#2f6f6a", edgecolor="white")
    ax.axvline(50, color="#c0392b", linestyle="--", label="Screening flag (<50)")
    ax.set_xlabel("WHO-5 scaled score (0-100)")
    ax.set_ylabel("Respondents")
    ax.set_title("Distribution of wellbeing scores")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _trend_chart(trend, path: Path) -> None:
    shown = trend[~trend["suppressed"]]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.errorbar(
        shown["wave"].astype(str),
        shown["mean_who5_scaled"],
        yerr=[
            shown["mean_who5_scaled"] - shown["mean_ci95_low"],
            shown["mean_ci95_high"] - shown["mean_who5_scaled"],
        ],
        marker="o",
        color="#2f6f6a",
        capsize=4,
        label="Mean WHO-5 (95% CI)",
    )
    ax.axhline(50, color="#c0392b", linestyle="--", label="Screening flag (<50)")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Mean WHO-5 scaled score (0-100)")
    ax.set_title("Wellbeing trend across survey waves")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _table(frame) -> str:
    return frame.to_html(index=False, na_rep="suppressed (n<5)", border=0, classes="data")


def build(input_csv: str, output_html: str, data_label: str | None = None) -> Path:
    df = load_survey(input_csv)
    s = summarise(df)
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    chart = out.with_name("who5_distribution.png")
    _chart(df, chart)
    trend_section = ""
    if "wave" in df.columns and df["wave"].nunique() >= 2:
        trend = wave_trend(df)
        trend_chart = out.with_name("who5_trend.png")
        _trend_chart(trend, trend_chart)
        trend_section = f"""<h2>Trend across survey waves</h2>
<p>Descriptive comparison of repeated cross-sections: differences can reflect
who responded, not only changes in wellbeing. Error bars are approximate 95%
confidence intervals for each wave mean.</p>
<img src="{html.escape(trend_chart.name)}" alt="Line chart of mean WHO-5 by survey wave" style="max-width:100%">
{_table(trend)}"""
    theme_section = ""
    if "comments" in df.columns and df["comments"].fillna("").astype(str).str.strip().ne("").any():
        themes = theme_summary(df)
        theme_section = f"""<h2>Free-text themes</h2>
<p>Keyword-coded themes from optional comments (multi-label, so percentages
of commenters need not sum to 100). This is a transparent first-pass triage
aid, not a sentiment analysis: keyword matching misses negation and themes
expressed in other words. No verbatim comments are shown, and themes
mentioned by fewer than 5 respondents are suppressed.</p>
{_table(themes)}"""
    label_banner = (
        f'<p><strong>{html.escape(data_label)}</strong></p>' if data_label else ""
    )
    body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Wellbeing Insights dashboard</title>
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1c2b2a}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap}}.card{{background:#eef5f4;border-radius:12px;padding:1rem 1.25rem;min-width:160px}}
.card b{{font-size:1.8rem;display:block}}table.data{{border-collapse:collapse;width:100%}}
table.data th,table.data td{{padding:.45rem .6rem;border-bottom:1px solid #dde7e5;text-align:left}}</style></head>
<body><h1>Staff Wellbeing Insights</h1>
<p>Anonymised WHO-5 survey analysis. Scores below 50 are a screening flag for
poor wellbeing, not a diagnosis. Groups with fewer than 5 respondents are suppressed.</p>
{label_banner}
<div class="cards">
<div class="card"><b>{s['respondents']}</b>Respondents</div>
<div class="card"><b>{s['mean_who5_scaled']}</b>Mean WHO-5 (0-100)<br><small>95% CI {s['mean_ci95_low']}–{s['mean_ci95_high']}</small></div>
<div class="card"><b>{s['median_who5_scaled']}</b>Median WHO-5</div>
<div class="card"><b>{s['pct_poor_wellbeing_flag']}%</b>Below screening flag</div>
</div>
<h2>Score distribution</h2><img src="{html.escape(chart.name)}" alt="Histogram of WHO-5 scores" style="max-width:100%">
<h2>By team</h2>{_table(group_summary(df, 'team'))}
<h2>By work mode</h2>{_table(group_summary(df, 'work_mode'))}
{trend_section}
{theme_section}
</body></html>"""
    out.write_text(body, encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(
        description="Build a wellbeing dashboard, optionally with a PDF report"
    )
    p.add_argument("input_csv")
    p.add_argument("--output", default="output/dashboard.html")
    p.add_argument(
        "--pdf",
        metavar="PATH",
        help="also write a PDF leadership report to PATH (must end in .pdf)",
    )
    p.add_argument(
        "--data-label",
        metavar="TEXT",
        help="data-provenance label printed in both outputs, e.g. "
        "'Synthetic demo data — not real survey responses'",
    )
    args = p.parse_args(argv)
    if args.pdf and not args.pdf.lower().endswith(".pdf"):
        p.error("--pdf path must end in .pdf")
    if args.pdf:
        # Build the PDF first so a bad report path fails before the
        # dashboard is written.
        report = build_pdf_report(
            args.input_csv, args.pdf, data_label=args.data_label
        )
        print(f"PDF report written to {report}")
    print(
        f"Dashboard written to "
        f"{build(args.input_csv, args.output, data_label=args.data_label)}"
    )


if __name__ == "__main__":
    main()
