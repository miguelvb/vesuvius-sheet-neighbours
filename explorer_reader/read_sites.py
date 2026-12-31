#!/usr/bin/env python3
"""Read any place of a scroll above and below its sheet, starting from a position in the scan.

  python read_sites.py sites.tsv [--out results] [--save-sheets sheets] [--sides ab] [--depths=-20,-14,-8,0,8,14,20]

sites.tsv is the file downloaded from the Papyrus Explorer, or any tab-separated table with the columns scroll, zone, id, z, y, x
(level-0 voxels of the masked scan). The sheet is traced again from z, y, x, as in our first pass. Needs Python 3.10+
with PyTorch, torchvision, NumPy and Pillow. An NVIDIA GPU makes it much faster; without one it runs on the CPU. The first run
installs the other packages and downloads the code and weights of the ink reader into --work.

Each reading is saved as SCROLL_zA-B_sN-M_dz+14_b.png (no dz: the traced sheet itself). Open the folder in the explorer to
compare them. Run the same command again after an interruption: finished sites are skipped.

--save-sheets also writes every traced sheet as tifxyz, for VC3D and for ../sheet_reseat_neighbours/sheet_split.py, which puts it
back on one sheet and writes the sheets next to it.

Uses ink-prospector (neg-0, MIT) to sample the scan and Reader V3 (Domenico Russo) to read it. It reads what the scan and the
model show; a stroke is not a letter until someone else can read it too.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

LAYERS = 17  # what Reader V3 takes at once
NEG0, NEG0_REV = "https://github.com/neg-0/vesuvius-research", "52394fb6f402d02568459b16590aaa4dda2e2562"
VILLA, VILLA_REV = "https://github.com/ScrollPrize/villa", "47a9c37f6f8e99afdab47bb46ad425aa726f5dc0"
NEG0_FILES = [f"ink-prospector/{n}" for n in ("grow.py", "lazyvol.py", "reader.py", "LICENSE")]
# Only the files that Reader V3 imports, out of a repository of 650 MB.
VILLA_FILES = ["LICENSE"] + [f"ink-detection/koine_machines/{n}.py" for n in """
    __init__ inference/__init__ inference/infer models/__init__ models/hybrid_3d2d models/input_padding
    models/make_model models/resnet3d
""".split()] + [f"vesuvius/src/vesuvius/{n}.py" for n in """
    __init__ data/__init__ data/utils data/volume image_proc/__init__ image_proc/intensity/__init__
    image_proc/intensity/normalization install/__init__ install/accept_terms models/__init__ models/build/__init__
    models/build/activations models/build/build_network_from_config models/build/decoder models/build/encoder
    models/build/pretrained_backbones/__init__ models/build/pretrained_backbones/dinov2
    models/build/pretrained_backbones/dinovol_2_builder models/build/pretrained_backbones/dinovol_2_eva
    models/build/pretrained_backbones/patch_encode_decode models/build/pretrained_backbones/rope
    models/build/primus_wrapper models/build/resblocks models/build/simple_conv_blocks
    models/build/transformers/__init__ models/build/transformers/abstract_arch models/build/transformers/eva
    models/build/transformers/flash_rope models/build/transformers/patch_encode_decode models/build/transformers/pope
    models/build/transformers/primus models/utilities/__init__ models/utilities/utils models/utils
    structure_tensor/__init__ tifxyz/reader tifxyz/types
""".split()]
WEIGHTS = "https://huggingface.co/domenicor046/reader-v3/resolve/39f626e595304c35c6ef574ffc0b6cc1e0ed44cb/reader-v3.pth"
WEIGHTS_SHA = "ea405417450abd8ace1b8ff79ebce3adb646c5e48ab95da46844d77efe984d8a"
SURFACE = "20260413222639-surface-m7-L0-th0.2.zarr"
SCANS = {
    "0175A": "20250521115057-8.640um-1.2m-116keV", "0175B": "20250521125822-8.640um-1.2m-116keV",
    "0268": "20251110183117-8.640um-1.2m-116keV", "0483A": "20250521140913-8.640um-1.2m-116keV",
    "0490A": "20250521151210-8.640um-1.2m-116keV", "0490B": "20250521151215-8.640um-1.2m-116keV",
    "0800": "20250521135224-8.640um-1.2m-116keV", "0813": "20250821151723-9.362um-1.2m-113keV",
    "1203": "20250820131727-9.362um-1.2m-113keV", "1218": "20250521120456-8.640um-1.2m-116keV",
}
PIP = ["zarr==2.18.7", "numcodecs==0.15.1", "scipy", "tifffile", "imagecodecs", "requests",
       "pynrrd", "pyyaml", "fsspec", "tqdm", "einops", "timm", "huggingface_hub", "opencv-python-headless"]  # second line: imported by the reader


def fetch(base: str, name: str, start: int | None = None, size: int | None = None) -> bytes:
    """A file of the page, or a byte range of it, from a folder or over HTTP."""
    if not base.startswith(("http://", "https://")):
        with open(Path(base) / name, "rb") as f:
            f.seek(start or 0)
            return f.read(-1 if size is None else size)
    headers = {} if start is None else {"Range": f"bytes={start}-{start + size - 1}"}
    with urllib.request.urlopen(urllib.request.Request(f"{base.rstrip('/')}/{name}", headers=headers), timeout=60) as r:
        data = r.read()
        return data[start:start + size] if start is not None and r.status == 200 else data


def read_sheet(data: bytes) -> tuple[np.ndarray, np.ndarray, dict]:
    """tifxyz zip -> positions (rows, columns, zyx), mask, meta."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = {n.rsplit("/", 1)[-1]: n for n in z.namelist()}
        p = np.stack([np.asarray(Image.open(io.BytesIO(z.read(names[f"{e}.tif"])))) for e in "zyx"], -1).astype(np.float32)
        meta = json.loads(z.read(names["meta.json"]))
    ok = (p > -1).all(-1)
    return np.where(ok[..., None], p, 0), ok, meta


def trace_sheet(scroll: str, seed: tuple[float, ...], half_nodes: int = 192, threads: int = 32) -> tuple[np.ndarray, np.ndarray, dict]:
    """Trace the sheet again from its starting point on the public surface prediction, as the first pass did."""
    import grow
    from lazyvol import LazyVol
    scan = SCANS[scroll]
    m7 = LazyVol(f"PHerc{scroll}/representations/predictions/surfaces/{scan.split('-')[0]}-surface-{SURFACE}", threads=threads, max_cache_gb=2)
    frame = grow.seed_frame(m7, np.asarray(seed, float))
    if frame is None:
        raise ValueError("no sheet at the starting point")
    p, ok, _ = grow.grow(m7, *frame[:4], half_nodes=half_nodes)
    return np.where(ok[..., None], p, 0).astype(np.float32), ok, {"target_volume": f"{scan}-masked.zarr", "scale": [.25, .25]}


def save_tifxyz(folder: Path, p: np.ndarray, ok: np.ndarray, seed: tuple[float, ...], meta: dict) -> None:
    """One vertex every 20 voxels, the step the sheet correction was tested with."""
    import tifffile
    skip = max(1, round(20 * meta["scale"][0]))
    first = [n // 2 % skip for n in ok.shape]  # keeps the middle node, where the trace started
    p, ok = p[first[0]::skip, first[1]::skip], ok[first[0]::skip, first[1]::skip]
    folder.mkdir(parents=True, exist_ok=True)
    for c, axis in enumerate("zyx"):
        tifffile.imwrite(folder / f"{axis}.tif", np.where(ok, p[..., c], -1).astype(np.float32))
    v = p[ok]
    (folder / "meta.json").write_text(json.dumps({
        "format": "tifxyz", "type": "seg", "name": folder.name, "uuid": folder.name, "scale": [meta["scale"][0] / skip] * 2,
        "seed": list(seed[::-1]), "bbox": [v.min(0)[::-1].tolist(), v.max(0)[::-1].tolist()], "target_volume": meta["target_volume"]}, indent=1))


def depth_name(site: str, depth: int, side: str) -> str:
    return f"{site}{f'_dz{depth:+d}' if depth else ''}_{side}.png"


def get_code(target: Path, repo: str, rev: str, files: list[str]) -> None:
    """Some files of a public repository at a fixed version."""
    def save(path: str) -> None:
        (target / path).parent.mkdir(parents=True, exist_ok=True)
        (target / path).write_bytes(fetch(f"{repo.replace('github.com', 'raw.githubusercontent.com')}/{rev}", path))

    with ThreadPoolExecutor(16) as pool:
        list(pool.map(save, files))


def setup(work: Path) -> tuple[Path, Path, Path]:
    work.mkdir(parents=True, exist_ok=True)
    code, villa, weights = work / "neg0", work / "villa", work / "reader-v3.pth"
    done = work / "ready"
    if not done.exists() or done.read_text() != " ".join(PIP):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *PIP], check=True)
        get_code(code, NEG0, NEG0_REV, NEG0_FILES)
        get_code(villa, VILLA, VILLA_REV, VILLA_FILES)
        if not weights.exists() or hashlib.sha256(weights.read_bytes()).hexdigest() != WEIGHTS_SHA:
            print("Downloading Reader V3...", flush=True)
            urllib.request.urlretrieve(WEIGHTS, weights)
            if hashlib.sha256(weights.read_bytes()).hexdigest() != WEIGHTS_SHA:
                raise SystemExit("The Reader V3 file is damaged. Run the command again.")
        done.write_text(" ".join(PIP))
    return code / "ink-prospector", villa, weights


def picture(ink: np.ndarray, valid: np.ndarray) -> Image.Image:
    a = (np.clip((ink - .25) / .5, 0, 1) * 255).astype(np.uint8)
    a[~valid] = 0
    return Image.fromarray(a).resize((a.shape[1] // 4, a.shape[0] // 4), Image.LANCZOS)


class Watchdog:
    """A hung GPU driver never returns, so a rented machine would bill for nothing: stop the program instead."""

    def __init__(self, seconds: float):
        self.last, self.seconds = time.time(), seconds
        threading.Thread(target=self._watch, daemon=True).start()

    def beat(self) -> None:
        self.last = time.time()

    def _watch(self) -> None:
        while time.time() - self.last < self.seconds:
            time.sleep(min(5, self.seconds))
        print(f"STOPPED: nothing finished in {self.seconds / 60:.0f} minutes. The GPU or the network is stuck. Run the same command again to go on.", flush=True)
        os._exit(3)


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("sites", type=Path)
    a.add_argument("--sheets", help="where the explorer lives, to use its ready-made sheets instead of tracing again")
    a.add_argument("--save-sheets", type=Path, help="also write every sheet as tifxyz in this folder")
    a.add_argument("--out", type=Path, default=Path("results"))
    a.add_argument("--work", type=Path, default=Path("reader_files"))
    a.add_argument("--sides", choices=["a", "b", "ab"], default="ab")
    a.add_argument("--depths", default="-20,-14,-8,0,8,14,20", help="voxels from the sheet; write --depths=-14,0,14")
    a.add_argument("--batch", type=int, default=4, help="lower it if the GPU runs out of memory")
    a.add_argument("--threads", type=int, default=32, help="parallel downloads of the scan")
    a.add_argument("--ahead", type=int, default=2, help="sites sampled while the GPU reads another")
    a.add_argument("--stuck-minutes", type=float, default=15, help="stop if nothing finishes in this time")
    v = a.parse_args()
    depths = sorted({int(d) for d in v.depths.split(",")})
    extra = max(map(abs, depths))

    with open(v.sites, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if not rows:
        raise SystemExit("sites.tsv has no sites.")
    index = json.loads(fetch(v.sheets, "data/sheets.json")) if v.sheets else {}
    todo, missing = [], []
    for r in rows:
        key, site = f"{r['scroll']}-{r['zone']}_{r['id']}", f"{r['scroll']}_z{r['zone']}_{r['id']}"
        seed = tuple(float(r[c]) for c in "zyx")
        if key not in index and r["scroll"] not in SCANS:
            missing.append(site)
        elif not all((v.out / depth_name(site, d, s)).exists() for d in depths for s in v.sides):
            todo.append((site, r["scroll"], index.get(key), seed))
    print(f"{len(rows)} sites: {len(todo)} to read, {len(rows) - len(todo) - len(missing)} already done, {len(missing)} that cannot be read", flush=True)
    for m in missing:
        print(f"  this program does not know the scroll: {m}")
    if not todo:
        return 0

    import torch
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        print("No NVIDIA GPU found, using the CPU: expect minutes per picture. In Colab: Runtime > Change runtime type > GPU.", flush=True)
    code, villa, weights = setup(v.work)
    sys.path.insert(0, str(code.resolve()))
    import grow
    import reader
    from lazyvol import LazyVol

    model = reader.load_reader(str(weights), str(villa))
    v.out.mkdir(parents=True, exist_ok=True)

    def sample(job):
        """The scan around one sheet: a stack of layers along its normals."""
        site, scroll, where, seed = job
        t = time.time()
        if where:
            pack, start, size = where
            p, ok, meta = read_sheet(fetch(v.sheets, f"sheets/{scroll}_{pack:02d}.bin", start, size))
        else:
            p, ok, meta = trace_sheet(scroll, seed, threads=v.threads)
        ct = LazyVol(f"PHerc{scroll}/volumes/{meta['target_volume']}", threads=v.threads, max_cache_gb=2)
        if v.save_sheets:
            save_tifxyz(v.save_sheets / site, p, ok, seed, meta)
        points, valid, normals = grow.densify(p, ok, round(1 / meta["scale"][0]))
        stack = grow.render_fast(ct, points, normals, LAYERS + 2 * extra, valid=valid)
        stack[:, ~valid] = 0
        return stack, valid, time.time() - t, ct.bytes / 1e9

    failed, dog, t0 = [], Watchdog(v.stuck_minutes * 60), time.time()
    with ThreadPoolExecutor(v.ahead) as pool:
        waiting = [pool.submit(sample, j) for j in todo[:v.ahead]]
        for n, (site, *_) in enumerate(todo, 1):
            try:
                stack, valid, t_ct, gb = waiting.pop(0).result()
                dog.beat()
                t = time.time()
                for d in depths:
                    first = extra + d
                    seen = valid & ((stack[first:first + LAYERS] > 0).mean(0) >= .5)
                    for s in v.sides:
                        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16, enabled=device != "cpu"):
                            ink = reader.run_stack(model, stack, layer_start=first, reverse=s == "b", overlap=.5, batch=v.batch, device=device)
                        f = v.out / depth_name(site, d, s)
                        picture(np.asarray(ink, np.float32), seen).save(f.with_suffix(".part"), "PNG")
                        f.with_suffix(".part").replace(f)
                        dog.beat()
                left = (time.time() - t0) / n * (len(todo) - n) / 60
                print(f"{n}/{len(todo)} {site}: scan {t_ct:.0f} s ({gb:.2f} GB), ink {time.time() - t:.0f} s, about {left:.0f} min left", flush=True)
            except Exception as e:  # one bad site must not stop a rented machine; it is listed at the end
                failed.append(site)
                print(f"{n}/{len(todo)} {site}: FAILED, {type(e).__name__}: {e}", flush=True)
                torch.cuda.empty_cache()
            if n - 1 + v.ahead < len(todo):  # only now, so that at most --ahead stacks wait in memory
                waiting.append(pool.submit(sample, todo[n - 1 + v.ahead]))
    print(f"Done: {len(todo) - len(failed)} read, {len(failed)} failed. Results in {v.out.resolve()}")
    for f in failed:
        print(f"  failed: {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
