# ECO346 Assignment 3: FA24-BED-080

**Language:** Python (pandas, numpy, matplotlib). All files are read from the course repository (downloaded to a temporary folder by `code/maplib.py`, no local copies in this repo).

**Focus country:** N = 80, so k = ((80 - 1) mod 217) + 1 = 80. Row 80 of `countries.csv` is **Guatemala (GTM)**.

**Run order** (from the main folder of the repo):

```
pip install pandas numpy matplotlib
python3 code/01_remittances_map.py
python3 code/02_projections.py
python3 code/03_change_map.py
python3 code/04_bonus_dorling.py
```

`code/maplib.py` holds the shared helper functions. Every figure is saved as SVG in `figures/`.

---

## Question 1: From a raw World Bank file to a world map

**1.1** The raw file has 4 note lines above the column names and one column per year. I read it with `skiprows=4`, reshaped it to one row per country-year and joined the metadata by country code. One code (INX, "Not classified") is not in the metadata and has no Region, so it is dropped with the aggregates.
- Economies remaining: **217**
- Economies with a 2023 value: **174**

**1.2** Map units that receive a 2023 value (out of 177):

| Key | Map units with a value |
|---|---|
| ISO_A3 | 141 |
| ISO_A3_EH | 143 |
| ADM0_A3 | 142 |

**1.3** Best key: ISO_A3_EH. The two anti-joins show 8 map units with no World Bank economy and 31 economies with a 2023 value but no map unit. Kosovo is in both lists: its map key is -99 but its World Bank code is XKX. After recoding it, **144** map units have a value.

**Written answer:**
ISO_A3 holds the placeholder -99 for France and Norway, so they never match; ISO_A3_EH holds FRA and NOR. After the best join, 33 of 177 map units are still gray. Seven have no World Bank economy (Taiwan, Western Sahara, Falklands, Northern Cyprus, Somaliland, French Southern Lands, Antarctica), and 26 match an economy that has no 2023 value. Separately, 30 more economies with 2023 data, mostly small islands and city-states, have no polygon on the map at all.

**1.4** Guatemala's 2023 value: **19.16% of GDP**. It **has a map unit** after the join.

**1.5** Map in Equal Earth, without Antarctica, with a sequential palette:

![Figure 1](figures/fig1_remittances_2023_equal_earth.svg)

---

## Question 2: Projections change what a map says

Share of total area (all map units except Antarctica), one decimal:

| Continent | Web Mercator (%) | Equal Earth (%) |
|---|---|---|
| Africa | 10.2 | 22.2 |
| Asia | 14.4 | 23.1 |
| Europe | 31.1 | 17.1 |
| North America | 34.6 | 18.1 |
| Oceania | 3.3 | 6.3 |
| South America | 6.4 | 13.2 |
| Seven seas (open ocean) | 0.0 | 0.0 |

![Figure 2](figures/fig2_projections_side_by_side.svg)

**Written answer:**
A choropleth should use an equal-area projection such as Equal Earth, because the reader judges how much of the map a colour covers. Web Mercator inflates areas far from the equator: it gives Europe 31.1% of the mapped area against 17.1% in Equal Earth, and shrinks Africa to 10.2% from 22.2%. Colours would then seem to cover far more of Europe and North America than they do, and far less of Africa and South America. Mercator suits navigation and web tiles, not comparing regions.

---

## Question 3: Mapping change, 2013 to 2023

- Countries on the map with a change: **141**
- Countries with a fall: **57**
- Largest rise: **Nicaragua**, +16.34 percentage points (9.85% to 26.18%)
- Largest fall: **Armenia**, -13.32 percentage points (19.71% to 6.40%)
- Guatemala: **+9.15 percentage points** (10.01% to 19.16%)

![Figure 3](figures/fig3_remittance_change_2013_2023.svg)

**Written answer:**
The midpoint must be zero because zero is the one meaningful dividing line: a rise in remittances and a fall are different things, so they need different hues, with white for no change. If the two sides of the scale have different lengths, the same colour depth stands for different-sized changes above and below zero, so a small fall could look as dramatic as a large rise, and the reader would misjudge which countries changed most.

---

## Bonus: Dorling cartogram

![Figure 4](figures/fig4_bonus_dorling_cartogram.svg)

**Written answer:**
The Question 1 map gives each country area in proportion to land, so Russia, Canada and Brazil dominate and small but populous places vanish. The cartogram sizes circles by population, so India, China, Pakistan and Bangladesh grow large, while Guatemala and its small Central American neighbours, with high shares of GDP, shrink to dark dots. It shows that the highest remittance dependence sits in small populations, and the biggest countries (China, the USA, Brazil) fall in the lowest class.
