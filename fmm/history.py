"""Bet-historie inlezen (CSV-export van de eigen bet-administratie)."""

import csv
import io
import re


def js_num(s):
    """toNum() van de beheer-pagina: '15,0' / '15.0' → 15 ; '' / 'X' → None."""
    if s is None:
        return None
    s = str(s).strip()
    if s in ("", "X", "x"):
        return None
    m = re.match(r"^[+-]?(\d+([.,]\d*)?|[.,]\d+)", s.replace(",", ".", 1))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "."))
    except ValueError:
        return None


def lees_bets(tekst):
    """Alleen de bet-regels (zelfde regel als ingestHistorieCSV: kolom Bet gevuld)."""
    rows = [r for r in csv.reader(io.StringIO(tekst.lstrip("﻿"))) if any(c.strip() for c in r)]
    if not rows:
        return []
    kop = [h.lower().strip() for h in rows[0]]

    def i(naam):
        return next((j for j, h in enumerate(kop) if naam in h), -1)
    ib = i("bet") if i("bet") >= 0 else i("market")
    idx = [i("datum"), i("match"), ib, i("fair"), i("bookie"), i("edge"), i("uitslag"),
           i("g/f"), i("result"), i("inzet"), i("winst"), i("notitie")]
    uit = []
    for r in rows[1:]:
        cel = lambda j: (r[j] if 0 <= j < len(r) else "").strip()
        if not cel(ib):
            continue
        b = {"date": cel(idx[0]), "matchup": cel(idx[1]), "market": cel(idx[2]),
             "fair": js_num(cel(idx[3])), "bookie": js_num(cel(idx[4])), "edge": js_num(cel(idx[5])),
             "score": cel(idx[6]), "gf": cel(idx[7]).upper(), "result": cel(idx[8]),
             "bet": js_num(cel(idx[9])), "winloss": js_num(cel(idx[10])), "note": cel(idx[11])}
        uit.append(b)
    return uit
