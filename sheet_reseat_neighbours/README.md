# Sheet reseat with neighbouring sheets and filled gaps

A fork of [hayasheesh/vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat) (MIT, commit 35b18d7). The method, the use of the
winding-surface model v3 and most of the code are theirs. This version changes four things in `sheet_split.py`:

1. **Neighbouring sheets** (`--neighbours 2`): also writes the whole patch on the sheets next to the seed's. A seed is often one sheet away from the writing.
2. **Filled gaps** (`--fill 8`): closes holes with the smoothest surface that continues their edges. `filled.tif` marks every vertex that was filled and not measured.
3. **Links across cubes** (`stitch`): the usable parts of two cubes overlap by 16 voxels, but the vertices are 20 apart, so whole blocks could be lost.
4. **Centring** (`centre`): a seed half-way between two sheets made the tool drop almost the whole patch (1 vertex left of 5,030 in one case, 3,255 now).

Changes 3 and 4 alone are in [`upstream/links_and_centring.patch`](upstream/links_and_centring.patch).

![before and after](img/before_after.png)

## Result so far

23 traced patches from PHerc. 211, 343, 846A and 846B, compared with published surfaces. Vertices within 5.5 voxels of the published sheet:

| | traced | as released, seed's sheet | as released + neighbours | this version, no filling | this version, filled |
|---|---|---|---|---|---|
| 13 patches the changes were developed on | 20,815 | 14,626 | 30,608 | 35,675 | **42,037** |
| 10 later patches | 6,688 | 2,560 | 7,913 | 8,094 | **9,929** |
| all | 27,503 | 17,186 | 38,521 | 43,769 | **51,966** |

The last three columns use the best of the five sheets, picked **with** the published surface. On the seed's own sheet this version reaches 24,718 filled:
more than the released 17,186, but fewer than the 27,503 of the traced patches, because many of these seeds start on the sheet next to the published one.

- **The 846B reference is not independent:** that surface was made by hand with the same winding model. Without 846B (14 patches): traced 18,892,
  released + neighbours 19,351, this version 23,368, filled 27,269.
- **How often a vertex is right**, where the published sheet is within 40 voxels: traced 38 %, measured vertices 81 %, filled vertices 69 %.
- Filling also helps the released version (38,521 to 45,680 with neighbours), so it is not tied to the other changes.
- On the 10 later patches, changes 3 and 4 add only 2 %; the gain comes from the neighbouring sheets and the filling. With filling, six of the 10 improve, two get worse and two have nothing on the published sheet, before or after.
- Picking the sheet blind, from ink on the written side, was right in 6 of 8 later patches.

![sections](img/sections.png)

*One patch where it works and one where it fails: there the sheet runs one layer above the published one.*

## Exam on two other scrolls: passed, narrowly

13 patches of PHerc. 306B and 358, run in full on an RTX 4090 (24 December 2026). The [criterion](exam/CRITERION.md) and the [scorer](exam/score.py) were
written before seeing any result (in our working repository, so you have to take our word for the order).

| | result | needed | |
|---|---|---|---|
| vertices on the published sheet, best sheet, filled | 31,968 (traced: 27,363) | 31,500 | pass |
| patches better than traced | 10 of 13 | 9 | pass |
| released + neighbours, filled the same way | 31,191 | at most ours | pass |
| filled vertices that are right | 3,282 of 5,321, 62 % | 60 % | pass |

![exam](img/exam.png)

*Traced on the left, this version on the right. Three patches get worse (red names).*

- Without filling the gain is small: 28,686 against 27,363 traced. Most of it comes from the holes.
- On the seed's own sheet, filled, it is **below** the traced patches: 25,575. Choosing the right sheet matters as much as the correction.
- 306B s8-1208 loses a third (4,855 to 3,107) and 306B s3-1419 a quarter: on the left side this version runs about 15 voxels, one sheet, below the published surface (cut below).
  They part where the sheets touch. We cannot tell by eye which is right and count it as a failure. In 358 s2-1646 nothing usable is left.
- Changes 3 and 4 add 2 % here too (28,001 to 28,686).

![failures](img/exam_failures.png)

All numbers: `exam/scores.json`.

## Tried and dropped

Snapping the filled sheet to the m7 prediction, alone or together with both neighbours (LOGISMOS, non-crossing graph cut), did not pass a test fixed beforehand:
9,298 and 9,250 vertices against 9,899 for plain filling on the 6 later patches that could be scored.

## Not tested yet

- **Data the winding model has not seen.** The author of the original tool tested on the top third of each scan because v3 was not trained there. Our patches are not
  limited to that part, so some may lie in its training data.
- **Our filling against the ones that already exist.** [Mend](https://github.com/snesan821/mend) follows the CT across a hole and reports far fewer misses than a smooth fill like ours, above all in large
  holes. villa has `vc_fill_quadmesh`. Ours only continues the edges and we have not compared them. To use Mend, run this tool without `--fill` and pass it the result.
- The ATLAS-15k ground truth used by the original.

## Use

```
pip install -r requirements.txt        # plus the `vesuvius` package from ScrollPrize/villa, for the model code
python sheet_split.py --patches PATCHES --ct https://.../volume.zarr/0 --ckpt winding_surface_model_v3.pt --out OUT --neighbours 2 --fill 8
```

`OUT/<name>/<name>_reseated/` is the seed's sheet, `<name>_sheet-2/` to `<name>_sheet+2/` its neighbours. All are tifxyz on the grid of the input.
Read a filled vertex as a guess: mask it with `filled.tif` when it matters.

The 13 exam patches took under 3 minutes per scroll with the CT already on disk, and 4.7 GB of GPU memory.

## Repeat the numbers

- `exam/run.py` runs the exam on a GPU. `exam/model_output` holds what it produced, so `exam/score.py exam/model_output HERCULABELS scores.json` repeats the scoring without one.
- `eval/fill_23_patches.json` has the numbers of the 23 earlier patches and `eval/fill_eval.py` the script. Its input patches are not included.
