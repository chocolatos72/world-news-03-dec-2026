# THE WORLD TODAY — Thursday 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/chocolatos72/world-news-03-dec-2026/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/chocolatos72/world-news-03-dec-2026/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

One image that sums up the world's news of Thursday 3 December 2026 —
43 verified stories, 13 of them pictured, in a newspaper page drawn
entirely by code. Entry for the
[make.fun bounty news-image-20261203](https://make.fun/bounty/news-image-20261203).

## What is on the page

- **Lead:** a missile hits the Oasis mall in Kyiv, Obolon, on Thursday
  morning — 4 killed, 7 wounded.
- **13 pictured stories** (Kyiv, Hormuz Strait, Gaza, East China Sea,
  New Delhi, Riyadh, Tianjin, Nepal, Sydney heatwave, Washington,
  Georgia, Utah iguana research, and Europa Clipper's Earth flyby in
  space), each with a source badge (CONFIRMED / OFFICIAL / REPORTED /
  CLAIM), a location tag, a one-line subtitle, and — on the three big
  cards — a WHY line and its source.
- **The rest of the day, 14 to 43:** a two-column list with a source
  outlet on every row.
- **In numbers:** 4 killed in Kyiv, 5,366 Nepal flood toll, 20:14 UTC
  Clipper flyby, $17bn Google in Georgia, 40°C Sydney heatwave,
  20,000 tents flooded in Gaza.
- **World map:** 12 stories pinned, the 13th in space.
- **Date check:** every story here happened or was first reported on
  Thu 3 Dec 2026. Stories that were actually 1–2 Dec (Buffett, the
  Mauritania boat, Kyiv's Wednesday toll, Kenya oil, Brazil GDP,
  Sánchez, Duterte, Sarkozy) are named in LEFT OUT instead of being
  drawn as 3 Dec news.

## How it works

`main.py` is pure Python 3.13 standard library. It draws the page on a
1024×1024 canvas and writes `/output/entry.png` (PNG, ≤ 1 MiB).

The print-style serif type comes from the system DejaVu fonts: glyph
bitmaps are extracted at 56 px, compressed into the embedded font blob
in `main.py`, and rendered by area-averaging down to each target size
with a gamma lift so small text stays dark and sharp. No photos are
used — every scene is drawn by the program.

## Run it

```sh
python3 main.py
```

Set `MAKEFUN_OUTPUT_DIR` to choose where `entry.png` is written
(default: the current directory).

## Determinism

No clock, no randomness, no network. Two runs write byte-identical
PNGs.

## License

MIT — see `LICENSE`.
