"""
═══════════════════════════════════════════════════════════════════════════════
  HISTORIE CLV  —  verslaan de echte bets de Pinnacle closing line?
  ───────────────────────────────────────────────────────────────────────────
  Leest een historie.csv (alle afgerekende bets) en zoekt bij elke bet de
  wedstrijd op in de football-data.co.uk-bestanden die backtest.py al heeft
  gedownload. Daar staat de Pinnacle closing odd bij. Zo zie je per bet of de
  genomen odd beter was dan de markt bij de aftrap.

  Welke bets kunnen worden beoordeeld:
    • 1X2 (thuis / gelijk / uit)  → altijd, als de wedstrijd gevonden wordt
    • O/U 2.5                     → altijd
    • andere O/U-lijnen, combi's,
      dubbele kans e.d.           → tellen mee voor de ROI, maar zonder CLV
                                    (daar heeft football-data.co.uk geen closing odds voor)

  Bron van historie.csv (in deze volgorde):
    1. --bestand pad/naar/historie.csv
    2. data/historie.csv

  Draaien (in de hoofdmap van de repo):
    python3 clv_analysis.py
    python3 clv_analysis.py --bestand ~/Downloads/historie.csv
═══════════════════════════════════════════════════════════════════════════════
"""

import argparse
import math
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import pandas as pd

import backtest as fb
from fmm import config as cfg
from fmm.history import lees_bets
from fmm.teams import canon_team

UIT_DIR = fb.UIT_DIR
DAGEN_MARGE = 3          # wedstrijd mag zoveel dagen van de bet-datum afwijken
MIN_SCORE = 0.70         # minimale naam-overeenkomst om een wedstrijd te koppelen

# football-data.co.uk kort namen af; dit zet ze om naar een herkenbare vorm
CO_UK = {
    "man united": "manchester united", "man city": "manchester city",
    "nott'm forest": "nottingham forest", "sheffield weds": "sheffield wednesday",
    "ath bilbao": "athletic bilbao", "ath madrid": "atletico madrid", "sociedad": "real sociedad",
    "betis": "real betis", "vallecano": "rayo vallecano", "celta": "celta vigo",
    "espanol": "espanyol", "m'gladbach": "monchengladbach", "ein frankfurt": "eintracht frankfurt",
    "fc koln": "koln", "paris sg": "paris saint germain", "st etienne": "saint etienne",
    "sp lisbon": "sporting", "sp braga": "braga", "guimaraes": "vitoria guimaraes",
    "for sittard": "fortuna sittard", "nijmegen": "nec", "waalwijk": "rkc waalwijk",
    "wolves": "wolverhampton", "inter": "internazionale", "verona": "hellas verona",
    "bayern munich": "bayern munchen", "leverkusen": "bayer leverkusen", "dortmund": "borussia dortmund",
}
RUIS = {"fc", "afc", "cf", "sc", "sv", "ac", "as", "ss", "ssc", "us", "rc", "rcd", "cd", "ud", "sl",
        "fk", "club", "de", "da", "calcio", "tsg", "vfb", "vfl", "1", "04", "05", "07", "1899", "1909",
        "1913", "1907", "1901", "29", "63", "65", "osc", "sco", "ogc", "hsc", "balompie", "futbol"}


# ═════════════════════════════════════════════════════════════════ namen
def basis(naam):
    s = unicodedata.normalize("NFD", str(naam or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("&", " and ")
    s = CO_UK.get(s.strip(), s)
    s = canon_team(s)
    return [t for t in re.split(r"[^a-z0-9']+", s) if t and t not in RUIS]


def lijkt(a, b):
    """0..1: hoe goed twee teamnamen op elkaar lijken."""
    ta, tb = basis(a), basis(b)
    if not ta or not tb:
        return 0.0
    if ta == tb:
        return 1.0
    seq = SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio()
    kort, lang = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    pref = sum(any(l.startswith(k) or k.startswith(l) for l in lang) for k in kort) / len(kort)
    return max(seq, pref * 0.95)


# ═════════════════════════════════════════════════════════════════ markt lezen
def lees_markt(tekst):
    """('1X2', 'gelijk'|'team', label) · ('O/U', 'over'|'under', lijn) · (None, ...)"""
    t = str(tekst or "").strip()
    tl = t.lower()
    if re.search(r"\b(1x|x2|12)\b|dubbele kans|double chance|btts|beide teams|combi|parlay", tl):
        return (None, "overig", t)
    m = re.search(r"(over|under)\s*([0-9]+(?:[.,][0-9]+)?)", tl) or \
        re.search(r"([0-9]+(?:[.,][0-9]+)?)\s*(over|under)", tl)
    if m:
        a, b = m.groups()
        kant, lijn = (a, b) if a in ("over", "under") else (b, a)
        return ("O/U", kant, float(lijn.replace(",", ".")))
    rest = re.sub(r"^\s*1x2\s*", "", t, flags=re.I).strip()
    if re.fullmatch(r"(gelijkspel|gelijk|draw|x)", rest.lower()):
        return ("1X2", "gelijk", None)
    if rest:
        return ("1X2", "team", rest)
    return (None, "overig", t)


# ═════════════════════════════════════════════════════════════════ wedstrijden
def alle_wedstrijden(vanaf_jaar):
    delen = []
    for lg in fb.DIVISIES:
        for jaar in range(vanaf_jaar, cfg.CURRENT_SEASON + 1):
            df = fb.lees_seizoen(lg, jaar)
            if df is None:
                continue
            df = df.copy()
            df["league"] = lg
            delen.append(df)
    if not delen:
        sys.exit(f"  ✗ Geen wedstrijddata in {fb.DATA_DIR}. Draai eerst backtest.py.")
    return pd.concat(delen, ignore_index=True)


def zoek_wedstrijd(wd, datum, home, away):
    """Beste wedstrijd binnen ±DAGEN_MARGE dagen. Geeft (rij, score) of (None, score)."""
    if datum is None:
        kand = wd
    else:
        kand = wd[(wd.datum - datum).abs() <= pd.Timedelta(days=DAGEN_MARGE)]
    beste, score = None, 0.0
    for _, r in kand.iterrows():
        s = min(lijkt(home, r.HomeTeam), lijkt(away, r.AwayTeam))
        if s > score:
            beste, score = r, s
    return (beste, score) if score >= MIN_SCORE else (None, score)


def datum_van(s):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", str(s or ""))
    if not m:
        return None
    j = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
    try:
        return pd.Timestamp(j, int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


# ═════════════════════════════════════════════════════════════════ historie inlezen
def lees_historie(pad=None):
    if pad:
        p = Path(pad).expanduser()
        return p.read_text(encoding="utf-8-sig"), p.name
    lokaal = fb.ROOT / "data" / "historie.csv"
    if lokaal.exists():
        return lokaal.read_text(encoding="utf-8-sig"), lokaal.name
    sys.exit("  ✗ Geen historie.csv gevonden.\n"
             "    Zet hem in data/historie.csv of geef hem mee met: python3 clv_analysis.py --bestand pad/naar/historie.csv")


# ═════════════════════════════════════════════════════════════════ koppelen
def koppel(bets, wd):
    uit = []
    for b in bets:
        res = (b.get("result") or "").strip().upper()
        gf = (b.get("gf") or "").strip().upper()[:1]
        if res == "X" or gf not in ("G", "F", "P"):
            continue                                        # niet afgerekend of void
        rij = {"datum": b["date"], "matchup": b["matchup"], "bet": b["market"], "odd": b["bookie"],
               "edge": b["edge"], "inzet": b["bet"], "winst": b["winloss"], "gf": gf,
               "status": "", "league": None, "cp": None, "markt": None, "score": None}
        delen = re.split(r"\s+[-–]\s+|\s+vs\.?\s+", b["matchup"] or "", maxsplit=1)
        type_, kant, extra = lees_markt(b["market"])
        if type_ is None:
            rij["status"] = "markt zonder closing (combi, dubbele kans, …)"
        elif len(delen) != 2:
            rij["status"] = "match-up niet te lezen"
        elif not rij["odd"]:
            rij["status"] = "geen bookie-odd"
        else:
            home, away = delen
            w, score = zoek_wedstrijd(wd, datum_van(b["date"]), home, away)
            rij["score"] = round(score, 2)
            if w is None:
                rij["status"] = "wedstrijd niet gevonden"
            else:
                rij["league"] = w.league
                rij["fd_match"] = f"{w.HomeTeam} - {w.AwayTeam}"
                c1x2, cou = fb.closing_kansen(w.to_dict())
                if type_ == "1X2":
                    if kant == "gelijk":
                        idx = 1
                    else:
                        sh, sa = lijkt(extra, home), lijkt(extra, away)
                        sh, sa = max(sh, lijkt(extra, w.HomeTeam)), max(sa, lijkt(extra, w.AwayTeam))
                        idx = 0 if sh > sa else 2
                        if max(sh, sa) < 0.5:
                            idx = None
                    if idx is None:
                        rij["status"] = "team in de bet niet herkend"
                    elif not c1x2:
                        rij["status"] = "geen closing odds in de data"
                    else:
                        rij["markt"] = ["Thuis", "Gelijk", "Uit"][idx]
                        rij["cp"] = c1x2[idx]
                else:
                    if abs(extra - 2.5) > 1e-9:
                        rij["status"] = f"O/U {extra:g}: geen closing voor deze lijn"
                        rij["markt"] = f"{kant.title()} {extra:g}"
                    elif not cou:
                        rij["status"] = "geen closing odds in de data"
                    else:
                        rij["markt"] = f"{kant.title()} 2.5"
                        rij["cp"] = cou[0] if kant == "over" else cou[1]
                if rij["cp"] is not None:
                    rij["status"] = "gekoppeld"
        uit.append(rij)
    return pd.DataFrame(uit)


# ═════════════════════════════════════════════════════════════════ rapport
def samenvatting(g):
    n = len(g)
    if n == 0:
        return {"bets": 0}
    clv = g.clv.dropna()
    nc = len(clv)
    sd = clv.std(ddof=1) if nc > 1 else np.nan
    inz = g.inzet.fillna(0).sum()
    return {"bets": n, "met_CLV": nc,
            "CLV_gem": clv.mean() if nc else np.nan,
            "CLV_t": clv.mean() / sd * math.sqrt(nc) if nc > 1 and sd > 0 else np.nan,
            "verslaat_close": 100 * (clv > 0).mean() if nc else np.nan,
            "trefkans": 100 * (g.gf == "G").mean(),
            "gem_odd": g.odd.mean(),
            "ROI": 100 * g.winst.fillna(0).sum() / inz if inz else np.nan}


def tabel(groepen):
    t = pd.DataFrame([{"groep": n, **samenvatting(g)} for n, g in groepen])
    return t.round({"CLV_gem": 2, "CLV_t": 2, "verslaat_close": 1, "trefkans": 1, "gem_odd": 2, "ROI": 1}).to_string(index=False)


def main():
    ap = argparse.ArgumentParser(description="CLV van je echte bets tegen de Pinnacle closing line.")
    ap.add_argument("--bestand", help="pad naar historie.csv (anders lokaal of GitHub)")
    ap.add_argument("--offline", action="store_true", help="geen nieuwe wedstrijddata downloaden")
    a = ap.parse_args()
    pd.set_option("display.width", 220)

    print("═" * 78)
    print("  HISTORIE CLV  ·  de echte bets tegen de Pinnacle closing line")
    print("═" * 78)
    tekst, bron = lees_historie(a.bestand)
    bets = lees_bets(tekst)
    print(f"  Historie: {bron} · {len(bets)} bet-regels")
    datums = [d for d in (datum_van(b["date"]) for b in bets) if d is not None]
    if not datums:
        sys.exit("  ✗ Geen datums te lezen in historie.csv.")
    eerste = min(datums)
    vanaf = eerste.year - (1 if eerste.month < 7 else 0)
    if not a.offline:
        fb.download(list(fb.DIVISIES), cfg.CURRENT_SEASON)      # alleen ontbrekende + lopend seizoen
    wd = alle_wedstrijden(vanaf)

    df = koppel(bets, wd)
    df["clv"] = np.where(df.cp.notna(), (df.odd * df.cp - 1) * 100, np.nan)
    gekoppeld = df[df.status == "gekoppeld"]

    regels = []
    def p(s=""):
        print(s)
        regels.append(s)

    p(f"\n  Periode: {eerste:%d-%m-%Y} t/m {max(datums):%d-%m-%Y} · {len(df)} afgerekende bets")
    p("  Koppeling: " + " · ".join(f"{k}: {v}" for k, v in df.status.value_counts().items()))
    p("\nCLV_gem = gemiddeld hoeveel % de odd beter was dan de Pinnacle closing (zonder marge)")
    p("CLV_t   = betrouwbaarheid: boven ~2 is een positieve CLV waarschijnlijk geen toeval")
    p("ROI     = gerealiseerd rendement in % (bedragen worden bewust niet getoond)")

    p("\n── 1. Totaal ───────────────────────────────────────────────────────────────")
    p(tabel([("ALLE bets (ook zonder CLV)", df), ("bets mét CLV", gekoppeld)]))

    p("\n── 2. Per markt (bets mét CLV) ─────────────────────────────────────────────")
    p(tabel([(m, g) for m, g in gekoppeld.groupby("markt")]))

    p("\n── 3. Per competitie ───────────────────────────────────────────────────────")
    p(tabel([(cfg.COMPETITION_LABELS.get(l, l), g) for l, g in gekoppeld.groupby("league")]))

    p("\n── 4. Per edge die het model gaf ────────────────────────────────────────────")
    p("   Werkt de selectie, dan stijgt de CLV mee met de edge.")
    grenzen = [-1000, 0, 5, 10, 15, 25, 1000]
    namen = ["< 0%", "0–5%", "5–10%", "10–15%", "15–25%", "> 25%"]
    gk = gekoppeld[gekoppeld.edge.notna()].copy()
    gk["klasse"] = pd.cut(gk.edge, grenzen, labels=namen)
    p(tabel([(n, g) for n, g in gk.groupby("klasse", observed=True)]))


    gekoppeld = gekoppeld.copy()
    gekoppeld["maand"] = gekoppeld.datum.map(lambda d: (datum_van(d) or pd.Timestamp(1970, 1, 1)).strftime("%Y-%m"))
    p("\n── 5. Per maand ────────────────────────────────────────────────────────────")
    p(tabel([(m, g) for m, g in gekoppeld.groupby("maand")]))

    twijfel = gekoppeld[gekoppeld.score < 0.8]
    if len(twijfel):
        p(f"\n  ⚠ {len(twijfel)} koppeling(en) met een twijfelachtige naam-overeenkomst — controleer ze in de CSV")
        for _, r in twijfel.head(8).iterrows():
            p(f"     {r.datum}  {r.matchup}  →  {r.fd_match}  (score {r.score})")
    niet = df[df.status == "wedstrijd niet gevonden"]
    if len(niet):
        p(f"\n  {len(niet)} bet(s) niet gekoppeld (wedstrijd niet gevonden). Voorbeelden:")
        for _, r in niet.head(8).iterrows():
            p(f"     {r.datum}  {r.matchup}  ·  {r.bet}")

    UIT_DIR.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["inzet", "winst"]).to_csv(UIT_DIR / "historie_clv_bets.csv", index=False)
    (UIT_DIR / "historie_clv_rapport.txt").write_text("\n".join(regels) + "\n", encoding="utf-8")
    print(f"\n  Opgeslagen: {UIT_DIR / 'historie_clv_rapport.txt'}")
    print(f"              {UIT_DIR / 'historie_clv_bets.csv'}  (per bet: koppeling, closing, CLV)")


if __name__ == "__main__":
    main()
