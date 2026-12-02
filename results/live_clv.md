# Live-evaluatie: echte bets tegen de Pinnacle closing line

Periode april – november 2026 (t/m 23 november) · **1.752 gespeelde bets** · **1.489** daarvan gekoppeld aan een
Pinnacle closing odd. Gemaakt met `clv_analysis.py`. Bedragen zijn bewust weggelaten; ROI staat in procenten.

**CLV** = hoeveel procent de genomen odd beter was dan de marge-vrije Pinnacle closing odd.
**CLV_t** = t-waarde van de gemiddelde CLV (|t| > 2: waarschijnlijk geen toeval).

## Koppeling

| | bets |
|---|---:|
| gekoppeld aan een Pinnacle closing odd | 1.489 |
| Over/Under 3.5, 4.5 of 1.5: geen closing-data voor deze lijnen | 261 |
| play-off: geen competitiedata | 2 |
| **totaal gespeeld** | **1.752** |

football-data.co.uk heeft alleen closing odds voor 1X2 en Over/Under 2.5, en geen play-offwedstrijden.
Bij 656 bets was de wedstrijd niet apart genoteerd (alleen bijvoorbeeld "Rayo V Win"); die zijn gekoppeld via
datum + teamnaam, inclusief afkortingen ("ManU", "Spurs") en met controle op dubbelzinnige namen.

## Totaal

| groep | bets | met CLV | CLV gem. | CLV t | beter dan close | trefkans | gem. odd | ROI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| alle bets | 1.752 | 1.489 | −2,75% | −13,18 | 30,0% | 44,1% | 2,76 | +3,2% |
| bets met CLV | 1.489 | 1.489 | −2,75% | −13,18 | 30,0% | 42,7% | 2,90 | +3,4% |

## Per markt

| markt | bets | CLV gem. | CLV t | beter dan close | trefkans | gem. odd | ROI |
|---|---:|---:|---:|---:|---:|---:|---:|
| Over 2.5 | 202 | −1,41% | −3,38 | 38,1% | 54,5% | 1,94 | +4,0% |
| Uit | 307 | −1,97% | −3,21 | 35,8% | 41,0% | 3,31 | +14,4% |
| Gelijk | 305 | −2,16% | −5,91 | 28,9% | 28,2% | 4,19 | +14,6% |
| Thuis | 430 | −3,77% | −9,90 | 26,7% | 45,1% | 2,66 | −2,3% |
| Under 2.5 | 245 | −3,79% | −7,91 | 22,9% | 49,0% | 2,02 | −2,4% |

## Per competitie

| competitie | bets | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|
| Bundesliga | 135 | −1,46% | −2,08 | 38,5% | +8,1% |
| Eredivisie | 146 | −1,64% | −1,76 | 37,0% | +4,1% |
| Premier League | 236 | −2,24% | −4,68 | 31,4% | +2,2% |
| Serie A | 312 | −2,28% | −5,83 | 29,2% | −0,5% |
| La Liga | 266 | −2,49% | −5,37 | 32,0% | +7,7% |
| Ligue 1 | 213 | −4,03% | −7,32 | 25,4% | +10,4% |
| Primeira Liga | 181 | −4,98% | −8,47 | 19,9% | −7,0% |

## Per edge die het model gaf

Werkt de selectie, dan moet de CLV stijgen naarmate het model meer edge ziet.

| model-edge | bets | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|
| < 0% | 25 | −1,83% | −1,07 | 32,0% | −30,1% |
| 0–5% | 59 | −4,40% | −4,77 | 20,3% | +10,7% |
| 5–10% | 273 | −3,43% | −8,29 | 23,4% | +3,0% |
| 10–15% | 281 | −2,97% | −7,18 | 26,3% | +9,4% |
| 15–25% | 420 | −3,30% | −9,10 | 28,6% | +1,8% |
| > 25% | 430 | −1,48% | −3,11 | 39,1% | +1,4% |

## Per maand

| maand | bets | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|
| april | 321 | −4,45% | −12,94 | 17,4% | −0,6% |
| mei | 334 | −3,14% | −8,05 | 24,0% | +4,5% |
| augustus | 166 | −2,41% | −3,84 | 41,0% | +7,3% |
| september | 249 | −1,32% | −2,01 | 34,9% | +5,0% |
| oktober | 235 | −2,10% | −4,07 | 34,9% | −0,7% |
| november (t/m 23e) | 184 | −2,17% | −3,38 | 39,7% | +9,6% |

## Conclusies

1. **Positieve ROI, negatieve CLV.** Het rendement was positief (+3,2%), maar de genomen odds lagen gemiddeld
   2,75% onder de closing line, en dat is statistisch overtuigend (t = −13,2). Over 1.500 bets voorspelt de CLV
   het verwachte rendement veel betrouwbaarder dan de gerealiseerde ROI. De winst is dus grotendeels toeval,
   geen structurele voorsprong op de markt.
2. **Een hoge edge volgens het model is geen voorsprong op de markt.** De CLV stijgt niet mee met de edge die
   het model ziet; een hoge "value" betekent hier vooral dat het model afwijkt van de markt.
3. **Waar het model het best standhoudt:** Over 2.5 en uit-overwinningen zitten het dichtst bij de markt, net als
   de Bundesliga en Eredivisie (Eredivisie niet significant van 0 te onderscheiden). Thuis, Under 2.5 en de
   Primeira Liga zijn het zwakst: daar prijst de markt structureel scherper dan het model.
4. **Verbetering in de tijd.** De CLV ging van −4,5% in april naar ongeveer −1,3% tot −2,2% vanaf augustus, en
   het aandeel bets dat de closing odd versloeg steeg van 17% naar 35–41%. De selectie werd scherper, maar
   kwam nog niet boven de markt uit.

Kanttekeningen:

- **Early payout.** Veel bets zijn gezet tegen odds met early payout. Die liggen structureel iets lager dan
  dezelfde markt zonder die functie, terwijl de Pinnacle closing odd geen early payout bevat. De CLV hierboven is
  daardoor iets onderschat; hoeveel is niet gemeten.
- **Timing.** De bets worden op een vast moment gezet, soms dagen vooraf en vóór tussenliggende Europese, beker-
  of interlandwedstrijden. Het model corrigeert voor afwezigheid en vermoeidheid, maar de closing line bevat
  nieuws dat op dat moment nog niet bekend was. Een deel van de negatieve CLV komt daar waarschijnlijk vandaan.

Vervolgstappen: de backtest ([`backtest.md`](backtest.md)) laat zien dat het model alleen, ook gemengd met de
marktkans, de closing line niet verslaat. Een voorsprong vraagt informatie die de markt later verwerkt
(opstellingen, blessures, timing), en alleen spelen in markten waar de CLV over een langere periode ≥ 0 blijft.
