# Read a place above and below its sheet

Found something in the [Papyrus Explorer](https://arkinos.net/papiros/explorador/) that looks like writing? This reads that place again: on the sheet, and at several depths above and below it, on both sides.

**From the browser, with a free Colab GPU:** choose places in the explorer, download `sites.tsv` and open
[the notebook](https://colab.research.google.com/github/miguelvb/vesuvius-sheet-neighbours/blob/main/explorer_reader/read_above_and_below.ipynb). It has not been run on Colab yet: tell us if it fails.

**On your own Linux machine,** with Python 3.10+, PyTorch, torchvision, NumPy and Pillow:

```
python read_sites.py example_sites.tsv --out results --save-sheets sheets --sides b --depths=0,8
```

- `results/` gets one picture per depth and side. White is what the ink reader believes is ink.
- `sheets/` gets the traced sheet as tifxyz, to open in VC3D or to pass to [`sheet_split.py`](../sheet_reseat_neighbours), which writes the sheets next to it.
- `sites.tsv` can hold any place, not only ours: tab-separated `scroll, zone, id, z, y, x`, in level-0 voxels of the masked scan. The ten scrolls of the explorer are supported. `zone` and `id` only name the files.

**What we tested.** The example above, from an empty folder and without a GPU: 3 minutes on 4 CPU cores, with 1 GB of scan downloaded. The version before this one read four places on an RTX 3060: seven depths took 4 to 7 minutes per side.
Tracing again from the saved position gave the same sheet in the 13 places we compared, in four scrolls. The saved sheet loads in `sheet_split.py`; we have not run the whole chain in one go.

**A stroke is not a letter.** Look for strokes that hold at neighbouring depths, fade on the other side of the sheet and do not follow the papyrus fibres. If you think you have one,
[tell everybody](https://github.com/miguelvb/vesuvius-sheet-neighbours/issues/new?template=possible_letters.md) or take it to the Vesuvius Challenge Discord.

Built on [ink-prospector](https://github.com/neg-0/vesuvius-research) (neg-0, MIT), [villa](https://github.com/ScrollPrize/villa) and [Reader V3](https://huggingface.co/domenicor046/reader-v3) (Domenico Russo).
