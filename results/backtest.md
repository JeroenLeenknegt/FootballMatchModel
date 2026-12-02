# Extra test: backtest van het model zonder handmatige selectie

Gemaakt met `backtest.py` · seizoen 2019/20 t/m 2026/27 (lopend) · 7 competities · instap-odds 1xBet,
aangevuld met Bet365 waar 1xBet ontbreekt · selectie: EV > 5% (gelijkspel EV > 0) · vaste inzet van 1 eenheid.
Per wedstrijd gebruikt het model alleen uitslagen van vóór die speeldag (geen look-ahead) en geen handmatige
context. Het volledige rapport staat in `backtest_1xbet_ev5_rapport.txt`.

> Dit zijn gesimuleerde bets van het basismodel, niet de live-resultaten. Die staan in [`live_clv.md`](live_clv.md).

## Totaal en per markt

| groep | bets | trefkans | gem. odd | CLV gem. | CLV t | beter dan close | ROI |
|---|---:|---:|---:|---:|---:|---:|---:|
| alle bets | 28.807 | 45,8% | 2,44 | −4,73% | −115,2 | 21,0% | −6,5% |
| Thuis | 7.424 | 50,6% | 2,23 | −5,08% | −58,7 | 19,8% | −6,7% |
| Gelijk | 4.368 | 26,0% | 3,81 | −2,98% | −31,8 | 28,9% | −4,7% |
| Uit | 5.373 | 40,5% | 2,88 | −5,56% | −47,7 | 22,0% | −8,5% |
| Over 2.5 | 7.979 | 55,1% | 1,79 | −4,97% | −78,9 | 17,0% | −5,0% |
| Under 2.5 | 3.663 | 47,4% | 2,01 | −4,37% | −40,9 | 21,3% | −8,1% |

## Per seizoen

| seizoen | bets | CLV gem. | beter dan close | ROI |
|---|---:|---:|---:|---:|
| 2019/20 | 3.660 | −4,75% | 21,4% | −4,3% |
| 2020/21 | 4.025 | −5,34% | 20,6% | −9,7% |
| 2021/22 | 3.922 | −4,94% | 20,8% | −8,0% |
| 2022/23 | 4.140 | −4,92% | 18,6% | −5,7% |
| 2023/24 | 3.792 | −5,05% | 18,5% | −4,9% |
| 2024/25 | 4.182 | −3,09% | 31,4% | −6,8% |
| 2025/26 | 3.849 | −5,09% | 15,4% | −6,0% |
| 2026/27 (lopend) | 1.237 | −4,83% | 20,3% | −5,0% |

## Voorspelkracht 1X2 (log-loss, lager = beter)

| | log-loss |
|---|---:|
| model | 1,0208 |
| Pinnacle closing line | 0,9585 |
| 50/50-mix model + markt | 0,9716 |

17.432 duels. Ook de mix is niet beter dan de closing line: het model voegt geen informatie toe die de markt nog niet heeft.

## Conclusies

1. **Het basismodel verslaat de markt niet.** Dat is consistent in elk seizoen, elke competitie en elke
   markt, dus geen pech. Een standaard Poisson/Dixon-Coles-model op uitslagen alleen haalt de
   scherpste markt niet in; dat bevestigt deze test.
2. **De negatieve CLV is grotendeels marge.** De instap-odds (1xBet, aangevuld met Bet365) bevatten zo'n 5% marge.
   Het model kiest dus ongeveer willekeurig ten opzichte van de markt en betaalt die marge.
3. **Hogere model-EV geeft geen hogere CLV.** Gemiddeld ziet het model 20% EV bij de gekozen bets; dat is
   onrealistisch hoog en betekent vooral dat het model te zeker is waar het van de markt afwijkt.
4. **Live doet het beter dan het model alleen** (CLV −2,75% tegen −4,73%), waarschijnlijk door eigen selectie
   en handmatige context (de backtest neemt elke bet die aan de regels voldoet). Een echte voorsprong vraagt informatie die de markt mist
   (opstellingen, blessures, timing), niet alleen uitslagen.
