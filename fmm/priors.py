"""Priors: team-eigen cijfers uit de vorige drie seizoenen (gewogen)."""


def accumulate_season(teams, matches, weight=1.0):
    """
    Telt de wedstrijden van één seizoen op bij 'teams', met een gewicht.
    Doelpunten en gespeelde-tellingen worden allemaal × weight geschaald, zodat
    een recenter seizoen (hoger gewicht) zwaarder meetelt in de gemiddelden.
    Roep dit meerdere keren aan voor meerdere seizoenen.
    """
    def ensure(tid, name):
        if tid not in teams:
            teams[tid] = {"name": name, "played": 0.0,
                          "gf": 0.0, "ga": 0.0,
                          "home_gf": 0.0, "home_ga": 0.0, "home_games": 0.0,
                          "away_gf": 0.0, "away_ga": 0.0, "away_games": 0.0}
        return teams[tid]

    for m in matches:
        if m.get("status") != "FINISHED":
            continue
        hg = m["score"]["fullTime"]["home"]
        ag = m["score"]["fullTime"]["away"]
        if hg is None or ag is None:
            continue
        h = ensure(m["homeTeam"]["id"], m["homeTeam"]["name"])
        a = ensure(m["awayTeam"]["id"], m["awayTeam"]["name"])
        # alles × weight: recenter seizoen weegt zwaarder
        h["played"] += weight; a["played"] += weight
        h["gf"] += weight * hg; h["ga"] += weight * ag
        a["gf"] += weight * ag; a["ga"] += weight * hg
        h["home_gf"] += weight * hg; h["home_ga"] += weight * ag; h["home_games"] += weight
        a["away_gf"] += weight * ag; a["away_ga"] += weight * hg; a["away_games"] += weight

    return teams


def multi_season_team_stats(season_matches_weighted):
    """
    Combineert meerdere seizoenen tot één set team-stats.
    Input: lijst van (matches, weight) tuples, recentste eerst.
    De thuis/uit-splitsing is nu gebaseerd op ALLE meegewogen seizoenen samen,
    dus structureel en stabiel — ook voor wedstrijd 1 van het nieuwe seizoen.
    """
    teams = {}
    for matches, weight in season_matches_weighted:
        accumulate_season(teams, matches, weight)
    return teams


def to_prior(stats):
    """Zet ruwe tellingen om naar de gemiddelden die v8.1 verwacht."""
    def avg(x, n): return round(x / n, 3) if n > 0 else None
    return {
        "name": stats["name"],
        "played": stats["played"],
        "scored_avg":        avg(stats["gf"], stats["played"]),
        "conceded_avg":      avg(stats["ga"], stats["played"]),
        "home_scored_avg":   avg(stats["home_gf"], stats["home_games"]),
        "home_conceded_avg": avg(stats["home_ga"], stats["home_games"]),
        "away_scored_avg":   avg(stats["away_gf"], stats["away_games"]),
        "away_conceded_avg": avg(stats["away_ga"], stats["away_games"]),
        "goal_diff": stats["gf"] - stats["ga"],
    }


def league_baseline(teams):
    """Competitiegemiddelde thuis/uit — fallback voor teams zonder prior."""
    total_home_gf = sum(t["home_gf"] for t in teams.values())
    total_home_games = sum(t["home_games"] for t in teams.values())
    total_away_gf = sum(t["away_gf"] for t in teams.values())
    total_away_games = sum(t["away_games"] for t in teams.values())
    lah = round(total_home_gf / total_home_games, 3) if total_home_games else 1.5
    laa = round(total_away_gf / total_away_games, 3) if total_away_games else 1.1
    return lah, laa
