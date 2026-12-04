# The World Today — Thursday 3 December 2026

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/chocolatos72/world-news-03-dec-2026/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/chocolatos72/world-news-03-dec-2026/reward.svg)](https://make.fun/bounty/news-image-20261203)

One image summing up the world's news of Thursday 3 December 2026:
**45 verified stories, 13 of them pictured, across 9 regions.**

## The day

The lead is the missile strike on the Oasis shopping mall in Kyiv's
Obolon district on Thursday morning (~08:50, 4 killed, 7+ wounded) —
the only genuine Thursday-morning lead of the day. Around it: the LNG
tanker hit in the Strait of Hormuz, the storm flooding 20,000 tents in
Gaza, China jets patrolling as Japan scrambles, India's vote to expand
its parliament to 850 seats with a third reserved for women, the Houthi
missile debris hitting a Riyadh tower, Kim Jong Un's China visit ending
in Tianjin, Nepal's flood toll reaching 5,366, Australia's 40°C
heatwave, Trump's $1.5tn budget call, Google's $17bn Georgia data
centres, an iguana protein that cuts dengue 10,000-fold, and the Europa
Clipper's Earth flyby at 20:14 UTC.

Every pictured card carries a two-line WHY — why the story matters —
and every story carries a source badge (CONFIRMED / CLAIM / OFFICIAL /
REPORTED). DATE CHECK and LEFT OUT name the big stories that are NOT
3 December, with their real dates (Buffett 1 Dec, Mauritania boat 224
1–2 Dec, Kyiv's Wednesday toll of 24 on 2 Dec, Kenya oil 2 Dec,
Brazil GDP 2 Dec, Sánchez/Duterte/Sarkozy 30 Nov).

## How it is built

`main.py` (Python 3.13, standard library only) draws the whole page
with code — no photos, no network. It writes `/output/entry.png`
(1024×1024 PNG, under 1 MiB, deterministic: two runs are
byte-identical). The serif type comes from a slimmed bitmap font
extracted from DejaVu Serif Bold (used glyphs only).

## Run it

```sh
python3 main.py
```
