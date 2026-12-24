"""Score the exam with CRITERION.md. Written and committed before seeing any result. Needs no GPU.

    python score.py exam_out HERCULABELS scores.json

HERCULABELS holds the 2d/ folder of https://huggingface.co/datasets/Dreamskid/herculabels (only PHerc. 306B and 358 are used)."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE.parent, HERE) if (p / "sheet_split.py").exists()]
import sheet_split as S

SHEETS = range(-2, 3)


def cloud(folder):
    """The published surface as points about 5 voxels apart."""
    g = np.stack([tifffile.imread(folder / f"{c}.tif").astype(np.float32) for c in "xyz"], -1)
    ok = (g > 0).all(-1)
    n = max(1, round(1 / json.loads((folder / "meta.json").read_text())["scale"][0] / 5))
    i, j = np.where(ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:])
    t = (np.arange(n) + 0.5) / n
    return np.concatenate([(1 - a) * (1 - b) * g[i, j] + a * (1 - b) * g[i + 1, j] + (1 - a) * b * g[i, j + 1] + a * b * g[i + 1, j + 1]
                           for a in t for b in t])


def count(g, v, new, tree):
    """Vertices on the published sheet and vertices with it within 40 voxels: measured, then filled."""
    d = np.full(v.shape, np.inf)
    d[v] = tree.query(g[v], distance_upper_bound=40)[0]
    return [int((m & (d <= t)).sum()) for m in (v & ~new, v & new) for t in (5.5, 40)]


def one(job):
    ref, out, labels = job
    name, scroll = ref["patch"], ref["patch"].split("_")[0]
    p = S.load_patch(HERE / "patches" / scroll / name, np.zeros(3, np.float32))
    x, = labels.glob(f"2d/*/PHerc0{scroll}/*/{ref['published']}/**/x.tif")
    pts, q = cloud(x.parent), p["g"][p["v"]]
    tree = cKDTree(pts[((pts > q.min(0) - 120) & (pts < q.max(0) + 120)).all(1)])
    none = np.zeros(p["v"].shape, bool)
    traced = count(p["g"], p["v"], none, tree)
    assert traced[:2] == [ref["traced_on_sheet"], ref["near40"]], f"{name}: reference differs {traced}"
    row = dict(traced=traced)
    for version in ("released", "ours"):
        z = np.load(out / version / scroll / name / "phases.npz")
        off, p["lines"] = z["off"], [(z["idx"], z["lineas"])]
        row[version], row[version + "_filled"] = [], []
        for k in SHEETS:
            g, v = S.reseat(p, off - k)
            row[version].append(count(g, v, none, tree))
            row[version + "_filled"].append(count(*S.fill(g, v, 8), tree) if v.sum() > 9 else row[version][-1])
            written = out / version / scroll / name / (f"{name}_sheet{k:+d}" if k else f"{name}_reseated")
            if version == "ours" and (written / "filled.tif").exists():
                h = np.stack([tifffile.imread(written / f"{c}.tif") for c in "xyz"], -1)
                assert count(h, h[..., 0] > 0, tifffile.imread(written / "filled.tif") > 0, tree) == row["ours_filled"][-1], f"{name} {k}: files differ"
    return name, row


def report(rows):
    best = {}
    for version in ("released", "ours"):
        for n, r in rows.items():
            k = max(range(len(SHEETS)), key=lambda k: r[version][k][0])   # measured vertices only
            best[version, n] = r[version][k], r[version + "_filled"][k], r[version + "_filled"][len(SHEETS) // 2], SHEETS[k]
    on = lambda c: c[0] + c[2]
    total = lambda version, i: sum(on(best[version, n][i]) for n in rows)
    traced = sum(r["traced"][0] for r in rows.values())
    for n, r in rows.items():
        print(f"{n:13s} near {r['traced'][1]:5d}  traced {r['traced'][0]:5d}  released+neighbours, filled {on(best['released', n][1]):5d}"
              f"  ours {on(best['ours', n][0]):5d}  ours, filled {on(best['ours', n][1]):5d}  sheet {best['ours', n][3]:+d}")
    for version in ("released", "ours"):
        seed = sum(r[version][len(SHEETS) // 2][0] for r in rows.values())
        print(f"{version}: seed's sheet {seed}, filled {total(version, 2)}; best sheet {total(version, 0)}, filled {total(version, 1)}; traced {traced}")
    more = sum(on(best["ours", n][1]) > r["traced"][0] for n, r in rows.items())
    right, near = (sum(best["ours", n][1][i] for n in rows) for i in (2, 3))
    checks = [("1. at least 31,500 vertices", total("ours", 1), total("ours", 1) >= 31500),
              ("2. more than traced in 9 of 13", more, more >= 9),
              ("3. at least the released program with neighbours, filled", total("released", 1), total("ours", 1) >= total("released", 1)),
              ("4. 60 % of filled vertices right", f"{right}/{near}", right >= 0.6 * near)]
    for text, value, ok in checks:
        print("PASS" if ok else "FAIL", text, value)
    print("EXAM", "PASSED" if all(c[2] for c in checks) else "FAILED")


if __name__ == "__main__":
    out, labels = Path(sys.argv[1]), Path(sys.argv[2])
    refs = json.loads((HERE / "published_by_patch.json").read_text())
    with Pool(4) as pool:
        rows = dict(pool.map(one, [(r, out, labels) for r in refs], chunksize=1))
    Path(sys.argv[3]).write_text(json.dumps(rows, indent=1))
    report(rows)
