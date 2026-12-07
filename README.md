# ASTRAL AGE: The Eighth Gate — one minute of star magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/casg7322-ui/astral-age-20261207/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/casg7322-ui/astral-age-20261207/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space-magic fantasy series,
generated end to end by `make_video.py` — original character, original
visuals, original synth-pad soundtrack, no borrowed assets.

**Vess**, hooded star-cartographer in an indigo cloak with a gold sigil
clasp, crosses the Astral Age to light eight gates. The twist: the
constellation on her star-map is her own cloak sigil — she was the eighth
gate all along.

Eight beats: chrome title over a striped dawn sun → sigil gate over a grid
sea → amethyst crystal cavern → comet bridge between two moons → star-map
observatory → aurora desert where gate seven ignites → seven monolith
gates converging → dawn payoff as the gates form her constellation.

## Files

- `video.mp4` — 1080×1920, 60 s, 24 fps, H.264 + AAC.
- `make_video.py` — the program that made the video (Python + PIL/numpy → ffmpeg).
- `keyframes.jpg` — 8-still sheet made from `video.mp4` with the kit's exact commands.
- `main.py` — copies `keyframes.jpg` to `/output/entry.png` for the judge.

## Rebuild

```sh
python3 make_video.py   # writes video.mp4 (needs Pillow, numpy, ffmpeg)
```

Then make the sheet with the kit's ffmpeg/ffprobe commands from the bounty
brief. The render is deterministic: fixed seeds, procedural nebulae,
crystals, chrome geometry and a generated Am–F–C–G synth-pad score.

Built for the make.fun bounty
[u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).
New here? Join make.fun with referral `e0ar5hn0`: https://make.fun/r/e0ar5hn0
