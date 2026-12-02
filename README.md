# FootballMatchModel

Een voetbalvoorspelmodel (Poisson met Dixon-Coles-correctie) dat fair odds berekent voor 1X2 en
Over/Under, en dat zichzelf **eerlijk toetst tegen de markt**: tegen de Pinnacle closing line, de
scherpste openbare schatting van de echte kans.

Het model draaide in 2026 dagelijks op een eigen Linux-server voor zeven Europese competities
(Eredivisie, Premier League, Bundesliga, Serie A, La Liga, Ligue 1 en Primeira Liga). Deze repo bevat
de modelkern, de backtest en de evaluatie van de live-resultaten.

**Visueel overzicht van de resultaten:** [jeroenleenknegt.github.io/FootballMatchModel](https://jeroenleenknegt.github.io/FootballMatchModel/)

## Wat zit erin

| bestand | wat |
|---|---|
| `fmm/model.py` | teamsterkte, verwachte goals (λ) en de Dixon-Coles-scorematrix |
| `fmm/priors.py` | priors: gewogen teamcijfers uit de vorige drie seizoenen (1,0 / 0,8 / 0,6) |
| `fmm/config.py` | parameters: thuisvoordeel en Dixon-Coles-ρ per competitie, shrinkage |
| `backtest.py` | speelt seizoenen wedstrijd voor wedstrijd na, met alleen informatie van vóór de speeldag |
| `clv_analysis.py` | koppelt echte bets aan de Pinnacle closing odds en meet CLV per markt, competitie en edge |
| `results/live_clv.md` | uitkomsten van de live-periode (april – november 2026) |
| `tests/` | unit tests voor de modelkern |
| `docs/` | resultatenpagina (GitHub Pages) |

## Odds-monitor (niet openbaar)

Naast het model draait een eigen odds-monitor die elke paar minuten de voetbalodds van 19 Nederlandse
bookmakers ophaalt (18 stabiel, 1 in testfase), via de publiek bereikbare JSON-API's en websockets die de
websites zelf gebruiken: alleen lezen, zonder in te loggen en met een vaste pauze tussen verzoeken.
Bookmakers die alleen bereikbaar zijn door beveiliging te omzeilen, zoals Bet365, zijn bewust niet opgenomen.

- Gelijkwaardige markten worden over bookmakers heen gekoppeld (bijvoorbeeld draw no bet en Asian handicap 0).
- Merken op hetzelfde platform (10 op Kambi) tellen als één stem, zodat één prijsfeed niet tien keer meeweegt.
- Per platform wordt de afwijking ten opzichte van Bet365 gemeten (Bet365-odds uit de openbare bestanden van
  football-data.co.uk, er gaan geen verzoeken naar Bet365 zelf); daarmee schat de monitor de Bet365-prijs,
  die het model als instap-odd gebruikt.

De code is niet openbaar, omdat hij live endpoints van bookmakers aanspreekt.

## Hoe het model werkt

1. **Teamsterkte met prior-blending (shrinkage).** Aan het begin van het seizoen zeggen een paar wedstrijden nog
   weinig. Daarom wordt de aanvals- en verdedigingssterkte van dit seizoen gemengd met de team-eigen cijfers
   van de afgelopen drie seizoenen:
   `sterkte = (n · dit_seizoen + K · prior) / (n + K)` met K = 8, dus na 8 wedstrijden weegt dit
   seizoen 50%. Het **niveau** komt uit alle duels samen; het **thuis/uit-verschil** uit de prior,
   zodat drie thuisduels de thuiscijfers niet in hun eentje bepalen. Promovendi zonder prior
   krijgen een aparte behandeling.
2. **Verwachte goals (λ).** Aanval × verdediging van de tegenstander, genormaliseerd op het
   competitiegemiddelde, × thuisvoordeel per competitie, met kleine correcties voor vorm (laatste 6,
   exponentieel gewogen), tabelpositie en onderlinge duels.
3. **Dixon-Coles.** Twee onafhankelijke Poisson-verdelingen onderschatten 0-0 en 1-1. De
   Dixon-Coles-correctie (ρ ≈ −0,10 tot −0,14 per competitie) verschuift kans naar die lage scores.
   Uit de genormaliseerde scorematrix volgen alle marktkansen.
4. **Markt.** Bookmaker-odds worden ontdaan van marge (devig) en vergeleken met de modelkans:
   `EV = kans_model × odd − 1`.

## Hoe het getoetst wordt

- **CLV (closing line value):** was de genomen odd beter dan de marge-vrije Pinnacle closing odd?
  Over honderden bets is dit een veel betrouwbaardere maatstaf dan ROI, die sterk door toeval wordt bepaald.
- **CLV per edge-klasse:** als het model echt iets ziet, moet de CLV stijgen met de edge.
- **Log-loss tegen de markt:** is een 50/50-mix van model en closing line beter dan de closing line
  alleen? Alleen dan voegt het model informatie toe die de markt mist.
- **Geen look-ahead:** de backtest gebruikt per wedstrijd alleen uitslagen van eerdere speeldagen.

## Resultaten

**Live (1.752 gespeelde bets, april – november 2026, 1.489 met closing odd):** zie
[`results/live_clv.md`](results/live_clv.md). Kort: de ROI was positief (+3,2%), maar de gemiddelde CLV was
−2,75% (t = −13,2). De positieve ROI is dus vooral toeval, geen structurele voorsprong op de markt. Over 2.5,
de Bundesliga en de Eredivisie zaten het dichtst bij de closing line; Thuis, Under 2.5 en de Primeira Liga
waren het zwakst. De CLV verbeterde van −4,5% in april naar rond −2% vanaf augustus.

### Extra test: backtest van het model zonder handmatige selectie

Los van de live-bets is het basismodel teruggetoetst op seizoen 2019/20 t/m 2026/27 (7 competities),
met alleen informatie van vóór elke speeldag en zonder handmatige context. Zie
[`results/backtest.md`](results/backtest.md).

| | backtest (model alleen) | live (eigen selectie) |
|---|---:|---:|
| bets | 28.807 | 1.752 |
| CLV gemiddeld | −4,73% | −2,75% |
| ROI (vaste inzet) | −6,5% | +3,2% |

Het model alleen verslaat de markt niet: de log-loss op 17.432 duels is 1,021 tegen 0,959 voor de
Pinnacle closing line, en ook een 50/50-mix van model en markt is niet beter dan de markt alleen.
De CLV van −4,73% komt grotendeels overeen met de marge van de gebruikte bookmaker-odds (1xBet, aangevuld met Bet365).
De live-bets scoren ongeveer 2 procentpunt beter, waarschijnlijk door eigen selectie en handmatige context,
maar ook dat is nog geen voorsprong op de markt.

## Gebruik

```bash
pip install -r requirements.txt
python3 -m pytest                     # tests
python3 backtest.py                   # downloadt football-data.co.uk-CSV's en draait de backtest
python3 backtest.py --bookie b365     # andere bookmaker-odds als instap
# rapport: results/backtest_<bookie>_ev<drempel>_rapport.txt
python3 clv_analysis.py --bestand pad/naar/historie.csv
```

Data: [football-data.co.uk](https://www.football-data.co.uk) (uitslagen en historische odds, inclusief
Pinnacle closing odds). Bestanden worden lokaal in `data/` opgeslagen en niet in de repo opgenomen.

## Beperkingen

- football-data.co.uk heeft alleen closing odds voor 1X2 en Over/Under 2.5; andere lijnen tellen mee
  voor de ROI maar niet voor de CLV.
- Veel live bets zijn gezet tegen odds met early payout. Die liggen structureel iets lager dan dezelfde
  markt zonder die functie, terwijl de Pinnacle closing odd geen early payout bevat. De live-CLV is
  daardoor iets onderschat; hoeveel is niet gemeten.
- Live bets worden op een vast moment gezet, soms dagen vooraf en vóór tussenliggende Europese, beker- of
  interlandwedstrijden. Het model corrigeert voor afwezigheid en vermoeidheid, maar de closing line bevat
  nieuws dat op dat moment nog niet bekend was. Een deel van de negatieve CLV komt daar waarschijnlijk vandaan.
- De backtest test het basismodel. Handmatige context in de live-versie (blessures, belang,
  vermoeidheid) zit er niet in.
- De modelparameters (thuisvoordeel, ρ, gewichten) zijn vaste waarden per competitie en worden nog
  niet per seizoen geschat.
