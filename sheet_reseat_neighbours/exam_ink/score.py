"""Score the readings with CRITERION.md. Needs no GPU.

    python score.py OUT HERCULABELS scores.json --prospector vesuvius-research/ink-prospector"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
Image.MAX_IMAGE_PIXELS = None
LETTERS = {"306B": "letters/3d/8.64um/PHerc0306B/pherc0306b_warner_bodill/warner-bodill-papyrologist-tracing.letters.parquet",
           "358": "letters/3d/9.36um/PHerc0358/pherc0358_siteB_X5c/pommeret-PHerc0358_siteB_X5c.letters.parquet"}
MICRONS = {"306B": 8.64, "358": 9.362}
REACH, MARKED, READ = 40, .15, .6
OURS = [f"ours{k:+d}" for k in range(-2, 3)]


def truth(labels, scroll):
    """Points of the published sheet every 4 canvas pixels: position, letter number (-1 outside every box) and stroke or not."""
    from read import TRUTH, canvas
    G, ok, px = canvas(labels, scroll)
    ink = np.asarray(Image.open(labels / TRUTH[scroll] / "ink.png").convert("L")) > 0
    yx = np.stack(np.meshgrid(*[np.arange(0, (n - 1) * px, 4) for n in ok.shape], indexing="ij"))
    keep = nd.map_coordinates(ok.astype(float), yx / px, order=1) > .99
    at = yx[:, keep]
    rows = pq.read_table(labels / LETTERS[scroll]).to_pylist()
    box = np.full(at.shape[1], -1)
    for n, r in enumerate(rows):
        y0, x0, y1, x1 = r["box_yx"]
        box[(at[0] >= y0) & (at[0] <= y1) & (at[1] >= x0) & (at[1] <= x1)] = n
    at = at.astype(int)
    painted = ink[np.minimum(at[0], ink.shape[0] - 1), np.minimum(at[1], ink.shape[1] - 1)]
    points = np.stack([nd.map_coordinates(G[..., k], at / px, order=1) for k in range(3)], -1)
    return points, box, painted, [r["letter"] for r in rows]


def readings(f, points):
    """Ink of the nearest vertex within REACH of every point; -1 where there is none."""
    z = np.load(f)
    if "empty" in z:
        return np.full(len(points), -1.)
    ink, ok = z["ink"].astype(np.float32), z["ok"]
    ink = nd.uniform_filter(ink, 4)[::4, ::4]
    ok = ok[:ink.shape[0], :ink.shape[1]]
    d, i = cKDTree(z["p"][:ink.shape[0], :ink.shape[1]][ok]).query(points, distance_upper_bound=REACH)
    hit = np.isfinite(d)
    out = np.full(len(points), -1.)
    out[hit] = ink[ok][i[hit]]
    return out


def text_score(f, scroll, textscore):
    """ink-prospector's score of one side: share of the patch with confident ink in letter-sized shapes."""
    z = np.load(f)
    if "empty" in z:
        return 0.
    v = z["valid"][::4, ::4]
    png = np.where(v, 1 + nd.uniform_filter(z["ink"].astype(np.float32), 4)[::4, ::4] * 254, 0).astype(np.uint8)
    return float(textscore.side(png, MICRONS[scroll] * 4)[0])


def report(rows, names):
    use = [n for n in rows if rows[n]["letters"]]
    print(f"{len(use)} of {len(rows)} patches have a published letter, {sum(len(rows[n]['letters']) for n in use)} letters in all (a letter can count in two patches)")
    get = lambda n, s: rows[n]["surfaces"][{"exam": rows[n]["exam_sheet"], "ink": rows[n]["ink_sheet"]}.get(s, s)]
    total = lambda s: sum(get(n, s)["hit"] for n in use) / sum(rows[n]["strokes"] for n in use)
    read = lambda s: sum(len(get(n, s)["read"]) for n in use)
    for s in names + ["exam", "ink"]:
        print(f"{s:14s} stroke recall {total(s):.3f}  letters read {read(s)}")
    for n in rows:
        r = rows[n]
        print(n, "".join(r["letters"]), "exam", r["exam_sheet"], "ink", r["ink_sheet"], {s: (round(get(n, s)["hit"] / max(r["strokes"], 1), 2), get(n, s)["read"]) for s in ("published", "traced", "released", "exam", "ink")})
    up, down = (sum(f * (get(n, "exam")["hit"] - get(n, "traced")["hit"]) > 0 for n in use) for f in (1, -1))
    # Changed after the first scoring: a patch where no sheet has any ink score cannot agree. In 358_s2-1646 all five were 0 and both picks fell on -2.
    same = sum(rows[n]["exam_sheet"] == rows[n]["ink_sheet"] and get(n, "ink")["score"] > 0 for n in rows)
    a = [total("exam") >= 1.1 * total("traced"), read("exam") >= read("traced"), up > down]
    b = [same >= 9, total("ink") >= total("traced")]
    print("A. letters read better:", "PASS" if all(a) else "FAIL", a, f"up {up}, down {down}")
    print("B. ink chooses the sheet:", "PASS" if all(b) else "FAIL", b, f"same sheet in {same} of {len(rows)}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    for x in ("out", "labels", "scores"):
        a.add_argument(x, type=Path)
    a.add_argument("--prospector", type=Path, required=True)
    a = a.parse_args()
    sys.path.insert(0, str(a.prospector))
    import textscore
    from read import SURFACES
    exam = json.loads((HERE.parent / "exam/scores.json").read_text())
    sheets, rows = {s: truth(a.labels, s) for s in LETTERS}, {}
    for name in exam:
        scroll = name.split("_")[0]
        points, box, painted, letters = sheets[scroll]
        near = np.load(a.out / f"{name}__traced.npz")
        near = np.isfinite(cKDTree(near["p"][near["ok"]]).query(points, distance_upper_bound=REACH)[0])
        counted = [n for n in range(len(letters)) if near[painted & (box == n)].mean() >= .5]
        stroke = painted & np.isin(box, counted)
        blank = near & (box < 0) & ~painted
        row = dict(letters=[letters[n] for n in counted], strokes=int(stroke.sum()), surfaces={})
        for s in SURFACES:
            f = a.out / f"{name}__{s}.npz"
            ink = readings(f, points)
            b = ink[blank & (ink >= 0)]
            cut = np.quantile(b, 1 - MARKED) if len(b) > 100 else 1.
            hit = (ink >= cut) & (ink >= 0)
            row["surfaces"][s] = dict(hit=int(hit[stroke].sum()), cut=float(cut), score=text_score(f, scroll, textscore),
                                      read="".join(letters[n] for n in counted if hit[painted & (box == n)].mean() >= READ))
        best = max(range(5), key=lambda k: exam[name]["ours"][k][0])
        row["exam_sheet"], row["ink_sheet"] = OURS[best], max(OURS, key=lambda s: row["surfaces"][s]["score"])
        rows[name] = row
    a.scores.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    report(rows, SURFACES)
