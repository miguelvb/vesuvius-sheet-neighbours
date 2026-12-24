"""Rank the patches of an ink-prospector scan by the text score of the written side only.

ink-prospector ranks by |score a - score b|. Fibres that light up on the blank side then cancel real letters on the other one.
Here the side is chosen by geometry, without looking at ink: the written side is the one that faces the scroll axis.

    python rank_written_side.py RUN --prospector PATH/ink-prospector --um 9.362 --cy 3700 --cx 3370 --out ranked.tsv

RUN holds scores.tsv or shard-*/scores.tsv. --cy and --cx are the rough scroll axis in level-0 voxels. Ranks are counted within 500 slices.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

BLOCK = 500
UNSURE = 0.2


def written_side(P, ok, cy, cx):
    """('a' or 'b', |cos|): the side whose normal faces the axis. Below about 0.2 the answer is not reliable."""
    P, ok = P[::6, ::6].astype(float), ok[::6, ::6].astype(bool)
    i, j = np.nonzero(ok)
    if len(i) < 10:
        return "a", 0.0
    plane = np.linalg.lstsq(np.c_[i, j, np.ones(len(i))], P[ok], rcond=None)[0]
    normal = np.cross(plane[0], plane[1])
    out = P[ok].mean(0) - [0, cy, cx]
    out[0] = 0
    cos = normal @ out / (np.linalg.norm(normal) * np.linalg.norm(out) + 1e-9)
    return ("b" if cos < 0 else "a"), abs(float(cos))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--prospector", required=True, help="ink-prospector folder, for its textscore.py")
    ap.add_argument("--um", type=float, required=True, help="voxel size of the volume, in micrometres")
    ap.add_argument("--cy", type=float, required=True)
    ap.add_argument("--cx", type=float, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.prospector)
    import textscore

    rows = []
    for table in sorted([*a.run.glob("scores.tsv"), *a.run.glob("shard-*/scores.tsv")]):
        for r in csv.DictReader(table.open(), delimiter="\t"):
            base = table.parent / f"p{int(r['id']):04d}"
            if r["status"] != "ok" or not base.with_suffix(".npz").exists():
                continue
            with np.load(base.with_suffix(".npz")) as g:
                P, ok = g["P"], g["ok"].astype(bool)
            side, cos = written_side(P, ok, a.cy, a.cx)
            _, sa, sb = textscore.score(f"{base}_a.png", f"{base}_b.png", a.um)
            z, y, x = P[ok].mean(0)
            rows.append(dict(patch=str(base.relative_to(a.run)), z=round(z), y=round(y), x=round(x), side=side, cos=round(cos, 2),
                             side_unsure=int(cos < UNSURE), score_a=round(sa, 5), score_b=round(sb, 5), written=sb if side == "b" else sa,
                             block=int(z // BLOCK) * BLOCK, difference=abs(sa - sb)))
    if not rows:
        sys.exit(f"no finished patches in {a.run}")
    for key in ("difference", "written"):
        seen = {}
        for r in sorted(rows, key=lambda r: -r[key]):
            seen[r["block"]] = r["rank_" + key] = seen.get(r["block"], 0) + 1
    names = ["patch", "block", "rank_written", "rank_difference", "side", "cos", "side_unsure", "score_a", "score_b", "z", "y", "x"]
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, names, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["block"], r["rank_written"])))
    print(f"{len(rows)} patches; side unsure in {sum(r['side_unsure'] for r in rows)}")


if __name__ == "__main__":
    main()
