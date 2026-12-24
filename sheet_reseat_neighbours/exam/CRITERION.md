# Exam on 306B and 358, criterion fixed before running (24 Dec 2026)

- **Patches:** 13 traced patches (7 of PHerc. 306B, 6 of PHerc. 358) none of the changes was developed on. They were picked earlier because they lie on published letters.
- **Reference:** one published surface per patch from [HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels), the one that runs next to most of the traced patch. Fixed in `published_by_patch.json`.
- **Before:** the traced patches have 27,363 vertices within 5.5 voxels of that surface, of 45,852 with it within 40 voxels.
- **Same choice for everyone:** the best of the five sheets is picked with the reference, by measured vertices only. The seed's sheet is reported too.

The new version passes if all of these hold:

1. best sheet with filled gaps: at least 31,500 vertices on the published surface (15 % more than traced);
2. more than traced in at least 9 of the 13 patches;
3. at least as many as the released program with its neighbours added, both filled;
4. of the filled vertices with the reference within 40 voxels, at least 60 % on it.

If it fails, the result is published as it is and the claim is limited to the 23 earlier patches.
