# Ranking a blind scan by the written side only

[ink-prospector](https://github.com/neg-0/vesuvius-research) (neg-0, MIT) grows patches, reads both sides and ranks them by |score a - score b|. When fibres light up
on the blank side they cancel real letters on the other. `rank_written_side.py` picks the written side from geometry (it faces the scroll axis) and ranks by that score alone.

![example](ranked_239_to_27.png)

## Test

Four complete scans of scrolls with published letters. A patch counts if it covers at least half of a published letter; ranks are within blocks of 500 slices.
Several orders were compared on 211 and 343; this one was then checked on 306B and 358.

| scroll | patches in the scan | with letters | typical rank, difference | typical rank, written side | in the first 100 |
|---|---|---|---|---|---|
| PHerc0211 | 892 | 6 | 64 | **21** | 4, now 6 |
| PHerc0343 | 1,805 | 12 | 25 | **21** | 9, now 9 |
| PHerc0306B | 1,614 | 5 | 36 | **25** | 4, now 4 |
| PHerc0358 | 1,598 | 5 | **66** | 73 | 3, now 3 |

Typical rank is the geometric mean. 20 patches move up, 6 down, 2 stay. All ranks: `ranks_28_patches.csv`.

**Limits**

- It passed a criterion written down before the final ranks, but part of the 211 result, the example above included, was already known from a rougher check.
- On 306B and 358 together the typical rank goes from 49 to 42, mostly because of one patch (513 to 183). Without it: 38 to 36.
- 28 patches are few.
- **It depends on the axis you give it.** We tried PHerc0846A (11 patches) and PHerc0846B (19) afterwards. With our first axis it pointed at the blank side and the typical rank got worse:
  160 to 199 and 44 to 128. We then took the centre of the cloud of patches and it improved: 160 to 119 and 44 to 32. We changed the axis after seeing the ranks, so this does not count as a test.
  Check the axis on a CT section first. Ranks with both axes: `ranks_846A_846B.csv`.
- The rule needs a rough axis. In half scrolls such as PHerc0175A the written side may not face it: read both sides there.
- Line detectors and row spacing did not improve the order on single patches.

## Use

```
python rank_written_side.py RUN --prospector vesuvius-research/ink-prospector --um 9.362 --cy 3700 --cx 3370 --out ranked.tsv
```

Rows with `side_unsure = 1` face neither way clearly; look at both sides.
