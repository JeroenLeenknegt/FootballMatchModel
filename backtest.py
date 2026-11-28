"""
═══════════════════════════════════════════════════════════════════════════════
  FOOTBALL BACKTEST  —  verslaat het model de Pinnacle closing line?
  ───────────────────────────────────────────────────────────────────────────
  Speelt de afgelopen seizoenen wedstrijd voor wedstrijd na met het model:
  dezelfde functies als het live model (fmm/) (blend met prior, vorm, stand,
  onderling, λ, Dixon-Coles) en dezelfde priors-opbouw (fmm/priors.py).
  Voor elke wedstrijd gebruikt hij ALLEEN wat vóór die dag bekend was.

  Odds en uitslagen komen van football-data.co.uk (gratis, geen key):
    • "bookie-odds"   : verzameld op vrijdagmiddag (midweek: dinsdag), dus
                        ongeveer het moment waarop jij live wedt.
    • "closing odds"  : Pinnacle vlak voor de aftrap = de scherpste schatting
                        van de echte kans. Die marge halen we eruit.

  Wat hij meet:
    • CLV (closing line value): kreeg je betere odds dan de Pinnacle closing?
      Dit is de snelste eerlijke toets of je model een edge heeft.
    • ROI met vaste inzet (1 eenheid).
    • Of hogere model-EV ook echt hogere CLV geeft (zo niet: het model ziet
      ruis als value).
    • Log-loss van je model tegen de markt op ÁLLE wedstrijden.

  Beperkingen (eerlijk):
    • football-data.co.uk heeft alleen O/U 2.5, geen andere lijnen.
    • Handmatige match-context (belang, aan-/afwezigen, vermoeidheid) en correcties
      zitten er niet in: dit test het BASISMODEL. Die context kan helpen of
      schaden; dat meet je later met je echte bets.
    • Onderling: alleen duels uit de seizoenen in deze data (live haalt de
      API er ook oudere bij).

  Draaien (in de hoofdmap van de repo):
    python3 backtest.py                      standaard: 1xBet-odds, EV > 5%
    python3 backtest.py --bookie b365        Bet365-odds
    python3 backtest.py --bookie max         beste odds van alle bookmakers
    python3 backtest.py --vanaf 2021         alleen seizoenen vanaf 2021/22
    python3 backtest.py --verversen          alle CSV's opnieuw downloaden
═══════════════════════════════════════════════════════════════════════════════
"""

import argparse
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from fmm import config as cfg
from fmm import model as fs
from fmm import priors as bp

BRON = "https://www.football-data.co.uk/mmz4281/{seizoen}/{div}.csv"
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "football-data"
UIT_DIR = ROOT / "results"

DIVISIES = {
    "eredivisie": "N1", "premier_league": "E0", "bundesliga": "D1",
    "serie_a": "I1", "la_liga": "SP1", "ligue_1": "F1", "primeira_liga": "P1",
}
EERSTE_DATA_SEIZOEN = 2016           # 2016/17: nodig als prior voor 2019/20
STANDAARD_VANAF = 2019               # eerste seizoen met Pinnacle closing O/U

# kolommen per bookmaker: (thuis, gelijk, uit, over 2.5, under 2.5)
BOOKIES = {
    "1xbet":    [("1XBH", "1XBD", "1XBA"), None],
    "b365":     [("B365H", "B365D", "B365A"), ("B365>2.5", "B365<2.5")],
    "pinnacle": [("PSH", "PSD", "PSA"), ("P>2.5", "P<2.5")],
    "max":      [("MaxH", "MaxD", "MaxA"), ("Max>2.5", "Max<2.5")],
    "avg":      [("AvgH", "AvgD", "AvgA"), ("Avg>2.5", "Avg<2.5")],
}
OUDE_NAMEN = {"MaxH": "BbMxH", "MaxD": "BbMxD", "MaxA": "BbMxA", "AvgH": "BbAvH", "AvgD": "BbAvD",
              "AvgA": "BbAvA", "Max>2.5": "BbMx>2.5", "Max<2.5": "BbMx<2.5",
              "Avg>2.5": "BbAv>2.5", "Avg<2.5": "BbAv<2.5"}
TERUGVAL = ["b365", "avg"]           # als de gekozen bookie een markt niet heeft
CLOSING = [("PSCH", "PSCD", "PSCA"), ("PC>2.5", "PC<2.5")]
CLOSING_TERUGVAL = [("AvgCH", "AvgCD", "AvgCA"), ("AvgC>2.5", "AvgC<2.5")]


def seizoen_code(jaar):
    return f"{jaar % 100:02d}{(jaar + 1) % 100:02d}"


# ═════════════════════════════════════════════════════════════════ downloaden
def download(leagues, tot_jaar, verversen=False):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "FootballMatchModel-backtest"
    nieuw = 0
    for lg in leagues:
        for jaar in range(EERSTE_DATA_SEIZOEN, tot_jaar + 1):
            pad = DATA_DIR / f"{lg}_{seizoen_code(jaar)}.csv"
            lopend = jaar == tot_jaar
            if pad.exists() and pad.stat().st_size > 1000 and not verversen and not lopend:
                continue
            url = BRON.format(seizoen=seizoen_code(jaar), div=DIVISIES[lg])
            try:
                r = s.get(url, timeout=30)
            except requests.RequestException as e:
                print(f"  ✗ {lg} {jaar}/{jaar + 1 - 2000}: geen verbinding ({e})")
                continue
            if r.status_code != 200 or len(r.content) < 500:
                if not lopend:
                    print(f"  ✗ {lg} {jaar}/{jaar + 1 - 2000}: niet beschikbaar (HTTP {r.status_code})")
                continue
            pad.write_bytes(r.content)
            nieuw += 1
            time.sleep(0.3)
    if nieuw:
        print(f"  {nieuw} bestand(en) gedownload naar {DATA_DIR}")


def lees_seizoen(lg, jaar):
    pad = DATA_DIR / f"{lg}_{seizoen_code(jaar)}.csv"
    if not pad.exists():
        return None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(pad, encoding=enc, on_bad_lines="skip")
            break
        except UnicodeDecodeError:
            continue
    df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).copy()
    if df.empty:
        return None
    df["datum"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["datum"]).sort_values("datum").reset_index(drop=True)
    df["FTHG"] = df["FTHG"].astype(int)
    df["FTAG"] = df["FTAG"].astype(int)
    df["HomeTeam"] = df["HomeTeam"].str.strip()
    df["AwayTeam"] = df["AwayTeam"].str.strip()
    for nieuw, oud in OUDE_NAMEN.items():
        if nieuw not in df.columns and oud in df.columns:
            df[nieuw] = df[oud]
    return df


# ═════════════════════════════════════════════════════════════════ naar football-data.org-vorm
def als_api_match(row, idx):
    """Eén regel als dict in het formaat dat het model verwacht (team-id = naam)."""
    return {"id": idx, "status": "FINISHED", "utcDate": row.datum.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "homeTeam": {"id": row.HomeTeam, "name": row.HomeTeam},
            "awayTeam": {"id": row.AwayTeam, "name": row.AwayTeam},
            "score": {"fullTime": {"home": int(row.FTHG), "away": int(row.FTAG)}}}


def maak_priors(lg, jaar, seizoenen):
    """Zelfde opbouw als build_priors.build_league_priors, maar uit de CSV's."""
    prior_jaren = [jaar - 1, jaar - 2, jaar - 3]
    data = [(j, seizoenen[j], w) for j, w in zip(prior_jaren, cfg.PRIOR_SEASON_WEIGHTS) if j in seizoenen]
    if not data:
        return {}, None, None
    api = {j: [als_api_match(r, f"{j}-{i}") for i, r in enumerate(df.itertuples())] for j, df, _ in data}
    stats = bp.multi_season_team_stats([(api[j], w) for j, _, w in data])
    lah, laa = bp.league_baseline(stats)
    aanwezig = {j: {t for m in api[j] for t in (m["homeTeam"]["id"], m["awayTeam"]["id"])} for j in api}
    priors = {}
    for team, st in stats.items():
        p = bp.to_prior(st)
        n = sum(team in aanwezig[j] for j in prior_jaren if j in aanwezig)
        p["source"] = {3: "prior_full", 2: "prior_partial"}.get(n, "prior_thin")
        p["reliable"] = n == 3
        priors[team] = p
    return priors, lah, laa


def stand(teams, matches):
    """Tabelstand uit de duels tot nu toe, in de vorm van football-data.org."""
    t = {n: {"team": {"id": n}, "playedGames": 0, "points": 0, "goalsFor": 0, "goalsAgainst": 0}
         for n in teams}
    for m in matches:
        h, a = m["homeTeam"]["id"], m["awayTeam"]["id"]
        hg, ag = m["score"]["fullTime"]["home"], m["score"]["fullTime"]["away"]
        for team, gf, ga in ((h, hg, ag), (a, ag, hg)):
            r = t[team]
            r["playedGames"] += 1
            r["goalsFor"] += gf
            r["goalsAgainst"] += ga
            r["points"] += 3 if gf > ga else (1 if gf == ga else 0)
    rijen = sorted(t.values(), key=lambda r: (-r["points"], -(r["goalsFor"] - r["goalsAgainst"]),
                                              -r["goalsFor"], r["team"]["id"]))
    for i, r in enumerate(rijen, 1):
        r["position"] = i
    return rijen


# ═════════════════════════════════════════════════════════════════ model per wedstrijd
def model_kansen(lg, home, away, eerder, eerder_per_team, h2h, standings, priors, lah_p, laa_p):
    prior_obj = {"leagues": {lg: {"league_avg_home": lah_p, "league_avg_away": laa_p}}}
    lgh, lga = fs.extract_league_averages(standings, prior_obj, lg)
    hs = fs.blend_with_prior(fs.extract_team_stats(eerder_per_team.get(home, []), home),
                             priors.get(home), lgh, lga)
    aws = fs.blend_with_prior(fs.extract_team_stats(eerder_per_team.get(away, []), away),
                              priors.get(away), lgh, lga)
    hst = fs.extract_standings_info(standings, home)
    ast = fs.extract_standings_info(standings, away)
    hform = fs.extract_form(eerder_per_team.get(home, []), home)
    aform = fs.extract_form(eerder_per_team.get(away, []), away)
    h2h_info = fs.extract_h2h(h2h, home, away)

    def kies(split, alg):
        return split if split is not None else alg
    lam_h, lam_a = fs.calculate_xg(
        lgh, lga, kies(hs.get("home_scored_avg"), hs["scored_avg"]),
        kies(hs.get("home_conceded_avg"), hs["conceded_avg"]),
        kies(aws.get("away_scored_avg"), aws["scored_avg"]),
        kies(aws.get("away_conceded_avg"), aws["conceded_avg"]),
        league_code=lg, home_form=hform, away_form=aform,
        home_rank_frac=hst["rank_frac"], away_rank_frac=ast["rank_frac"], h2h_stats=h2h_info)
    mat = fs.build_score_matrix(lam_h, lam_a, cfg.DIXON_COLES_RHO.get(lg, -0.13))
    ph, pd_, pa = fs._result_probs(mat)
    po, pu = fs._ou(fs._total_pmf(mat), 2.5)
    played = min(hs["played_home"] + hs["played_away"], aws["played_home"] + aws["played_away"])
    return {"ph": ph, "pd": pd_, "pa": pa, "po": po, "pu": pu, "lam_h": lam_h, "lam_a": lam_a,
            "gespeeld_min": played}


# ═════════════════════════════════════════════════════════════════ odds
def getal(row, kol):
    v = row.get(kol) if kol else None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v > 1.0 else None


def odds_set(row, kolommen):
    if not kolommen:
        return None
    vals = [getal(row, k) for k in kolommen]
    return vals if all(vals) else None


def bookie_odds(row, bookie):
    """(1X2-odds, O/U-odds, bron 1X2, bron O/U) met terugval als een markt ontbreekt."""
    uit = []
    for markt in (0, 1):
        for naam in [bookie] + [t for t in TERUGVAL if t != bookie]:
            o = odds_set(row, BOOKIES[naam][markt])
            if o:
                uit.append((o, naam))
                break
        else:
            uit.append((None, None))
    return uit[0][0], uit[1][0], uit[0][1], uit[1][1]


def closing_kansen(row):
    """Pinnacle closing zonder marge (terugval: gemiddelde closing)."""
    uit = []
    for markt in (0, 1):
        o = odds_set(row, CLOSING[markt]) or odds_set(row, CLOSING_TERUGVAL[markt])
        uit.append(fs._devig(o) if o else None)
    return uit


# ═════════════════════════════════════════════════════════════════ hoofdloop
def backtest(leagues, vanaf, tot, bookie, ev_drempel):
    bets, alle = [], []
    for lg in leagues:
        seizoenen = {}
        for j in range(EERSTE_DATA_SEIZOEN, tot + 1):
            df = lees_seizoen(lg, j)
            if df is not None:
                seizoenen[j] = df
        api_per_seizoen = {j: [als_api_match(r, f"{j}-{i}") for i, r in enumerate(df.itertuples())]
                           for j, df in seizoenen.items()}
        for jaar in range(vanaf, tot + 1):
            if jaar not in seizoenen:
                continue
            df = seizoenen[jaar]
            priors, lah_p, laa_p = maak_priors(lg, jaar, seizoenen)
            if not priors:
                print(f"  {lg} {jaar}: geen prior-seizoenen — overgeslagen")
                continue
            teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))
            api = api_per_seizoen[jaar]
            oud = [m for j in (jaar - 1, jaar - 2, jaar - 3) for m in api_per_seizoen.get(j, [])]
            n_voor = len(bets)
            dagen = df.datum.dt.normalize().to_numpy()
            # records i.p.v. itertuples: kolomnamen als '1XBH' en 'B365>2.5' blijven zo intact
            for i, rij in enumerate(df.to_dict("records")):
                # alleen duels van EERDERE dagen (niet dezelfde dag: die uitslag ken je nog niet)
                eerder = api[:int(np.searchsorted(dagen, dagen[i], side="left"))]
                per_team = {}
                for m in eerder:
                    per_team.setdefault(m["homeTeam"]["id"], []).append(m)
                    per_team.setdefault(m["awayTeam"]["id"], []).append(m)
                home, away = rij["HomeTeam"], rij["AwayTeam"]
                h2h = [m for m in oud + eerder
                       if {m["homeTeam"]["id"], m["awayTeam"]["id"]} == {home, away}]
                k = model_kansen(lg, home, away, eerder, per_team, h2h,
                                 stand(teams, eerder), priors, lah_p, laa_p)
                o1x2, oou, bron1, bron2 = bookie_odds(rij, bookie)
                c1x2, cou = closing_kansen(rij)
                hg, ag = int(rij["FTHG"]), int(rij["FTAG"])
                uitkomst = 0 if hg > ag else (1 if hg == ag else 2)
                alle.append({"league": lg, "seizoen": jaar, "datum": rij["datum"], "home": home,
                             "away": away, "uitkomst": uitkomst, "goals": hg + ag,
                             **k, "c_h": c1x2[0] if c1x2 else None, "c_d": c1x2[1] if c1x2 else None,
                             "c_a": c1x2[2] if c1x2 else None, "c_o": cou[0] if cou else None})
                kand = []
                if o1x2 and c1x2:
                    for j, (naam, mp) in enumerate((("Thuis", k["ph"]), ("Gelijk", k["pd"]), ("Uit", k["pa"]))):
                        kand.append({"markt": naam, "type": "1X2", "mp": mp, "odd": o1x2[j],
                                     "cp": c1x2[j], "wint": uitkomst == j, "bron": bron1})
                if oou and cou:
                    for j, (naam, mp) in enumerate((("Over 2.5", k["po"]), ("Under 2.5", k["pu"]))):
                        kand.append({"markt": naam, "type": "O/U", "mp": mp, "odd": oou[j],
                                     "cp": cou[j], "wint": (hg + ag > 2.5) == (j == 0), "bron": bron2})
                for b in kand:
                    b["ev"] = (b["mp"] * b["odd"] - 1) * 100
                # selectieregels van het live model (alleen O/U 2.5 beschikbaar)
                hw = [b for b in kand if b["markt"] in ("Thuis", "Uit")]
                beste = max(hw, key=lambda b: b["ev"], default=None)
                ou = [b for b in kand if b["type"] == "O/U"]
                dom = max(ou, key=lambda b: b["ev"], default=None)
                for b in kand:
                    if b["markt"] == "Gelijk":
                        b["aanbevolen"] = b["ev"] > 0
                    elif b["type"] == "1X2":
                        b["aanbevolen"] = b is beste and b["ev"] > ev_drempel
                    else:
                        b["aanbevolen"] = b is dom and b["ev"] > ev_drempel
                    b.update(league=lg, seizoen=jaar, datum=rij["datum"], home=home,
                             away=away, gespeeld_min=k["gespeeld_min"])
                    bets.append(b)
            print(f"  {cfg.COMPETITION_LABELS.get(lg, lg):<15} {jaar}/{jaar + 1 - 2000}: "
                  f"{len(df):>3} duels · {sum(b['aanbevolen'] for b in bets[n_voor:]):>3} aanbevolen bets")
    return pd.DataFrame(bets), pd.DataFrame(alle)


# ═════════════════════════════════════════════════════════════════ rapport
def verrijk(b):
    b = b.copy()
    b["clv"] = (b["odd"] * b["cp"] - 1) * 100            # = odd / fair closing odd - 1
    b["winst"] = np.where(b["wint"], b["odd"] - 1, -1.0)
    return b


def samenvatting(b):
    if len(b) == 0:
        return {"bets": 0}
    n = len(b)
    sd_c = b.clv.std(ddof=1) if n > 1 else np.nan
    sd_w = b.winst.std(ddof=1) if n > 1 else np.nan
    return {
        "bets": n,
        "trefkans": 100 * b.wint.mean(),
        "gem_odd": b.odd.mean(),
        "model_ev": b.ev.mean(),
        "CLV_gem": b.clv.mean(),
        "CLV_t": b.clv.mean() / sd_c * math.sqrt(n) if sd_c and sd_c > 0 else np.nan,
        "verslaat_close": 100 * (b.clv > 0).mean(),
        "ROI_vast": 100 * b.winst.mean(),
        "ROI_t": b.winst.mean() / sd_w * math.sqrt(n) if sd_w and sd_w > 0 else np.nan,
    }


def tabel(groepen):
    rijen = []
    for naam, g in groepen:
        rijen.append({"groep": naam, **samenvatting(g)})
    t = pd.DataFrame(rijen)
    return t.round({"trefkans": 1, "gem_odd": 2, "model_ev": 1, "CLV_gem": 2, "CLV_t": 2,
                    "verslaat_close": 1, "ROI_vast": 1, "ROI_t": 2}).to_string(index=False)


def logloss(df):
    """Log-loss 1X2 op alle wedstrijden: model tegen Pinnacle closing."""
    d = df.dropna(subset=["c_h"])
    if d.empty:
        return None
    eps = 1e-12
    def ll(ph, pd_, pa):
        p = np.where(d.uitkomst == 0, ph, np.where(d.uitkomst == 1, pd_, pa))
        return float(-np.log(np.clip(p, eps, 1)).mean())
    return {"duels": len(d), "model": ll(d.ph, d.pd, d.pa), "closing": ll(d.c_h, d.c_d, d.c_a),
            "half_half": ll((d.ph + d.c_h) / 2, (d.pd + d.c_d) / 2, (d.pa + d.c_a) / 2)}


def rapport(bets, alle, bookie, ev_drempel):
    pd.set_option("display.width", 220)
    b = verrijk(bets)
    rec = b[b.aanbevolen]
    regels = []
    def p(s=""):
        print(s)
        regels.append(s)

    p("\n" + "═" * 78)
    p(f"  RESULTAAT  ·  odds: {bookie}  ·  aanbevolen = selectieregels (EV > {ev_drempel:g}%, gelijkspel EV > 0)")
    p("═" * 78)
    p("\nCLV_gem  = gemiddeld hoeveel % je odd beter was dan de Pinnacle closing (zonder marge)")
    p("CLV_t    = betrouwbaarheid: boven ~2 is de CLV waarschijnlijk geen toeval")
    p("ROI_vast = rendement met een vaste inzet van 1 eenheid per bet")

    p("\n── 1. Aanbevolen bets, totaal en per type ─────────────────────────────────")
    p(tabel([("ALLE aanbevolen", rec)] + [(t, g) for t, g in rec.groupby("type")]
            + [(m, g) for m, g in rec.groupby("markt")]))

    p("\n── 2. Per competitie (aanbevolen) ─────────────────────────────────────────")
    p(tabel([(cfg.COMPETITION_LABELS.get(l, l), g) for l, g in rec.groupby("league")]))

    p("\n── 3. Per seizoen (aanbevolen) — is het stabiel? ──────────────────────────")
    p(tabel([(f"{s}/{s + 1 - 2000}", g) for s, g in rec.groupby("seizoen")]))

    p("\n── 4. Ziet hogere model-EV ook echt meer value? (alle uitkomsten) ─────────")
    p("   Werkt je model, dan stijgt CLV mee met de EV. Blijft CLV rond 0 of daalt")
    p("   hij, dan is 'hoge EV' vooral een teken dat het model ernaast zit.")
    grenzen = [-100, 0, 2.5, 5, 10, 15, 25, 1000]
    namen = ["< 0%", "0–2,5%", "2,5–5%", "5–10%", "10–15%", "15–25%", "> 25%"]
    b["ev_klasse"] = pd.cut(b.ev, grenzen, labels=namen)
    p(tabel([(n, g) for n, g in b.groupby("ev_klasse", observed=True)]))

    p("\n── 5. Vroeg in het seizoen (prior weegt zwaar) vs later ───────────────────")
    p(tabel([("< 8 duels gespeeld", rec[rec.gespeeld_min < 8]),
             (">= 8 duels gespeeld", rec[rec.gespeeld_min >= 8])]))

    ll = logloss(alle)
    if ll:
        p("\n── 6. Voorspelkracht 1X2 op alle wedstrijden (lager = beter) ──────────────")
        p(f"   {ll['duels']} duels · log-loss model {ll['model']:.4f} · Pinnacle closing "
          f"{ll['closing']:.4f} · 50/50-mix {ll['half_half']:.4f}")
        if ll["half_half"] < ll["closing"]:
            p("   → De mix is béter dan de closing line: je model voegt informatie toe die de markt mist.")
        else:
            p("   → De mix is niet beter dan de closing line: je model voegt (nog) niets toe aan de markt.")

    bronnen = b.groupby("type").bron.agg(lambda s: ", ".join(f"{k} {v}" for k, v in s.value_counts().items()))
    p("\n   Gebruikte odds-bron per markt: " + " · ".join(f"{t}: {v}" for t, v in bronnen.items()))
    return regels, b


def main():
    ap = argparse.ArgumentParser(description="Backtest van de Football Sim tegen de Pinnacle closing line.")
    ap.add_argument("--bookie", default="1xbet", choices=list(BOOKIES))
    ap.add_argument("--ev", type=float, default=cfg.BET_EV_THRESHOLD_PCT, help="aanbeveel-drempel EV in %%")
    ap.add_argument("--vanaf", type=int, default=STANDAARD_VANAF, help="eerste seizoen (startjaar)")
    ap.add_argument("--tot", type=int, default=cfg.CURRENT_SEASON, help="laatste seizoen (startjaar)")
    ap.add_argument("--leagues", default=",".join(DIVISIES))
    ap.add_argument("--verversen", action="store_true", help="alle CSV's opnieuw downloaden")
    ap.add_argument("--offline", action="store_true", help="niets downloaden, alleen lokale CSV's")
    a = ap.parse_args()
    leagues = [x.strip() for x in a.leagues.split(",") if x.strip() in DIVISIES]

    print("═" * 78)
    print(f"  FOOTBALL BACKTEST  ·  seizoenen {a.vanaf}/{a.vanaf + 1 - 2000} t/m {a.tot}/{a.tot + 1 - 2000}"
          f"  ·  {len(leagues)} competities")
    print("═" * 78)
    if not a.offline:
        download(leagues, a.tot, a.verversen)
    bets, alle = backtest(leagues, a.vanaf, a.tot, a.bookie, a.ev)
    if bets.empty:
        sys.exit("  ✗ Geen bets: controleer of de CSV's in " + str(DATA_DIR) + " staan.")
    regels, verrijkt = rapport(bets, alle, a.bookie, a.ev)

    UIT_DIR.mkdir(parents=True, exist_ok=True)
    stam = f"backtest_{a.bookie}_ev{a.ev:g}"
    verrijkt.drop(columns=["ev_klasse"]).to_csv(UIT_DIR / f"{stam}_bets.csv", index=False)
    (UIT_DIR / f"{stam}_rapport.txt").write_text("\n".join(regels) + "\n", encoding="utf-8")
    print(f"\n  Opgeslagen: {UIT_DIR / (stam + '_rapport.txt')}")
    print(f"              {UIT_DIR / (stam + '_bets.csv')}")


if __name__ == "__main__":
    main()
