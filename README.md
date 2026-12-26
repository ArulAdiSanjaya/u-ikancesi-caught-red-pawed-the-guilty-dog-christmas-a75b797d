[![make.fun · u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/ArulAdiSanjaya/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/ArulAdiSanjaya/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

# Caught Red-Pawed: The Guilty Dog Christmas Picture Contest

Bounty: https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d

A program that produces one square picture of a dog caught red-handed
beside a ruined Christmas dinner, trying to look innocent. This golden
dog sits very still under a slipped Santa hat, huge eyes slid sideways
away from the wreckage, brows raised, mouth in a guilty zigzag — while
the missing turkey drumstick pokes out of its mouth, gravy drips off
its chin and chest, one raised paw is stained cranberry-red, and a
trail of red paw prints leads across the rug from the toppled turkey
platter straight to it. Behind it: a tilted table with the cloth
sliding off, spilt wine, raining peas, a Christmas tree and string
lights. Warm family-friendly humour, clean square composition, no
lettering. See `preview.png` for the exact output.

## How it works

`main.py` is pure Python standard library — no PIL, no network, no
external assets or fonts. A small scanline rasterizer (ellipses,
polygons, rounded boxes, thick capsules, ellipse rings, alpha
blending, vertical gradients) draws the scene at 2048×2048 (2×
supersampling), box-downscales to 1024×1024 for anti-aliasing, and
encodes the PNG by hand with `zlib` + `struct`. A `validate()` gate
checks the PNG signature, the 1024×1024 dimensions and the 1 MiB cap
before writing. Output is deterministic: every run produces
byte-identical output (~92 KiB, well under 1 MiB).

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024×1024) to `/output/entry.png`, falling back to
`output/entry.png` if `/output` is not writable.

## License

MIT — see [LICENSE](LICENSE).
