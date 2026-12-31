# Where we read in ten scrolls

Where we tried between 22 and 24 December 2026 (three scans are missing, see the end), so that others can skip it or read it again with a better surface. **We confirmed no letter in any of them.**

None had published letters then. PHerc. 1218 has since won a First Letters prize (Priyank Aranke, announced 28 December), with letters at slices 10,570 to 12,143. The table has nothing there.

![coverage](coverage.png)

| scroll | seeds | patches read | area, cm², overlaps counted |
|---|---|---|---|
| PHerc0175A | 8,335 | 5,497 | 4,653 |
| PHerc0175B | 12,166 | 7,566 | 6,013 |
| PHerc0268 | 48,755 | 35,328 | 28,611 |
| PHerc0483A | 8,362 | 5,853 | 6,589 |
| PHerc0490A | 30,934 | 30,934 | 28,368 |
| PHerc0490B | 5,231 | 3,669 | 3,637 |
| PHerc0800 | 62,075 | 44,123 | 40,915 |
| PHerc0813 | 30,094 | 30,094 | 34,423 |
| PHerc1203 | 13,648 | 9,256 | 9,693 |
| PHerc1218 | 5,774 | 3,388 | 2,529 |
| **total** | **225,374** | **175,708** | **165,431** |

- `seeds.csv.gz`: every seed with its position (level-0 voxels of the masked volume), what happened there, and the area of the patch.
- `bands.csv`: the same per 1,000 slices.
- `make_tables.py` built both from our own logs, which are not included. `plot_bands.py` draws the figure.

**How it was read.** Patches about 13 mm wide (some 7 mm) were grown from the seeds with a modified [ink-prospector](https://github.com/neg-0/vesuvius-research) (neg-0, MIT).
Both sides were read with Reader V3 at depths -3, 0 and +3.

## What a blank here means: little

- **The surface was often wrong.** On 23 patches made the same way in scrolls with published surfaces, only 38 % of the vertices near the published sheet were on it.
  [`sheet_reseat_neighbours`](../sheet_reseat_neighbours) is our attempt to repair that. These ten scrolls were read without it.
- **Few were looked at.** Only the best-ranked patches were seen by a person or a vision model. The ink scores and the spots we flagged for a second look are not in this table: see them in the [Papyrus Explorer](https://arkinos.net/papiros/explorador/).
- **The scrolls are not covered whole.** The figure shows the gaps. Neighbouring patches overlap, so the area is not the papyrus surface read.
- **For 0490A and 0813** only the patches that were read are listed, not the seeds that failed.
- **`scan_holder` = 1** marks 88 patches of 0490A seen to lie on the scan holder, not on papyrus. Patches never looked at have 0 as well. See [`data_notes`](../data_notes).
- Three more scans of ours are missing: PHerc0483B, slices 1,536 to 8,400 of PHerc1203, and slices 10,060 to 11,025 of PHerc1218 (877 patches; 410 of them can already be seen in the [explorer](https://arkinos.net/papiros/explorador/)).
- **That last one shows how weak a blank is.** Three of its patches reach the lowest line of the winning text, and we could read no letter in them: they jump between sheets.
  On the winner's own surface the same reader does show letters.
