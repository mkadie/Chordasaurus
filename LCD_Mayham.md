# LCD Mayham — the screens that wore out while we watched

**In short.** The ribbon-cable screens on our units got worse the longer they were on. A picture left on the
screen faded within minutes and then "printed" itself onto whatever came next. Our best explanation is that the
backlight, driven at its rated power, was too much for this panel. We cut the backlight power, which slowed the
damage a lot but did not stop it. We then found a way to pull the panel's polarisation back into line. It is an
imperfect correction, but it is good enough to live with, so it now runs automatically every time the screen
blanks on the panel type that needs it.

The pictures are in [`LCD_Mayham/`](LCD_Mayham/). The full measurements are in `RESULTS.md` (2026-11-22 to
2026-12-01) and the draft article in `docs/article/`. Every frame is from the bench webcam, which watched the
screens through the automated test runs.

![The damage and the fix, one panel](LCD_Mayham/00-damage-and-rest-before-after.jpg)

*One panel, one cycle. 1: a fresh picture. 2: the same picture after 5 minutes, already faded. 3: the screen
told to show black, but showing the old picture instead. 4: a fresh picture after the 10-minute rest
described below, clean again.*

---

## The screen

The unit's status screen is a **2.0-inch, 240×320 IPS panel on a 12-pin ribbon cable**: Hansheng HS20HS072RX,
with a Sitronix ST7789 controller. It is cheap, sharp and easy to assemble, which is why we chose it.

Its backlight is four white LEDs in parallel, **rated 80 mA at about 3.0 V**, roughly a quarter of a watt. Our
first boards fed it from **5 V through a 33 Ω resistor**, which measured **about 60 mA**, close to its rating.

The second screen we use, a 1.8-inch through-hole module (ST7735), has a different controller and different glass.
It never showed any of this, and it served as our control throughout.

---

## How we noticed

1. **"Old data stays on the screen, even after a power cycle"** (2026-11-22). A unit showed parts of an old
   picture with nothing driving the panel, not even the backlight. It was a ghost in the glass, not stale data.
2. **A replacement panel arrived with our own screen layout already burnt in** (2026-11-24). The new panel showed
   a stuck copy of our normal screen that did not follow what was in the screen's memory.
3. **It happened in minutes, not months.** We put a test pattern up and watched it with a 4K webcam. The pattern
   faded while it was being shown: **35–43 % of its contrast was gone in 3 minutes**. Asked to show black
   afterwards, the panel showed the pattern instead, bright and reversed.

| | |
|---|---|
| ![fresh](LCD_Mayham/01-fresh-picture.jpg) | ![after 10 min](LCD_Mayham/02-same-picture-after-10-min.jpg) |
| Fresh picture | The same picture 10 minutes later: **71 % of its contrast gone** |
| ![printed](LCD_Mayham/03-old-picture-printed-on-black.jpg) | ![ghost](LCD_Mayham/04-ghost-on-a-grey-field.jpg) |
| Told to show black: the whole old screen printed bright | A grey field: the old screen still visible |

*The worst panel we measured (2026-11-24 13:33). The longer a picture stays up, the deeper it sinks in.*

---

## What we ruled out

We changed one thing at a time and measured the fade with the camera. Each line below changed nothing:

- The display controller's settings. We tried the common-electrode voltage (VCOM), how the panel alternates its
  drive polarity (dot or column inversion), a slower frame rate (39 Hz), and the drive voltage (VDV ±0.4 V).
- The bus timing and our firmware's start-up sequence. We even reverted to the panel's factory-trimmed values.
- The driver board and the host. The same symptoms showed up on different boards.

The **control screen** (the ST7735 module), on the same board and the same bus, lost **0.5 %** with no ghost. Two
ribbon panels on the **same** board behaved completely differently: 0.5 % versus 71 % in 10 minutes. **The
glass itself was the variable, not our electronics.**

---

## Our guess: the backlight was too much

What separated good panels from bad ones was **how much time they had spent on a board that drove the backlight
from 5 V**:

| Panel | History | Result |
|---|---|---|
| Five panels from one batch | used on 5 V-backlight boards | **all five failed** (user's count) |
| A panel from the same batch, never powered before | only ever on our modified board, backlight from **3.3 V** | **0 %** loss in 5 minutes, clean black afterwards |
| An older panel | a few hours on the 5 V board, then rested, then the 3.3 V board | 0.5–2 % |

Our hypothesis is that the rated backlight power, about a quarter of a watt, is too much for this panel. Our
guess at the mechanism is that heat from the backlight speeds up the ion drift that causes "image sticking" in
LCDs. **We did not measure temperature**, so this is a hypothesis, not a proven cause.

**What we changed:** the ribbon backlight now runs from **3.3 V** instead of 5 V, through the same 33 Ω resistor.
That leaves only a few tenths of a volt across the resistor, so the current is far lower. **The current itself
has not been measured.** The backlight still looks fine indoors and might be a little dim outdoors. This is in
the board design from the rev4 work on (DECISIONS.md, 2026-11-26).

**It helped, but it is not a cure.** We ran a never-used panel on the 3.3 V board overnight in 19 cycles of
pictures and rests. It never faded inside a 5-minute window, but a ghost still built up slowly over 7 hours.
That is **about ten times slower** than on 5 V, and it ends in the same place.

---

## Re-aligning the polarisation

An LCD pixel is a thin layer of liquid crystal between two electrodes. The controller swaps the voltage
polarity on every frame so that no net DC builds up. In a weak panel, charge collects anyway: the cell slowly
**polarises** toward the picture it has been showing. That leftover charge is the ghost.

**The fix is to give the charge a way to relax back to neutral.** We measured six ways to "wash" a panel after
the same 5-minute stress. In each, the screen spent 10 minutes in a different state:

| What the screen did for 10 minutes | Ghost left on black (lower is better) | Fresh picture's contrast afterwards |
|---|---|---|
| A. Backlight off, picture still driven | 30.6 | 29.6 |
| **B. Lit black screen** | **4.1** | **48.1** (the best) |
| C. Fully asleep (display off) | 4.1 | 39.9 |
| D. The negative of the picture | 18.6 | 36.2 |
| E. Lit white screen | 0.3 | 31.7, but a grey ghost (13.1) |
| F. Controller reset, then asleep | 4.0 | 42.9 |

**A lit black screen is the best wash.** The controller keeps alternating the drive as usual while every pixel
sits at the same level, so the stored charge drains away evenly. Switching only the backlight off does
nothing, because the picture is still being driven into the glass.

| | |
|---|---|
| ![stressed](LCD_Mayham/05-stress-5-min-faded.jpg) | ![after rest](LCD_Mayham/07-fresh-picture-after-10-min-rest.jpg) |
| After 5 minutes of a static picture | After 10 minutes of rest: full contrast, no ghost |

**Why "imperfect":**

- A short stress washes out completely. After 5 minutes of stress and 10 minutes of rest, the panel came back
  to **44.7 against its starting 45.0**.
- **A long stress does not.** After the 7-hour soak, one hour of rest still left the old picture legible, and
  fresh pictures were about **30 % less contrasty** than on the panel's first day.
- A **10-hour** rest did clear even the worst panel by eye.

So the rest keeps up with normal use, but it cannot undo days of abuse.

---

## Built into the screen blanking

The procedure runs automatically, **only on the ribbon panel**, which is the susceptible one. The code is in
`aac/app/panel.py`, and has run on the units since 2026-12-01.

1. After the sleep time with no key or knob use (default **5 minutes**, in the Settings menu), the screen
   enters **REST**: a black screen with the **backlight on** for **10 minutes**. This is wash B from the table.
2. Then it goes **DARK**: display off, controller asleep, backlight off.
3. Any key or turn of the knob wakes it. The rest wiped the screen, so it redraws everything.

The through-hole ST7735 module keeps the plain sleep, because it never needed the wash. The rest time can be
changed for tests with `CHORD_BRAILLE_REST_MIN`.

**Checked:** the unit's log shows the rest, the dark and the wake at the right times (RESULTS 2026-12-01 05:41).
**Still to do:** confirm with the camera that the panel really sits lit black for the 10 minutes, and keep
measuring panels over weeks, not hours.

---

## What to take from this

- If you use this panel, **do not run its backlight at the rated current.** Run it from 3.3 V or dimmer.
- **Never leave a static picture up for long.** Blank on idle, and blank with a lit black screen rather than by
  switching off the backlight.
- **Test a new panel before you trust it.** A 20-minute camera run (`docs/article/data.md`) separates a good
  panel from a bad one.
- The register settings people usually suggest (VCOM, inversion, frame rate) **did not help this panel at all.**

Sources: `RESULTS.md` 2026-11-22 23:20, 2026-11-24 00:10 → 21:10, 2026-11-25 (protocols, qualification,
overnight soak), 2026-12-01 05:40; `DECISIONS.md` 2026-11-26; `docs/article/data.md`. The overnight soak grids
(fig6, fig7) and the never-used panel's qualification (fig8) are in the project's Google Drive folder
`braille-device/panel-image-sticking-2026-11`.
