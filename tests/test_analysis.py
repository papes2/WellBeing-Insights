import pandas as pd
import pytest
from wellbeing_insights.analysis import group_summary, load_survey, summarise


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
