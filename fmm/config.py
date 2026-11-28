"""Modelparameters (overgenomen uit de productieversie van het model)."""

CURRENT_SEASON    = 2026


PRIOR_SHRINK_K = 8.0


NO_PRIOR_SHRINK_K = 0.0


NO_PRIOR_MIN_GAMES = 3


STANDINGS_MIN_GAMES = 3


HOME_ADVANTAGE = {
    "eredivisie": 1.13, "premier_league": 1.10, "bundesliga": 1.11,
    "serie_a": 1.08, "la_liga": 1.09, "ligue_1": 1.10,
    "primeira_liga": 1.11, "champions_league": 1.08,
}


DIXON_COLES_RHO = {
    "eredivisie": -0.10, "premier_league": -0.13, "bundesliga": -0.12,
    "serie_a": -0.14, "la_liga": -0.13, "ligue_1": -0.12,
    "primeira_liga": -0.12, "champions_league": -0.13,
}


COMPETITION_LABELS = {
    "eredivisie": "Eredivisie", "premier_league": "Premier League",
    "bundesliga": "Bundesliga", "serie_a": "Serie A", "la_liga": "La Liga",
    "ligue_1": "Ligue 1", "primeira_liga": "Primeira Liga",
    "champions_league": "Champions League",
}


BET_EV_THRESHOLD_PCT = 5.0

PRIOR_SEASON_WEIGHTS = [1.0, 0.8, 0.6]   # vorig seizoen, twee en drie seizoenen terug
