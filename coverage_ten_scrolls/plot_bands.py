"""Draw where along each scroll the patches in seeds.csv.gz were read.

    python plot_bands.py        # reads seeds.csv.gz, writes coverage.png"""
import csv, gzip
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STEP = 250
area = defaultdict(lambda: defaultdict(float))
for r in csv.DictReader(gzip.open("seeds.csv.gz", "rt")):
    if r["status"] == "read":
        area[r["scroll"]][int(r["z"]) // STEP * STEP] += float(r["area_cm2"] or 0)
top = max(max(a.values()) for a in area.values())
fig, ax = plt.subplots(figsize=(11, 5.4), dpi=160)
names = sorted(area)
for i, s in enumerate(names):
    ax.axhline(i, color="#d5d5d5", lw=0.8, zorder=0)
    ax.bar(list(area[s]), [-0.85 * v / top for v in area[s].values()], STEP, bottom=i, align="edge", color="#2F5E8C")
ax.set_yticks(range(len(names)), names)
ax.invert_yaxis()
ax.set_xlabel("slice (z, level-0 voxels)")
ax.set_title(f"Where we read, 22 to 24 December 2026. Bar height: cm² read per {STEP} slices (tallest {top:,.0f})", loc="left", fontsize=11)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(left=False)
fig.tight_layout()
fig.savefig("coverage.png")
