import copy
import pytest

from app.generator_syntetic_data import SyntheticMatchGeneratorV2


VALID_BASE = {
    "league": "Premier League",
    "season": "2025/26",
    "home_team": "Team A",
    "away_team": "Team B",
    "closing_odds": {"home": 1.8, "draw": 3.4, "away": 4.5},
    "final_result": "home_win",
    "form_home": 0.75,
    "form_away": 0.60,
    "sentiment": 0.5,
    "possession_home": 55,
    "shots_home": 12,
    "shots_away": 9,
    "injuries_home": 1,
    "injuries_away": 2,
}


def test_accepts_valid_base_and_generates():
    gen = SyntheticMatchGeneratorV2(copy.deepcopy(VALID_BASE))
    out = gen.generate()
    assert isinstance(out, list)
    assert len(out) > 0


def test_missing_field_raises():
    bad = copy.deepcopy(VALID_BASE)
    bad.pop("form_home")
    with pytest.raises(ValueError):
        SyntheticMatchGeneratorV2(bad)


def test_closing_odds_structure_raises():
    bad = copy.deepcopy(VALID_BASE)
    bad["closing_odds"] = {"home": 1.9, "draw": 3.2}  # brak 'away'
    with pytest.raises(ValueError):
        SyntheticMatchGeneratorV2(bad)
