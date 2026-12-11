# One Image: The Fridge at 3 A.M.

[![One Image: The Fridge at 3 A.M.](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![Rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/hanifestore/fridge-at-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![Reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/hanifestore/fridge-at-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

An entry for the
[One Image: The Fridge at 3 A.M.](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
bounty on [make.fun](https://make.fun), drawn by `main.py`.

> At 3 a.m. the whole fridge is asleep — milk, egg and cheese all
> snoring downstairs — except the carrot, who is sunbathing under the
> fridge light on a lettuce-leaf towel, sunglasses on, sunscreen within
> reach, legs crossed over the shelf edge.

One frame, one joke, no words: a cold fridge, a hot holiday. The clock
says exactly 3:00, the snowflakes say freezing, and the carrot is
treating the bulb as the sun anyway.

## How it is drawn

`main.py` uses only the Python standard library: a small scanline
rasteriser (rects, ellipses, polygons, capsule lines) renders the scene
at 2048x2048, box-downscales it to 1024x1024 for clean edges, and a
hand-rolled PNG encoder writes the file. No packages, no network, no
external assets, fully deterministic.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG, under 1 MiB)
```

## Verify

```sh
python3 main.py && sha256sum /output/entry.png
python3 main.py && sha256sum /output/entry.png
# both runs must print the same hash
```
