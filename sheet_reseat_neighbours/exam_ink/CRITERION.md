# Do published letters read better on the corrected sheets? Written before reading any of them (25 Dec 2026)

**Patches:** the same 13 traced patches of PHerc. 306B and 358 as in `../exam`, with the surfaces stored there. Nothing is traced or corrected again.

**Surfaces read, for every patch:** as traced; as traced with holes filled like ours; the released program on the seed's sheet; this version on each of its five sheets, filled;
and the published surface itself, cut to the patch, as the most that can be expected.

**Reader:** Reader V3, central depth only, on the written side (the one that faces the scroll axis). Same settings for all.

**Truth:** the strokes published by Warner and Bodill for 306B and by Pommeret and others for 358 ([HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels)).
A published letter counts for a patch if at least half of its strokes lie within 40 voxels of the traced patch. The list is the same for every surface.

**Measure.** At every stroke point we take the ink of the nearest vertex within 40 voxels. No vertex there counts as not read. The cut-off is set for each surface so that
15 % of the published sheet outside the letters is marked. *Stroke recall* is the share of stroke points above the cut-off, all patches together. A letter is *read* if 60 % of its strokes are.

**A. The letters read better** if, on the sheet that the exam picked with the published surface:
1. stroke recall is at least 1.10 times that of the traced patches, and
2. at least as many letters are read, and
3. recall goes up in more patches than it goes down.

**B. Ink can choose the sheet** if the sheet with the highest ink-prospector text score, chosen without the published surface:
1. is the exam's sheet in at least 9 of the 13 patches (guessing gives 2 or 3), and
2. has at least the stroke recall of the traced patches.

**Known in advance.** These patches were picked because the traced surface touches published letters, which favours the traced version. Sheet and letters are few: 27 letters at most.
Whatever comes out is published.
