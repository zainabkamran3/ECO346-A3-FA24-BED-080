# Bonus: Dorling cartogram of 2023 remittances, each country a circle sized by population.

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from maplib import *
from maplib import _ring_area

YEAR = 2023

# ---- data: remittances, population (wdi_multi.csv) and the map ---------------
long, _ = load_remittances()
v = long[long["year"] == YEAR].rename(columns={"Country Code": "code", "remit": "value"})
wdi = pd.read_csv(get_file(WDI_FILE))
pop = wdi[wdi["year"] == YEAR][["iso3", "pop"]]

units, polys = load_map()
units["key"] = np.where(units["ADMIN"] == "Kosovo", "XKX", units["ISO_A3_EH"])
units = units.merge(v[["code", "value"]], left_on="key", right_on="code", how="left")
units = units.merge(pop, left_on="key", right_on="iso3", how="left")
keep = ((units["CONTINENT"] != "Antarctica") & units["pop"].notna()).values
print("Countries drawn as circles:", int(keep.sum()), "(units without population are left out)")
units = units[keep].reset_index(drop=True)
polys = [p for p, m in zip(polys, keep) if m]

# ---- circle centres: centre of each country's largest polygon, Equal Earth ---
proj = project_units(polys, equal_earth)
centres = []
for unit in proj:
    biggest = max(unit, key=lambda rings: abs(_ring_area(rings[0][:, 0], rings[0][:, 1])))
    xy = biggest[0]
    centres.append(xy[:-1].mean(axis=0))            # simple centre of the outline
centres = np.array(centres)
start = centres.copy()

# circle area proportional to population: radius ~ sqrt(population)
width = centres[:, 0].max() - centres[:, 0].min()
r = np.sqrt(units["pop"].values)
r = r / r.max() * 0.085 * width                      # biggest circle (China or India) = 8.5% of the map width

# ---- push overlapping circles apart (simple repeated relaxation) -------------
pos = centres.copy()
for _ in range(600):
    diff = pos[:, None, :] - pos[None, :, :]
    dist = np.sqrt((diff ** 2).sum(axis=2)) + 1e-9
    overlap = (r[:, None] + r[None, :]) * 1.03 - dist
    np.fill_diagonal(overlap, 0)
    push = np.where(overlap > 0, overlap, 0)[:, :, None] * diff / dist[:, :, None]
    pos += 0.25 * push.sum(axis=1)                   # move away from overlapping neighbours
    pos += 0.02 * (start - pos)                      # gentle pull back to the true location

# ---- draw -----------------------------------------------------------------------
bins = [0, 1, 2, 5, 10, 20, 100]
colors = plt.get_cmap("YlGnBu")(np.linspace(0.15, 0.95, len(bins) - 1))
cls = classify(units["value"].values, bins)

fig, ax = plt.subplots(figsize=(12, 6.2))
for (x, y), rad, c in zip(pos, r, cls):
    ax.add_patch(Circle((x, y), rad, facecolor=NODATA if np.isnan(c) else colors[int(c)],
                        edgecolor="white", linewidth=0.4))
for (x, y), rad, code in zip(pos, r, units["key"]):
    if rad > 0.018 * width or code == "GTM":
        ax.text(x, y, code, ha="center", va="center", fontsize=6.5,
                fontweight="bold", color="black")
ax.set_xlim((pos[:, 0] - r).min() - 1e5, (pos[:, 0] + r).max() + 1e5)
ax.set_ylim((pos[:, 1] - r).min() - 1e5, (pos[:, 1] + r).max() + 1e5)
ax.set_aspect("equal")
ax.axis("off")
ax.legend(handles=legend_handles(colors, class_labels(bins)), title="% of GDP",
          loc="lower left", frameon=False, fontsize=8, title_fontsize=9)
ax.set_title("Personal remittances received, 2023 (% of GDP), circles sized by population: "
             "source World Bank WDI", loc="left", fontsize=10.5, fontweight="bold")
fig.text(0.01, 0.02, "Dorling cartogram on an Equal Earth (EPSG:8857) base; circle area proportional to "
         "2023 population (wdi_multi.csv). Gray = no 2023 remittances value.", fontsize=7.5)
os.makedirs("figures", exist_ok=True)
fig.savefig("figures/fig4_bonus_dorling_cartogram.svg", bbox_inches="tight")
