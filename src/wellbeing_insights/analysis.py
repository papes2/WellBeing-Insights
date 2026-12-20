"""Core analysis for anonymised staff-wellbeing survey data.

Scores use the WHO-5 Well-Being Index convention (0-25 raw, scaled 0-100).
A scaled score below 50 is commonly used as a screening flag for poor
wellbeing; it is not a diagnosis.
"""
from __future__ import annotations

import pandas as pd

WHO5_ITEMS = ["who5_1", "who5_2", "who5_3", "who5_4", "who5_5"]
REQUIRED = WHO5_ITEMS + ["team", "work_mode"]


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


def summarise(df: pd.DataFrame) -> dict:
    return {
        "respondents": int(len(df)),
        "mean_who5_scaled": round(float(df["who5_scaled"].mean()), 1),
        "median_who5_scaled": round(float(df["who5_scaled"].median()), 1),
        "pct_poor_wellbeing_flag": round(float(df["poor_wellbeing_flag"].mean() * 100), 1),
    }


def group_summary(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Group means with small-group suppression (n < 5) for anonymity."""
    out = (
        df.groupby(by)
        .agg(
            respondents=("who5_scaled", "size"),
            mean_who5_scaled=("who5_scaled", "mean"),
            pct_poor_wellbeing_flag=("poor_wellbeing_flag", lambda s: s.mean() * 100),
        )
        .reset_index()
    )
    small = out["respondents"] < 5
    out.loc[small, ["mean_who5_scaled", "pct_poor_wellbeing_flag"]] = pd.NA
    out["suppressed"] = small
    return out.round(1)
