"""Run the released sheet_split.py and this version on the 13 exam patches. One command on a machine with a CUDA GPU:

    python run.py --work /tmp/exam --out exam_out

The model needs only a few modules of the vesuvius package, so stand-ins replace the rest (same as our earlier Kaggle runs)."""
import argparse, json, subprocess, sys, time, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEAT = "https://github.com/hayasheesh/vesuvius-sheet-reseat", "35b18d77f85a2fca1691bfcc83dc0249a6f8f20e"
VILLA = "https://github.com/ScrollPrize/villa", "71b92c0c0fd64c5b4bd573a59c651540c63af160"
WEIGHTS = "https://huggingface.co/scrollprize/winding_surface_model_v3/resolve/c465422ef757649cbe3e4c9e0c98316129453e71/winding_surface_model_v3.pt"
S3 = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
CT = {"306B": S3 + "PHerc0306B/volumes/20250521133212-8.640um-1.2m-116keV-masked.zarr/0",
      "358": S3 + "PHerc0358/volumes/20250821151737-9.362um-1.2m-113keV-masked.zarr/0"}


def sh(*a, **k):
    print("$", *a, flush=True)
    subprocess.run([str(x) for x in a], check=True, **k)


def clone(url, commit, dst, folders=()):
    if (dst / ".git").exists():
        return
    sh("git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, dst)
    if folders:
        sh("git", "sparse-checkout", "set", *folders, cwd=dst)
    sh("git", "checkout", "-q", commit, cwd=dst)


def stand_ins(work, program):
    import torch

    class Normalize:
        def __init__(self, mode, nonzero=False, masked=False, eps=1e-6):
            assert mode == "zscore" and nonzero and not masked, "only the mode the model was trained with"
            self.eps = eps

        def batch(self, x):
            x = x.float()
            m = x != 0
            n = m.sum((2, 3, 4), keepdim=True).clamp(min=1)
            mean = (x.double() * m).sum((2, 3, 4), keepdim=True) / n
            std = (((x - mean) ** 2 * m).sum((2, 3, 4), keepdim=True) / n).sqrt()
            return torch.where(m, ((x - mean) / std.clamp(min=self.eps)).float(), torch.zeros_like(x))

    vc, tr, ves = (types.ModuleType(n) for n in ("vc_reader", "vc_reader.transforms", "vesuvius"))
    tr.Normalize, vc.transforms = Normalize, tr
    ves.__path__ = [str(work / "villa/vesuvius/src/vesuvius")]
    sys.modules.update({"vc_reader": vc, "vc_reader.transforms": tr, "vesuvius": ves})
    sys.path[:0] = [str(work / "villa/dinovol"), str(program)]


def worker(args):
    """One version on one scroll, in its own process."""
    program = args.work / "reseat" if args.version == "released" else HERE.parent if (HERE.parent / "sheet_split.py").exists() else HERE
    stand_ins(args.work, program)
    import numpy as np, torch, sheet_split as S
    assert Path(S.__file__).parent == program
    write = S.write_pieces

    def write_and_keep(p, off, a, shift):            # keep the model output, so that every step can be replayed without a GPU
        rows = write(p, off, a, shift)
        np.savez_compressed(a.out / p["path"].name / "phases.npz", off=off, idx=np.concatenate([i for i, _ in p["lines"]]),
                            lineas=np.concatenate([x for _, x in p["lines"]]))
        return rows

    S.write_pieces = write_and_keep
    out = args.out / args.version / args.scroll
    out.mkdir(parents=True, exist_ok=True)
    extra = [] if args.version == "released" else ["--neighbours", "2", "--fill", "8"]
    sys.argv = ["sheet_split.py", "--patches", str(HERE / "patches" / args.scroll), "--ct", CT[args.scroll], "--ckpt", str(args.work / "wsm3.pt"),
                "--out", str(out), "--cache", str(args.work / "ct" / args.scroll), *extra]
    t = time.time()
    S.main()
    (out / "time.json").write_text(json.dumps(dict(seconds=round(time.time() - t), gpu=torch.cuda.get_device_name(),
                                                   peak_gib=round(torch.cuda.max_memory_allocated() / 2**30, 1))))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=Path("/tmp/exam"))
    ap.add_argument("--out", type=Path, default=Path("exam_out"))
    ap.add_argument("--version", choices=("released", "ours"))
    ap.add_argument("--scroll", choices=tuple(CT))
    args = ap.parse_args()
    args.work, args.out = args.work.resolve(), args.out.resolve()
    if args.version:
        worker(args)
        sys.exit()
    sh("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv")
    sh(sys.executable, "-m", "pip", "install", "-q", "tifffile", "numcodecs>=0.15.1", "einops", "timm", "scipy")
    args.work.mkdir(parents=True, exist_ok=True)
    clone(*RESEAT, args.work / "reseat")
    clone(*VILLA, args.work / "villa", ("vesuvius/src/vesuvius/neural_tracing/winding_models", "dinovol/dinovol_2"))
    if not (args.work / "wsm3.pt").exists():
        sh("curl", "-sfL", "--retry", "5", "-o", args.work / "wsm3.part", WEIGHTS)
        (args.work / "wsm3.part").rename(args.work / "wsm3.pt")
    for scroll in CT:                                # the second version reuses the CT the first one downloaded
        for version in ("released", "ours"):
            sh(sys.executable, __file__, "--work", args.work, "--out", args.out, "--version", version, "--scroll", scroll)
