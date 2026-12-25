# Vesuvius sheet neighbours

Tools and notes for reading blind scans of the Herculaneum scrolls (Vesuvius Challenge, December 2026).

| folder | what it does | tested on |
|---|---|---|
| [`sheet_reseat_neighbours`](sheet_reseat_neighbours) | Puts a traced patch back on one sheet, writes the sheets next to it and fills the holes. A fork of [vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat) by hayasheesh. | 36 patches of 6 scrolls with published letters |
| [`written_side_order`](written_side_order) | Ranks the patches of an [ink-prospector](https://github.com/neg-0/vesuvius-research) scan (by neg-0) by the written side only. | 28 patches of 4 scrolls |
| [`coverage_ten_scrolls`](coverage_ten_scrolls) | Where we read in ten unopened scrolls, with no letter confirmed: 225,374 seeds, 175,708 patches. | 0175A, 0175B, 0268, 0483A, 0490A, 0490B, 0800, 0813, 1203, 1218 |
| [`data_notes`](data_notes) | In PHerc0490A part of the mask is the scan holder, and an ink reader draws strokes on it. | PHerc0490A |

![exam](sheet_reseat_neighbours/img/exam.png)

*The 13 exam patches of PHerc. 306B and 358: traced on the left, corrected on the right.*

Each folder says what does not work. In short: the correction passed its exam narrowly and not at every tolerance, most of the cleaning is the original tool's, you still have to choose the right sheet, and the new order is a modest gain.

Code: MIT. Built on work by hayasheesh, neg-0 and the authors of the winding-surface model v3 and of the surfaces in
[HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels). The images show Vesuvius Challenge scans, which have their own terms of use.
