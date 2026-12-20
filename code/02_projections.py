# Question 2: projections change what a map says.

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from maplib import *

YEAR = 2023

# ---- data, exactly as in script 01 ------------------------------------------
long, _ = load_remittances()
v = long[long["year"] == YEAR].rename(columns={"Country Code": "code", "remit": "value"})
units, polys = load_map()
units["key"] = np.where(units["ADMIN"] == "Kosovo", "XKX", units["ISO_A3_EH"])
units = units.merge(v[["code", "value"]], left_on="key", right_on="code", how="left")

# leave out Antarctica
keep = (units["CONTINENT"] != "Antarctica").values
units = units[keep].reset_index(drop=True)
polys = [p for p, m in zip(polys, keep) if m]
print("Map units used:", len(units))

# ---- 2.1 continent shares of total area in two projections ------------------
proj_wm = project_units(polys, web_mercator)       # EPSG:3857
proj_ee = project_units(polys, equal_earth)        # EPSG:8857
units["area_wm"] = [unit_area(p) for p in proj_wm]
units["area_ee"] = [unit_area(p) for p in proj_ee]

by_cont = units.groupby("CONTINENT")[["area_wm", "area_ee"]].sum()
shares = (100 * by_cont / by_cont.sum()).round(1)
shares.columns = ["Web Mercator (%)", "Equal Earth (%)"]
shares["Difference (pp)"] = (shares["Web Mercator (%)"] - shares["Equal Earth (%)"]).round(1)
print("\nContinent share of total area:")
print(shares.sort_values("Equal Earth (%)", ascending=False).to_string())
os.makedirs("figures", exist_ok=True)
shares.to_csv("figures/q2_continent_area_shares.csv")

# ---- 2.2 the Question 1 map in both projections, side by side ----------------
bins = [0, 1, 2, 5, 10, 20, 100]
colors = plt.get_cmap("YlGnBu")(np.linspace(0.15, 0.95, len(bins) - 1))
cls = classify(units["value"].values, bins)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1, 1.25]})
draw_choropleth(axes[0], proj_wm, cls, colors)
axes[0].set_title("Web Mercator (EPSG:3857)", loc="left", fontsize=10, fontweight="bold")
draw_choropleth(axes[1], proj_ee, cls, colors)
axes[1].set_title("Equal Earth (EPSG:8857)", loc="left", fontsize=10, fontweight="bold")
fig.suptitle("Personal remittances received, 2023 (% of GDP): source World Bank WDI",
             x=0.01, ha="left", fontsize=11, fontweight="bold")
fig.legend(handles=legend_handles(colors, class_labels(bins)), title="% of GDP",
           loc="lower center", ncol=7, frameon=False, fontsize=8, title_fontsize=9)
fig.text(0.01, 0.01, "Antarctica not shown. Gray = no data.", fontsize=7.5)
fig.tight_layout(rect=(0, 0.1, 1, 0.94))
fig.savefig("figures/fig2_projections_side_by_side.svg", bbox_inches="tight")
