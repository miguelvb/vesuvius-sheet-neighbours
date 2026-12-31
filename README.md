# Vesuvius sheet neighbours

Tools and notes for reading blind scans of the Herculaneum scrolls (Vesuvius Challenge, December 2026).

| folder | what it does | tested on |
|---|---|---|
| [`sheet_reseat_neighbours`](sheet_reseat_neighbours) | Puts a traced patch back on one sheet, writes the sheets next to it and fills the holes. A fork of [vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat) by hayasheesh. | 36 patches of 6 scrolls with published letters |
| [`written_side_order`](written_side_order) | Ranks the patches of an [ink-prospector](https://github.com/neg-0/vesuvius-research) scan (by neg-0) by the written side only. | 28 patches of 4 scrolls |
| [`coverage_ten_scrolls`](coverage_ten_scrolls) | Where we read in ten scrolls that had no published letters at the time, with no letter confirmed: 225,374 seeds, 175,708 patches. | 0175A, 0175B, 0268, 0483A, 0490A, 0490B, 0800, 0813, 1203, 1218 |
| [`data_notes`](data_notes) | In PHerc0490A part of the mask is the scan holder, and an ink reader draws strokes on it. | PHerc0490A |

![exam](sheet_reseat_neighbours/img/exam.png)

*The 13 exam patches of PHerc. 306B and 358: traced on the left, corrected on the right.*

Each folder says what does not work. In short: the correction passed its exam narrowly and not at every tolerance, most of the cleaning is the original tool's, letters read better only on the right sheet and ink alone does not find it reliably, and the new order is a modest gain.
On a public test of 12 hard points in PHerc. 139 the correction holds the sheet for 2 mm at only 1 of them, so **it does not solve sheet jumps**.

## What we tried and did not work

Five more ideas, on scrolls with published letters. Each had a pass mark written down before measuring, in our working repository. None is in the code.

- **Cropping the clean part of a patch by its gaps and steps.** We wanted 90 % of the crops to lie at least 95 % on one published sheet. On 11 patches of PHerc. 306B and 358 only 2 did.
  Uncropped, the median share of a patch on one published sheet was 79 % in 306B, 61 % in 211, 34 % in 343, 26 % in 358, 17 % in 846B and 16 % in 846A (67 patches of about 12 mm).
  These shares are a lower bound: a patch also leaves the published sheet where that sheet ends.
  [OneSheet](https://github.com/praysimanjuntak/onesheet) already does this better: on the 5 patches of 358 its largest piece was purer than ours in all five, though smaller. By its own check it would not have judged those five; we forced it.
- **A trained ranker.** Logistic regression and boosted trees on our scan scores, trained on five scrolls and tested on the sixth, six times. Over 58 patches with letters the typical rank was 46 and 62. The plain written-side order gave 38, with the second axis described in [its folder](written_side_order).
- **Turning the patch before reading.** Reader V3 on six readings of four scrolls, upright, mirrored both ways and rotated by 180°. The ink on the letters changed by 8 % at most, but up to two letters came or went. Our pass mark called that undecided.
- **Telling letters from fibres by oblique strokes.** The share of oblique edges in the ink map was no higher in 162 published letters than in boxes placed at random (AUC 0.48).
- **Snapping the filled sheet to the m7 prediction** with LOGISMOS, see [the correction](sheet_reseat_neighbours).

Code: MIT. Built on work by hayasheesh, neg-0 and the authors of the winding-surface model v3 and of the surfaces in
[HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels). The images show Vesuvius Challenge scans, which have their own terms of use.
