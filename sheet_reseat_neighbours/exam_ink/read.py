"""Read the exam surfaces with Reader V3. Resumable: one file per surface, no scores printed. CPU or GPU.

    python read.py --model-output ../exam/model_output --labels HERCULABELS --prospector vesuvius-research/ink-prospector \\
        --villa villa --weights reader-v3.pth --out OUT [--only PATCH] [--surfaces published,traced]

villa is ScrollPrize/villa at 47a9c37 (folders ink-detection and vesuvius/src). HERCULABELS needs the canvases in TRUTH below."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import tifffile
import torch
from scipy import ndimage as nd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sheet_split as S

CT = {"306B": "PHerc0306B/volumes/20250521133212-8.640um-1.2m-116keV-masked.zarr", "358": "PHerc0358/volumes/20250821151737-9.362um-1.2m-113keV-masked.zarr"}
AXIS = {"306B": (4240, 4760), "358": (4240, 3700)}             # rough scroll axis, y and x
TRUTH = {"306B": "2d/8.64um/PHerc0306B/pherc0306b_warner_bodill/warner-bodill-papyrologist-tracing",
         "358": "2d/9.36um/PHerc0358/pherc0358_siteB_X5c/pommeret-PHerc0358_siteB_X5c"}
STEP, FINE, LAYERS = 20, 4, 17
SURFACES = ["published", "traced", "traced_filled", "released"] + [f"ours{k:+d}" for k in range(-2, 3)]


def finer(g, v):
    """From a vertex every 20 voxels to one every 4. Single missing vertices are bridged, as in the scans."""
    w = nd.gaussian_filter(v.astype(float), 1)
    near = np.stack([nd.gaussian_filter(np.where(v, g[..., k], 0), 1) for k in range(3)], -1) / np.maximum(w, 1e-6)[..., None]
    ok = v | (nd.uniform_filter(v.astype(float), 3) > .6)
    p = np.where(v[..., None], g, near)[tuple(nd.distance_transform_edt(~ok, return_distances=False, return_indices=True))]
    r = STEP // FINE
    yx = np.meshgrid(*[np.arange((n - 1) * r + 1) / r for n in v.shape], indexing="ij")
    return np.stack([nd.map_coordinates(p[..., k], yx, order=1) for k in range(3)], -1), nd.map_coordinates(ok.astype(float), yx, order=1) > .99


def canvas(labels, scroll):
    """The published surface (z, y, x) on its own grid, its valid mask and the canvas pixels per vertex."""
    d = labels / TRUTH[scroll] / "surface"
    g = np.stack([tifffile.imread(d / f"{c}.tif") for c in "zyx"], -1).astype(float)
    return g, (g > 0).all(-1), 1 / json.loads((d / "meta.json").read_text())["scale"][0]


def published(labels, scroll, g, v):
    """The published surface over the patch: the canvas window that lies next to it, one vertex every 4 voxels."""
    G, ok, px = canvas(labels, scroll)
    d, i = cKDTree(G[ok]).query(g[v], distance_upper_bound=60)
    at = np.argwhere(ok)[i[np.isfinite(d)]] * px
    lo, hi = np.percentile(at, 1, 0) - 60, np.percentile(at, 99, 0) + 60
    n = np.minimum(((hi - lo) // FINE).astype(int), 480)
    yx = np.meshgrid(*[(lo[k] + FINE * np.arange(n[k])) / px for k in (0, 1)], indexing="ij")
    m = nd.map_coordinates(ok.astype(float), yx, order=1) > .99
    return np.stack([nd.map_coordinates(G[..., k], yx, order=1) for k in range(3)], -1), m


def mesh(grow, p, ok):
    """One point per voxel and normals smoothed over about 40 voxels, so that the layers do not cross at steps."""
    d, valid, _ = grow.densify(np.where(ok[..., None], p, 0), ok, FINE)
    w = nd.gaussian_filter(ok.astype(float), 4)
    s = np.stack([nd.gaussian_filter(np.where(ok, p[..., k], 0), 4) for k in range(3)], -1) / np.maximum(w, 1e-3)[..., None]
    s = s[tuple(nd.distance_transform_edt(w < .05, return_distances=False, return_indices=True))]
    n = np.cross(np.gradient(s, axis=1), np.gradient(s, axis=0))
    size = np.linalg.norm(n, axis=-1, keepdims=True)
    n = (n / np.maximum(size, 1e-9))[tuple(nd.distance_transform_edt((size[..., 0] < 1e-6) | ~ok, return_distances=False, return_indices=True))]
    yx = np.mgrid[0:valid.shape[0], 0:valid.shape[1]] / FINE
    n = np.stack([nd.map_coordinates(n[..., k], yx, order=1, mode="nearest") for k in range(3)], -1)
    return d, valid, (n / np.linalg.norm(n, axis=-1, keepdims=True)).astype(np.float32)


def faces_out(p, ok, axis):
    """True if the layers run from the outside of the scroll to the inside, so the written side needs no flip."""
    i, j = np.nonzero(ok[::6, ::6])
    q = p[::6, ::6][i, j]
    a = np.linalg.lstsq(np.c_[i, j, np.ones(len(i))], q, rcond=None)[0]
    return np.cross(a[0], a[1])[1:] @ (q.mean(0)[1:] - axis) > 0


def surface(name, patch, scroll, stored, labels):
    """(z, y, x) vertices every 4 voxels and their mask."""
    g, v = patch["g"], patch["v"]
    if name == "published":
        return published(labels, scroll, g[..., ::-1].astype(float), v)
    if name == "traced_filled":
        g, v = S.fill(g, v, 8)[:2]
    elif name != "traced":
        version, k = ("released", 0) if name == "released" else ("ours", int(name[4:]))
        z = np.load(stored / version / scroll / patch["path"].name / "phases.npz")
        g, v = S.reseat({**patch, "lines": [(z["idx"], z["lineas"])]}, z["off"] - k)
        if version == "ours" and v.sum() > 9:
            g, v = S.fill(g, v, 8)[:2]
    return finer(g[..., ::-1].astype(float), v) if v.sum() > 9 else (None, None)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    for x in ("--model-output", "--labels", "--prospector", "--villa", "--weights", "--out"):
        a.add_argument(x, type=Path, required=True)
    a.add_argument("--only", default="")
    a.add_argument("--surfaces", default=",".join(SURFACES))
    a.add_argument("--threads", type=int, default=4)
    a = a.parse_args()
    sys.path.insert(0, str(a.prospector))
    import grow
    import reader
    from lazyvol import LazyVol
    torch.set_num_threads(a.threads)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = reader.load_reader(str(a.weights), str(a.villa))
    a.out.mkdir(parents=True, exist_ok=True)
    for ref in json.loads((HERE.parent / "exam/published_by_patch.json").read_text()):
        name, scroll = ref["patch"], ref["patch"].split("_")[0]
        if a.only and name not in a.only.split(","):
            continue
        patch, ct = S.load_patch(HERE.parent / "exam/patches" / scroll / name, np.zeros(3, np.float32)), None
        for s in a.surfaces.split(","):
            f = a.out / f"{name}__{s}.npz"
            if f.exists():
                continue
            t = time.time()
            p, ok = surface(s, patch, scroll, a.model_output, a.labels)
            if p is None or ok.sum() < 100:
                np.savez_compressed(f, empty=True)
                continue
            ct = ct or LazyVol(CT[scroll], threads=16, max_cache_gb=2)
            d, valid, n = mesh(grow, p, ok)
            assert np.isfinite(d[valid]).all() and np.isfinite(n[valid]).all()
            stack = grow.render_fast(ct, d, n, LAYERS, valid=valid)
            t1 = time.time()
            stack = stack if faces_out(p, ok, AXIS[scroll]) else stack[::-1]
            with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "cuda"):
                ink = reader.run_stack(model, np.ascontiguousarray(stack), layer_start=0, batch=8, device=device)
            ink = np.where(valid, ink, 0).astype(np.float16)
            np.savez_compressed(f, p=p.astype(np.float32), ok=ok, ink=ink, valid=valid, middle=stack[LAYERS // 2])
            print(name, s, ink.shape, f"CT {t1 - t:.0f} s, reader {time.time() - t1:.0f} s, {ct.bytes / 1e9:.2f} GB so far", flush=True)
