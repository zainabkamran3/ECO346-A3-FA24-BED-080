# Question 1: from the raw World Bank file to a world map of remittances, 2023.
# Focus country: row k of countries.csv, with k = ((N - 1) mod 217) + 1 and N = 80.

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from maplib import *

N = 80                                    # last three digits of my registration number
YEAR = 2023

# ---- 1.1 read the raw file, reshape, remove aggregates ----------------------
long, failed = load_remittances()
print("Codes in the remittance file that the metadata did not match:", failed)
print("Economies remaining:", long["Country Code"].nunique())
v = long[long["year"] == YEAR].rename(columns={"Country Code": "code", "remit": "value"})
print("Economies with a", YEAR, "value:", int(v["value"].notna().sum()))

# ---- 1.2 join the 2023 values to the map, once on each key ------------------
units, polys = load_map()
print("\nMap units:", len(units))
counts = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    joined = units.merge(v[["code", "value"]], left_on=key, right_on="code", how="left")
    counts[key] = int(joined["value"].notna().sum())
    print(f"{key:10s} map units with a value: {counts[key]}   (rows matched: {int(joined['code'].notna().sum())})")
best = max(counts, key=counts.get)
print("Best key:", best)

# ---- 1.3 anti-joins with the best key, and the one recode -------------------
no_value_in_wb = units[~units[best].isin(v["code"])]
print("\nAnti-join 1: map units with no World Bank economy:")
print(no_value_in_wb[["ADMIN", best]].to_string(index=False))
no_map_unit = v[(~v["code"].isin(units[best])) & v["value"].notna()]
print("\nAnti-join 2: economies with a 2023 value but no map unit:", len(no_map_unit))
print(no_map_unit[["code", "Country Name"]].to_string(index=False))

# Kosovo is in both lists: its map key is -99, the World Bank code is XKX
units["key"] = np.where(units["ADMIN"] == "Kosovo", "XKX", units[best])
units = units.merge(v[["code", "value"]], left_on="key", right_on="code", how="left")
print("\nMap units with a value after the recode:", int(units["value"].notna().sum()))

# ---- 1.4 focus country --------------------------------------------------------
countries = pd.read_csv(get_file(COUNTRIES_FILE))
k = ((N - 1) % 217) + 1
focus = countries.iloc[k - 1]
fv = v[v["code"] == focus["iso3"]]["value"]
on_map = (units["key"] == focus["iso3"]).any()
print(f"\nFocus country: k = {k}, {focus['country']} ({focus['iso3']})")
print("2023 value:", None if fv.empty or fv.isna().all() else round(float(fv.iloc[0]), 2),
      "| has a map unit:", on_map)

# ---- 1.5 map in Equal Earth, without Antarctica, sequential palette ----------
keep = (units["CONTINENT"] != "Antarctica").values
proj_ee = project_units([p for p, m in zip(polys, keep) if m], equal_earth)
vals = units.loc[keep, "value"].values
bins = [0, 1, 2, 5, 10, 20, 100]
colors = plt.get_cmap("YlGnBu")(np.linspace(0.15, 0.95, len(bins) - 1))
cls = classify(vals, bins)

fig, ax = plt.subplots(figsize=(11, 5.8))
draw_choropleth(ax, proj_ee, cls, colors)
ax.legend(handles=legend_handles(colors, class_labels(bins)), title="% of GDP",
          loc="lower left", frameon=False, fontsize=8, title_fontsize=9)
ax.set_title("Personal remittances received, 2023 (% of GDP): source World Bank WDI",
             loc="left", fontsize=11, fontweight="bold")
fig.text(0.01, 0.02, "Projection: Equal Earth (EPSG:8857); Antarctica not shown. "
         "Gray = no data (no 2023 value, or no match to a map unit).", fontsize=7.5)
os.makedirs("figures", exist_ok=True)
fig.savefig("figures/fig1_remittances_2023_equal_earth.svg", bbox_inches="tight")
