# Article: "A popular 1.14" IPS panel that cannot hold a picture — image sticking on the ST7789T3 ribbon module"

Started 2026-11-25 (user: "we will probably be publishing an article on this — 2, 1 scientific and 1 youtube").
Working folder for both pieces. Source of every number: `RESULTS.md` (dated entries 2026-11-24 → 25); photos in
`figures/` are the bench webcam frames (3840×2160, cropped to the panel), metric = std of the grey-level inner
region ("contrast") and of the title band on a black fill ("ghost").

| file | what |
|---|---|
| `technical-article.md` | the measured write-up: setup, method, results, mechanism, mitigation, what is still open |
| `youtube-script.md` | the narrative version: the mystery, the chase, the reveal, the fix; shot list |
| `data.md` | every measurement in one table, with the RESULTS entry it comes from |
| `figures/` | fig1–fig5 strips (see data.md for what each frame is) |

Google Drive mirror (user's folder `braille-device/panel-image-sticking-2026-11`, 2026-11-25): the findings report as a
Google Doc, `data.md`, and fig1–fig8 (fig6/7 = overnight soak grids, fig8 = virgin qualification) —
https://drive.google.com/drive/folders/1Jb3RI-BnWl5U0HSqA-saH1xd4hgcXeXg

**Status / what is still needed before submitting (user, 2026-11-25):** verification on **never-plugged-in panels**
(1–2 swapped into device 3, `scratchpad/cam/qualify.sh TAG` — identical 20-min sequence per panel). The user's
reasoning: the screen is popular and "unusable as is"; even if the virgin panels are fine, the article changes
(lot/aging story) rather than disappears. Lot facts so far: the panel that fails worst (71 %/10 min) was bought a
year after the others; the one that held (0.5 %/10 min) is from the older purchase.

Also pending: the overnight protocol comparison (A backlight off, B black fill, C full rest, D complement/INVOFF,
E white fill, F reset+rest; 10/30/60 min rest curve) — `scratchpad/cam/recover.log`, ends ~08:00 UTC 2026-11-25.
