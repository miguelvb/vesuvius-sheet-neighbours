# Read a place above and below its sheet

Found something in the [Papyrus Explorer](https://arkinos.net/papiros/explorador/) that looks like writing? This reads that place again: on the sheet, and at several depths above and below it, on both sides.

Choose places in the explorer, download `sites.tsv`, and then use one of these:

**In the browser, with a free Colab GPU.** Open [the notebook](https://colab.research.google.com/github/miguelvb/vesuvius-sheet-neighbours/blob/main/explorer_reader/read_above_and_below.ipynb) and run its cells.

**On Windows.** Download [`papyrus_reader.cmd`](papyrus_reader.cmd) (the download button is at the top right of that page), open it and choose your `sites.tsv`. It installs what it needs, reads the places and opens the folder with the pictures. Windows may warn that the publisher is unknown: the file is plain text, so you can read what it does.

**On Linux.** Download [`papyrus_reader.sh`](papyrus_reader.sh) and run `bash papyrus_reader.sh sites.tsv`.

Both work with or without an NVIDIA GPU. The first time they download from 1 to 4 GB. To uninstall, delete the folder named at the top of the file.

**With your own Python** (3.10+, PyTorch, torchvision, NumPy and Pillow):

```
python read_sites.py example_sites.tsv --out results --save-sheets sheets --sides b --depths=0,8
```

- `results/` gets one picture per depth and side. White is what the ink reader believes is ink.
- `sheets/` gets the traced sheet as tifxyz, to open in VC3D or to pass to [`sheet_split.py`](../sheet_reseat_neighbours), which writes the sheets next to it.
- `sites.tsv` can hold any place, not only ours: tab-separated `scroll, zone, id, z, y, x`, in level-0 voxels of the masked scan. The ten scrolls of the explorer are supported. `zone` and `id` only name the files.

**What we tested.** The two installers, on [clean Windows and Linux machines](https://github.com/miguelvb/vesuvius-sheet-neighbours/actions/workflows/papyrus_reader.yml) without a GPU: installing and reading one picture took under 5 minutes. **It does not work on a Mac yet:** there it installed, but stopped after 15 minutes without finishing a picture, and we do not know why. Not tested yet: with an NVIDIA GPU, and the window that asks for your `sites.tsv` on Windows (the test gave the file directly; you can also drag it onto the installer).

The example above on Colab, with a T4 GPU: seven depths on both sides in about 4 minutes. That run used the version just before this one, and loaded `example_sites.tsv` directly instead of through the upload cell.
The current `read_sites.py`, in a new Python environment on Linux without a GPU: one picture in 2 and a half minutes on 4 CPU cores, with 1 GB of scan downloaded. An earlier version read four places on an RTX 3060: seven depths took 4 to 7 minutes per side.
Tracing again from the saved position gave the same sheet in the 13 places we compared, in four scrolls. The saved sheet loads in `sheet_split.py`; we have not run the whole chain in one go.

**A stroke is not a letter.** Look for strokes that hold at neighbouring depths, fade on the other side of the sheet and do not follow the papyrus fibres. If you think you have one,
[tell everybody](https://github.com/miguelvb/vesuvius-sheet-neighbours/issues/new?template=possible_letters.md) or take it to the Vesuvius Challenge Discord.

Built on [ink-prospector](https://github.com/neg-0/vesuvius-research) (neg-0, MIT), [villa](https://github.com/ScrollPrize/villa) and [Reader V3](https://huggingface.co/domenicor046/reader-v3) (Domenico Russo).
