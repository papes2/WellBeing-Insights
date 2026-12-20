"""Core analysis for anonymised staff-wellbeing survey data.

Scores use the WHO-5 Well-Being Index convention (0-25 raw, scaled 0-100).
A scaled score below 50 is commonly used as a screening flag for poor
wellbeing; it is not a diagnosis.

Wave comparisons are descriptive: repeated cross-sections can differ because
of who responded, not only because wellbeing changed. They are not causal
estimates and should be read alongside response rates and composition.
"""
from __future__ import annotations

import math

import pandas as pd

WHO5_ITEMS = ["who5_1", "who5_2", "who5_3", "who5_4", "who5_5"]
REQUIRED = WHO5_ITEMS + ["team", "work_mode"]
MIN_GROUP_N = 5  # groups smaller than this are suppressed for anonymity
_Z95 = 1.959963984540054  # standard-normal 97.5th percentile


def load_survey(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    for col in WHO5_ITEMS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if not df[col].dropna().between(0, 5).all():
            raise ValueError(f"{col} must contain WHO-5 item scores from 0 to 5")
    df = df.dropna(subset=WHO5_ITEMS).copy()
    df["who5_raw"] = df[WHO5_ITEMS].sum(axis=1)
    df["who5_scaled"] = df["who5_raw"] * 4
    df["poor_wellbeing_flag"] = df["who5_scaled"] < 50
    return df


def mean_ci95(values: pd.Series) -> tuple[float, float]:
    """Approximate 95% CI for a mean (normal approximation).

    Returns (nan, nan) for fewer than 2 observations. The interval is
    clipped to the WHO-5 scaled range, 0-100.
    """
    clean = pd.to_numeric(values, errors="coerce").dropna()
    n = len(clean)
    if n < 2:
        return (math.nan, math.nan)
    mean = float(clean.mean())
    half_width = _Z95 * float(clean.std(ddof=1)) / math.sqrt(n)
    return (max(0.0, mean - half_width), min(100.0, mean + half_width))


def summarise(df: pd.DataFrame) -> dict:
    low, high = mean_ci95(df["who5_scaled"])
    return {
        "respondents": int(len(df)),
        "mean_who5_scaled": round(float(df["who5_scaled"].mean()), 1),
        "mean_ci95_low": round(low, 1),
        "mean_ci95_high": round(high, 1),
        "median_who5_scaled": round(float(df["who5_scaled"].median()), 1),
        "pct_poor_wellbeing_flag": round(float(df["poor_wellbeing_flag"].mean() * 100), 1),
    }


def group_summary(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Group means with 95% CIs and small-group suppression (n < 5)."""
    rows = []
    for key, group in df.groupby(by, sort=True):
        low, high = mean_ci95(group["who5_scaled"])
        rows.append(
            {
                by: key,
                "respondents": int(len(group)),
                "mean_who5_scaled": float(group["who5_scaled"].mean()),
                "mean_ci95_low": low,
                "mean_ci95_high": high,
                "pct_poor_wellbeing_flag": float(group["poor_wellbeing_flag"].mean() * 100),
            }
        )
    out = pd.DataFrame(rows)
    small = out["respondents"] < MIN_GROUP_N
    value_cols = [
        "mean_who5_scaled",
        "mean_ci95_low",
        "mean_ci95_high",
        "pct_poor_wellbeing_flag",
    ]
    out.loc[small, value_cols] = pd.NA
    out["suppressed"] = small
    return out.round(1)


def wave_trend(df: pd.DataFrame, wave_col: str = "wave") -> pd.DataFrame:
    """Per-wave summary with change versus the previous wave.

    Waves are ordered as they first appear in the data, so label them in
    chronological order (e.g. "2026-Q1", "2026-Q2"). Waves with fewer than
    5 respondents are suppressed, and changes involving a suppressed wave
    are suppressed too. Changes are in WHO-5 points (mean) and percentage
    points (screening-flag share); they are descriptive, not causal.
    """
    if wave_col not in df.columns:
        raise ValueError(f"Missing wave column: {wave_col!r}")
    order = list(dict.fromkeys(df[wave_col].dropna()))
    rows = []
    for wave in order:
        group = df[df[wave_col] == wave]
        low, high = mean_ci95(group["who5_scaled"])
        rows.append(
            {
                wave_col: wave,
                "respondents": int(len(group)),
                "mean_who5_scaled": float(group["who5_scaled"].mean()),
                "mean_ci95_low": low,
                "mean_ci95_high": high,
                "pct_poor_wellbeing_flag": float(group["poor_wellbeing_flag"].mean() * 100),
            }
        )
    out = pd.DataFrame(rows)
    out["mean_change_vs_prev_wave"] = out["mean_who5_scaled"].diff()
    out["pct_flag_change_vs_prev_wave_pp"] = out["pct_poor_wellbeing_flag"].diff()
    small = out["respondents"] < MIN_GROUP_N
    value_cols = [
        "mean_who5_scaled",
        "mean_ci95_low",
        "mean_ci95_high",
        "pct_poor_wellbeing_flag",
    ]
    out.loc[small, value_cols] = pd.NA
    # A change is only reportable when both waves in the pair are reportable.
    change_cols = ["mean_change_vs_prev_wave", "pct_flag_change_vs_prev_wave_pp"]
    out.loc[small | small.shift(1, fill_value=False), change_cols] = pd.NA
    out["suppressed"] = small
    return out.round(1)
