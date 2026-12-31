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

- **Hardly any of this is our two fixes.** Of the 777 vertices over the released tool with neighbours, 714 come from one patch, 358 s1-1921. Without that patch's gain the exam would have failed.
- **Thirteen patches of two scrolls are few.** The gain over traced is 4,605 vertices, with a 95 % interval of -2,400 to +11,800 (bootstrap over patches), so it could be zero.
- Without filling the gain is small: 28,686 against 27,363 traced. Most of it comes from the holes.
- On the seed's own sheet, filled, it is **below** the traced patches: 25,575. Choosing the right sheet matters as much as the correction.
- 306B s8-1208 loses a third (4,855 to 3,107) and 306B s3-1419 a quarter: on the left side this version runs about 15 voxels, one sheet, below the published surface (cut below).
  They part where the sheets touch. We cannot tell by eye which is right and count it as a failure. In 358 s2-1646 nothing usable is left.

![failures](img/exam_failures.png)

### The same exam at every tolerance (added afterwards)

We fixed 5.5 voxels, about 50 µm, before the exam. hayasheesh measured at 3, and **at 3 the traced patches win**. Vertices on the published sheet, 13 patches, filled unless it says otherwise:

| tolerance, voxels | 2 | 3 | 4 | 5 | 5.5 | 6 | 7 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| traced, not filled | 9,691 | 21,509 | 25,150 | 26,719 | 27,363 | 27,963 | 29,028 | 29,855 | 31,119 |
| released + neighbours, best sheet | 7,220 | 20,084 | 27,201 | 30,256 | 31,191 | 31,970 | 32,988 | 33,668 | 34,751 |
| this version, best sheet | 7,452 | 20,729 | 27,922 | 31,012 | 31,968 | 32,763 | 33,845 | 34,578 | 35,816 |
| this version, seed's sheet | 5,886 | 16,405 | 22,125 | 24,732 | 25,575 | 26,297 | 27,275 | 27,971 | 29,178 |

So the corrected surface follows the right sheet more often but less tightly.

Counting vertices also hides what the tool removes. Share of the nearby vertices that are on the published sheet, and area, at 5.5 voxels:

| | on the right sheet | right, cm² | wrong, cm² |
|---|---|---|---|
| traced | 60 % | 8.7 | 5.7 |
| traced, filled | 58 % | 10.2 | 8.3 |
| released + neighbours, best sheet | 78 % | 8.4 | 2.0 |
| released + neighbours, best sheet, filled | 77 % | 10.7 | 3.1 |
| this version, best sheet, filled | 76 % | 11.0 | 3.4 |
| this version, seed's sheet, filled | 63 % | 9.0 | 4.9 |

The cleaning is the released method's work. Ours is writing the neighbours and filling, which add area. The share goes up in 9 of the 13 patches. `exam/details.py` repeats both tables.

All numbers: `exam/scores.json` and `exam/details.json`.

## Do the letters read better? Yes with the right sheet, but ink alone does not find it

The same 13 patches, read with Reader V3 on every surface (25 December 2026). The [criterion](exam_ink/CRITERION.md) was written before comparing them. Stroke recall is the share of
the published strokes that show up when 15 % of the blank sheet is marked too. A letter counts as read at 60 % of its strokes. Neighbouring patches share letters.

| surface | stroke recall | letters read, of 42 |
|---|---|---|
| published surface, the most to expect | 78 % | 35 |
| traced | 55 % | 22 |
| traced, filled | 56 % | 23 |
| released tool, seed's sheet | 57 % | 22 |
| this version, seed's sheet | 58 % | 23 |
| **this version, best sheet, picked with the published surface** | **65 %** | **26** |
| this version, sheet picked by ink alone | 58 % | 22 |

![ink](img/ink_three_patches.jpg)

*Left to right: published strokes, then the ink on the published surface, as traced, released tool, our best sheet, our sheet picked by ink. In 306B s2-794 letters appear on the neighbouring sheet where the
traced patch is blank. 358 s2-1646 is lost: the correction leaves nothing there. All 13: [img/ink_13_patches.jpg](img/ink_13_patches.jpg).*

- **A. Letters read better on the best sheet: passed.** Recall is 1.18 times that of the traced patches (1.10 needed). It goes up in 8 patches and down in 5.
- **B. Ink can choose the sheet: failed.** The ink-prospector text score picks that sheet in 8 of 13 patches (9 needed), and no more letters are read than on the traced patches.
  Our first count said 9. One was a tie at zero in 358 s2-1646, where no sheet had any ink score, so we changed the scorer to not count it.
- **The gain rests on few patches.** Without 306B s2-794 recall goes from 63 to 67 %. Resampling the patches gives -6 to +23 points, so it could be zero.
- The patches were picked because the traced surface touches published letters, which favours the traced version.

`exam_ink/read.py` reads the surfaces (about two hours on 4 CPU cores), `exam_ink/score.py` scores them and `exam_ink/scores.json` has every number. The ink maps are not included.

## A public test on another scroll: failed

Twelve points of PHerc. 139 that AndreasHad published in the Vesuvius Challenge Discord on 26 December 2026. The question is how many millimetres a surface stays on the hand-followed sheet, up to 2 mm.
We fixed our surfaces and the pass mark (4 points, median above 1.45 mm) before opening the answers.

| surface | holds 2 mm | median, mm |
|---|---|---|
| traced patch | 0 of 12 | 0 |
| released tool, seed's sheet | 0 of 12 | 0.19 |
| this version, seed's sheet | 0 of 12 | 0.15 |
| **this version, seed's sheet, filled** | **1 of 12** | **0.27** |
| *reported by others:* OneSheet | 2 of 12 | 1.45 |
| *reported by others:* Papyrus Ridge | 2 of 12 | 0.63 |
| *reported by others:* VOLUTA | 1 of 12 | 0.50 |

- At points 1, 4, 10 and 12 our surface steps onto the neighbouring sheet. At point 8 no patch grew. At points 2 and 7 the patch ends early.
- Our scorer is our own. With the rule used for the other tools, which does not judge holes, ours holds at 0 of 12, median 0.30 mm.
- The points were chosen where VOLUTA fails, and VOLUTA uses the same winding model, so they are hard for this tool too.
- The neighbouring sheets were not scored. Our links and centring add nothing here; the filling adds a little.

## Tried and dropped

Snapping the filled sheet to the m7 prediction, alone or together with both neighbours (LOGISMOS, non-crossing graph cut), did not pass a test fixed beforehand:
9,298 and 9,250 vertices against 9,899 for plain filling on the 6 later patches that could be scored.

## Not tested yet

- **Data the winding model has not seen.** The author of the original tool tested on the top third of each scan because v3 was not trained there. Nine of the 13 exam patches
  lie wholly below that part and no patch is mostly above it. We do not know whether v3 was trained on these scrolls.
- **Our filling against the ones that already exist.** [Mend](https://github.com/snesan821/mend) follows the CT across a hole and reports far fewer misses than a smooth fill like ours, above all in large
  holes. villa has `vc_fill_quadmesh`. Ours only continues the edges and we have not compared them. To use Mend, run this tool without `--fill` and pass it the result.
- The ATLAS-15k ground truth used by the original.

## Other tools for the same problem

None of them was run here, except the original.

- [Sheet Lock](https://github.com/ScrollPrize/villa/pull/2900) works inside GrowPatch while the patch grows. hayasheesh compared it with the original tool.
- [sheet-guard](https://github.com/archie-fox/sheet-guard) detects switches and repairs surfaces from the CT, without a model.
- [OneSheet](https://github.com/praysimanjuntak/onesheet) scores traces and cuts those that jump. [sheetclean](https://github.com/robwilliams74/sheetclean) flags likely crossings and keeps the clean regions.
- [vesuvius-surface-patches](https://github.com/udemex10/vesuvius-surface-patches) pulls a patch back onto the sheet it already follows.

- OneSheet, VOLUTA (AndreasHad) and layercount (hooman, 25 December) also number the sheets around a point or through a whole scroll.

Ours differs in taking an existing tifxyz patch and writing the whole patch again on the two sheets to each side, on the same grid.

## Use

```
pip install -r requirements.txt        # plus the `vesuvius` package from ScrollPrize/villa, for the model code
python sheet_split.py --patches PATCHES --ct https://.../volume.zarr/0 --ckpt winding_surface_model_v3.pt --out OUT --neighbours 2 --fill 8
```

`OUT/<name>/<name>_reseated/` is the seed's sheet, `<name>_sheet-2/` to `<name>_sheet+2/` its neighbours. All are tifxyz on the grid of the input.
Read a filled vertex as a guess: mask it with `filled.tif` when it matters.

The 13 exam patches took under 3 minutes per scroll with the CT already on disk, and 4.7 GB of GPU memory.

## Repeat the numbers

- `exam/run.py` runs the exam on a GPU. `exam/model_output` holds what it produced, so `exam/score.py exam/model_output HERCULABELS scores.json` repeats the scoring without one, and `exam/details.py` the extra tables.
- `eval/fill_23_patches.json` has the numbers of the 23 earlier patches and `eval/fill_eval.py` the script. Its input patches are not included.
