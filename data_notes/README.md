# Two traps in the public data

## Trap 1: 28 to 49 % of the public m7 surface prediction lies outside the masked CT

![m7 outside the CT](m7_outside_ct.png)

The `surface-m7-L0-th0.2` volumes carry a stepped band around the scroll where the masked CT is zero. Share of m7 voxels there, 10 planes per scroll:

| 0175A | 0175B | 0268 | 0483A | 0483B | 0490A | 0490B | 0800 | 0813 | 1203 | 1218 |
|---|---|---|---|---|---|---|---|---|---|---|
| 47 % | 34 % | 28 % | 46 % | 39 % | 36 % | 43 % | 38 % | 45 % | 49 % | 49 % |

Counted at pyramid level 4. Random boxes at full resolution agree: 41 % (0490A), 42 % (0813), 49 % (1203). **Fix:** drop seeds where the masked CT is 0. `m7_outside_ct.py` repeats the count.

## Trap 2: the scan holder is inside the mask, and an ink reader finds strokes on it

![holder](scan_holder_0490A.png)

*PHerc0490A near z 1040: printed wall and plastic film, no papyrus.*

Below z 1,650 (with y > 3,000) and above about 10,700, most of what is left in the 0490A mask is this wall. Reader V3 draws thin curved strokes on it that look like letters.
It happens in other scrolls too. **Check:** look at a CT section at the spot before trusting a shape.
