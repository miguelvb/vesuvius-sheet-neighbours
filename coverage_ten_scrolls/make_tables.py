"""Build the public tables from our internal ones: what was read, without ink scores or anything that marks a spot.

    python make_tables.py trozos_fase1.tsv.gz trozos_67657758.tsv.gz out/"""
import csv, gzip, sys
from collections import defaultdict
from pathlib import Path

STATUS = {"ok": "read", "small": "surface too small", "repeat": "repeats another patch", "masked": "seed outside the masked CT", "no_sheet": "no sheet found",
          "small_area": "surface too small"}
BAND = 1000
best = {}                                           # parallel jobs repeated some seeds: keep one row per position, a read one if any
bands = defaultdict(lambda: [0, 0.0, 0])
for path in sys.argv[1:3]:
    for r in csv.DictReader(gzip.open(path, "rt"), delimiter="\t"):
        if r["rollo"] == "1545":                    # a small control, not one of the ten
            continue
        s = STATUS[r.get("estado") or "ok"]
        z, y, x = (int(float(r[k])) for k in "zyx")
        wall = int(bool(r.get("soporte")))
        row = ("PHerc" + r["rollo"], z, y, x, s, r["cm2"] if s == "read" else "", wall)
        old = best.get(row[:4])
        if old is None or (s == "read", wall) > (old[4] == "read", old[6]):
            best[row[:4]] = row
rows = sorted(best.values())
for r in rows:
    b = bands[r[0], r[1] // BAND * BAND]
    b[0] += 1
    if r[4] == "read":
        b[1] += float(r[5] or 0)
        b[2] += 1
out = Path(sys.argv[3])
with gzip.GzipFile(out / "seeds.csv.gz", "wb", mtime=0) as f:
    f.write(("scroll,z,y,x,status,area_cm2,scan_holder\n" + "".join(",".join(map(str, r)) + "\n" for r in rows)).encode())
with open(out / "bands.csv", "w") as f:
    f.write("scroll,z_from,z_to,seeds,patches_read,area_cm2\n")
    for (s, z), (n, a, k) in sorted(bands.items()):
        f.write(f"{s},{z},{z + BAND},{n},{k},{a:.0f}\n")
tot = defaultdict(lambda: [0, 0, 0.0])
for r in rows:
    t = tot[r[0]]
    t[0] += 1
    t[1] += r[4] == "read"
    t[2] += float(r[5] or 0)
for s, t in tot.items():
    print(f"| {s} | {t[0]:,} | {t[1]:,} | {t[2]:,.0f} |")
print(len(rows), sum(t[1] for t in tot.values()), round(sum(t[2] for t in tot.values())))
