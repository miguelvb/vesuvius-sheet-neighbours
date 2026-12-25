# The scan holder is inside the mask, and an ink reader finds strokes on it

![holder](scan_holder.png)

*PHerc0490A near z 1040: printed wall and plastic film, no papyrus.*

Below z 1,650 (with y > 3,000) and above about 10,700, most of what is left in the 0490A mask is this wall. Reader V3 draws thin curved strokes on it that look like letters.
It happens in other scrolls too. **Check:** look at a CT section at the spot before trusting a shape.

## Also worth knowing

The public m7 surface predictions mark surface where the masked CT is empty. This is not our finding: spencerdavis-tx reported it in July 2026 in
[villa#1114](https://github.com/ScrollPrize/villa/issues/1114), and others measured it in every sample. The code is fixed, but the `m7-L0-th0.2` files of the 11 scrolls we checked
still had it on 24 December 2026, so drop seeds where the masked CT is 0.
