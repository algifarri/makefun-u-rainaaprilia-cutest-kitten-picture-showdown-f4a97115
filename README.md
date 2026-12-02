# Luna Asleep on the Moon — Cutest Kitten Picture Showdown

[![make.fun bounty](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/algifarri/makefun-u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/algifarri/makefun-u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

Entry for the [Cutest Kitten Picture Showdown](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
bounty on make.fun — a single AI-generated (procedurally drawn) picture of a kitten.

## The picture

**Luna**, a tiny ginger kitten, is fast asleep curled up on a golden full
moon in a starry night sky. She is wrapped in a soft mint blanket stitched
with little stars, her tail curled around her, her eyes closed in peaceful
sleep, a tiny pink nose and blush on her cheeks. One paw drapes over the
moon's edge and rests on a little star she caught, while "Z z z" floats
above her head, fireflies glow below, and a small caption at the bottom
reads *"GOODNIGHT, LUNA!"*.

The scene is built for the judge's brief: a kitten as the whole point of
the frame, cute at a glance (closed sleepy eyes, pink ears, tiny nose), a
small story (a kitten who climbed up to the moon and fell asleep there),
warm light and colour, and a fresh angle on the usual "cat in a box" pose.

## How it works

`main.py` is deterministic and stdlib-only (Python 3.13, no network, no
external dependencies). It rasterises the scene onto a 1024×1024 RGB canvas
with its own drawing primitives (ellipses, polygons, arcs, sparkles, a tiny
5×7 bitmap font) and writes a PNG with a hand-rolled encoder (`zlib` +
`struct`).

```sh
python3 main.py        # writes /output/entry.png (or ./output/entry.png)
```

Output: one PNG, 1024×1024, ~31 KB — well inside the gate (≤ 1 MiB,
≤ 1024×1024).

## License

MIT — see [LICENSE](LICENSE).
