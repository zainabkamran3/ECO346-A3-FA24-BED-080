# Question 3: mapping change in remittances, 2013 to 2023 (percentage points of GDP).

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from maplib import *

N = 80
Y0, Y1 = 2013, 2023

# ---- data, exactly as in scripts 01 and 02 ----------------------------------
long, _ = load_remittances()
wide = long.pivot(index="Country Code", columns="year", values="remit")
change = (wide[Y1] - wide[Y0]).rename("change")            # 2023 minus 2013, percentage points
tab = pd.DataFrame({"v0": wide[Y0], "v1": wide[Y1], "change": change})

units, polys = load_map()
units["key"] = np.where(units["ADMIN"] == "Kosovo", "XKX", units["ISO_A3_EH"])
units = units.merge(tab, left_on="key", right_index=True, how="left")
names = long.drop_duplicates("Country Code").set_index("Country Code")["Country Name"]

# ---- 3.1 the numbers -----------------------------------------------------------
on_map = units[(units["CONTINENT"] != "Antarctica") & units["change"].notna()]
print("Economies with a value in both years:", int(tab["change"].notna().sum()))
print("Countries on the map with a change:", len(on_map))
print("Of these, falls (change < 0):", int((on_map["change"] < 0).sum()))
up = on_map.loc[on_map["change"].idxmax()]
down = on_map.loc[on_map["change"].idxmin()]
for label, r in [("Largest rise", up), ("Largest fall", down)]:
    print(f"{label}: {r['ADMIN']}  change {r['change']:+.2f} pp  "
          f"({r['v0']:.2f}% in {Y0} -> {r['v1']:.2f}% in {Y1})")

countries = pd.read_csv(get_file(COUNTRIES_FILE))
focus = countries.iloc[((N - 1) % 217)]
f = tab.loc[focus["iso3"]] if focus["iso3"] in tab.index else None
if f is not None and not np.isnan(f["change"]):
    print(f"Focus country {focus['country']}: change {f['change']:+.2f} pp "
          f"({f['v0']:.2f}% -> {f['v1']:.2f}%)")
else:
    print("Focus country:", focus["country"], "- no change can be computed")

# ---- 3.2 map with a diverging palette, midpoint zero, equal sides ------------
keep = (units["CONTINENT"] != "Antarctica").values
proj = project_units([p for p, m in zip(polys, keep) if m], equal_earth)
vals = units.loc[keep, "change"].values

bins = [-20, -10, -5, -2, -0.5, 0.5, 2, 5, 10, 20]          # symmetric around zero
assert np.allclose(bins, -np.array(bins[::-1]))
colors = plt.get_cmap("RdBu")(np.linspace(0.05, 0.95, len(bins) - 1))   # red = fall, blue = rise
cls = classify(vals, bins)

fig, ax = plt.subplots(figsize=(11, 5.8))
draw_choropleth(ax, proj, cls, colors, edge="#777777")   # grey outlines so near-white countries show
ax.legend(handles=legend_handles(colors, class_labels(bins, last_open=False),
                                 nodata_label="No change computable (gray)"),
          title="Percentage points of GDP", loc="lower left", frameon=False,
          fontsize=8, title_fontsize=9)
ax.set_title(f"Change in personal remittances received, {Y0} to {Y1} (percentage points of GDP): "
             "source World Bank WDI", loc="left", fontsize=10.5, fontweight="bold")
fig.text(0.01, 0.02, "Projection: Equal Earth (EPSG:8857); Antarctica not shown. "
         "Gray = no value in 2013 or 2023. Scale symmetric around zero (white = no change).",
         fontsize=7.5)
os.makedirs("figures", exist_ok=True)
fig.savefig("figures/fig3_remittance_change_2013_2023.svg", bbox_inches="tight")
