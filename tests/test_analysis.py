import pandas as pd
import pytest
from wellbeing_insights.analysis import (
    group_summary,
    load_survey,
    mean_ci95,
    summarise,
    wave_trend,
)


def write(tmp_path, rows):
    p = tmp_path / "survey.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    return str(p)


def row(team="A", score=5):
    return {"team": team, "work_mode": "Hybrid", **{f"who5_{i}": score for i in range(1, 6)}}


def test_scores_are_scaled(tmp_path):
    df = load_survey(write(tmp_path, [row(score=5), row(score=0)]))
    assert list(df["who5_scaled"]) == [100, 0]
    assert summarise(df)["pct_poor_wellbeing_flag"] == 50.0


def test_invalid_item_rejected(tmp_path):
    bad = row(); bad["who5_1"] = 9
    with pytest.raises(ValueError):
        load_survey(write(tmp_path, [bad]))


def test_small_groups_suppressed(tmp_path):
    df = load_survey(write(tmp_path, [row("Tiny")] + [row("Big") for _ in range(6)]))
    out = group_summary(df, "team").set_index("team")
    assert bool(out.loc["Tiny", "suppressed"]) is True
    assert bool(out.loc["Big", "suppressed"]) is False


def test_mean_ci95_known_values():
    # mean 50, sd ~15.81, n=5 -> half-width 1.96*15.81/sqrt(5) ~= 13.9
    low, high = mean_ci95(pd.Series([30, 40, 50, 60, 70]))
    assert low == pytest.approx(36.1, abs=0.1)
    assert high == pytest.approx(63.9, abs=0.1)
    assert mean_ci95(pd.Series([50]))[0] != mean_ci95(pd.Series([50]))[0]  # nan


def test_group_summary_includes_ci_and_suppresses_it(tmp_path):
    rows = [row("Tiny")] + [row("Big", score=s) for s in (2, 3, 3, 4, 4, 5)]
    out = group_summary(load_survey(write(tmp_path, rows)), "team").set_index("team")
    assert pd.isna(out.loc["Tiny", "mean_ci95_low"])
    assert out.loc["Big", "mean_ci95_low"] < out.loc["Big", "mean_who5_scaled"]
    assert out.loc["Big", "mean_ci95_high"] > out.loc["Big", "mean_who5_scaled"]


def test_wave_trend_change_and_suppression(tmp_path):
    rows = (
        [{**row(score=3), "wave": "Wave 1"} for _ in range(10)]   # mean 60
        + [{**row(score=4), "wave": "Wave 2"} for _ in range(10)]  # mean 80
        + [{**row(score=5), "wave": "Wave 3"} for _ in range(3)]   # suppressed
    )
    out = wave_trend(load_survey(write(tmp_path, rows))).set_index("wave")
    assert out.loc["Wave 2", "mean_change_vs_prev_wave"] == 20.0
    assert out.loc["Wave 2", "pct_flag_change_vs_prev_wave_pp"] == 0.0
    assert bool(out.loc["Wave 3", "suppressed"]) is True
    assert pd.isna(out.loc["Wave 3", "mean_change_vs_prev_wave"])


def test_wave_trend_requires_wave_column(tmp_path):
    df = load_survey(write(tmp_path, [row() for _ in range(6)]))
    with pytest.raises(ValueError):
        wave_trend(df)
