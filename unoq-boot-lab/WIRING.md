# Wiring the boot-lab rig — build sheet for the bench

Written 2026-10-07 for building the divider and the harness. Four wires from the
UNO Q to the Pico, plus the Pico's own USB cable to the PC. **The Pico only
listens.** It never drives the UNO Q and is never powered from it.

## Parts

| qty | part | note |
|---|---|---|
| 1 | Pico / any RP2040 or RP2350 board with CircuitPython | `pico/code.py` goes on it as `code.py` |
| 1 | 15 kΩ resistor | top of the divider (VBUS side) |
| 1 | 22 kΩ resistor | bottom of the divider (GND side) |
| 1 | USB-C pass-through breakout with a VBUS pad, or any way to tap VBUS at the UNO Q end of its cable | the timer's t0 |
| 4 | jumper wires | VBUS tap, D2, D3, GND |

## The divider

```
UNO Q VBUS (5 V) ──[ 15 kΩ ]──┬── Pico GP2
                              │
                           [ 22 kΩ ]
                              │
UNO Q GND ────────────────────┴── Pico GND
```

| VBUS | GP2 | |
|---|---|---|
| 5.00 V | 2.97 V | nominal |
| 5.25 V | 3.12 V | USB maximum, still under the Pico's 3.3 V |
| 3.4 V | 2.0 V | where the Pico input first reads HIGH |

Divider current is about 135 µA, so 1/8 W parts and any tolerance are fine.

**If 15k/22k are not in the drawer**, any pair with a bottom/top ratio near
1.5 works: 10k/15k (3.0 V at 5 V), 4.7k/6.8k (2.96 V), 1k/1.5k (3.0 V, draws
2 mA). Keep the bottom resistor the larger of the two, and keep GP2 under
3.3 V at 5.25 V in.

## The four connections

| Pico | UNO Q | signal | what it times |
|---|---|---|---|
| GP2 | VBUS, through the divider | 5 V → 3 V | **t0**, power applied |
| GP3 | D2 (PB3) | 3.3 V, direct | first statement in `setup()` |
| GP4 | D3 (PB0) | 3.3 V, direct | mirror of pin 67, the Linux-ready line |
| GND | GND | — | common reference, **required** |

- D2 and D3 are 3.3 V logic from the STM32U585. No level shifting, no series
  resistor needed.
- The Pico sets internal pull-downs on GP2, GP3 and GP4, so an unpowered UNO Q
  reads LOW on all three and the timer re-arms correctly between cable pulls.
- The Pico stays plugged into the PC the whole time; the UNO Q's USB-C is what
  gets pulled and replugged per run.

## Where to tap VBUS

**Preferred:** the VBUS pad of a USB-C pass-through breakout placed between the
cable and the UNO Q. That is the moment the board gets power, with no board
circuitry in between.

**Second choice:** the UNO Q header's 5 V pin. It is probably the same rail, but
that is unverified. If using it, check with a meter that it rises at the same
instant the cable is plugged in rather than after an internal power path; any
delay there shifts t0 and makes every number read small.

## Checks before the first run

1. UNO Q unplugged: GP2 node reads 0 V. Pico serial prints `{"event": "ready"}`.
2. UNO Q plugged in: GP2 node reads about 3.0 V. Pico prints one JSON line
   after the run completes or times out (180 s).
3. `stm_high_at_t0: true` in that line means D2 is floating or back-powered.
   Fix the wiring before trusting any run.
4. **Pin 67 polarity** (first run only). The probe sketch assumes the
   Linux-ready line goes HIGH. Confirm by printing `digitalRead(67)` over
   `Serial` before and after Linux is up (`arduino-app-cli monitor` on the
   board), and set `LINUX_READY_LEVEL` in the sketch to match.

## Bench status, 2026-10-07 (from the braille-q session)

Verified before any wiring: the board's core 0.90.0 has Startup mode =
Immediate; the probe sketch compiles on the board in Immediate and
Wait-for-Linux modes (after installing Arduino_RouterBridge, which the core
requires); pin 67 is PG13 "Internal SPI RDY" in the variant; Linux's own
systemd-analyze reports 23.2 s, and its ready line to the STM32 goes high at
about 15.4 s on the kernel clock. The external timer is what turns those into
a number from power-on. Not on the bench: a Pico, the wiring above, and a
switchable hub (none, so cable pulls are by hand). Full record in
braille-q/RESULTS.md.

## Then

```bash
cd /home/trex/claude/unoQ/chord_braille/unoq-boot-lab
python3 host/bootlab.py --label immediate-dynamic --runs 10 --ssh arduino@10.42.0.119
```

No switchable hub on the bench, so omit `--uhubctl`; the runner prompts for
each unplug and replug. Results in `results/boots.csv`.
