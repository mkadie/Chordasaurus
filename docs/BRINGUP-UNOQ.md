# UNO Q software bring-up — stage 1: monitor + USB keyboard, Piper TTS (2026-10-30)

Goal: the **hs10k configuration** (the "10,000 phrases you need for high school"
tree, ordered-hold selection) running on our one UNO Q, speaking through Piper,
before the boards arrive. A USB keyboard stands in for the keys, a monitor for the
TFT. Nothing here touches the STM32 or the App Lab setup, so the board stays
recoverable with the stock image.

## What exists now

| piece | file | status |
|---|---|---|
| Ordered-hold selector (runtime for the library trees) | `aac/library/selector.py` | **new**, 9 tests |
| Device logic: modes, thumbs, compose, lists, braille, menu | `aac/app/device.py` | **new**, tests in `tests/test_app.py` |
| Monitor + keyboard front end (pygame) | `aac/app/main.py` | **new**, scripted headless run checked |
| Speech: Piper HTTP client, WAV cache, espeak-ng fallback | `aac/app/speech.py` | **new**, tested against a fake Piper server |
| Config | `aac/app/configs/hs10k.json` | **new** |
| Pre-synthesis + Piper benchmark | `bin/precache` | **new** |
| Synthetic 10 000-node load-test tree | `aac/library/make_stress.py` | **new** (not content) |
| Install | `setup/unoq/install.sh`, `chord-braille-piper.service` | **new**, not yet run on the board |
| Library trees, compose, braille (UEB via liblouis) | `aac/library`, `aac/compose`, `aac/braille` | existing |

Verified so far (x86, Python 3.13): all 46 tests pass, including the braille
round trips with liblouis 3.29. **Not yet verified:** a real Piper voice (the
voice download was blocked from the build machine) and anything on the UNO Q itself.

## The 10k in "hs10k" — where the content stands

- Base layer = `hs-words` (8 shelves: People, Actions, Describing, Little words,
  School, Things and places, Time, Interests). **1 790 nodes today**, depth ≤ 4.
- Capacity of a no-reuse tree: 2 080 at depth ≤ 4, **8 800 at depth ≤ 5**,
  28 960 at depth ≤ 6. So 10 000 in one tree needs depth 6 on some branches
  (or ~1 200 entries in the thumb lists). The tree grows in place: appended
  children never move a learned path (tested in `test_library.py`).
- Until the real list is written, `make_stress.py` builds a synthetic tree of
  exactly 10 000 nodes (8 / 56 / 336 / 1 680 / 6 720 / 1 200 by depth) with
  phrase-length text, to measure Piper time, cache size and UI speed at full size.
- The same tree can feed the T-Rex Talker as recorded clips; one source, two devices.

## Gestures (bring-up assignment, all in the config)

| input | does |
|---|---|
| dots held in sequence, release all | select (hs-words → compose buffer; Core phrases → spoken at once) |
| lift the last key, keep the rest held (> release window) | step back a level; lift-and-press = change last choice |
| thumb during a sequence | cancel |
| left thumb tap / right thumb tap / both | backspace / say the buffer (empty: repeat) / clear |
| left thumb + 1, 2, 6, 8 | Phrases (saved, alphabetical), Core phrases, Math, AU 2027 booth; left + 7 closes |
| right thumb + 1 4 2 5 3 7 8 | repeat, stop, louder, quieter, save buffer, help, braille mode |
| encoder (Up/Down/Enter) | menu: library, braille, release window ±25 ms, stop |
| 2+ parts in the buffer, right thumb | then 1 Say · 4 Save · 2 Both |

Keyboard: `A S D F | J K L ;` = dots 7 3 2 1 | 4 5 6 8, Space = left thumb, Right Alt = right
thumb (V / N also work), F1/F2 library/braille, F11 fullscreen, F12 screenshot, Ctrl+Q quit.

**Release window (default 150 ms)** is the one new parameter: all keys up within it
commits the full path, even if the last key came up first; a slower lift is an
undo. Every key edge and commit (with first-press-to-commit time) is logged to
`~/.local/share/chord_braille/events-YYYYMMDD.csv`, so the window and the
hold-vs-tap time model in ENCODINGS.md get measured, not argued.

## Hardware for stage 1

- UNO Q (which RAM variant do we have? Arduino recommends the 4 GB board for desktop use).
- **USB-C hub with PD pass-through + HDMI + USB-A**, and a 5 V / 3 A (or larger PD) supply.
- **NKRO keyboard.** Depth 5 holds 5 keys; many cheap keyboards drop or ghost keys past 3–6.
  The key tiles light for every key the app receives: a tile that stays dark while held = keyboard limit.
- **Audio:** the UNO Q has no audio out of its own until our board (PM4125 line-out → PAM8302A).
  Use a USB audio adapter (USB Audio Class works under ALSA) + powered speaker, or HDMI audio if the hub passes it.

## What the first run on the real board changed (2026-11-16, RESULTS.md)

- **Reach it:** `uno-q.local` on the LAN; first-boot SSH has no host keys → `ssh-keygen -A` as root
  (the stock image gives adb on TCP 5555 a root shell; the core's own adb is at
  `~/.arduino15/packages/arduino/tools/adb/*/adb`). Governor over that root shell, since `./hil perf`
  cannot answer a sudo prompt.
- **Install without a terminal:** do the apt line and `loginctl enable-linger` as root first, then
  `./hil run 'SUDO=: setup/unoq/install.sh --stress'`.
- **It is the 2 GB unit.** Enough without a desktop session; see RESULTS for the four snapshots.
- **Piper RTF 0.54 (medium)** on performance; the low voice was *slower* (0.72). Fill the hs10k cache on
  the board (~20 min) or copy it from the Ventuno Q; the stress cache does not fit the disk.
- **App Lab:** run `arduino-cli lib update-index` once (the image's index predates Arduino_RouterBridge);
  the app icon must be a single emoji App Lab accepts (⠿ is not). The Python side runs in a container
  on a Docker bridge network — the relay addresses the host via its default gateway and the desktop
  replies to the sender (`app/chord-braille/python/relay_net.py`), nothing to configure.
- **Audio from the PM4125 line-out does not play yet** (UCM `Arduino-Imola.conf` says LineOut is TODO;
  EIO on write after enabling it). Stage 1 on this board is silent until that or a USB audio adapter.

## Audio watchdog (root unit) — what it watches, how to force a test

`setup/unoq/chord-braille-audio-watchdog.service` runs `setup/unoq/audio-watchdog.sh` as root
from boot (installed by `root.sh` / `install.sh`). Two measured failures, one recovery:

| failure | measured | detection | recovery |
|---|---|---|---|
| sound card never registers at boot (1 boot in 8) | RESULTS 2026-11-19 | `ArduinoImola` absent from `/proc/asound/cards` 8 s after the ADSP is up | ADSP remoteproc stop/start, wait for the card |
| playback stream frozen (second PCM opened while the service held `hw:,0`) | RESULTS 2026-11-21 08:06 | `/proc/asound/ArduinoImola*/pcm0p/sub0/status` says `state: RUNNING` but `hw_ptr` is unchanged across two 3 s polls, on two consecutive polls (≥ 6 s); or a kernel line `q6adm … DSP returned error` not followed by an advancing stream within 4 polls | **controlled reboot** (`systemctl reboot`; back speaking ~35 s later). The in-place ADSP stop/start **reset the board** when tried with the card bound (RESULTS 2026-11-22 17:49) and is kept only behind `CHORD_BRAILLE_AUDIO_RECOVERY=adsp` |

A healthy stream moves 132 300 frames per 3 s poll (44.1 kHz). `appl_ptr − hw_ptr` equals the buffer
size even when healthy, so it is **not** a marker. `closed` / PAUSED / XRUN are "idle" and never trigger.
In the experimental `adsp` mode attempts are bounded by `CHORD_BRAILLE_AUDIO_ATTEMPTS` (default 2) per
incident; after that the unit exits 1 and systemd retries 60 s later with a fresh count. The default
reboot mode cannot loop: the boot check never reboots, and the runtime trigger needs a stream that ran
and then stalled.

```bash
journalctl -u chord-braille-audio-watchdog -f            # one line per step
setup/unoq/audio-watchdog.sh --probe                     # read-only: live verdict (any user)
sudo touch /run/chord-braille-audio-recover              # force one recovery = REBOOTS the board (default policy)
journalctl -b -1 -u chord-braille-audio-watchdog         # the previous boot's story after a forced run
pytest tests/test_audio_watchdog.py -q                   # the decision logic on saved status files
```

Never open a second PCM on the card while the service runs (`bin/say-inject` or stop the service and
use `aplay`); the watchdog is the safety net, not permission.

## Steps

1. **First boot**: setup wizard (password for user `arduino`), Wi-Fi, desktop on the monitor.
   No picture through the hub? Known issue: the monitor's preferred mode is picked and gives no
   signal. Workaround from the Arduino forum: force 1920×1080 on DP-1 with `xrandr` after LightDM
   starts (systemd oneshot) — see the source link below.
2. **Link from the dev machine** with the existing HIL driver (RESTART.md, "Getting the board
   talking again"): `./hil init arduino <ip>`, `./hil check`, `./hil perf`. The board's IP changes
   between boots; `hil` finds it by hostname.
3. **Push the tree**: `./hil push` (→ `~/chord_braille` on the board; the sibling project uses its own dir).
4. `./hil shell`, then `cd ~/chord_braille && setup/unoq/install.sh --stress` (interactive, because `sudo` asks for the password) — apt packages, venv with `piper-tts[http]==1.8.0`
   (aarch64 wheel), voices `en_US-lessac-medium` and `-low`, library builds, the Piper user service on
   127.0.0.1:5057 (linger, so it runs at boot; loopback only, so it is not a network dependency),
   a desktop launcher, then the tests. Needs WiFi once for apt/pip/voice download (development only).
   **Disk:** root is 10 GB and shared with unoq-gaze-spike — check `./hil raw 'df -h /'` first; the
   full 10k cache is roughly 0.5 GB at 22 kHz.
5. **Audio check**: `aplay -l`; `speaker-test -c1 -t wav -D plughw:<card>`; if the USB card is not the
   default, set it in `~/.asoundrc` (`defaults.pcm.card N` / `defaults.ctl.card N`).
6. **Piper benchmark** (after `./hil perf` — timing on `schedutil` is void): `bin/precache --limit 50`
   prints the real-time factor; report percentiles from the events log, not means. Repeat with
   `"voice": "en_US-lessac-low"` in the config. Then fill the cache: `bin/precache -j 2`
   (2 068 unique texts for hs10k). The cache can also be filled on a Linux PC with the same voice and
   copied to `~/.cache/chord_braille/tts/<voice>/`.
7. **Run**: launcher, or `~/.local/share/chord_braille/venv/bin/python aac/app/main.py`.

## Numbers to record (first board measurements)

| measure | how |
|---|---|
| Piper RTF, medium vs low | `bin/precache --limit 50` per voice |
| Commit → sound, cached vs live | events CSV commit time vs ear/scope; status bar shows live synthesis seconds |
| Cache size and fill time at 10k | `bin/precache --trees stress-10k -j 2` |
| RAM with app + Piper running | `free -h`, `ps -o rss -C python3` |
| Release spread per user (window tuning) | events CSV |
| Keyboard rollover | hold 1-2-3-4-5-6-7-8 and watch the tiles |

## Next stages

1. **Keys from the STM32 over Bridge** (App Lab): the sketch sends key edges with millisecond
   timestamps; the Python side feeds `Device.key()`; the keyboard stays as a second input.
   In an App Lab container, Piper stays a host service (reachable at 172.17.0.1).
2. **Our boards**: audio through PM4125 line-out → PAM8302A, `tts_eq.py` (DR-003) applied once at
   cache time so cached phrases are already equalised; TFT driven by the STM32.
3. **Autostart / kiosk** and boot-to-ready time (boot lab).
4. **Content**: grow `hs-words` toward 10 000 (depth 5, some depth 6); voice and icon pass.

## Licences to check before shipping

- `piper-tts` is GPL-3.0-or-later; it runs as its own process and nothing here imports it.
- Each Piper voice has its own model card and dataset licence; check the chosen voice's terms
  before any sold unit.

Sources: Arduino forum, UNO Q USB-C DP alt-mode no-signal workaround
(forum.arduino.cc/t/…/1449858); Arduino forum, audio output on UNO Q (forum.arduino.cc/t/…/1424680);
piper-tts 1.8.0 wheel metadata (OHF-Voice/piper1-gpl).
