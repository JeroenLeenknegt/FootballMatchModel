# Live-evaluatie: echte bets tegen de Pinnacle closing line

Periode april – oktober 2026 · 816 afgerekende bets · 477 daarvan gekoppeld aan een Pinnacle closing odd
(1X2 en Over/Under 2.5; andere lijnen en combinaties hebben geen closing-data in football-data.co.uk).
Gemaakt met `clv_analysis.py`. Bedragen zijn bewust weggelaten; ROI staat in procenten.

**CLV** = hoeveel procent de genomen odd beter was dan de Pinnacle closing odd zonder marge.
**CLV_t** = t-waarde van de gemiddelde CLV (|t| > 2: waarschijnlijk geen toeval).

## Totaal

| groep | bets | met CLV | CLV gem. | CLV t | beter dan close | trefkans | gem. odd | ROI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| alle bets | 816 | 477 | −1,98% | −4,67 | 36,3% | 46,7% | 2,69 | +7,7% |
| bets met CLV | 477 | 477 | −1,98% | −4,67 | 36,3% | 47,2% | 2,65 | +6,8% |

## Per markt

| markt | bets | CLV gem. | CLV t | beter dan close | trefkans | gem. odd | ROI |
|---|---:|---:|---:|---:|---:|---:|---:|
| Thuis | 130 | −1,86% | −2,50 | 35,4% | 50,0% | 2,47 | +0,1% |
| Gelijk | 77 | −2,12% | −2,89 | 32,5% | 37,7% | 4,18 | +51,1% |
| Uit | 117 | −1,57% | −1,30 | 37,6% | 47,0% | 2,71 | +17,3% |
| Over 2.5 | 82 | 0,00% | 0,00 | 51,2% | 57,3% | 1,96 | +10,5% |
| Under 2.5 | 71 | −4,97% | −6,19 | 22,5% | 40,8% | 2,00 | −20,0% |

## Per competitie

| competitie | bets | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|
| Bundesliga | 35 | +0,53% | 0,34 | 40,0% | +30,2% |
| La Liga | 85 | +0,41% | 0,44 | 52,9% | −0,5% |
| Eredivisie | 59 | −0,10% | −0,05 | 39,0% | +24,1% |
| Serie A | 96 | −2,12% | −2,61 | 35,4% | +2,2% |
| Premier League | 78 | −2,82% | −3,88 | 33,3% | +4,1% |
| Ligue 1 | 57 | −3,15% | −2,68 | 33,3% | +9,2% |
| Primeira Liga | 67 | −5,77% | −6,72 | 17,9% | −4,2% |

## Per edge die het model gaf

Werkt de selectie, dan moet de CLV stijgen naarmate het model meer edge ziet.

| model-edge | bets | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|
| < 0% | 5 | −0,39% | −0,16 | 40,0% | +181,5% |
| 0–5% | 11 | +1,57% | 0,64 | 45,5% | +55,6% |
| 5–10% | 63 | −3,65% | −3,94 | 27,0% | −0,6% |
| 10–15% | 72 | −1,08% | −0,99 | 40,3% | +3,7% |
| 15–25% | 141 | −3,66% | −6,56 | 28,4% | +6,3% |
| > 25% | 184 | −0,71% | −0,85 | 43,5% | +6,4% |

## Conclusies

1. **Positieve ROI, negatieve CLV.** Over deze periode was het rendement positief (+7,7%), maar de
   genomen odds lagen gemiddeld 2% onder de closing line, en dat is statistisch overtuigend (t = −4,7).
   Over honderden bets voorspelt de CLV het verwachte rendement veel betrouwbaarder dan de
   gerealiseerde ROI. De conclusie is daarom dat de winst grotendeels toeval is, geen structurele voorsprong op de markt.
2. **Een hoge edge volgens het model is geen voorsprong op de markt.** De CLV stijgt niet mee met de edge die
   het model ziet. Een hoge "value" volgens het model betekent hier vooral dat het model afwijkt van
   de markt, niet dat de markt ernaast zit.
3. **Waar het model wel standhoudt:** Over 2.5 zit precies op de closing line, en in de Bundesliga, La Liga en
   Eredivisie is de CLV ongeveer neutraal. Under 2.5 en de Primeira Liga zijn duidelijk het zwakst:
   daar wordt de markt structureel beter ingeschat dan door het model.
4. **Datakwaliteit:** 228 bets konden niet automatisch gekoppeld worden, omdat de wedstrijdnaam in de
   administratie niet eenduidig te lezen was. Met een vaste notatie of wedstrijd-ID's kan bijna
   alles gekoppeld worden.

Vervolgstappen: de backtest ([`backtest.md`](backtest.md)) laat zien dat het model alleen, ook gemengd met de
marktkans, de closing line niet verslaat. Een voorsprong vraagt informatie die de markt later verwerkt
(opstellingen, blessures, timing), en alleen spelen in markten waar de CLV over een langere periode ≥ 0 blijft.
