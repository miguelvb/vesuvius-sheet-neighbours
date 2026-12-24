"""Replay stored model output on 23 patches and compare every version with the published surfaces, measured and filled vertices apart.

usage: fill_eval.py JOBS.json OUT.json, where JOBS lists [name, stored phases, traced patch, published points] for each patch."""
import argparse, json, sys, tempfile, warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import tifffile
from scipy.spatial import cKDTree

warnings.simplefilter("ignore")
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import sheet_split as S
from cose import cose

DEV = {"211_s0-216", "211_s3-615", "211_s8-332", "211_s9-573", "846A_s10-562", "846A_s4-736", "846A_s9-285", "846A_s9-729", "846B_s0-448",
       "846B_s16-1304", "846B_s1-173", "846B_s18-438", "846B_s5-728"}


def score(g, v, new, tree):
    """Vertices on the published sheet, vertices with that sheet within 40 voxels; measured and filled."""
    d = np.full(v.shape, np.inf)
    d[v] = tree.query(g[v], distance_upper_bound=40)[0]
    return [int((m & (d <= t)).sum()) for m in (v & ~new, new) for t in (5.5, 39.9)]


def one(job):
    name, phases, traced, gt = job
    z = np.load(phases)
    p = S.load_patch(Path(traced), np.zeros(3, np.float32))
    p["lines"] = [(z["idx"], z["lineas"])]
    near = np.where(p["v"] & np.isfinite(z["off"]), np.linalg.norm(p["g"] - p["seed"], axis=-1), np.inf)
    root = int(np.argmin(near))
    c = np.load(gt)
    q = p["g"][p["v"]]
    tree = cKDTree(c[((c > q.min(0) - 120) & (c < q.max(0) + 120)).all(1)])
    cose(p, z)
    ours = S.centre(p, S.integrate(p, root) + z["off"].ravel()[root])
    none = np.zeros(p["v"].shape, bool)
    row = dict(traced=[score(p["g"], p["v"], none, tree)])
    for tag, off in (("released", z["off"]), ("ours", ours)):
        row[tag], row[tag + "_filled"] = [], []
        for k in range(-2, 3):
            g, v = S.reseat(p, off - k)
            row[tag].append(score(g, v, none, tree))
            row[tag + "_filled"].append(score(*S.fill(g, v, 8), tree) if v.sum() > 9 else row[tag][-1])
    if name == "846A_s9-285":                       # the program itself writes the same thing
        with tempfile.TemporaryDirectory() as t:
            S.write_pieces(p, ours, argparse.Namespace(out=Path(t), neighbours=2, fill=8, tol=0.3, min_area=4000), np.zeros(3, np.float32))
            for k in range(-2, 3):
                d = Path(t) / p["path"].name / (p["path"].name + (f"_sheet{k:+d}" if k else "_reseated"))
                g = np.stack([tifffile.imread(d / f"{c}.tif") for c in "xyz"], -1)
                assert score(g, g[..., 0] > 0, tifffile.imread(d / "filled.tif") > 0, tree) == row["ours_filled"][k + 2], "output differs"
    return name, row


if __name__ == "__main__":
    jobs, out = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
    with Pool(4) as pool:
        rows = dict(pool.imap_unordered(one, jobs))
    out.write_text(json.dumps(dict(sorted(rows.items())), indent=1))
    for title, names in (("13 development", [n for n in rows if n in DEV]), ("10 later", [n for n in rows if n not in DEV]), ("all 23", list(rows))):
        print(title)
        for arm in ("traced", "released", "released_filled", "ours", "ours_filled"):
            best = [max(rows[n][arm], key=lambda s: s[0]) if "filled" not in arm else
                    rows[n][arm][int(np.argmax([s[0] for s in rows[n][arm[:-7]]]))] for n in names]
            seed = [rows[n][arm][len(rows[n][arm]) // 2] for n in names]
            f = lambda L: [sum(s[0] + s[2] for s in L)] + [sum(s[i] for s in L) for i in range(4)]
            print(f"  {arm:16s} seed's sheet {f(seed)[0]:6d}   best sheet {f(best)[0]:6d}   measured {f(best)[1]}/{f(best)[2]}  filled {f(best)[3]}/{f(best)[4]}")
