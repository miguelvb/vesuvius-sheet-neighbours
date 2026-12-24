# Vesuvius sheet neighbours

Tools and notes for reading blind scans of the Herculaneum scrolls (Vesuvius Challenge, December 2026).

| folder | what it does | tested on |
|---|---|---|
| [`sheet_reseat_neighbours`](sheet_reseat_neighbours) | Puts a traced patch back on one sheet, writes the sheets next to it and fills the holes. A fork of [vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat) by hayasheesh. | 36 patches of 6 scrolls with published letters |
| [`written_side_order`](written_side_order) | Ranks the patches of an [ink-prospector](https://github.com/neg-0/vesuvius-research) scan (by neg-0) by the written side only. | 28 patches of 4 scrolls |
| [`data_notes`](data_notes) | Two traps in the public data: surface predicted outside the masked CT, and the scan holder inside the mask. | 11 scrolls |

![exam](sheet_reseat_neighbours/img/exam.png)

*The 13 exam patches of PHerc. 306B and 358: traced on the left, corrected on the right.*

Each folder says what does not work. In short: the correction passed its exam narrowly, you still have to choose the right sheet, and the new order is a modest gain.

Code: MIT. Built on work by hayasheesh, neg-0 and the authors of the winding-surface model v3 and of the surfaces in
[HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels). The images show Vesuvius Challenge scans, which have their own terms of use.
