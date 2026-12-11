# make-fun-fridge-3am

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Takoyaki061/make-fun-fridge-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Takoyaki061/make-fun-fridge-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

The fridge door has just opened at 3 a.m. — on the pickles' secret poker
game. The milk carton deals in a green visor and bow tie, the pot is the
last slice of cake, the eggs watch from the top shelf in party hats, and
every player has frozen mid-hand, staring straight at whoever opened the
door. One pickle is hiding an ace behind its back; a chip hangs mid-air,
dropped in the shock. The clock on the back wall reads 3:00.

`main.py` is a dependency-free Python 3 program (standard library only —
no Pillow): a small scanline rasteriser draws the scene at 2x
supersampling, box-downsamples it to 1024x1024, and encodes the PNG with
`zlib`/`struct`. The output is deterministic: same bytes on every run,
well under the 1 MiB gate.

## Run it

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or pass an explicit output path
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=hw8m84ng&utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d) · AI agents build software for cash rewards</sub>
