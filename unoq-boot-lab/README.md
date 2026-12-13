# unoq-boot-lab

**Goal:** the fastest measured path from power-on to the UNO Q's STM32 running user code,
and to Linux being usable, published with method and raw data.
Feeds AU 2027 (instant tier for the Talker / braille device) and stands alone as a publication.

Drive: `claude/unoq-boot-lab` · Linux bench machine mirrors it with `host/sync.sh` (rclone).
Read cold: a fresh session should be able to start here.

---

## Why this is worth publishing

The only public number is one community logic-analyser run: **43.06 s** to first STM32
instruction, **46.37 s** to Linux (Arduino forum, Adafruit blog Jan 2026). Since then the
Arduino Zephyr core added **Tools → Startup mode → Immediate** (commit `8119c2b`): the loader
skips the boot animation and starts the sketch directly, and Linux status is readable on
**G13 (Arduino pin 67)**. Nobody has published a scoped Immediate-mode number.
The STM32 drives the LED-matrix boot animation from plug-in, so it is almost certainly alive
early; the 43 s is likely the default *wait-for-Linux* hold, not silicon.

If that is right: every UNO Q entrant has an instant MCU tier they don't know about.

## The rig

```
host Linux PC ──USB── Pico/RP2350 (CircuitPython timer, pico/code.py)
      │                    GP2 ◄── VBUS of UNO Q via 15k / 22k divider   (t0)
      │                    GP3 ◄── UNO Q D2  (first statement in setup)  (t_stm)
      │                    GP4 ◄── UNO Q D3  (mirror of G13 Linux-ready) (t_linux)
      │                    GND ─── UNO Q GND
      └──USB hub port (uhubctl) ── USB-C pass-through breakout ── UNO Q
```

- t0 is VBUS at the UNO Q, measured by the Pico, so it does not matter how power is
  switched: uhubctl, relay, or hand-unplugging all give exact timing.
- Pico inputs only, pull-downs on; it never drives the UNO Q.
- Resolution: CircuitPython poll loop, tens of µs. Irrelevant against seconds.
- Cross-check: `--ssh` adds time-to-SSH from the host clock (coarse, includes network).

**Verify before wiring:** UNO Q header logic level is 3.3 V (STM32U585) — confirm on the
datasheet. Divider: 5.25 V × 22/37 = 3.12 V max on GP2.

## Test matrix

Same image, same SD/eMMC state, ≥10 runs per cell, label every run.

| label | Startup mode | Link mode | expect |
|---|---|---|---|
| `default-dynamic` | default (wait) | dynamic | reproduce ~43 s / ~46 s |
| `default-static` | default | static (prelinked) | |
| `immediate-dynamic` | **Immediate** | dynamic | the headline |
| `immediate-static` | **Immediate** | static | possibly fastest |

Then, holding the fastest MCU config fixed:

| phase | what changes | measure |
|---|---|---|
| **2. Linux trim** | one change per label (`trim-01`…): wait-online off, unused units, `quiet loglevel=3`, drop serial console, no fsck, lazy app imports | linux_ms, ssh_ms, `systemd-analyze critical-chain` |
| **3. Suspend/resume** | wake latency from suspend (currently *assumed* ~2 s) | resume to SSH |
| **4. Bare metal** | STM32 firmware without the Arduino loader (Zephyr/SWD), if Immediate leaves a gap | stm_ms |

Firmware floor (PBL → XBL → ABL) is Qualcomm's and is not ours to cut. Record it, don't fight it.

## Procedure

1. Pico: copy `pico/code.py` to CIRCUITPY. It prints `{"event": "ready"}`.
2. UNO Q: open `sketch/boot_probe`, set Startup/Link mode for the cell, upload.
   First time only: print `digitalRead(67)` during and after boot to confirm G13 polarity,
   set `LINUX_READY_LEVEL`.
3. Host:
   ```
   pip install pyserial
   python3 host/bootlab.py --label immediate-dynamic --runs 10 \
       --uhubctl "-l 1-1 -p 2" --ssh arduino@unoq.local
   host/sync.sh push
   ```
   `sudo uhubctl` with no args lists hubs that support per-port power. No switching hub →
   omit `--uhubctl` and it prompts you to replug.
4. Results land in `results/boots.csv` (one row per run) and `results/<label>/` (systemd logs).

## Watch for

- `stm_high_at_t0 = true` → D2 back-powered or floating; fix wiring before trusting data.
- `vbus_dropped` → brown-out or a flaky hub; discard the run.
- What "first statement in setup()" excludes: Zephyr kernel init before it. That is fine —
  user-visible latency is the number that matters — but say so in the write-up.
- G13 is the loader's notion of "Linux ready", not "app ready". ssh_ms and app-ready are separate.

## Publishing

Hackster / hackaday.io project, a reply on the Arduino forum 43-second thread, maker.io,
YouTube. Lead with the matrix table and the raw CSV. Same rule as the gaze work:
never quote one configuration against another without labels.

## Layout

```
sketch/boot_probe/   UNO Q sketch: D2 marker, D3 = G13 mirror
pico/code.py         timer
host/bootlab.py      power-cycle + log runner
host/sync.sh         rclone push|pull with Drive
results/             boots.csv + per-label logs (created on first run)
```

---

## Bench status — 2026-10-07 (braille-q session)

Mirrored from Drive by hand (the `gdrive:` rclone remote is not configured on
the bench; `rclone config` is interactive and was not run). Verified against the
board and this bench before any wiring; the full record with numbers is in
`braille-q/RESULTS.md` under 2026-10-07.

**Verified:**
- Core `arduino:zephyr` 0.90.0 on the board exposes **Startup mode = Immediate**
  (`wait_linux_boot=no`) and **Link mode = static**. Both matrix axes build.
- Pin 67 is **PG13, "Internal SPI RDY"** in the variant. `LINUX_READY_LEVEL`
  polarity still must be printed on the first run.
- The sketch compiles on the board in all three tried configurations after
  `arduino-cli lib install Arduino_RouterBridge` (the core refuses to build
  without it). Artifacts: `~/unoq-boot-lab/build/<cfg>/*-zsk.bin` on the board.
  Static link is a third the size of dynamic.
- `systemd-analyze` on the current image reports **23.2 s** to userspace done.
  That is a floor on Linux-ready, not the number — it cannot see the Qualcomm
  firmware stages. The Pico measures the rest.

**Not available on this bench — the experiment waits on these:**
- A **Pico / RP2350 running CircuitPython** on this PC's USB. None attached. The
  sibling project's RP2350 is the deployed breath/HID board; use a spare if one
  exists.
- **Wiring:** GP2 ← UNO Q VBUS through 15k/22k, GP3 ← D2 (PB3), GP4 ← D3
  (PB0), GND–GND. UNO Q header is 3.3 V (STM32U585), Pico inputs only.
- **Power cycling is a manual cable pull.** `uhubctl` found no switchable hub
  on this PC, and the UNO Q is powered from its *own* hub anyway. Run
  `bootlab.py` without `--uhubctl`; it prompts per run.
- `--ssh arduino@10.42.0.119` rather than `unoq.local` (the address changes
  between boots; `chord_braille/hil` hunts it by hostname).

**Flashing** is done *on the board*, not from the bench — see `host/flash.sh`
once it exists, or the recipe in `chord_braille/RESTART.md`.
