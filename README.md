# Wellbeing Insights

Reproducible, anonymity-aware analysis of staff-wellbeing surveys, built
around the WHO-5 Well-Being Index.

![CI](https://github.com/papes2/wellbeing-insights/actions/workflows/ci.yml/badge.svg)

## Why this exists

Organisations run wellbeing surveys, then struggle to turn responses into
decisions. This project takes an anonymised survey export and produces a
clean, shareable dashboard: headline scores, the score distribution, and
breakdowns by team and work mode — with small groups suppressed so no
individual can be identified.

## Features

- WHO-5 scoring (raw 0–25, scaled 0–100) with input validation
- Screening flag for scores below 50 (a prompt for support, not a diagnosis)
- Team and work-mode breakdowns with **small-group suppression (n < 5)**
- Approximate 95% confidence intervals for headline and group means
- Trend comparison across survey waves (descriptive, with CIs and
  wave-on-wave change; not a causal estimate)
- Free-text theme summary from an optional `comments` column: transparent
  keyword coding (multi-label), no verbatim comments shown, rare themes
  suppressed — a first-pass triage aid, not sentiment analysis
- Self-contained HTML dashboard with charts, generated in one command
- PDF leadership report (headline scores, breakdowns, trend, themes,
  methods/limits/ethics page) with the same suppression rules
- Explicit data-provenance labelling: pass `--data-label` and it is
  printed in both outputs and the PDF metadata
- Tested core analysis and reporting (17 tests); a GitHub Actions
  workflow is included in the repository files and takes effect once pushed with workflows permission

## Quick start

```bash
pip install -e .
wellbeing-dashboard data/sample_survey.csv --output output/dashboard.html \
    --pdf output/wellbeing-report.pdf \
    --data-label "Synthetic demo data — not real survey responses"
```

Then open `output/dashboard.html` in a browser, or share
`output/wellbeing-report.pdf`. The `--pdf` and `--data-label` flags are
optional; for a real survey, label it as such (for example
`"Anonymised staff survey, 2026-Q1"`) so nobody mistakes demo output for
findings, or vice versa.

## Data format

A CSV with one row per respondent:

| Column | Description |
| --- | --- |
| `respondent_id` | Anonymous ID (never a name or email) |
| `team` | Team or department |
| `work_mode` | e.g. Hybrid, Remote, On-site |
| `wave` | Optional survey wave label, in chronological order (e.g. `2026-Q1`) |
| `comments` | Optional free-text comment (anonymised; never quoted in output) |
| `who5_1` … `who5_5` | WHO-5 item scores, each 0–5 |

`data/sample_survey.csv` contains **synthetic demo data** (240 invented
respondents across two invented waves, 120 per wave, with invented
template comments for 170 of them) so the project runs out
of the box. No real survey responses are included, and the wave difference
in the demo (61.5 → 59.7, with overlapping confidence intervals) illustrates
the output format only — it is not a finding about any real workforce.

![Mean WHO-5 by survey wave, synthetic demo data](docs/who5_trend.svg)

## Ethics and privacy

- Only anonymised data should ever be loaded; keep identifiers out of the CSV.
- State the data's provenance with `--data-label` on every shared output.
  A PDF generated without a label says so on its methods page.
- Groups with fewer than 5 respondents are suppressed in every breakdown,
  including free-text themes; verbatim comments are never displayed.
- WHO-5 is a wellbeing screen, not a clinical diagnosis. Results should
  inform supportive action and signposting, never individual performance
  management.

## Roadmap

- [x] Trend comparison across survey waves
- [x] Confidence intervals for group means
- [x] Free-text theme summary (keyword-coded thematic triage)
- [x] Export to PDF for leadership reports

## About

Built by Garrett Enright — BSc Psychology (First Class Honours), MPH Public
Health candidate, with experience in staff-wellbeing evaluation, research
and people analytics.

## Licence

MIT
