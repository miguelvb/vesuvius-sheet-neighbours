"""Look closer at the exam: every tolerance, area on the right and the wrong sheet, and what each patch adds.
Written after the exam, so these numbers were not part of its criterion. Needs no GPU.

    python details.py model_output HERCULABELS details.json"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from score import HERE, SHEETS, S, cloud

TOLERANCES = [2, 3, 4, 5, 5.5, 6, 7, 8, 10]
MICRONS = {"306B": 8.64, "358": 9.362}
EXAM = TOLERANCES.index(5.5)


def measure(g, v, tree, microns):
    """Vertices within each tolerance, vertices within 40 voxels, and cm2 on the right and on the wrong sheet at 5.5."""
    d = np.full(v.shape, np.inf)
    if v.any():
        d[v] = tree.query(g[v], distance_upper_bound=40)[0]
    a = S.cell_area(g, v) * (microns / 1e4) ** 2
    return dict(on=[int((d <= t).sum()) for t in TOLERANCES], near=int((d <= 40).sum()),
                right_cm2=float(a[d <= 5.5].sum()), wrong_cm2=float(a[(d > 5.5) & (d <= 40)].sum()))


def fill(g, v):
    return S.fill(g, v, 8)[:2] if v.sum() > 9 else (g, v)


def one(ref, out, labels):
    name, scroll = ref["patch"], ref["patch"].split("_")[0]
    p = S.load_patch(HERE / "patches" / scroll / name, np.zeros(3, np.float32))
    x, = labels.glob(f"2d/*/PHerc0{scroll}/*/{ref['published']}/**/x.tif")
    pts, q = cloud(x.parent), p["g"][p["v"]]
    tree = cKDTree(pts[((pts > q.min(0) - 120) & (pts < q.max(0) + 120)).all(1)])
    m = lambda g, v: measure(g, v, tree, MICRONS[scroll])
    row = {"traced": m(p["g"], p["v"]), "traced, filled": m(*fill(p["g"], p["v"]))}
    for version in ("released", "ours"):
        z = np.load(out / version / scroll / name / "phases.npz")
        p["lines"] = [(z["idx"], z["lineas"])]
        sheets = [S.reseat(p, z["off"] - k) for k in SHEETS]
        best = max(range(len(SHEETS)), key=lambda k: m(*sheets[k])["on"][EXAM])     # picked with the published surface, as in the exam
        for label, k in ("best sheet", best), ("seed's sheet", len(SHEETS) // 2):
            row[f"{version}, {label}"] = m(*sheets[k])
            row[f"{version}, {label}, filled"] = m(*fill(*sheets[k]))
    return name, row


if __name__ == "__main__":
    refs = json.loads((HERE / "published_by_patch.json").read_text())
    rows = dict(one(r, Path(sys.argv[1]), Path(sys.argv[2])) for r in refs)
    Path(sys.argv[3]).write_text(json.dumps(dict(tolerances=TOLERANCES, patches=rows), indent=1))
    print("| | " + " | ".join(map(str, TOLERANCES)) + " | right sheet | right, cm2 | wrong, cm2 |")
    for k in next(iter(rows.values())):
        r = [row[k] for row in rows.values()]
        on, near = np.sum([x["on"] for x in r], 0), sum(x["near"] for x in r)
        print(f"| {k} | " + " | ".join(f"{n:,}" for n in on) + f" | {on[EXAM] / near:.0%} | {sum(x['right_cm2'] for x in r):.1f} | {sum(x['wrong_cm2'] for x in r):.1f} |")
    get = lambda k: np.array([row[k]["on"][EXAM] for row in rows.values()])
    ours, pick = get("ours, best sheet, filled"), np.random.default_rng(0).integers(0, len(rows), (20000, len(rows)))
    for k in "traced", "traced, filled", "released, best sheet, filled":
        d = ours - get(k)
        print(f"ours - {k}: {d.sum()}, 95 % bootstrap over patches {np.percentile(d[pick].sum(1), [2.5, 97.5]).round()}", dict(zip(rows, d.tolist())))
    share = [[row[k]["on"][EXAM] / max(row[k]["near"], 1) for k in ("traced", "ours, best sheet, filled")] for row in rows.values()]
    print("share on the right sheet goes up in", sum(b > a for a, b in share), "of", len(rows))
