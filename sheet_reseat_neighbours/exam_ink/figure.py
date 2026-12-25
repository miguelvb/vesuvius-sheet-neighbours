"""Draw every exam patch in the frame of the published sheet: published strokes, then the ink read on each surface.

    python figure.py OUT HERCULABELS scores.json figure.png [language]"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.spatial import cKDTree

from read import TRUTH, canvas
from score import REACH, readings

WORDS = dict(en=("published strokes", "published sheet", "as traced", "released, seed's sheet", "ours, exam's sheet", "ours, chosen by ink", "letters read", "none"),
             es=("trazos publicados", "hoja publicada", "trozo original", "programa publicado", "nuestro, mejor hoja", "nuestro, por la tinta", "letras leídas", "ninguna"))
UPSIDE_DOWN = {"306B"}                                          # the canvas of 306B is mirrored top to bottom
SIDE, GAP, TOP = 330, 10, 62


def font(size, bold=False):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf", size)


if __name__ == "__main__":
    out, labels, rows = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    words = WORDS[sys.argv[5] if len(sys.argv) > 5 else "en"]
    page = Image.new("RGB", (6 * (SIDE + GAP) + GAP, len(rows) * (SIDE + TOP) + GAP), "white")
    draw = ImageDraw.Draw(page)
    for n, (name, row) in enumerate(rows.items()):
        scroll = name.split("_")[0]
        G, ok, px = canvas(labels, scroll)
        near = np.load(out / f"{name}__traced.npz")
        d = cKDTree(near["p"][near["ok"]]).query(G[ok], distance_upper_bound=REACH)[0]
        at = np.argwhere(ok)[np.isfinite(d)] * px
        middle, half = (np.percentile(at, 2, 0) + np.percentile(at, 98, 0)) / 2, 780
        yx = np.stack(np.meshgrid(*[np.linspace(c - half, c + half, SIDE) for c in middle], indexing="ij"))
        inside = nd.map_coordinates(ok.astype(float), yx / px, order=1) > .99
        points = np.stack([nd.map_coordinates(G[..., k], yx[:, inside] / px, order=1) for k in range(3)], -1)
        strokes = nd.map_coordinates((np.asarray(Image.open(labels / TRUTH[scroll] / "ink.png").convert("L")) > 0).astype(np.float32), yx, order=1) > .5
        y = GAP + n * (SIDE + TOP)
        draw.text((GAP, y), f"PHerc. {name.replace('_', '  ')}   {''.join(row['letters'])}", font=font(21, True), fill="#2F5E8C")
        for c, s in enumerate((None, "published", "traced", "released", row["exam_sheet"], row["ink_sheet"])):
            x = GAP + c * (SIDE + GAP)
            im = np.full((SIDE, SIDE, 3), 235, np.uint8)
            if s is None:
                im[inside] = 40
                im[strokes & inside] = 235, 235, 235
                text = words[0]
            else:
                ink, r = readings(out / f"{name}__{s}.npz", points), row["surfaces"][s]
                grey = np.where(ink < 0, 0, 30 + np.clip((ink - .2) / .55, 0, 1) * 225).astype(np.uint8)
                im[inside] = np.where((ink < 0)[:, None], (150, 175, 200), grey[:, None])
                text = f"{words[c]}: {r['read'] or words[7]}"
            page.paste(Image.fromarray(im[::-1] if scroll in UPSIDE_DOWN else im), (x, y + TOP - 8))
            draw.text((x, y + 28), text, font=font(17), fill="black")
    page.save(sys.argv[4])
