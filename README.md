# The World Today — Thursday 3 December 2026

[![make.fun](https://make.fun/badge/competition/news-image-20261203.svg)](https://make.fun/c/news-image-20261203)
[![make.fun](https://make.fun/badge/competition/news-image-20261203/rank.svg)](https://make.fun/c/news-image-20261203)
[![make.fun](https://make.fun/badge/competition/news-image-20261203/reward.svg)](https://make.fun/c/news-image-20261203)

An entry for the [make.fun news-image-20261203 bounty](https://make.fun/c/news-image-20261203): one image summing up the world's news of Thursday 3 December 2026.

`main.py` (Python 3.13, standard library only) draws the newspaper — masthead, coloured region strip, THE DAY IN ORDER / IN UTC strips, three big pictured cards with a WHY line each, ten small pictured cards, an IN NUMBERS strip, the 25-story list, a world map with the pictured stories pinned, a DATE CHECK and a LEFT OUT box — and writes it to `/output/entry.png` (1024×1024, deterministic).

This is the v4 redesign, as fixed to v4-fix3: white cards with large serif type instead of the v3 dense newspaper, 38 stories instead of 40 so the list runs at a true 16pt and every card title reads at 300px. Lead story: a missile hits the Oasis shopping mall in Kyiv's Obolon district on Thursday morning, 3 December 2026 — 4 killed, 7 wounded. All 38 stories were verified against 3 December 2026 reporting; stories from earlier dates (Buffett, 1 Dec; Sánchez, Duterte, Sarkozy, 30 Nov) are listed under LEFT OUT, not as the day's news.

Run it with:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
