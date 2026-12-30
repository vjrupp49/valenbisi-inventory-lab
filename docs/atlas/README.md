


# Valencia bike atlas

**What 275 bike stations did, minute by minute, over 81 days (10 October to 29 December 2026).**

This is a picture book, not an argument. It collects what the data shows about how Valencia's public bikes
move. The data is a reading of every station every 10 minutes, collected automatically by this project.
Everything here describes what happened; it does not prove why. [How it was made](#how-it-was-made) and
[what to be careful about](#what-to-be-careful-about) are at the end.

![Animated map of an average weekday: station fill level hour by hour](figures/day_in_valencia.svg)

*Watch the clock: red stations are nearly empty, blue nearly full. Around 08:00 the map flips.*

**[Open the clickable map](stations_map.geojson)** (zoom in and click any station).

**New: [Part 2, over time and up close](part2.md)**: Christmas, a calendar of every day, weekly trends, every station's
day in one picture, and report cards for the hardest stations.

## Ten things in the data

1. Across the whole network a station has no bike **11.6%** of the time, and no free dock **6.3%** of the time.
2. Stations fall into **four daily patterns**: 63 drain in the morning, 51 fill in the morning, 86 stay low all day, 75 stay steady.
3. The busiest hour of the week is **Wednesday at 08:00**.
4. The busiest **32%** of stations see half of all bike movement.
5. When a station is empty, another within 400 m has a bike **90%** of the time.
6. But empty stations **cluster**: there is no bike nearby 9.5% of the time, against 5.7% if stations emptied independently.
7. In the middle of a weekday about **311** fewer bikes sit in racks than at night.
8. **Rain** goes with 32% less movement (plausible range 8% to 44%).
9. Sudden arrivals of 8 or more bikes spike at **08:00**, and 90% of them are at stations that fill in the morning.
10. The number of bikes parked in racks **rose** from about 1,893 in October to 2,160 in December.

## 1. The network

![Map of all stations, sized by number of docks](figures/01_network.png)

275 stations with 5,439 docks. The median station has 20 docks;
the largest has 40.

## 2. Where it runs empty, and where it runs full

![Two maps: share of time with no bike, and share of time with no free dock](figures/02_empty_full.png)

The two problems live in different places. Empty stations concentrate in the west and centre and around the
university campus; full stations concentrate in the east.


**Most often with no bike**

|Station                                      | Docks|Share of time |
|:--------------------------------------------|-----:|:-------------|
|113 Ets Caminos                              |    38|40%           |
|105 Avda. De Los Naranjos                    |    30|38%           |
|40 Calle Barcas Frente  Teatro Principal     |    26|36%           |
|70 Calle Colon Esq Almirante Roger De Lauria |    20|35%           |
|114 Adolfo Suarez                            |    30|34%           |
|16 Colon I                                   |    16|32%           |
|4 Plaza De La Virgen Calle Bailia            |    25|31%           |
|15 Ribera                                    |    34|31%           |

**Most often with no free dock**

|Station                                 | Docks|Share of time |
|:---------------------------------------|-----:|:-------------|
|84 Serreria Esq Pintor Ferrer Calatayud |    15|33%           |
|151 Jeronimo Monsoriu                   |    20|30%           |
|68 Avda. Del Puerto Iv                  |    20|28%           |
|69 Avda. Del Puerto                     |    25|28%           |
|159 Francisco Cubells                   |    17|28%           |
|154 Pescadores                          |    15|27%           |
|62 Menorca                              |    20|26%           |
|273 Calle Moraira Calle Dalt De La Mar  |    15|26%           |

## 3. Four kinds of station

I grouped stations by the shape of their average weekday (how full they are at each hour), using a standard
clustering method (k-means). The names are mine.

![Four daily fill curves](figures/03_personalities.png)

![Where each of the four kinds of station is](figures/04_personality_map.png)

The morning magnets include the university campus and Hospital La Fe: places people ride **to**. The morning
drains are places people ride **from**, most likely homes.

**How firm are the groups?** Choosing four is a judgement. Re-grouping on separate halves of the data keeps
92% of stations in the same group (alternate weekdays) and 73%
(first half against second half). Treat them as a useful summary with soft edges.

## 4. The morning tide

![Maps of how many bikes each station gains or loses in the morning and evening](figures/05_tide.png)

In the morning, bikes leave the red areas and pile up in the blue ones. The evening is a fainter mirror image:
the return is spread over more of the day than the departure.

## 5. The shape of a week

![Heatmaps of movement, empty stations and full stations by day and hour](figures/06_week.png)

Weekdays have a sharp 08:00 peak and a long afternoon. Weekends start late and have no morning peak. Stations
are most likely to be empty, and also most likely to be full, **in the small hours**, when few people ride and
whatever the evening left behind stays put.

## 6. Bikes in the racks

![Total bikes parked by hour, and daily totals](figures/07_fleet.png)

A bike that is not in a rack is being ridden, on a truck, or out of the system, so the dips are a rough guide to
use. Two things changed over the period and I cannot say why:

- Bikes in racks rose by 14% from October to December. A few stations
  were switched on in November, but that is only 3 stations.
- Bikes marked as out of service fell from about 58 to 25.

## 7. Is there a bike a short walk away?

![Map of how often an empty station has a neighbour with bikes](figures/08_backup.png)

"Nearby" means within 400 m in a straight line, so the real walk is longer. The dark dots are the places where
an empty station is a real problem. Many are on the edge of the network: 10 stations have no
neighbour at all within 400 m. The table lists the worst of those that do have neighbours.

|Station                                            | Neighbours within 400 m|Time empty |Bike nearby when empty |
|:--------------------------------------------------|-----------------------:|:----------|:----------------------|
|111 Universidad Politecnica – Junto Pistas Deporti |                       3|24%        |41%                    |
|188 Hospital Nueva Fe                              |                       1|19%        |41%                    |
|106 Avda. De Los Naranjos                          |                       2|27%        |42%                    |
|156 C/ Cuba                                        |                       1|11%        |52%                    |
|190 Malilla,99                                     |                       1|9%         |54%                    |
|50 Avda. Autopista Del Saler                       |                       1|24%        |62%                    |
|48 Avda. Antonio Ferrandis                         |                       1|7%         |64%                    |
|80 Amadeo Savoia                                   |                       1|14%        |64%                    |

## 8. Where the action is

![Map of movement per station and how concentrated it is](figures/09_activity.png)

"Movement" counts changes in the number of bikes between readings. It is a **lower bound** on trips: one bike
leaving and another arriving within the same 10 minutes cancel out.

## 9. Rain

![Bike movement in rainy and dry hours](figures/10_rain.png)

Only 17 days had any rain (113 hours), and some weather readings are missing, so
the size of the drop is very uncertain. The direction is what you would expect.

## 10. Trucks, or commuters?

![Sudden large changes by hour of day](figures/11_jumps.png)

A jump of 8 or more bikes in 10 minutes looks like a truck. But at 08:00, 471 of 525 such
arrivals were at morning-magnet stations, the places people commute to. That looks more like **a crowd
arriving** than a delivery.

This mattered for the rest of the project, because the [rebalancing simulation](../simulation_findings.md) treats
every such jump as a truck and leaves it out of rider demand. So I re-ran it counting them all as riders instead.
The ranking of strategies did not change; the benefit of the 3-hour forecast got somewhat smaller
([numbers](../simulation_jump_sensitivity.md)).

## Records


**Longest unbroken spell with no bike**

|Station                   |Hours |Starting   |
|:-------------------------|:-----|:----------|
|105 Avda. De Los Naranjos |79    |2026-10-10 |
|106 Avda. De Los Naranjos |78    |2026-10-10 |
|112 Avda. De Los Naranjos |78    |2026-10-10 |
|269 Campamento 81         |47    |2026-11-06 |
|113 Ets Caminos           |35    |2026-10-17 |

**Longest unbroken spell with no free dock**

|Station                                          |Hours |Starting   |
|:------------------------------------------------|:-----|:----------|
|232 San Vicente De Paul Santiago Rusiñol         |32    |2026-12-06 |
|37 Avda. Peris Y Valero                          |21    |2026-12-15 |
|209 Avda Gaspar Aguilar Esq Calle Musico Penella |20    |2026-12-06 |
|275 Camino De Las Moreras Esq Ronda De Nazaret   |19    |2026-12-06 |
|171 Calle Gran Canaria                           |19    |2026-12-15 |

The three longest empty spells are the university stations over the holiday weekend of 10 to 13 October, when the
campus was quiet. A very long spell can also mean a station that stopped reporting properly. Relatedly, 24 stations
at some point reported **no bikes and no free docks at once** while claiming to be open
(6,516 readings), which is what a broken station looks like. Those readings are left out of
the records above and, since 30 December, out of the headline empty and full rates.

## How it was made

1. A scheduled job saves every station's status every 10 minutes (official open feed).
2. SQL models (dbt on DuckDB) clean it. This atlas uses the frozen copy data-freeze-2026-12-29, so it can be
   rebuilt exactly.
3. [`src/atlas/build_data.py`](../../src/atlas/build_data.py) makes the summary tables in [`data/`](data/).
4. [`figures.R`](figures.R) draws the charts, [`src/atlas/animate_day.py`](../../src/atlas/animate_day.py) the
   animation, and [`atlas.Rmd`](atlas.Rmd) writes this page.

## What to be careful about

- **One autumn and early winter.** No spring, no summer, no Fallas, and only one Christmas.
- **No trip data.** We see how many bikes are at each station, not who went where. Arrows between places are
  never measured, only inferred from what rises and falls.
- **Stations can be empty between readings** and we would miss it.
- **Station names** come from the feed, tidied up automatically.
- **Descriptive only.** Nothing here shows that one thing causes another.

---

*Station data: JCDecaux Open Licence (Valenbisi GBFS). Weather: Open-Meteo, CC BY 4.0.*
