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
- Self-contained HTML dashboard with chart, generated in one command
- Tested core analysis and GitHub Actions CI

## Quick start

```bash
pip install -e .
wellbeing-dashboard data/sample_survey.csv --output output/dashboard.html
```

Then open `output/dashboard.html` in a browser.

## Data format

A CSV with one row per respondent:

| Column | Description |
| --- | --- |
| `respondent_id` | Anonymous ID (never a name or email) |
| `team` | Team or department |
| `work_mode` | e.g. Hybrid, Remote, On-site |
| `who5_1` … `who5_5` | WHO-5 item scores, each 0–5 |

`data/sample_survey.csv` contains **synthetic demo data** (240 invented
respondents) so the project runs out of the box. No real survey responses
are included.

## Ethics and privacy

- Only anonymised data should ever be loaded; keep identifiers out of the CSV.
- Groups with fewer than 5 respondents are suppressed in every breakdown.
- WHO-5 is a wellbeing screen, not a clinical diagnosis. Results should
  inform supportive action and signposting, never individual performance
  management.

## Roadmap

- [ ] Trend comparison across survey waves
- [ ] Confidence intervals for group means
- [ ] Free-text theme summary (thematic analysis)
- [ ] Export to PDF for leadership reports

## About

Built by Garrett Enright — BSc Psychology (First Class Honours), MPH Public
Health candidate, with experience in staff-wellbeing evaluation, research
and people analytics.

## Licence

MIT
