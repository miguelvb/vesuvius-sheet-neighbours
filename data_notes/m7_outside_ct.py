"""Share of the public m7 surface prediction that lies where the masked CT is empty, over 10 z planes per scroll.

    python m7_outside_ct.py --level 4 --out out.json 0490A 0813

Needs numpy and numcodecs. Reads the open-data bucket directly.
"""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numcodecs import get_codec

BUCKET = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"


def get(path):
    """The bytes of an object, or None if it does not exist (an empty zarr chunk)."""
    for attempt in range(5):
        try:
            return urllib.request.urlopen(BUCKET + path, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
        except Exception:
            pass
        time.sleep(2**attempt)
    raise RuntimeError(f"cannot read {path}")


def folders(prefix):
    page = get(f"?list-type=2&delimiter=/&prefix={prefix}").decode()
    return re.findall(r"<Prefix>([^<]+/)</Prefix>", page)[1:]


class Volume:
    def __init__(self, path):
        meta = json.loads(get(path + "/.zarray"))
        self.path, self.shape, self.chunks = path, meta["shape"], meta["chunks"]
        self.codec = get_codec(meta["compressor"]) if meta["compressor"] else None
        self.sep = meta.get("dimension_separator", ".")

    def plane(self, z):
        cz, cy, cx = self.chunks
        ny, nx = -(-self.shape[1] // cy), -(-self.shape[2] // cx)
        out = np.zeros((ny * cy, nx * cx), np.uint8)

        def read(yx):
            raw = get(f"{self.path}/" + self.sep.join(map(str, (z // cz, *yx))))
            if raw:
                data = np.frombuffer(self.codec.decode(raw) if self.codec else raw, np.uint8).reshape(self.chunks)
                out[yx[0] * cy:(yx[0] + 1) * cy, yx[1] * cx:(yx[1] + 1) * cx] = data[z % cz]

        with ThreadPoolExecutor(24) as pool:
            list(pool.map(read, np.ndindex(ny, nx)))
        return out[:self.shape[1], :self.shape[2]]


def pair(scroll):
    """The m7 prediction and the masked volume made from the same scan."""
    def scan(path):
        return path.split("/")[-2][:14]

    m7 = [p for p in folders(f"PHerc{scroll}/representations/predictions/surfaces/") if p.endswith("m7-L0-th0.2.zarr/")]
    ct = [p for p in folders(f"PHerc{scroll}/volumes/") if p.endswith("masked.zarr/") and "vctomo" not in p]
    return next((m, c) for m in m7 for c in ct if scan(m) == scan(c))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scrolls", nargs="+")
    ap.add_argument("--level", type=int, default=4)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    result = {}
    for scroll in a.scrolls:
        paths = pair(scroll)
        m7, ct = (Volume(f"{p}{a.level}") for p in paths)
        total = outside = 0
        for z in (np.linspace(0.08, 0.92, 10) * m7.shape[0]).astype(int):
            surface, scan = m7.plane(z) > 0, ct.plane(z) > 0
            h, w = (min(s) for s in zip(surface.shape, scan.shape))
            surface, scan = surface[:h, :w], scan[:h, :w]
            total += int(surface.sum())
            outside += int((surface & ~scan).sum())
        result[scroll] = dict(m7=paths[0], ct=paths[1], voxels=total, outside=round(outside / max(total, 1), 3))
        print(scroll, result[scroll]["outside"], flush=True)
    with open(a.out, "w") as f:
        json.dump(result, f, indent=1)


if __name__ == "__main__":
    main()
