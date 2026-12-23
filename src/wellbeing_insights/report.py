"""Generate a PDF leadership report from anonymised survey data.

The report reuses the same analysis functions as the HTML dashboard, so
small-group suppression (n < 5), screening-flag wording and free-text
handling are identical in both outputs: no verbatim comments are ever
included. It is built with matplotlib's PDF backend, so no extra
dependency is needed beyond the dashboard's.

Data provenance is the caller's responsibility to state: pass
``data_label`` (for example "Synthetic demo data — not real survey
responses") and it is printed on the first page, in every footer and in
the PDF metadata. Without a label the report says so explicitly, rather
than implying the data are real.
"""
from __future__ import annotations

import math
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

from .analysis import group_summary, load_survey, summarise, theme_summary, wave_trend

_PAGE = (8.27, 11.69)  # A4 portrait, inches
_TEAL = "#2f6f6a"
_FLAG_RED = "#c0392b"
_ROWS_PER_TABLE_PAGE = 16
_FOOTER = (
    "WHO-5 is a wellbeing screen, not a diagnosis. "
    "Groups with fewer than 5 respondents are suppressed."
)


def _fmt(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    try:
        if pd.isna(value):
            return "suppressed (n<5)"
    except (TypeError, ValueError):
        pass
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int,)):
        return str(value)
    if isinstance(value, float):
        return f"{value:.1f}"
    return str(value)


def _new_page(pdf: PdfPages, title: str, data_label: str | None):
    fig = plt.figure(figsize=_PAGE)
    fig.text(0.08, 0.95, title, fontsize=17, fontweight="bold", color="#1c2b2a")
    footer = _FOOTER if not data_label else f"{data_label}\n{_FOOTER}"
    fig.text(0.08, 0.03, footer, fontsize=8, color="#5a6b68", va="bottom")
    return fig


def _save(pdf: PdfPages, fig) -> None:
    pdf.savefig(fig)
    plt.close(fig)


def _distribution_page(pdf, df, summary, data_label, title) -> None:
    fig = _new_page(pdf, title, data_label)
    if data_label:
        fig.text(
            0.08, 0.915, data_label, fontsize=11, fontweight="bold", color=_FLAG_RED
        )
    lines = [
        f"Respondents: {summary['respondents']}",
        f"Mean WHO-5 (0–100): {summary['mean_who5_scaled']:.1f} "
        f"(95% CI {summary['mean_ci95_low']:.1f}–{summary['mean_ci95_high']:.1f})",
        f"Median WHO-5: {summary['median_who5_scaled']:.1f}",
        f"Below screening flag (<50): {summary['pct_poor_wellbeing_flag']:.1f}%",
        "",
        "Scores below 50 are a screening flag for poor wellbeing, not a",
        "diagnosis. Read group differences alongside response rates and",
        "who chose to respond; this report is descriptive, not causal.",
    ]
    fig.text(0.08, 0.88, "\n".join(lines), fontsize=11.5, va="top", linespacing=1.7)
    ax = fig.add_axes([0.1, 0.18, 0.82, 0.38])
    ax.hist(
        df["who5_scaled"], bins=range(0, 105, 10), color=_TEAL, edgecolor="white"
    )
    ax.axvline(50, color=_FLAG_RED, linestyle="--", label="Screening flag (<50)")
    ax.set_xlabel("WHO-5 scaled score (0–100)")
    ax.set_ylabel("Respondents")
    ax.set_title("Distribution of wellbeing scores")
    ax.legend(frameon=False)
    _save(pdf, fig)


def _table_pages(pdf, title, frame, columns, data_label, note=None) -> None:
    """Render a frame as one or more table pages.

    ``columns`` is a list of (column_name, display_label) pairs. Values
    already suppressed by the analysis layer (pandas NA) are shown as
    "suppressed (n<5)"; genuinely absent values (e.g. the first wave's
    change) are shown as an em dash.
    """
    chunks = [
        frame.iloc[i : i + _ROWS_PER_TABLE_PAGE]
        for i in range(0, max(len(frame), 1), _ROWS_PER_TABLE_PAGE)
    ]
    for page_no, chunk in enumerate(chunks, start=1):
        heading = title if len(chunks) == 1 else f"{title} ({page_no}/{len(chunks)})"
        fig = _new_page(pdf, heading, data_label)
        if note and page_no == 1:
            fig.text(
                0.08,
                0.915,
                "\n".join(textwrap.wrap(note, width=92)),
                fontsize=9.5,
                va="top",
                color="#33413e",
            )
        _draw_table(fig, chunk, columns, [0.06, 0.1, 0.88, 0.74])
        _save(pdf, fig)


def _draw_table(fig, frame, columns, bbox) -> None:
    ax = fig.add_axes(bbox)
    ax.axis("off")
    if frame.empty:
        ax.text(0, 0.95, "No data to report.", fontsize=11, va="top")
        return
    cell_text = [
        [_fmt(row[name]) for name, _ in columns] for _, row in frame.iterrows()
    ]
    table = ax.table(
        cellText=cell_text,
        colLabels=[label for _, label in columns],
        loc="upper center",
        cellLoc="left",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5 if len(columns) > 5 else 9.5)
    table.scale(1, 1.55)
    for (row_idx, _col_idx), cell in table.get_celld().items():
        cell.set_edgecolor("#dde7e5")
        if row_idx == 0:
            cell.set_facecolor("#eef5f4")
            cell.set_text_props(fontweight="bold")


def _trend_page(pdf, trend, data_label) -> None:
    shown = trend[~trend["suppressed"]]
    fig = _new_page(pdf, "Trend across survey waves", data_label)
    fig.text(
        0.08,
        0.915,
        "\n".join(
            textwrap.wrap(
                "Descriptive comparison of repeated cross-sections: differences "
                "can reflect who responded, not only changes in wellbeing. "
                "Error bars are approximate 95% confidence intervals.",
                width=92,
            )
        ),
        fontsize=9.5,
        va="top",
        color="#33413e",
    )
    ax = fig.add_axes([0.1, 0.42, 0.82, 0.38])
    if not shown.empty:
        ax.errorbar(
            shown["wave"].astype(str),
            shown["mean_who5_scaled"].astype(float),
            yerr=[
                shown["mean_who5_scaled"].astype(float)
                - shown["mean_ci95_low"].astype(float),
                shown["mean_ci95_high"].astype(float)
                - shown["mean_who5_scaled"].astype(float),
            ],
            marker="o",
            color=_TEAL,
            capsize=4,
            label="Mean WHO-5 (95% CI)",
        )
    ax.axhline(50, color=_FLAG_RED, linestyle="--", label="Screening flag (<50)")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Mean WHO-5 scaled score (0–100)")
    ax.set_title("Mean WHO-5 by survey wave")
    ax.legend(frameon=False)
    trend_columns = [
        ("wave", "Wave"),
        ("respondents", "n"),
        ("mean_who5_scaled", "Mean"),
        ("mean_ci95_low", "CI low"),
        ("mean_ci95_high", "CI high"),
        ("pct_poor_wellbeing_flag", "% below flag"),
        ("mean_change_vs_prev_wave", "Mean change"),
    ]
    if len(trend) <= 8:
        _draw_table(fig, trend, trend_columns, [0.06, 0.08, 0.88, 0.3])
        _save(pdf, fig)
    else:
        _save(pdf, fig)
        _table_pages(
            pdf, "Trend across survey waves — data", trend, trend_columns, data_label
        )


def _methods_page(pdf, data_label) -> None:
    fig = _new_page(pdf, "Methods, limits and ethics", data_label)
    provenance = (
        f"Data label supplied by the report generator: {data_label}"
        if data_label
        else "No data-provenance label was supplied when this report was "
        "generated. Verify the source of the data before sharing it."
    )
    paragraphs = [
        provenance,
        "Scoring: WHO-5 items (each 0–5) are summed (0–25) and scaled to "
        "0–100. A scaled score below 50 is used as a screening flag for "
        "poor wellbeing; it is not a clinical diagnosis and must never be "
        "used for individual performance management.",
        "Uncertainty: confidence intervals are approximate 95% intervals "
        "for the mean (normal approximation), clipped to 0–100. "
        "Overlapping intervals mean a difference is not clearly "
        "distinguishable from sampling variation.",
        "Anonymity: only anonymised data should be loaded. Groups and "
        "free-text themes with fewer than 5 respondents are suppressed in "
        "every breakdown, and verbatim comments are never shown.",
        "Waves: wave comparisons are descriptive. Repeated "
        "cross-sections can differ because of who responded, not only "
        "because wellbeing changed; they are not causal estimates.",
        "Free-text themes: keyword coding is a transparent first-pass "
        "triage aid, not sentiment analysis. It misses negation, sarcasm "
        "and themes expressed in other words, and one comment can count "
        "towards several themes, so percentages need not sum to 100.",
        "Use: results should inform supportive action and signposting. "
        "If a group scores low, the next step is a conversation and "
        "support, not a league table.",
    ]
    body = "\n\n".join(
        "\n".join(textwrap.wrap(p, width=88)) for p in paragraphs
    )
    fig.text(0.08, 0.9, body, fontsize=10.5, va="top", linespacing=1.55)
    _save(pdf, fig)


_GROUP_COLUMNS = [
    ("respondents", "n"),
    ("mean_who5_scaled", "Mean"),
    ("mean_ci95_low", "CI low"),
    ("mean_ci95_high", "CI high"),
    ("pct_poor_wellbeing_flag", "% below flag"),
]


def build_pdf_report(
    input_csv: str,
    output_pdf: str,
    *,
    title: str = "Staff Wellbeing Insights",
    data_label: str | None = None,
) -> Path:
    """Build a multi-page PDF leadership report from a survey CSV.

    ``data_label`` states the data's provenance (e.g. synthetic demo
    data vs a real anonymised survey) and is printed in the report and
    its metadata. Returns the path written.
    """
    out = Path(output_pdf)
    if out.suffix.lower() != ".pdf":
        raise ValueError(f"PDF report path must end in .pdf: {output_pdf!r}")
    df = load_survey(input_csv)
    if df.empty:
        raise ValueError("No complete survey responses to report")
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "Title": title,
        "Author": "Wellbeing Insights",
        "Subject": data_label or "WHO-5 staff-wellbeing survey report",
        "Keywords": "WHO-5, staff wellbeing, survey analysis",
    }
    with PdfPages(out, metadata=metadata) as pdf:
        _distribution_page(pdf, df, summarise(df), data_label, title)
        breakdowns = [
            ("team", "By team", "Team", group_summary(df, "team")),
            ("work_mode", "By work mode", "Work mode", group_summary(df, "work_mode")),
        ]
        note = (
            "Groups with fewer than 5 respondents are suppressed. "
            "Intervals are approximate 95% confidence intervals for the mean."
        )
        if sum(len(frame) for *_, frame in breakdowns) <= 14:
            fig = _new_page(pdf, "Breakdowns", data_label)
            fig.text(
                0.08, 0.915, "\n".join(textwrap.wrap(note, width=92)),
                fontsize=9.5, va="top", color="#33413e",
            )
            top = 0.86
            for by, heading, label, frame in breakdowns:
                height = 0.045 * (len(frame) + 1) + 0.05
                fig.text(0.08, top, heading, fontsize=13, fontweight="bold")
                _draw_table(
                    fig, frame, [(by, label)] + _GROUP_COLUMNS,
                    [0.06, top - height, 0.88, height - 0.04],
                )
                top -= height + 0.04
            _save(pdf, fig)
        else:
            for by, heading, label, frame in breakdowns:
                _table_pages(
                    pdf, heading, frame, [(by, label)] + _GROUP_COLUMNS,
                    data_label, note=note,
                )
        if "wave" in df.columns and df["wave"].nunique() >= 2:
            _trend_page(pdf, wave_trend(df), data_label)
        if "comments" in df.columns and (
            df["comments"].fillna("").astype(str).str.strip().ne("").any()
        ):
            _table_pages(
                pdf,
                "Free-text themes",
                theme_summary(df),
                [
                    ("theme", "Theme"),
                    ("respondents_mentioning", "Mentioned by (n)"),
                    ("pct_of_commenters", "% of commenters"),
                    ("mean_who5_scaled", "Mean WHO-5"),
                ],
                data_label,
                note="Keyword-coded themes from optional comments (multi-label, "
                "so percentages need not sum to 100). No verbatim comments are "
                "shown; themes mentioned by fewer than 5 respondents are suppressed.",
            )
        _methods_page(pdf, data_label)
    return out
