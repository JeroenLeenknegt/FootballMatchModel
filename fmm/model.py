"""
Kern van het model: teamsterkte (met prior-blending), verwachte goals (lambda)
en de Dixon-Coles-scorematrix waaruit alle marktkansen volgen.
"""

import math

from .config import (PRIOR_SHRINK_K, NO_PRIOR_SHRINK_K, NO_PRIOR_MIN_GAMES,
                     STANDINGS_MIN_GAMES, HOME_ADVANTAGE)


def extract_league_averages(standings, priors=None, league=None):
    """
    Competitiegemiddelde thuis/uit t.b.v. de xG-normalisatie.

    Prioriteit:
      1) Standings van DIT seizoen, mits genoeg wedstrijden gespeeld. Zodra het
         seizoen loopt is dit het meest actuele beeld.
      2) Het historische gemiddelde uit de prior (build_priors.py berekende dit
         over drie seizoenen). Cruciaal aan het seizoensbegin: de xG-formule
         normaliseert met dit gemiddelde, en de prior-cijfers die de lambda's nu
         volledig bepalen zijn IN datzelfde historische gemiddelde uitgedrukt.
         Een verkeerd (te laag) gemiddelde blaast elke lambda op — vooral in
         doelpuntrijke competities (Eredivisie, Bundesliga) — en dat vertekent
         de O/U-markt terwijl 1X2 (een verhouding) intact blijft.
      3) Pas als er niets beter is: een neutrale 2.5-default.

    De drempel is bewust hoger dan STANDINGS_MIN_GAMES: een competitiegemiddelde
    heeft meer duels nodig om stabiel te zijn dan de tabelpositie van één team.
    """
    LEAGUE_AVG_MIN_GAMES = 30          # ~ hele eerste speelronde van een 18-teams comp.

    g = p = 0
    for r in standings:
        g += r["goalsFor"]; p += r["playedGames"]

    # p telt elke wedstrijd twee keer (beide teams), dus echte duels = p/2.
    if p / 2 >= LEAGUE_AVG_MIN_GAMES:
        avg = g / (p / 2)
        return round(avg * 0.55, 3), round(avg * 0.45, 3)

    # Te weinig seizoensdata → historisch gemiddelde uit de prior.
    if priors and league:
        lg = priors.get("leagues", {}).get(league, {})
        lah = lg.get("league_avg_home")
        laa = lg.get("league_avg_away")
        if lah is not None and laa is not None:
            return round(lah, 3), round(laa, 3)

    # Allerlaatste vangnet.
    return round(2.5 * 0.55, 3), round(2.5 * 0.45, 3)


def extract_standings_info(standings, team_id):
    n = len(standings)
    for r in standings:
        if r["team"]["id"] == team_id:
            pos = r["position"]
            played = r["playedGames"]
            # De tabelstand is pas betekenisvol na een paar speelrondes. Vroeg in
            # het seizoen (of bij 0 gespeeld) is 'positie' ruis — dan neutraal
            # houden (rank_frac 0.5 → _pos_mult geeft exact 1.0, geen effect).
            if played < STANDINGS_MIN_GAMES:
                rank_frac = 0.5
            else:
                rank_frac = 1 - (pos - 1) / max(n - 1, 1)
            return {"position": pos, "total_teams": n, "points": r["points"],
                    "played": played, "rank_frac": rank_frac,
                    "standings_active": played >= STANDINGS_MIN_GAMES}
    return {"position": None, "total_teams": n, "points": 0, "played": 0,
            "rank_frac": 0.5, "standings_active": False}


def extract_team_stats(all_matches, team_id, decay=0.997):
    """Ruwe stats dit seizoen (voor blending) — thuis/uit gesplitst."""
    finished = [m for m in all_matches if m.get("status") == "FINISHED"
                and (m["homeTeam"]["id"] == team_id or m["awayTeam"]["id"] == team_id)]
    finished.sort(key=lambda x: x.get("utcDate", ""))
    hs = hc = as_ = ac = hp = ap = 0.0
    n = len(finished)
    for rank, m in enumerate(finished):
        hg = m["score"]["fullTime"]["home"]; ag = m["score"]["fullTime"]["away"]
        if hg is None or ag is None: continue
        w = decay ** (n - 1 - rank)
        if m["homeTeam"]["id"] == team_id:
            hs += w * hg; hc += w * ag; hp += w
        else:
            as_ += w * ag; ac += w * hg; ap += w
    def sd(a, b): return round(a / b, 3) if b > 0 else 0.0
    return {"scored_avg": sd(hs + as_, hp + ap), "conceded_avg": sd(hc + ac, hp + ap),
            "home_scored_avg": sd(hs, hp), "home_conceded_avg": sd(hc, hp),
            "away_scored_avg": sd(as_, ap), "away_conceded_avg": sd(ac, ap),
            "played_home": hp, "played_away": ap}


def blend_with_prior(stats, prior, lah, laa):
    """
    Blendt de stats van DIT seizoen met de TEAM-EIGEN prior (vorig seizoen).
    De prior dooft uit naarmate dit seizoen meer wedstrijden oplevert.

    - Is er een prior: shrink naar dat team-eigen cijfer, K = PRIOR_SHRINK_K.
    - Geen prior (nieuweling): shrink naar competitiegemiddelde, K = NO_PRIOR_SHRINK_K
      (= identiek aan v8.1-gedrag, zodat nieuwelingen niet crashen).

    Retourneert dezelfde structuur als v8.1's shrink_stats, plus 'prior_used'.
    """
    hp, ap = stats["played_home"], stats["played_away"]
    tp = hp + ap
    has_prior = prior is not None and prior.get("scored_avg") is not None

    if has_prior:
        K = PRIOR_SHRINK_K

        def target(field, league_fallback):
            v = prior.get(field)
            return v if v is not None else league_fallback

        def blend(val, prior_val, n):
            if n <= 0:
                return round(prior_val, 3)
            return round((n * val + K * prior_val) / (n + K), 3)

        avg_prior_scored   = target("scored_avg", (lah + laa) / 2)
        avg_prior_conceded = target("conceded_avg", (lah + laa) / 2)

        def blend_split(prior_split, prior_overall, cur_overall):
            """Huidig niveau (alle duels, n=tp) + thuis/uit-verschil uit de prior."""
            if tp <= 0:
                return round(prior_split, 3)
            cur = max(0.05, cur_overall + (prior_split - prior_overall))
            return round((tp * cur + K * prior_split) / (tp + K), 3)

        result = {
            "scored_avg":        blend(stats["scored_avg"],        avg_prior_scored,   tp),
            "conceded_avg":      blend(stats["conceded_avg"],      avg_prior_conceded, tp),
            "home_scored_avg":   blend_split(target("home_scored_avg",   lah), avg_prior_scored,   stats["scored_avg"]),
            "home_conceded_avg": blend_split(target("home_conceded_avg", laa), avg_prior_conceded, stats["conceded_avg"]),
            "away_scored_avg":   blend_split(target("away_scored_avg",   laa), avg_prior_scored,   stats["scored_avg"]),
            "away_conceded_avg": blend_split(target("away_conceded_avg", lah), avg_prior_conceded, stats["conceded_avg"]),
            "played_home": hp, "played_away": ap,
            "prior_used": prior.get("source", "prior_season"),
            "prior_reliable": prior.get("reliable", True),
            "prior_warning": prior.get("warning"),
        }
        return result

    # Geen prior. v9.5.4: vanaf NO_PRIOR_MIN_GAMES duels telt dit seizoen
    # volledig (K = NO_PRIOR_SHRINK_K = 0). Daaronder (seizoensstart) blijft de
    # noodterugval naar het competitiegemiddelde, anders valt er niets te rekenen.
    K = NO_PRIOR_SHRINK_K if tp >= NO_PRIOR_MIN_GAMES else 8.0
    lavg = (lah + laa) / 2
    def shrink(val, avg, n):
        if n <= 0: return round(avg, 3)
        return round((n * val + K * avg) / (n + K), 3)
    def shrink_split(split_avg, cur_overall):
        """Zelfde methode als met prior: niveau uit alle duels (n=tp),
        thuis/uit-verschil = dat van het competitiegemiddelde."""
        if tp <= 0: return round(split_avg, 3)
        cur = max(0.05, cur_overall + (split_avg - lavg))
        return round((tp * cur + K * split_avg) / (tp + K), 3)
    return {
        "scored_avg": shrink(stats["scored_avg"], lavg, tp),
        "conceded_avg": shrink(stats["conceded_avg"], lavg, tp),
        "home_scored_avg": shrink_split(lah, stats["scored_avg"]),
        "home_conceded_avg": shrink_split(laa, stats["conceded_avg"]),
        "away_scored_avg": shrink_split(laa, stats["scored_avg"]),
        "away_conceded_avg": shrink_split(lah, stats["conceded_avg"]),
        "played_home": hp, "played_away": ap,
        # "none" = alleen dit seizoen; "none_league" = nog te weinig duels,
        # noodterugval op het competitiegemiddelde.
        "prior_used": "none" if tp >= NO_PRIOR_MIN_GAMES else "none_league",
        "prior_reliable": False,
        "prior_warning": (f"Geen prior — alleen dit seizoen ({tp:.0f} duels)."
                          if tp >= NO_PRIOR_MIN_GAMES else
                          "Geen prior en < 3 duels — competitiegemiddelde gebruikt."),
    }


def extract_form(matches, team_id, n=6):
    results = []
    for m in sorted(matches, key=lambda x: x.get("utcDate", "")):
        if m.get("status") != "FINISHED": continue
        hg = m["score"]["fullTime"]["home"]; ag = m["score"]["fullTime"]["away"]
        if hg is None or ag is None: continue
        if m["homeTeam"]["id"] == team_id:
            results.append("W" if hg > ag else ("D" if hg == ag else "L"))
        else:
            results.append("W" if ag > hg else ("D" if ag == hg else "L"))
    return results[-n:]


def extract_h2h(matches, home_id, away_id):
    hw = d = aw = 0
    scored_total = conceded_total = 0
    scored_at_home = conceded_at_home = home_games = 0
    scored_away = conceded_away = away_games = 0
    for m in matches:
        if m.get("status") not in ("FINISHED", "FT"): continue
        hg = m["score"]["fullTime"]["home"]; ag = m["score"]["fullTime"]["away"]
        if hg is None or ag is None: continue
        mid = m["homeTeam"]["id"]; aid = m["awayTeam"]["id"]
        if {mid, aid} != {home_id, away_id}: continue
        if mid == home_id:
            gs, gc = hg, ag
            scored_at_home += gs; conceded_at_home += gc; home_games += 1
        else:
            gs, gc = ag, hg
            scored_away += gs; conceded_away += gc; away_games += 1
        if gs > gc: hw += 1
        elif gs == gc: d += 1
        else: aw += 1
        scored_total += gs; conceded_total += gc
    total = hw + d + aw
    def _avg(x, nn): return round(x / nn, 3) if nn > 0 else None
    return {"home_wins": hw, "draws": d, "away_wins": aw, "total": total,
            "h2h_home_scored_avg": _avg(scored_total, total),
            "h2h_home_conceded_avg": _avg(conceded_total, total),
            "h2h_home_scored_at_home": _avg(scored_at_home, home_games),
            "h2h_home_conceded_at_home": _avg(conceded_at_home, home_games),
            "h2h_home_games": home_games,
            "h2h_home_scored_away": _avg(scored_away, away_games),
            "h2h_home_conceded_away": _avg(conceded_away, away_games),
            "h2h_away_games": away_games}


def _form_mult(form, weight=0.15):
    if not form: return 1.0
    sc = {"W": 1.0, "D": 0.5, "L": 0.0}
    tw = ts = 0.0
    for i, r in enumerate(reversed(form)):
        w = 0.85 ** i; ts += w * sc.get(r.upper(), 0.5); tw += w
    return 1.0 + (ts / tw - 0.5) * 2 * weight


def _h2h_mult(w, d, l, wt=0.08):
    t = w + d + l
    if t == 0: return 1.0
    return 1.0 + ((w + 0.5 * d) / t - 0.5) * 2 * wt


def _h2h_goals_mult(h2h_info, for_home=True, goals_wt=0.05, cap=0.08):
    sc = h2h_info.get("h2h_home_scored_avg")
    co = h2h_info.get("h2h_home_conceded_avg")
    if sc is None or co is None: return 1.0
    diff = (sc - co) if for_home else (co - sc)
    return max(1.0 - cap, min(1.0 + cap, 1.0 + diff * goals_wt))


def _pos_mult(rank_frac, weight=0.04):
    return 1.0 + (rank_frac - 0.5) * 2 * weight


def calculate_xg(lah, laa, hsc, hco, asc, aco, league_code="premier_league",
                 home_form=None, away_form=None, form_weight=0.15,
                 home_rank_frac=0.5, away_rank_frac=0.5, position_weight=0.04,
                 h2h_stats=None, h2h_weight=0.08,
                 home_att=0.0, home_def=0.0, away_att=0.0, away_def=0.0,
                 home_fatigue=False, away_fatigue=False, fatigue_penalty=0.05,
                 home_importance=1.0, away_importance=1.0, importance_max_penalty=0.10,
                 verbose=False):
    ah = hsc / lah; dh = hco / laa; aa = asc / laa; da = aco / lah
    raw_lh = lah * ah * da; raw_la = laa * aa * dh
    hadv = HOME_ADVANTAGE.get(league_code.lower(), 1.10)
    lh = raw_lh * hadv; la = raw_la
    lh *= _form_mult(home_form or [], form_weight)
    la *= _form_mult(away_form or [], form_weight)
    lh *= _pos_mult(home_rank_frac, position_weight)
    la *= _pos_mult(away_rank_frac, position_weight)
    if h2h_stats is not None and h2h_stats.get("total", 0) > 0:
        hw = h2h_stats["home_wins"]; hdw = h2h_stats["draws"]; haw = h2h_stats["away_wins"]
        lh *= _h2h_mult(hw, hdw, haw, h2h_weight) * _h2h_goals_mult(h2h_stats, True)
        la *= _h2h_mult(haw, hdw, hw, h2h_weight) * _h2h_goals_mult(h2h_stats, False)
    if home_importance < 1.0: lh *= (1 - (1 - home_importance) * importance_max_penalty)
    if away_importance < 1.0: la *= (1 - (1 - away_importance) * importance_max_penalty)

    # ── AAN-/AFWEZIGHEIDS-CORRECTIE (transfers, blessures) ────────────────────
    # Directe goal-correctie t.o.v. de historische data. Teken-conventie:
    #   POSITIEF = zwakker dan de data, NEGATIEF = sterker dan de data.
    # De correcties KRUISEN, en let op het TEKEN per soort:
    #
    #   AANVAL (home_att / away_att): werkt op de EIGEN λ.
    #     sterker (negatief) → meer eigen goals → we TREKKEN de correctie AF:
    #       lh - home_att   (home_att=-0.30 → lh +0.30)
    #
    #   VERDEDIGING (home_def / away_def): werkt op de λ van de TEGENSTANDER.
    #     sterker (negatief) → tegenstander scoort MINDER → we TELLEN OP:
    #       la + home_def   (home_def=-0.20 → la -0.20)
    #
    #   Zo betekent NEGATIEF bij beide soorten consequent "sterker".
    lh = max(0.20, lh - home_att + away_def)
    la = max(0.20, la - away_att + home_def)

    if home_fatigue: lh *= (1 - fatigue_penalty)
    if away_fatigue: la *= (1 - fatigue_penalty)
    if verbose:
        print(f"    λ raw: {raw_lh:.3f}/{raw_la:.3f} → na modifiers: {lh:.3f}/{la:.3f}")
    return round(lh, 4), round(la, 4)


def _pmf(lam, k):
    if k < 0 or lam <= 0: return 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def _tau(i, j, lh, la, rho):
    if i == 0 and j == 0: return 1 - lh * la * rho
    if i == 1 and j == 0: return 1 + la * rho
    if i == 0 and j == 1: return 1 + lh * rho
    if i == 1 and j == 1: return 1 - rho
    return 1.0


def build_score_matrix(lh, la, rho=-0.13, mg=10):
    mat = [[_pmf(lh, i) * _pmf(la, j) * _tau(i, j, lh, la, rho)
            for j in range(mg + 1)] for i in range(mg + 1)]
    tot = sum(mat[i][j] for i in range(mg + 1) for j in range(mg + 1))
    if tot <= 0: return mat
    return [[mat[i][j] / tot for j in range(mg + 1)] for i in range(mg + 1)]


def _total_pmf(mat, mg=10):
    d = {}
    for i in range(mg + 1):
        for j in range(mg + 1):
            t = i + j; d[t] = d.get(t, 0) + mat[i][j]
    return d


def _result_probs(mat, mg=10):
    ph = pd = pa = 0.0
    for i in range(mg + 1):
        for j in range(mg + 1):
            if i > j: ph += mat[i][j]
            elif i == j: pd += mat[i][j]
            else: pa += mat[i][j]
    return ph, pd, pa


def _ou(pmf, line):
    return (sum(v for k, v in pmf.items() if k > line),
            sum(v for k, v in pmf.items() if k <= line))


def _devig(odds_list):
    raw = [1 / o for o in odds_list if o and o > 1]
    tot = sum(raw)
    if tot <= 0: return [0.0] * len(odds_list)
    return [p / tot for p in raw]
