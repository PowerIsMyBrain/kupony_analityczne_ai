import copy
from itertools import product

class SyntheticMatchGeneratorV2:
    """
    Generuje syntetyczne dane meczów piłkarskich na bazie jednego rekordu,
    stosując tylko minimalne odchylenia, aby dane były zawsze poprawne.

    Instrukcja tworzenia base_record (przykład):
    base_record = {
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
        "injuries_away": 2
    }

    Kontrakt `base_record` (kluczowe):
    - Wymagane pola i typy:
        - `league`: str
        - `season`: str
        - `home_team`: str
        - `away_team`: str
        - `closing_odds`: dict z kluczami `home`, `draw`, `away` (liczby)
        - `final_result`: str
        - `form_home`: float (0..1)
        - `form_away`: float (0..1)
        - `sentiment`: float (0..1)
        - `possession_home`: int (0..100)
        - `shots_home`: int
        - `shots_away`: int
        - `injuries_home`: int (>=0)
        - `injuries_away`: int (>=0)

    Kluczowe: określenie kontraktu dla `base_record` i projektu implementacji —
    zespół powinien wiedzieć, jakie pola dostarcza i w jakim formacie. Ten
    generator wykonuje podstawową walidację zgodności z kontraktem przy
    inicjalizacji instancji.
    """

    HARD_FEATURES = {
        "league", "season", "home_team", "away_team",
        "closing_odds", "final_result"
    }

    # minimalne odchylenia do generowania wariantów
    SOFT_FEATURES_DEVIATION = {
        "form_home": [0.0, 0.02, -0.02],
        "form_away": [0.0, 0.02, -0.02],
        "sentiment": [0.0, 0.01, -0.01],
        "possession_home": [0, 1, -1],
        "shots_home": [0, 1],
        "shots_away": [0, 1],
        "injuries_home": [0, 1],
        "injuries_away": [0, 1]
    }

    # Kontrakt dla base_record: pole -> oczekiwany typ (prosty schemat)
    BASE_RECORD_SCHEMA = {
        "league": str,
        "season": str,
        "home_team": str,
        "away_team": str,
        "closing_odds": dict,
        "final_result": str,
        "form_home": float,
        "form_away": float,
        "sentiment": float,
        "possession_home": int,
        "shots_home": int,
        "shots_away": int,
        "injuries_home": int,
        "injuries_away": int,
    }

    def __init__(self, base_record: dict):
        self.base = base_record
        self._validate_base_record(self.base)

    def _validate_base_record(self, record: dict) -> None:
        """Prosta walidacja kontraktu `base_record`.

        Podstawowo sprawdzamy obecność wymaganych pól, typy oraz kilka
        zakresów (np. form w 0..1, possession 0..100, injuries >= 0).
        """
        missing = [k for k in self.BASE_RECORD_SCHEMA.keys() if k not in record]
        if missing:
            raise ValueError(f"Missing fields in base_record: {missing}")

        for k, expected in self.BASE_RECORD_SCHEMA.items():
            val = record[k]
            if expected is float:
                if not isinstance(val, (float, int)):
                    raise ValueError(f"Field '{k}' should be float-like")
            elif expected is int:
                if not isinstance(val, int):
                    raise ValueError(f"Field '{k}' should be int")
            elif expected is dict:
                if not isinstance(val, dict):
                    raise ValueError(f"Field '{k}' should be dict")
            elif expected is str:
                if not isinstance(val, str):
                    raise ValueError(f"Field '{k}' should be str")

        # dodatkowe sprawdzenia granic
        if not (0 <= record["form_home"] <= 1):
            raise ValueError("'form_home' must be in [0,1]")
        if not (0 <= record["form_away"] <= 1):
            raise ValueError("'form_away' must be in [0,1]")
        if not (0 <= record["sentiment"] <= 1):
            raise ValueError("'sentiment' must be in [0,1]")
        if not (0 <= record["possession_home"] <= 100):
            raise ValueError("'possession_home' must be in [0,100]")
        if record["injuries_home"] < 0 or record["injuries_away"] < 0:
            raise ValueError("'injuries_*' must be >= 0")

        # closing_odds structure
        co = record.get("closing_odds", {})
        for ck in ("home", "draw", "away"):
            if ck not in co or not isinstance(co[ck], (int, float)):
                raise ValueError("'closing_odds' must contain numeric keys: home, draw, away")

        return None

    def _apply_correlations(self, record):
        """
        Zasady korelacji:
        - kontuzje obniżają formę
        - forma powiązana z posiadaniem i strzałami
        - sentyment odzwierciedla przewagę formy
        """
        record["form_home"] = max(0, record["form_home"] - 0.05 * record["injuries_home"])
        record["form_away"] = max(0, record["form_away"] - 0.05 * record["injuries_away"])

        record["possession_home"] = min(100, max(0, 50 + 20 * (record["form_home"] - record["form_away"])))
        record["shots_home"] = max(0, int(10 + 10 * record["form_home"]))
        record["shots_away"] = max(0, int(10 + 10 * record["form_away"]))

        record["sentiment"] = min(1.0, max(0, 0.5 + 0.5 * (record["form_home"] - record["form_away"])))

        return record

    def generate(self):
        synthetic = []

        # tworzymy listę wszystkich możliwych kombinacji minimalnych odchyleń
        deviation_keys = list(self.SOFT_FEATURES_DEVIATION.keys())
        deviation_values = [self.SOFT_FEATURES_DEVIATION[k] for k in deviation_keys]

        for deltas in product(*deviation_values):
            rec = copy.deepcopy(self.base)
            for key, delta in zip(deviation_keys, deltas):
                if isinstance(rec[key], float):
                    rec[key] = min(max(0, rec[key] + delta), 1.0)
                elif isinstance(rec[key], int):
                    rec[key] = max(0, rec[key] + delta)

            rec = self._apply_correlations(rec)
            synthetic.append(rec)

        return synthetic
