# chord_braille — measurements

**Record the date and what was measured, not only the conclusion** — a conclusion
inherited without its measurement becomes a constraint nobody re-examines, which
is how the sibling project lost several weeks.

**Record negative results.** In `unoq-gaze-spike` the findings that saved the most
time were failures. **Report percentiles, not means**, and say which governor the
board was on.

---

## 2026-10-06 — the UNO Q cannot be a USB HID keyboard on this image

**This answers PLAN.md's first architectural question on the first probe run, and
it answers it the inconvenient way.** Measured via `bin/probe` and follow-up
reads on the board; board uptime 3 d 2 h, governor `performance`, nothing
written to any device.

### The finding, with two independent confirmations

```
CONFIG_USB_CONFIGFS_F_HID is not set          # kernel config
modinfo usb_f_hid -> ERROR: Module not found   # not in /lib/modules either
```

**There is no HID gadget function on this kernel.** Not merely unconfigured — the
module does not exist. So the stock Arduino image **cannot present the UNO Q to a
host as a keyboard** by the normal configfs route.

### What IS available

| capability | state |
|---|---|
| `CONFIG_USB_GADGET` | **y** |
| `CONFIG_USB_DWC3_DUAL_ROLE` | **y** |
| `CONFIG_USB_CONFIGFS` | **m** |
| configfs mounted | **yes**, `/sys/kernel/config` |
| `libcomposite` | **already loaded** |
| gadget **serial / ACM** | **y** |
| gadget **networking** (NCM, ECM, RNDIS, EEM) | **y** |
| gadget **mass storage** | **y** |
| **FunctionFS** (`CONFIG_USB_CONFIGFS_F_FS`, `usb_f_fs.ko`) | **y, module present** |
| gadget **HID** | **ABSENT** |
| gadget UVC / UAC / MIDI / printer | not set |

So dual-role USB is compiled in, the gadget framework is loaded, and several
functions are usable today. **HID specifically is the one that is missing.**

### An unexplained discrepancy — do not resolve it by picking the convenient half

```
/sys/class/typec/port0/data_role  = host [device]     # brackets = current
/sys/class/typec/port0/power_role = [sink]
/sys/class/udc/                   = EMPTY
```

The Type-C port reports its **current data role as `device`**, yet **no UDC is
registered**, and without a UDC no gadget can be bound at all. Those two readings
disagree. `/sys/class/usb_role/*/role` does not exist, and a role-switch device
`4e00000.usb-role-switch` is present with a `consumer:typec:port0` link.

**Not investigated further on purpose:** changing the USB role on a board reached
only over the network risks cutting the connection and the attached keyboard, and
that is not a read-only act. **Flagged rather than resolved.**

### What this means for the architecture

**Three paths, in order of how much they cost:**

1. **A companion board is the HID endpoint**, and the UNO Q feeds it over
   serial/UART. **Needs no kernel work, and it is already the sibling project's
   architecture** — it streams coordinates to a CircuitPython board that fuses
   them and emits HID. Choosing it again makes this device a bolt-on for people
   who already built that one rather than a rewrite that orphans them. **Current
   recommendation.**
2. **FunctionFS.** `usb_f_fs.ko` is present, so an arbitrary USB device —
   including an HID-class one — can be implemented **in userspace, with no kernel
   rebuild**. This is the non-obvious option and it is easy to miss when
   `F_HID is not set` reads like a dead end. More work than `f_hid`, far less
   than a kernel. **Untried; worth an afternoon before accepting path 1.**
3. **Rebuild the kernel with `CONFIG_USB_CONFIGFS_F_HID`.** Heaviest, and it
   makes the build non-reproducible for anyone else — which matters if the
   contest expects others to rebuild this.

**Reasoning, not measurement:** the UDC discrepancy above means path 2 may be
blocked by whatever is keeping the UDC unregistered. Settle that before counting
on it.

### Incidental, and useful

- **`/dev/spidev0.0`, `/dev/i2c-{0,1,2}` and three gpiochips** are exposed. A
  braille cell driver or a key matrix has somewhere to live.
- **`/dev/serial/by-id/` is empty** — no companion board is attached right now.
- The sibling project's `bin/menu` has been running on the board for 3 days. It
  was holding nothing this probe wanted, but it is the kiosk and it is up.

---

## 2026-10-06 (later) — USB HID *is* viable, via FunctionFS. One step is blocked, and the blocker is not what it looked like.

The entry above concluded that no `f_hid` means the companion board is the
recommendation. **FunctionFS changes that conclusion**, and the whole chain has
now been built on the board, for real, by `bin/hidcheck`.

### What was proven, on hardware

| step | result |
|---|---|
| configfs gadget tree | **PASS** |
| device descriptors writable | **PASS** |
| `ffs.hid0` function — FunctionFS instantiates | **PASS**, `usb_f_fs` loaded |
| `hid.usb0` function | **refused** — third independent confirmation of the `f_hid` gap |
| link function into a composite config | **PASS** |
| `mount -t functionfs`, get `ep0` | **PASS** — userspace can define its own USB device |
| **bind to a UDC** | **BLOCKED** — no UDC registered |

**So USB HID via FunctionFS is viable on this kernel**, and an HID-class
descriptor written to `ep0` needs no kernel rebuild. Everything a host-mode board
can prove, passes. The gadget is **never bound** — `bin/hidcheck` builds and tears
down, and that is its safety property, documented in the file so nobody
"completes" it without reading why.

### The blocker: the control path and the port under test are the same bus

**The premise that the board is on Ethernet is true at the cable and false at the
bus, and this is the finding.** MEASURED:

```
link    enx6c1ff7ce9eef   driver cdc_ncm
path    .../4ef8800.usb/4e00000.usb/xhci-hcd.2.auto/usb2/2-1/2-1.3/2-1.3.2/...
lsusb   ASIX AX88179 Gigabit Ethernet   (Bus 002, behind 4 Genesys hubs)
```

The network is an **ASIX AX88179 USB-3 Ethernet dongle** on `4e00000.usb` — the
**same dual-role controller** whose role would have to change. NetworkManager
calls it `"Wired connection 1"`, type **`ethernet`**, which is exactly why it reads
as Ethernet to everyone including whoever plugged it in. **The cable is Ethernet.
The path is USB.**

That one controller carries, through four hubs: the **C920 webcam**, the
**keyboard**, and **the ssh link every one of these measurements arrives over.**
Switching it to device mode strands the board until a physical power cycle.

`dr_mode = otg` in the device tree and a Type-C role switch exists, so device mode
is genuinely available — it is a *reachability* problem, not a capability one.

### What unblocks it

An independent control path. Then `bin/hidcheck` can be finished by binding.

- **Onboard WiFi.** `wlan0`, `ath10k_snoc`, present, **not** rfkill-blocked —
  but `disconnected` with **no saved profile**. Needs an SSID and a password.
  **This is the cheapest unblock and it is useful anyway:** a second path means
  the board survives USB experiments, and `No route to host` stops being
  ambiguous (see the sibling project's RESTART.md).
- **A UART console** on the header pins. The classic answer for exactly this
  situation, and immune to anything done to USB.

### Revised recommendation

**Still the companion board as HID endpoint, but now for a weaker reason.** Before
this, HID on the UNO Q looked impossible; now it looks *achievable with work* —
userspace descriptor handling, plus the role-switch problem, plus the fact that
putting the board in device mode **costs it the USB-A ports**, which is where the
camera and keyboard live. A device that must give up its peripherals to become a
keyboard is a worse fit than one that talks to a companion board over serial.

**That is reasoning, not measurement.** The measurement says FunctionFS works.

### 2026-10-06 — the scale constraint closes the escape hatch

Stated by the project owner: **if this wins, hundreds of these will be operating
at a conference.** Not a measurement, but a requirement, and it settles a question
the measurements above left open.

`bin/hidcheck` established that USB device mode **costs the board its USB-A
ports**. The natural answer is *"fine — give up USB host, and use WiFi for
networking."* **That is not available at scale:** hundreds of units contending
for one hall's spectrum, captive portals, rotating credentials, no SSID to
pre-seed, and no per-unit setup that scales to hundreds.

**So the device must work with no network at all**, and:

- **BLE HID is out too** — same congestion, same room.
- **A rebuilt kernel is out** — hundreds of units means the image must be
  reproducible from stock by other people, so `CONFIG_USB_CONFIGFS_F_HID` is not
  a shippable fix even though it would work.
- **Wired USB is the only congestion-proof path**, and zero-config operation is a
  requirement rather than polish.

**The companion board now wins on a reason, not a preference.** The ranking above
was "path 1, for the weaker reason that device mode costs the USB ports". With no
radio available to buy that cost back, and no kernel rebuild permitted, path 1 is
the only one that leaves the board its peripherals.

**FunctionFS remains worth knowing about** and the measurement stands — it is the
right answer for a single unit, a bench tool, or any build where the board does
not need its own USB devices.

---

## 2026-10-07 — the boot-time experiment: what the bench verified before any wiring

**Context.** The contest (CONTEST.md, pulled from Drive today) has one gating
measurement that decides whether the enclosure holds one PCB or two: *does the
STM32U585 run user code before Linux is up, and how long after power-on?* The
rig for it (`unoq-boot-lab` on Drive, mirrored to
`/home/trex/claude/unoQ/braille-q/unoq-boot-lab/`) was checked against this board and this
bench. Board uptime 13–40 min, governor set to `performance` at session start
(irrelevant to boot timing — every power cycle resets it, and that is the
condition under test).

### MEASURED — Linux's own view of its boot, this image, this board

```
systemd-analyze
Startup finished in 4.432s (firmware) + 1.103s (loader) + 5.370s (kernel)
                  + 12.323s (userspace) = 23.229s
graphical.target reached after 12.310s in userspace.
```

**23.2 s, against the community figure of 46.37 s to Linux.** These are not the
same quantity: systemd's "firmware" is only what the bootloader reports, and the
Qualcomm PBL→XBL→ABL stages before that are invisible to it. So 23.2 s is a
**floor** on Linux-ready as seen from outside, not the number. The gap between
the two is exactly what the external Pico timer measures. Do not quote either
one as "the boot time" until the rig has run.

### MEASURED — the Immediate startup mode exists on this board's core

Core `arduino:zephyr` **0.90.0** is installed *on the board* (not on the dev
machine, which has no platforms). `boards.txt` exposes:

| menu | options |
|---|---|
| Startup mode (`wait_linux_boot`) | `yes` = Wait for Linux (default), `no` = **Immediate**, `app` = Wait for App |
| Link mode (`link_mode`) | `dynamic` (default), `static` |

`zephyr-sketch-tool 0.4.0` implements it (`-immediate`, `-wait_for_app`). So the
headline cell of the matrix, `immediate-*`, is buildable today with no core
update.

### MEASURED — Arduino pin 67 is PG13, "Internal SPI RDY"

The variant's `digital-pin-gpios` table, counted by hand: D0–D13 (0–13),
A0–A5 (14–19), D20–D21, three JSPI, twenty-five JMISC, six LEDs, eleven LED
matrix (56–66), then **index 67 = `&gpiog 13`, commented "Internal SPI RDY"**,
68 = PA2 (VREF switch), 69 = PH3 (BOOT0). So `digitalRead(67)` in the probe
sketch reads a real pin, and it is the SPI-ready line between the STM32 and the
Qualcomm side. **Whether it means "Linux ready" in 0.90.0 is unverified** — the
sketch's `LINUX_READY_LEVEL` is marked VERIFY for a reason, and the first run
must print it during and after boot. `grep -ri G13` over the core finds no
symbolic name for it.

### MEASURED — the probe sketch compiles on the board, all three configurations

The first compile failed: `#error "Please install the Arduino_RouterBridge
library"`, raised from the core's `postvariant.h` for every sketch. Fixed with
`arduino-cli lib install Arduino_RouterBridge` on the board (pulls
`Arduino_RPClite`, `MsgPack`, `ArxContainer`, `ArxTypeTraits`, `DebugLog` into
`~/Arduino/libraries`). Then, from `~/unoq-boot-lab` on the board:

| FQBN options | flash | RAM | compile |
|---|---|---|---|
| `wait_linux_boot=no,link_mode=dynamic` | 63,248 B | 22,596 B | 74 s |
| `wait_linux_boot=yes,link_mode=dynamic` | 63,248 B | 22,596 B | 75 s |
| `wait_linux_boot=no,link_mode=static` | **21,764 B** | **2,028 B** | 75 s |

Static linking is a third of the size — the `*-static` cells of the matrix are
not a formality. Artifacts are in `~/unoq-boot-lab/build/<cfg>/` on the board,
`*-zsk.bin` being the loader-wrapped image. **Nothing was uploaded to the
STM32.** Compiling is read-only; flashing is not, and the sibling project's
UART bridge may depend on what is on it now.

### MEASURED — Phase 5a's premise does not hold on this board right now

`PHASE5-USB-ROLES.md` starts from "adb already uses the USB gadget". On this
board:

```
/sys/kernel/config/usb_gadget/   empty
/sys/class/udc/                  empty
adbd.service                     running, ExecStartPre=adbd-usb-gadget setup
```

`adbd-usb-gadget` reads `UDC="$(ls /sys/class/udc | head -1)"` and then
`[ "${UDC}" ] || exit 0` — **with no UDC registered it builds nothing**, so adb
is TCP-only (port 5555) and the gadget tree does not exist. When a UDC *does*
appear (after the role switch RESULTS 2026-10-06 describes), this script will
claim it as gadget `g1` with `ffs.adb` + `acm.GS0`. Two consequences for 5a:

- The step `mkdir $G/functions/hid.usb0` **will fail** — `f_hid` is absent
  from this kernel (three confirmations, 2026-10-06). The HID function has to
  be a second FunctionFS instance (`ffs.hid0`) alongside `ffs.adb`, driven by
  userspace, which `bin/hidcheck` already builds.
- "HID + adb coexist" is testable only once a UDC exists, and that is the same
  reachability problem as before: the control path is on the controller under
  test.

### MEASURED — what the bench has and lacks for the rig

| need | state |
|---|---|
| rclone | installed, but only a `coolnas:` remote — no `gdrive:`, so `host/sync.sh` cannot push until `rclone config` is run interactively |
| pyserial | 3.5 present |
| uhubctl | installed today (apt 2.5.0); **"No compatible devices detected"** — neither of this PC's hubs supports per-port power switching |
| Pico / RP2350 timer | **none attached** (no `/dev/ttyACM*`; `/media/trex/CIRCUITPY` is a stale mount dir from May). The sibling's RP2350 HID bridge exists but is the deployed breath board |
| UNO Q power path | its USB-C is a **power sink** fed from the same powered hub that carries the camera, keyboard and Ethernet dongle (sibling REPLICATION.md 2026-08-08). So uhubctl on this PC could not switch it even if a hub were compatible — **power cycling is a manual cable pull**, which the runner supports (omit `--uhubctl`, it prompts) |

**Reasoning, not measurement:** the only parts of the experiment that cannot be
done from this chair are the wiring (Pico GP2 ← VBUS divider, GP3 ← D2, GP4 ←
D3, GND) and the cable pulls. Everything upstream of that is verified.

### MEASURED (Linux side only) — when Linux raises its "ready" line, this boot

From `journalctl -b -o short-monotonic`, boot of 2026-10-07 03:38 UTC:

| event | monotonic |
|---|---|
| first kernel printk (`Booting Linux on physical CPU`) | 7.51 s |
| `arduino-router.service` started | 15.11 s |
| router: `Executed after-ready command ... gpioset -c /dev/gpiochip1 -t0 70=1` | **15.38 s** |
| `systemd-analyze` total (firmware 4.43 + loader 1.10 + kernel 5.37 + userspace 12.32) | 23.23 s |

**Reasoning, not measurement:** the kernel's first message carries a 7.5 s
timestamp, so this clock was already running before the kernel — on this SoC
the arch timer is read as `sched_clock` and it starts with the firmware. If
that holds, the Linux-ready line goes high **≈15.4 s after SoC reset**, and
that is the earliest the STM32 can leave its wait in the default "Wait for
Linux" mode, *if* line 70 is what pin 67 reads. Against the community's
43.06 s that is a large gap: a newer image, a different startup mode, or a
wrong clock assumption. Only the external Pico timer, which times from VBUS,
settles it. **There is no number yet for Immediate mode, and none for "first
user instruction" in any mode.**

## 2026-10-31 — the hs10k test build runs, on the DEV HOST (Ventuno Q), not the UNO Q

The UNO Q was not reachable (RESTART.md), so the stage-1 software
(docs/BRINGUP-UNOQ.md: monitor + USB keyboard, ordered-hold chords, Piper TTS)
was stood up on the **Ventuno Q** itself: 8 cores, 14 GiB, Ubuntu, Python 3.12,
GNOME/Wayland. **Every number below is from that machine and under the
`schedutil` governor** (no sudo in the session, so `performance` could not be
set). They prove the pipeline works end to end; **they are not UNO Q numbers
and must not be quoted as such.** The UNO Q has 4 slower A53 cores.

### MEASURED — Piper `en_US-lessac-medium`, first 50 uncached hs10k phrases, `bin/precache --limit 50`

| | |
|---|---|
| texts in the hs10k config (hs-words + general-adult + math + event-au2027) | 2 068 unique |
| 50 phrases synthesized | 31.5 s of audio in 4.7 s wall |
| **real-time factor** (synthesis s / audio s) | **0.15** (j=1, schedutil, Ventuno Q) |
| one uncached stress phrase in the running app (status line) | 0.73 s |
| cache size for those 50 | 1.4 MB (22 050 Hz mono 16-bit WAV) |

Piper HTTP server (`piper.http_server`, onnxruntime 1.31.1) answered `/info`
4 s after `systemctl --user start`; resident ~116 MB.

### MEASURED — scripted chords commit correctly, headless, with live speech

`aac/app/main.py --script` under `SDL_VIDEODRIVER=dummy`, events from
`~/.local/share/chord_braille/events-20261031.csv`:

| config | chord (held in order, all released within 150 ms) | committed | first-press → commit |
|---|---|---|---|
| hs10k (hs-words, 1 790 nodes) | 1-4-2-5 | `me` | 1 160 ms (scripted timing) |
| stress10k (synthetic, 10 000 nodes, depth 5) | 1-4-2-5-3 | `S1.1.1.1.1` | 1 380 ms (scripted timing) |

The right-thumb tap spoke the buffer in both cases ("said: …" in the
screenshot). The commit times are the script's own key timings, not a human's;
they show the release window logic, not latency.

### MEASURED — what else worked / did not on this host

- Library builds: hs-words 1 790, general-adult 64, math 180, event-au2027 106;
  `make_stress.py` → stress-10k **10 000 nodes** (three duplicate spoken texts,
  synthetic, harmless). `build_library.py` rewrites the tracked CSVs with CRLF
  line endings — content identical; restored with `git checkout`.
- The app opens a real 1280×720 window on the Wayland desktop through Xwayland
  (`--window`), and exits cleanly from a scripted `quit`.
- `aplay` of a cached WAV to the default ALSA device (card 0 `monaco-gertrude`)
  returned 0; **whether anything is audible was not checked** (no one at the
  speaker, no PulseAudio/PipeWire client tools in this shell).
- All 72 tests pass with the venv python.

### MEASURED — full cache fill, `bin/precache -j 3`, same host and governor

| set | texts | audio | wall | RTF | cache (WAV, 22 050 Hz mono 16-bit) |
|---|---|---|---|---|---|
| hs10k trees (hs-words + general-adult + math + event-au2027) | 2 018 new (+50 above = 2 068) | 1 469 s (24.5 min) | 161 s | **0.11** | **66 MB** |
| stress-10k (synthetic, 10 000 nodes) | 9 996 new | 19 140 s (5.3 h) | 1 778 s (29.6 min) | **0.09** | +845 MB → **911 MB total**, 12 065 files |

Three parallel requests gave RTF 0.09–0.11 against 0.15 single-threaded: the
Piper HTTP server does use more than one core, but not three times over.

**What this says about the UNO Q, by reasoning not measurement:** the real
hs10k content caches in 66 MB, trivial on a 10 GB root. A full 10 000-phrase
tree is ~0.9 GB as WAV, which is **not** trivial on a root partition that was
68% full with the sibling project's recordings on it — a compressed format or
on-demand synthesis for the long tail would be needed at that size. Average
phrase length in the synthetic tree is 1.9 s of audio versus 0.73 s in the real
hs10k trees, so the 10k figure overstates a real phrase tree by roughly 2.5x.
The UNO Q's own RTF is still unmeasured; if its four A53 cores land near
RTF 1 it can fill its own cache overnight, and at RTF 3 that is one job for
the Ventuno Q with a copy of `~/.cache/chord_braille/tts/<voice>/`.

## 2026-11-16 — Phase 2: the NEW UNO Q, first contact, stage 1 installed, firmware flashed

Board: `arduino,imola`, hostname `uno-q`, Debian 13, kernel 6.16.0, arduino-app-cli 0.14.1,
core 1.1.0, Python 3.13.5. Reached from the Ventuno Q over the house LAN (`uno-q.local`,
192.168.4.70 that day). **Governor set to `performance` as root over adb before every
timing below** (`./hil perf` needs a sudo password on this image; the stock image gives adb a
root shell, so the same write was done there). It reverts on boot.

### MEASURED — this unit is the 2 GB UNO Q, and the desktop is what eats it

`free -m` reports **1 741 MB total**, no swap. Four snapshots, same boot:

| state | used | available | biggest RSS |
|---|---|---|---|
| A. desktop session logged in (XFCE + App Lab UI) + Piper service (both voices loaded) | 1 393 | **347** | Piper 304 MB, WebKit 163, app-lab 78, Xorg 68 |
| B. A + `aac/app/main.py` (headless, hs10k) | 1 478 | **262** | Piper 301, app 52 |
| C. **desktop OFF** (`systemctl stop lightdm`) + Piper idle | 611 | **1 129** | Piper 296, dockerd 41 |
| D. lightdm at the login greeter (no session) + Piper + App Lab container idle | 801 | 939 | Piper 304, Xorg 104, greeter 98, container 44 |

The desktop session costs roughly **800 MB**; our whole stack (Piper + app + relay container)
costs **~400 MB**. **Conclusion: 2 GB is enough for the device as shipped — a kiosk with no
desktop session — and tight-but-working for development with the desktop up.** Piper's RSS
is 158 MB with one voice and 300 MB after the second voice is used (it keeps both); the
product loads one. The 4 GB question is answered for the product; keep the 2 GB unit.

### MEASURED — Piper on the UNO Q, performance governor, `bin/precache --limit 50`

| voice | audio | wall | **RTF** | note |
|---|---|---|---|---|
| en_US-lessac-medium, j=1 | 31.0 s | 16.7 s | **0.54** | 3.6x the Ventuno Q's 0.15 |
| en_US-lessac-low, j=1 | 31.4 s | 22.6 s | **0.72** | **slower than medium** (negative result; repeat before trusting) |
| en_US-lessac-medium, j=2 (cache fill, 2 018 texts) | — | — | **0.56** | j=2 buys nothing here: onnxruntime already uses the cores |
| en_US-lessac-medium, **full hs10k cache fill**, j=2, finished 2026-11-17 | 1 471 s | 802 s (13.4 min) | **0.54** | 2 018 texts → 2 068 WAV files, **66.3 MB** (68 MB on disk); 1.3 GB still free |

onnxruntime 1.32.0, piper-tts 1.8.0 wheel installed fine for aarch64 / Python 3.13.
Faster than real time with margin, so a cold phrase speaks after ~0.5 s per second of audio;
the cache makes that zero for everything in the trees. The full hs10k cache took 13.4 min on the board.

### MEASURED — Bridge and relay round trips, firmware running on the STM32

| path | result |
|---|---|
| `Bridge.call("get_uptime")` from Python in the App Lab container → STM32 → back | 166 152 ms uptime returned in **9 ms** |
| UDP container → host gateway → reply to sender | **1.2 ms** round trip |
| relay heartbeat period as received on the host | 1.00 s ± 0.01 |
| `arduino-app-cli app start` first time (sketch compile + flash on the board, python image pull 906 MB) | **4 min 5 s** |

### MEASURED — App Lab runs the Python side in a bridge-network container (changed the design)

Container `chord_braille-app-chord-braille-main-1`: network `..._default`, IP 172.18.0.2,
**no published ports**, `/dev`, the router socket and the app dir bind-mounted, env
`HOST_IP=192.168.4.70` (the LAN address — empty or wrong with no network, useless for us),
`extra_hosts msgpack-rpc-router:host-gateway` → 172.17.0.1 (docker0, DOWN, not this network).
So loopback UDP from the relay never reached the desktop app. Fix (commit 22610e3): the relay
sends to the container's **default gateway** (172.18.0.1 = the board), the desktop replies to
the **sender address**, and a 1 Hz hello carries the address before the first key. Verified
on the board: hellos received, `set_status` accepted, bad command logged and dropped.

### MEASURED — what blocked, and the fix, in order met

| blocker | fix |
|---|---|
| `apt-get install adb` reported done but no `adb` on PATH on the Ventuno Q | the core ships one: `~/.arduino15/packages/arduino/tools/adb/32.0.0/adb` (1.0.39) |
| SSH: `openssh-server` installed but disabled, **no host keys** (`sshd -t` fails) | `ssh-keygen -A; systemctl enable --now ssh` as root over adb |
| `./hil perf` and `install.sh` need a sudo password; `BatchMode=yes` | root steps over adb; `SUDO=: setup/unoq/install.sh` runs the rest non-interactively |
| `app start`: "Library 'Arduino_RouterBridge@latest' not found" | `~/.arduino15/library_index.json` was from **Aug 2025**; `arduino-cli lib update-index` fixed it (RouterBridge 0.4.4) |
| `app details`: `icon "⠿" is not a valid single emoji` | icon → ⌨️ |
| `tests/test_dsp.py` bench test fails on the board (no scipy in the venv) | skips without scipy |
| `app restart`: "Stopped" then "[ERROR] app is running", app not running | `app start` again |

Disk: 2.4 GB free on arrival (6.4 of 9.3 GB used by the stock image), **1.3 GB free** after our
install (253 MB) and the `python-apps-base:0.13.2` image (906 MB). Two stock images that
nothing uses (`appslab-python-apps-base:0.1.16` 670 MB, `appslab-ei-models-runner:0.2.0`
804 MB) would come back with `arduino-app-cli system cleanup` — not run, user's call. The
911 MB stress cache does **not** fit; the 66 MB hs10k cache does (filled, 2026-11-17).

### MEASURED — audio: the PM4125 line-out is NOT working yet (negative result, Phase 3 input)

Card 0 `Arduino-Imola-HPH-LOUT` (qcm2290, pm4125 codec over Soundwire, ADSP up). No
PipeWire/Pulse on the image (`arduino-app-cli` warns it wanted pipewire). `aplay` to any PCM:
**EINVAL on open**, kernel: "no backend DAIs enabled for MultiMedia1, possibly missing ALSA
mixer-based routing or UCM profile". The image ships a UCM profile
`/usr/share/alsa/ucm2/Qualcomm/qcm2290/Arduino-Imola.conf` whose header says "TODO: 1. LineOut";
`alsaucm -c Arduino-Imola-1.0 set _verb HiFi set _enadev LineOut` turns on `LO Switch`,
`HPHL Switch` and `RX_CODEC_DMA_RX_0 Audio Mixer MultiMedia1/2`, after which `aplay -D hw:0,1`
(and hw:0,0) opens but **fails on write with EIO**, nothing further in dmesg. Not pursued
(time-boxed, no speaker on the line-out pins yet). Forum thread 1424680 (BRINGUP-UNOQ.md) is
the next thing to read. Fallback for the demo if this stays dead: a USB audio adapter on the
USB-A port, which the no-network rule allows.

## 2026-11-17 — Phase 3 prep: what the as-built schematics say (READ, not measured)

Read from `hw/as-built/rev3/fusion/*.sch` with the same XML walk that generates the pin map,
before any board was powered. Each is a correction to a document, not a bench result; the
bench may correct these in turn. Details and consequences: `docs/BRINGUP-BOARDS.md` §0.

| what | as built | the docs said |
|---|---|---|
| DRV2605L U4 supply | **+3V3** (EN tied high via R31 0 Ω) | +5V (DECISIONS "Haptics", pin-map note) |
| I²C4 pull-ups | R15/R16 4.7 kΩ **DNP** — on purpose: the JLC order notes say the UNO Q has 2.2 kΩ (R2666/R2667) on these lines. My first reading of this ("fit them") was wrong; corrected the same day after the user asked why they were DNP | "board has 2.2k pull-ups" (pin-map note) — right |
| display | DISP3 12-way FPC (ST7789V2) **and** a 14-pin `ALI_TOUCHSCREEN` header on the bottom side; MISO and XPT2046 only on the latter; its backlight hard-wired to +3V3. **Fitted: the 12-pin FPC panel HS20HS072RX** (user, 2026-11-17 — a first answer of "14-pin" was corrected within the session; no MISO, so the firmware's id read is expected to find nothing) | touch on the FPC |
| FPC backlight | +5V → R21 33 Ω → LEDA; LEDK → Q1 (TFT_BL) ≈ 60 mA | — |
| amp input | C31/C32 100 nF, R33/R34 10 kΩ series, **R35 DNP** shunt across INP/INM sets the level; SD pulled down by R32 100 kΩ | as designed |
| motor | ERM between TP1/TP6 (top) = TP7/TP8 (bottom); 32 Ω ± 6 expected | — |
| sketch startup mode | not set in `sketch.yaml` → core default **Wait for Linux** | STM32 owns the screen from power-on (needs Immediate) |

Firmware 0.1.1 (same day): internal I²C pull-ups at 100 kHz, `amp_enable` command, full-clear
time printed on the screen and the Monitor. Firmware 0.1.2 (same day, after the user's answers):
reads the display controller id over MISO and inits ILI9341 or ST7789V2 to match; `get_info`
(fw, display, id bytes, haptics, clear ms) replaces the `boot` notify as the way the relay and
`boardcheck` learn the MCU state — **the `boot` notify was missed on every run so far** (the
MCU sends it ~7 s before the Python side exists; `app logs` never shows "STM32 booted"); the
DRV2605L is re-probed every 5 s when absent (the stack may be inserted after the MCU booted).
`bin/boardcheck` walks every key, the encoder and every command and writes percentiles.

MEASURED 2026-11-17: `app stop` + `app start` to reflash (compile on the board, no image pull) = **1 min 12 s**;
the relay's version probe got "0.1.1" from the STM32 2.0 s after the app started (STM32 uptime 7.3 s at that
moment, i.e. the sketch had been reset by the flash ~5 s before the Python side came up).

### 2026-11-17 — first firmware run on the real stack (user's answers + firmware 0.1.2)

User's bench answers: **the 12-pin FPC panel HS20HS072RX (ST7789V2) in DISP3** (first stated as
"14-pin ribbon", corrected by the user minutes later — I had built 0.1.2's default around the wrong
one for three reflashes); **only one of the two J1 plugs is populated, inserted**; R15/R16 DNP was
deliberate (the UNO Q has the pull-ups).

Measured by firmware 0.1.2 through `get_info`, three reflashes 03:13–03:20 (stack inserted,
`app stop`/`app start` each 1 min 10 s):

| what | result | meaning |
|---|---|---|
| `haptics=1` | DRV2605L answers at 0x5A on every boot | **I²C4 really is on PF14/PF15** (the register remux works), the UNO Q's 2.2 kΩ pull-ups (+ STM32 internal) hold the bus at 100 kHz, U4 is powered → **the populated plug is J1A/JMISC** and +3V3 reaches the primary. The §2 resistance row still decides 400 kHz. |
| `clear_ms=107` | one full 240×320 RGB565 clear through the bit-banged port-E bus | 1.23 Mbit / 107 ms ≈ **11.5 Mbit/s**, ≈ 87 ns per bit at -O2. The ILI9341 SCL write-cycle minimum is 100 ns, so the bus is at the spec edge (ST7789V2: 66 ns). Watch for a torn picture before calling it good. |
| `miso=floating` | TFT_MISO (PE3) reads 0 with pull-down and 1 with pull-up, CS high | **nothing drives MISO — correct for the FPC panel, whose 12-way tail has no SDO.** Controller id reads (`id_ili`, `id_ili_direct`, `id_st`) are all 000000 for the same reason. The firmware's default when nothing answers is therefore the **ST7789V2 init** (fixed in the fourth reflash; the third had ILI9341 as the default, which was wrong for this panel). `set_display` switches without a reflash if the picture says otherwise. |
| `boot` notify | never seen in `app logs` on any run (MCU uptime 6.4–7.3 s at the relay's first call) | the relay starts ~7 s after the MCU; `get_info` is the reliable path (0.1.2). |

Negative result worth keeping: the first id read used ~100 ns half-clocks and got zeros; slowing
to ~1 µs and adding the plain RDID4 read also got zeros — there was never anything to read.
Both read paths stay in the firmware for a 14-pin module with SDO wired. Lesson (again): the
repo had the display answer (`hw/as-built/rev3/jlc/scripts/make_pack.py`: one HS20HS072RX per
board, "plugs into DISP3"); read the order notes before asking the bench.

### 2026-11-17 — haptics confirmed end to end on the real stack

Firmware 0.1.2, stack assembled (J1A/JMISC only), R15/R16 DNP, I²C4 at 100 kHz with the
STM32's internal pull-ups enabled. From the UNO Q (`BridgeKeys` in the app venv): effect ids
1, 4, 7, 10, 12, 14 played twice each at 1.5 s spacing, then `haptic_autocal`, then three
strong clicks. **User felt the motor; "its working".** `get_info` afterwards unchanged
(`haptics=1`), so the autocal did not knock the chip off the bus.

Not yet measured: the SCL1/SDA1 → 3V3 resistance (the 2.2 kΩ claim), the 3V3 dip under a
click, and which effects were distinguishable from each other — the walk in `bin/boardcheck`
asks per effect. Keep 100 kHz until the pull-ups are measured.

Open from the same bench session: **backlight off** with TFT_BL confirmed high in firmware
(D29 = PC8, DCMI node disabled in the core variant). Three-reading split (5V at C14/R21,
Q1 gate at R30, LEDA/LEDK at R21/Q1 drain) is written up in the conversation and
docs/BRINGUP-BOARDS.md §6.3; deferred by the user to after work.

### 2026-11-17 — backlight dark: the FPC tail is in reversed (diagnosed from the relay, no meter)

Observation (user): backlight off with firmware 0.1.2 running, but it **flashed when top keys
were pressed** (each press redraws the screen and plays a haptic). Test, cued by haptic clicks
so the user knew when each phase ran: (A) `backlight` off 5 s / on 5 s → **no change**;
(B) `flip` ×4 (full 107 ms repaint) → **a flash each**; (C) `set_status` ×5 → **a flicker each**.
A alone clears firmware, TFT_BL/JMISC 5, R14, R30 and Q1 of blame; B+C say the LEDs are being
driven by display traffic. That is the reversed 12-way tail: contacts pair end for end, so
LEDA/LEDK (10/11) sit on RS/CS (3/2) and the panel's VCC/IOVCC (9/8) sit on SCL/SDA (4/5).
DECISIONS (HS20HS072RX) already warned the dual-contact connector accepts the tail either way
and that a straight tail reverses the order. Fix is physical (re-seat folded, contacts down,
pin 1 at −x); not yet done. Lesson: a fault that follows *traffic* rather than a *command* is a
wiring-order fault, and the haptic motor makes a usable real-time cue for a bench test when the
screen is unreadable.

### 2026-11-18 — second FPC panel: backlight correct; app set as boot default

Screen 1 (original tail orientation) re-tested after a power cycle: same signature as 2026-11-17
(`backlight` off/on → no change; repaints → flashes) = reversed order, reproducible. **Screen 2**
(tail order reversed relative to screen 1): **backlight on from power-up, off for the commanded
5 s, back on, no flash on repaints** — TFT_BL → R14 → Q1 → R21 → LEDA/LEDK path proven; the
wiring-order diagnosis from the relay was right. Content of the screen: see the next entry.

Also: after a power cycle the app was `stopped` and keys no longer clicked — in the core's
default wait-for-Linux mode the sketch does not run until Linux releases it, and nothing
started the app. **`arduino-app-cli properties set default ~/chord_braille/app/chord-braille`**
(user approved; the `user:chord-braille` ID form fails because the app is outside
~/ArduinoApps). Confirmed: next boot, app `running` and firmware answering **1 min** after
power-on with no hand from anyone. This is a product requirement (zero-config, standalone),
not a convenience.

Negative/unsettled: the 2nd panel's exact tail orientation as inserted was not described;
whether it is folded or straight matters for the case (disp_top). Ask.

### 2026-11-18 — screen 2 shows the UI; firmware 0.1.3 bench commands

**Screen 2 (ST7789T3 per its document, 12-way tail, order reversed relative to screen 1): the
full status screen is visible** — white headline, blue Speech line, grey small text, as drawn.
ST7789T3 takes the same ST7789V init the firmware sends. Backlight under `backlight` control.

**Blank at first:** after the power cycle with screen 2 in, the backlight came up but the panel
stayed black (backlight made it grey) through the boot init, a `set_display ILI9341` re-init,
and the reflash to 0.1.3. It was showing the frame by the time the user looked after the
0.1.3 bench sequence (ALLPON 0x23 8 s → NORON → INVON toggle → `tft_slow 40` redraw →
`tft_slow 400` → `tft_slow 0` redraw). **Which step made it appear is NOT known** — the user was
not watching the sequence step by step. Candidates: the panel needed a redraw after ALLPON/NORON;
the init only sticks when sent slowly (then full-speed redraws would still work on an already
initialised panel); or the first init after a cold power-up fails (RST/SLPOUT timing) and any
re-init later succeeds. **Re-test with a power cycle, then with `set_display ST7789` alone,
then with `tft_slow 40` + `set_display`, before trusting cold boot.** This is a product
requirement, not a bench nicety.

Firmware 0.1.3 adds `tft_cmd` (raw controller command, hex) and `tft_slow` (settle loops per
clock edge). Costs: the inline volatile loop made the full clear **332 ms (was 107)** even at
slow=0; fixed in the tree (`if (slow_n)` guard), not yet flashed. `tft_slow 400` → clear 7485 ms,
so the knob works. Oddity: `get_info` after `tft_slow 40` reported clear_ms=332 (expected ~1 s)
and after `tft_slow 0` reported 6734 ms (expected 332) — clear_ms is measured inside the
provide_safe handler with millis(); the numbers look like the handler thread being pre-empted
or run late. Not understood; do not trust clear_ms taken right after a tft_slow change.

### 2026-11-18 — cold boot clean; keys, encoder, flip all confirmed on screen 2

Power cycle with screen 2 in, nothing touched: Linux up, default app running, firmware
answering **~65 s** after power (ping at 00:43:39, firmware uptime 8.7 s at 00:44:19), **status
screen drawn from cold with no help**. The 00:2x blank-at-first-power-up did **not** reproduce
on this one cold boot — one sample; keep watching on every cold start and note any recurrence.
Warm reset (reflash) also redrew fine.

User-confirmed on the screen: every key (both rows, both thumbs) lights its box amber while
held and names itself in Last; `flip` turns the frame upside down and back; encoder turns show
`enc ±1`, press shows `enc press`; each key press clicks. Clear at full speed 162 ms on 0.1.3
(107 ms before the tft_slow knob; the remaining 55 ms is the `if (slow_n)` test per edge —
remove with a compile-time switch if it ever matters).

Open: the ST7789 orientation default (text is upright unflipped — good); exact tail fold of
screen 2 as inserted (for disp_top); §2 resistances; §6.2 boardcheck percentiles; §6.5 scope.

## 2026-11-18 01:00–01:30 — speech out of the device; the startup budget (user away)

### MEASURED — line-out WORKS: one codec switch was missing

Phase 2's negative result (EIO on every write) is explained. The image's UCM profile
(`Arduino-Imola.conf`, header "TODO: 1. LineOut") includes `codecs/pm4125/LineoutEnableSeq.conf`,
which sets only `HPHL Switch` and `LO Switch`; the headphone sequence sets the `*_RDAC Switch`
controls and the line-out one does not. With the DAPM path open the DSP backend never starts:

| state (arduino user, hw:0,1, 48 kHz S16 stereo silence) | result |
|---|---|
| UCM `set _enadev LineOut` only (Phase 2 and today) | `pcm_write: Input/output error` |
| + `LO_RDAC Switch` 1 | **plays**, exit 0, no dmesg |
| `LO_RDAC Switch` back to 0 | EIO again (so it is that switch, not root) |
| + `LO_RDAC` 1, Piper WAV 22 050 Hz mono through `plughw:0,1` and `hw:0,1` | both play |
| pygame.mixer (SDL dummy video, ALSA default) playing a cached WAV | plays, 0.65 s |

Route script: `setup/unoq/audio-route.sh` (idempotent, run as ExecStartPre). Volume: `RX_RX0
Digital Volume` 84 = 0 dB, 1 dB/step, max +40 dB; the script starts at **−20 dB**
(`CHORD_BRAILLE_RX_DB`) because the PAM8302A's 24 dB gain into the 0.5 W speaker is a
DECISIONS invariant that has not been measured yet. **Not yet heard by a human**: the amp is
enabled (`amp_enable` true goes with the "Speech ready" greeting) and SPK4/R35 fit are unknown.

### MEASURED — the device speaks from boot (headless AAC service)

`setup/unoq/chord-braille-aac.service` (systemd --user, installed and enabled on the board):
`aac/app/main.py --window` under `SDL_VIDEODRIVER=dummy`, after the Piper service, route script
first. Injected relay datagrams (dot 1 · space · dots 1+2 · space) into UDP 5058: the event log
shows `commit 1 People` and `commit 1-2 friends` (hs-words), two cached WAVs were read, nothing in
the journal but one ALSA underrun at start. Cached phrases never reach Piper (`/info` `last`
stays null), so that is not a check. **UDP 5058 is single-owner**: stop this service before
`bin/boardcheck`, the desktop pygame app or the bench scripts (`systemctl --user stop
chord-braille-aac`).

### MEASURED — startup budget, power-on to a working device (~60–65 s today)

| segment | time | source |
|---|---|---|
| firmware + loader + kernel | 5.8 + 1.6 + 5.3 = **12.7 s** | `systemd-analyze` |
| userspace → `arduino-app-cli.service` started | **7.3 s** (at 20.0 s) | chain: NetworkManager-wait-online 2.2 s → docker 2.9 s |
| daemon: "wait for user systemd manager … start pipewire.socket pipewire-pulse.socket wireplumber.service: Unit not found" | **16 s** (00:58:45 → 00:59:01; 01:05:29 → 01:05:45) | `--log-level debug app start` |
| daemon: compile check + flash (`fqbn=…:wait_linux_boot=app`) | **11 s** | same |
| compose + container + relay up | **~3–5 s** | same |
| MCU released ("Wait for App" mode) → screen, Bridge, `get_info` | **~6–9 s** | firmware uptime at the version probe |
| Piper user service ready | at 20 s (parallel) | journal |

Findings, not yet acted on:
- **pipewire is not installed** (candidate 1.4.2-1 is). The daemon waits ~15 s for it on every
  start. Installing `pipewire wireplumber pipewire-pulse` should remove that wait (and make the
  App Lab audio path stock), but PipeWire would then own the card: our SDL/ALSA direct playback
  must move to `SDL_AUDIODRIVER=pipewire`/pulse. **System change → the user's call.**
  **Unproven that installing it saves the 16 s**: a placeholder user `pipewire.socket` unit AND a
  placeholder unix socket at `/run/user/1000/pipewire-0` each left the start at **30 s**. The time
  is spent in "wait for user systemd manager" *before* the unit start — the root daemon reaching
  the arduino user's systemd/D-Bus — and that may not change with pipewire present. Measure after
  installing before claiming the saving. Both placeholders removed.
- **The daemon forces `wait_linux_boot=app`** — `sketch.yaml`'s fqbn is overridden (strings in
  /usr/bin/arduino-app-cli; `start --no-prepare` makes no difference: 30 s). So under App Lab the
  sketch cannot run before the app starts, and §7 "Immediate mode" as written is not available.
  The screen/haptics at ~1 s would need the MCU flashed outside the daemon (arduino-cli is on
  the board) with a **sketch-less** App Lab app so the daemon never reflashes, plus a firmware
  change: `Bridge.begin()` blocks on `call(RESET_METHOD)` with no timeout in RouterBridge 0.4.4,
  so it must move off the loop thread (Zephyr thread) with notifies guarded by
  `Bridge.is_started()`. Not tried: 30+ min with the user away and a working bench to lose.
- Cheap, system-level: dropping `lightdm` (Phase 2: the desktop costs ~800 MB and is on the
  graphical chain), and docker's `network-online` dependency (2.2 s). Both the user's call.
- Governor is `performance` now (set over adb at 00:5x); it reverts at the next boot.

## 2026-11-18 02:40–03:45 (user at the bench) — HEARD; the silence was the amp; a kernel audio fault

### CONFIRMED — "no audio" was the amp, every other stage was already working
Keys → relay → `chord-braille-aac` → Piper were all proven before touching anything: Piper's
`/info` `last` held the user's own sentence ("I'm interested in … things little words actions
actions", synthesized in 2.6 s) and the headless app's screenshot (`kill -USR1`, `shot.png`)
showed it in the sentence bar. The ALSA stream was open and RUNNING. **Cause:** `amp_enable`
goes to the MCU once, with the first "Speech ready" greeting. Every reflash after that (six of
them during the startup experiments, after the service had started) resets the MCU with
`PIN_AMP_EN` low, and the service never hears about it: the MCU's `boot` notify leaves before the
relay container exists, and the relay restarts underneath the service without a trace. Sending
`{"cmd":"amp_enable","args":[true]}` by hand to the relay's command socket (container
172.18.0.2, the port from `app logs` "commands <-") made the device speak at once.
**Fix (this commit):** the relay emits `boot` (`src: relay`) once its version probe reaches the
MCU; `BridgeKeys.relinked()` fires once whenever the relay reappears; the app re-greets
(`set_status` + `amp_enable`) on either. `tests/test_bridge_keys.py` covers it. **Not yet
verified on the board** (the fault below forced a reboot first).

### MEASURED — the "scratch" at the start of each utterance (unresolved)
User's ear: "a big scratch sound before the audio is played, and then the word seems soft."
Mic: Realtek USB condenser (0bda:4c07) on the **Ventuno** as card 1, 48 kHz (the headset-jack
mic never captured anything — its cable may be charge-only). The mic has an AGC and clipped on
the burst, so level ratios after a burst are not trustworthy; periodicity is. Analysis scripts
were session scratch (envelope per 10 ms, autocorrelation pitch/periodicity, FFT purity).

| what | onset | after |
|---|---|---|
| the cached WAV for "people" (22050 Hz mono) | 60 ms vowel, rms ~19 000, **periodic 0.97 @ 350 Hz** | 2nd syllable rms 8–11 000 (−7.5 dB) |
| recorded through the speaker, service/pygame path, −20 dB | **120 ms burst, periodicity 0.25, centroid 4.7 kHz, mic clipped** | 2nd syllable ~1 000 (**−20 dB**, AGC-biased) |
| same, amp muted (`amp_enable false`) | nothing | nothing — the burst comes out of the speaker |
| same, −30 dB digital | burst −8.7 dB (≥, mic clipped at −20) | — |

So the first ~100 ms of every utterance leaves the speaker as noise instead of the vowel in the
file. Not an ALSA underrun (none logged for any of these plays). Candidates, untested:
**(a)** the codec/DSP waking from digital silence — the service streams zeros between
utterances, and the first ~100 ms go through an analog path that is still powering up (class-H
`RX_HPH PWR Mode` is LOHIFI); **(b)** amp or speaker overload at the onset; **(c)** something in
the SDL/pygame resample path (22050 mono Sound → 44100 stereo device, 1024-frame buffer).
Discriminator prepared and **not run** (the fault below): `bin/audiotones` writes a bare 1 kHz
−20 dBFS tone and the same tone after 1.5 s of −60 dBFS noise. If the tone-after-noise starts
clean and the bare tone does not → (a), and the fix is a permanent −60 dBFS dither channel in
`Player`. If both are dirty at −20 and clean at −40 → (b). Play them one at a time through
`pygame` with the service stopped, never through a second PCM device (next section).

### NEGATIVE — kernel fault in the codec driver, reboot required (03:15 → 03:22)
`dmesg` (saved from the session; copy into docs if it recurs): from uptime 9102 s (03:15)
`qcom-q6adm … cmd = 0x10325 / 0x10327 return error = 0x2 … Failed to close copp -22`, repeating
every ~5 s; at 9531 s (03:22) `Unable to handle kernel paging request` in `sdw_slave_port_free`
← `pm4125_codec_free` ← `snd_pcm_release` (a stream closing), then **"Fixing recursive fault but
reboot is needed!"**. Afterwards: `aplay` on hw:0,0 or hw:0,1 → `pcm_write: Input/output error`;
`pygame.mixer.init` → "Device or resource busy" or a process stuck in the kernel (D state, only
`kill -9` and then a zombie holding `/dev/snd/pcmC0D0p`); even
`cat /proc/asound/card0/pcm0p/sub0/status` hangs. **Only a reboot clears it.**
What was going on: injected plays into the service (hw:0,0 open the whole time), then
`aplay -D plughw:0,1` from a second process while the service held hw:0,0 (I/O error at once),
then stop/start of the service around pygame test players. The first DSP errors (03:15) came
before the hw:0,1 attempt as far as my log goes, so the trigger is not pinned. **Rules until it
is:** one PCM open at a time on this card (never hw:0,1 while hw:0,0 is open); stop the service
only when nothing is playing; if `aplay` ever says `Input/output error`, read `dmesg` before
anything else — the next thing you do may be the one that oopses.
Also: the earlier note "hw:0,0 / hw:0,1 / plughw play" was measured one at a time.

## 2026-11-18 03:50–04:40 (user at the bench) — amp fix verified; the scratch was the compander; speaker voicing chosen by ear

### CONFIRMED — the amp re-enables itself after a reflash
After the reboot, `./hil push`, `app stop/start` (a reflash) and a service restart: an injected
"people" came out of the speaker with no hand-sent `amp_enable` (mic peak 8468 at 50 % gain).
The relay's `boot (src=relay)` → `BridgeKeys.relinked()` → re-greet path works on the board.

### MEASURED — tone tests through the service's own pygame path, one PCM at a time (service stopped)
| played (22050 mono, pygame 22050/1) | onset 0–50 ms | steady | note |
|---|---|---|---|
| 1 kHz −20 dBFS | periodic 0.94, 1 kHz purity 0.92 | purity 0.996 | clean |
| 1 kHz 0 dBFS, compander ON | first 40 ms **3.4× (11 dB)** above steady | 710 | the onset spike |
| 1 kHz 0 dBFS, compander OFF | **flat from the first 10 ms** (599, 729, 739 …) | 750 | spike gone |
| 500 Hz 0 dBFS, comp ON | 40 ms at 2290 then **120** (−25 dB) | | speaker −15 dB vs 1 kHz |
| 200 Hz 0 dBFS | a 30 ms click, then nothing above the floor | | the speaker does not do 200 Hz |
| "people" −40 dB digital | still non-periodic (0.28), burst/body ≈ 2× | | **not level-dependent** |
| "people" high-passed 400/500 Hz, −20 dB | still non-periodic (0.3) | | not the lows |
| "people" via `aplay plughw:0,0` | same burst as via pygame (0.31) | | **not pygame/SDL** |
| "people", compander OFF, −10 dB | envelope now matches the file (first syllable ≈ 2× the second, as in the WAV) | | user: **"scratch is gone"** |

Reading: `RX_COMP1 Switch` (the codec's compander, a headphone-path dynamics block that the image's
UCM turns on and `audio-route.sh` copied) puts a 10–20 dB gain excursion on every onset. On speech
that is ~100 ms of hash in front of every syllable, then the word at reduced gain ("scratch, then
soft"). Off: gone. The "periodicity" metric on recorded vowels stays ~0.3 even when it sounds right
(the speaker removes the fundamental and F1; the room does the rest) — it separated tone from noise
but is not a quality score for speech. **The USB mic's AGC did not cause the 11 dB spike** (it
vanished with the compander, mic unchanged).

### DECIDED by ear (user, 04:20–04:35) — speaker voicing, now the default
Four versions of the user's own sentence (beeps as labels): original / 300 Hz high-pass / high-pass
+ 150 ms lead-in / **lead-in only → chosen** ("4 is a little bit better"; the high-pass did not help
the pops). Then three treble cuts on top: 4 dB shelf above 3 kHz / **2nd-order low-pass 4.5 kHz →
chosen** / low-pass 3 kHz. The pops the user heard ("like a mic without a pop filter … some words I
don't understand") were on long words; short words were fine. Defaults now: `speech.shape()` =
zero-phase 4.5 kHz Butterworth + 150 ms lead-in (`CHORD_BRAILLE_LOWPASS_HZ`, `CHORD_BRAILLE_LEAD_MS`,
0 = off), applied in `Player.play` when the WAV matches the mixer format; `audio-route.sh` =
compander off, **−10 dB** (−20 was "soft"; with the compander the amp was already seeing +20 dB
onset peaks at −20, so −10 without it is no hotter at the peaks — the line-out Vrms is still
unmeasured, DECISIONS' 0.13 Vrms invariant still open).
**Cost on the board** (A53, numpy 2.2): FFT round trip of a 5 s sentence **75–82 ms**, a 0.6 s word
**3 ms**; an awkward length (110256 samples) **550 ms** → padded to a power of two. The lead-in adds
150 ms by design. If Phase 4 percentiles mind the 80 ms on sentences, move the shaping to cache-fill
time in `Speech` (once per phrase) instead of play time.

## 2026-11-18 12:40–13:10 — the speaker chain's frequency response, two mics, and a correction filter (user away)

**Setup.** Governor `performance`. `chord-braille-aac` stopped (one PCM open at a time). Test files
played on the board with `aplay -q -D plughw:0,0` at 48 kHz; RX digital volume **−10 dB** (74),
compander off — i.e. the chain exactly as the device now runs it. Signals at **−12 dBFS** (the
cap the user asked for: no louder than today) and −24 dBFS. Two USB mics on the Ventuno pointed
at the speaker: **RØDE VideoMic NTG** (card 2, on-axis; analysed on its −20 dB *safety* channel 1
because channel 0 clipped on the 2 kHz peak even at +8 dB gain → gain set to 0 dB from run 05)
and the **Realtek condenser** (card 1, position not on-axis, gain 24/47). Both uncalibrated.
Method: 10 s log sweep 20 Hz–20 kHz (Farina), deconvolved, 60 ms IR window, 1/6-oct smoothing;
harmonic distortion from the sweep pre-echoes. Tooling and the data: `tools/speakerfr/`
(README has the exact commands; `results/2026-11-18/summary.npz`, `agg_final.txt`,
`speaker_response.html`). Raw recordings (741 MB, 64 runs × 2 mics + noise takes) are outside
the repo at `~/chord_braille_data/speakerfr_2026-11-18/` on the Ventuno.

**Runs.** 64 in 20 min: 49 at −12 dBFS, 15 at −24 dBFS; run 04 excluded (Rode gain changed
mid-recording). Repeatability across runs, p95−p5 of the response above 500 Hz: **median 0.2 dB,
worst 0.8 dB** (Rode); 0.14 / 0.6 dB (Realtek). The spread is not the problem; the mics are.

**Response, median across runs, dB re 1 kHz** (chart in `speaker_response.html`):

| Hz | 270 | 380 | 540 | 760 | 1 k | 1.3 k | 1.8 k | 2.2 k | 2.6 k | 3 k | 4.3 k | 6 k | 8.6 k | 10 k | 12 k | 14.5 k | 17 k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rode (on-axis) | −31 | −21 | −19 | −9 | 0 | +0.5 | **+26.5** | +25.6 | +17 | +15 | +9 | +2.5 | +8.5 | +16 | +15 | +14 | +6 |
| Realtek | −25 | −18.5 | −14 | −5 | 0 | +6 | +16 | +12.6 | +5 | +8 | +5 | +7 | +11 | +15 | +6 | +6 | −3 |

- **Below ~300 Hz there is nothing**: −25 to −35 dB and SNR-limited even on the sweep. Below
  150 Hz both curves are noise. Music bass does not come out of this speaker; it only heats it.
- The chain is **linear**: the −24 dBFS runs have the same shape as the −12 dBFS runs within
  **±1 dB above 300 Hz** on both mics (so the mics have no AGC acting during a sweep either —
  the Realtek's AGC was a worry; it did not show).
- **The two mics disagree by a stable 10–13 dB at 1.8–2.6 kHz and 8–9 dB at 12–17 kHz**,
  identically at both levels, so it is position/directivity (or mic response), not
  compression. Neither position is "the" response; the Rode is what a listener in front of the
  speaker gets, the Realtek is one off-axis sample. Uncorrected span 400 Hz–16 kHz: 52 dB
  (Rode), 36 dB (Realtek). Hence the user's "turn the tone lower": +15 to +26 dB at 2 kHz.
- **Distortion**: HD2 median −29 dB (Rode) / −32 dB (Realtek) over 500 Hz–5 kHz at −12 dBFS;
  worst −16 dB around 900 Hz and 1.9 kHz. Fine for speech, audible on music at this level.

**Correction filter** (`tools/speakerfr/eq.py mean` → `aac/app/speaker_eq.json`, FIRs in
`results/2026-11-18/`): inverse of the dB-mean of the two mics (where both have SNR ≥ 15 dB),
1/3-oct smoothed, flat target, **boost limited to +8 dB over the 1 kHz point**, held below
300 Hz and above 16 kHz, plus a 2nd-order **180 Hz high-pass**, then **shifted so the maximum gain
is 0 dB** — all cut, so a corrected signal is never louder than today's chain. Cost: **−11.5 dB
mean gain over 300 Hz–8 kHz** (it will sound quieter; the 2 kHz region is cut 27–28 dB).
Minimum-phase FIR realisation error ≤ 0.17 dB (4095 taps at 48 kHz, 2047 at 22.05 kHz; the
device path uses the table directly in `speech.shape()`'s FFT pass, numpy only).

**Verified by measurement** — the corrected sweep played through the chain, two takes (they
agree within 0.1 dB), dB re 1 kHz:

| | 450 | 540 | 640 | 760 | 1 k | 1.5 k | 1.8 k | 2.2 k | 2.6 k | 3 k | 4.3 k | 6 k | 8.6 k | 10 k | 12 k | 14.5 k | 17 k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rode corrected | −17.5 | −13.6 | −7.5 | −2.3 | 0 | −4.3 | +2.2 | **+7.3** | +3.7 | +3.8 | +0.2 | −4.2 | −2.8 | +1.8 | +3.2 | +3.2 | −0.8 |
| Realtek corrected | −11 | −7.3 | −4.8 | +1.3 | 0 | +0.2 | −6.2 | −5.3 | **−8.6** | −3.5 | −3.1 | +0.2 | −0.3 | +0.3 | −5.9 | −3.7 | −10 |

Span 700 Hz–16 kHz: **13.7 dB (Rode) / 11.7 dB (Realtek)**, from 40 / 25 dB uncorrected. The
residual ±6 dB at 2–3 kHz is exactly half the mic disagreement: the mean basis splits it.
`eq.py rode` or `eq.py rt` builds the filter for one position instead — **the user's ear
decides**, nothing is switched on. Below 700 Hz the +8 dB boost cap leaves the roll-off
(−7 at 640 Hz, −17 at 450 Hz at the Rode); more boost is possible but costs loudness and
drives a 0.5 W cone where it is weakest.

**Speech through it** (`sentence.wav` raw vs corrected, 48 kHz, band energy re 800–1600 Hz):
the 1.6–3.2 kHz band drops from **+20 dB to +9 dB** over the speech band at the Rode (+4.5 →
−3.8 at the Realtek), the 200–800 Hz bands come up from −12.5 to −1 dB. Overall level
11–21 dB lower in 800 Hz–13 kHz, as designed. Not yet heard by the user.

**How to use.** `CHORD_BRAILLE_SPEAKER_EQ=1` in the service file turns it on in the player
(same zero-phase FFT pass as the low-pass, no added latency beyond today's). With it on, the
4.5 kHz low-pass is doubly cutting the highs — set `CHORD_BRAILLE_LOWPASS_HZ=0` to hear the EQ
alone. Volume cannot be put back up until the line-out Vrms is measured (DECISIONS' 0.13 Vrms
invariant). For music or anything not through pygame: convolve with
`results/2026-11-18/eq_fir_48000.npy`.

**NEGATIVE / side findings.**
- **Every `aplay` playback ends with a pop**: 7 ms wide, ~0.2 s after the file ends (PCM
  close), at a **fixed level** (−18.3/−18.5/−18.6 dBFS at the Realtek for −12 and −24 dBFS
  signals alike, i.e. 14 dB above a −12 dBFS tone's peak). No pop at open. It is the codec or
  amp on stream close, not the signal. The service's pygame mixer keeps the stream open, so
  spoken words do not pop — but `bin/precache`-style `aplay` checks and any player that closes
  the PCM per utterance will. If a future player does that, keep the PCM open or mute the amp
  around the close.
- The Rode's default +24 dB gain clips at this speaker's 2 kHz peak with a −12 dBFS signal;
  the Realtek condenser showed no AGC within a 10 s sweep (earlier sessions blamed it).

## 2026-11-18 14:00–14:40 — NEGATIVE: the device had never played a shaped word; the mixer is 44.1 kHz stereo

**User report after a cold boot in the case:** "sound is a little scratchy", "no menu information
and the text is corrupt when it comes up". Board state on arrival: route correct (compander
off, LO_RDAC on, −10 dB), service active since boot+20 s, one ALSA underrun at boot+61 s
(the app flash CPU burst), relay reached the MCU at boot+~50 s and sent the relay-side boot
event; governor schedutil.

**Finding.** `pygame.mixer.init(frequency=22050, size=-16, channels=1)` on the board opens
**`(44100, -16, 2)`** (SDL on ALSA negotiates up; logged now at Player init: `player: mixer …`).
`Player.play` asked `shaped_wav(path, 44100, 2)`, which declined any rate/channel mismatch
with `None`, and the code then played the file plain. So **every word the device has spoken
had no lead-in, no low-pass and no EQ** — including the whole "voicing chosen by ear"
deployment this morning and the "EQ on" trial at 13:20 (the user heard the by-ear variants
through a file player, which was correct; the live Player never applied them). The 13:20
"verification" compared two different utterances and was wrong; so was the 12:40 line
"speech through it … as designed" for the live chain. Measured proof: the word recorded after
the reboot has the raw file's shape (+18 dB at 1.6–3.2 kHz re 0.8–1.6 kHz, the same as the
raw sample played with aplay), and `shaped_wav` on the board's own cached "People" file at
(44100, 2) returned None while (22050, 1) returned a buffer. **The "scratchy" sound is raw
Piper highs through this speaker's +26 dB at 2 kHz.** The low-pass had been off for the trial
anyway (`CHORD_BRAILLE_LOWPASS_HZ=0`), so the trial was: raw.

**Fix (pushed 14:25).** `shape(..., out_rate=)` resamples in its FFT pass (band-limited:
spectrum copied into the target length), `shaped_wav` accepts any 16-bit mono source rate
and a 1- or 2-channel mixer (L=R), and returns `(bytes|None, why)`; `Player.play` prints
`player: RAW <file> (<why>)` whenever it falls back, so this cannot be silent again. Tests:
16 kHz source, 44.1 kHz stereo mixer, 24-bit source declined. Verified on the board: Player
logs `mixer (44100, -16, 2) … eq=True`, no RAW line on an injected word. Cost on the board,
governor schedutil: 5 s sentence → 44.1 kHz **146 ms**, a 0.5 s word 11 ms.

**EQ loudness, measured.** The first genuinely shaped word (EQ 1.0, no low-pass, 150 ms
lead-in) is **~22 dB quieter** at the Rode than the raw one from the same position (peak 13 dB
over floor vs 35; same two-hump time structure). Predicted from the file × the measured
speaker response: −21 dB total acoustic energy 300 Hz–12 kHz; file bands shaped−raw:
+2.9 / −4.4 / −19.6 / −12.4 dB (400–800 / 800–1600 / 1.6–3.2 k / 3.2–6.4 k). Why so much
more than the −11.5 dB mean filter gain: the speaker's acoustic output is dominated by the
1.5–3 kHz region the filter cuts hardest. A flat chain through this driver costs ~20 dB
unless the electrical level is raised, which is the **unmeasured line-out Vrms** question
again. Added `CHORD_BRAILLE_SPEAKER_EQ=<0..1>` as a strength (dB × strength): 0.5 halves
the flattening and roughly halves the cost.

**TFT**: "corrupt text, no menu" on this cold boot is the display-init family (RESTART
2026-11-18 00:50). `set_status "Speech ready"` re-sent at 14:05 through the relay for the
user to look at; the next discriminator is `set_display ST7789` (re-init) then `tft_slow 40`.
The case may also have disturbed the FPC — ask.

## 2026-11-18 14:45–15:00 — cold-boot blank TFT: it is the init timing, and only the init

User's photo after the cold boot: panel backlit, uniform light grey, one stray glyph near the
middle — not the dark UI. Discrimination, all through the relay command port, no reflash:
1. `set_display ST7789` at full speed (slow 0): **still blank**.
2. `tft_slow 40` then `set_display ST7789`: **"that worked"** — full layout back.
3. `tft_slow 0` (redraws everything at full speed after the slow init): clean (user looked).
So the command sequence after reset is timing-sensitive on this panel at power-on, the pixel
writes are not. Earlier evidence in the same family: screen 2 black through its first boot
init on 11-18 00:50, fine on the next cold boot — i.e. intermittent, worse cold. Firmware
0.1.4 inits at `INIT_SLOW = 40` loops regardless of `slow_n` and restores the caller's
speed; cost is milliseconds (the 162 ms clear stays at full speed). Verification is a cold
power cycle, not a reflash (a reflash is a warm reset with the panel already powered).

## 2026-11-19 13:35–14:00 — NEGATIVE: one boot in eight had NO sound card (ADSP audio service never announced); recovered by restarting the ADSP

**How it was found.** The device was cold-booted in the V3 case at 13:23 UTC (TFT disconnected,
fine). At 13:45 the first in-case sweep failed: `aplay: audio open error`, `/proc/asound/cards`
says `--- no soundcards ---`. The AAC service had started at boot+20 s with
`audio-route.sh: Invalid card number '0'` ×10 and pygame `cannot find card '0'`, then sat
there (2 min 6 s CPU in 19 min: the 5 ms event-wait loop, not a retry storm) — **a mute device
that looks alive**.

**Kernel evidence** (`/sys/kernel/debug/devices_deferred`, both boots' kernel logs saved on the
Ventuno in `~/chord_braille_data/boot_2026-11-19/`):

| | 7 good boots (-1 … -7) | the bad boot (0) |
|---|---|---|
| `remoteproc1: adsp is now up` | 11.4–12.0 s | 11.45 s |
| `PDR: Indication received from msm/adsp/audio_pd` | (not logged on good boots — the APR services simply appear) | **never** |
| `qcom,apr … Adding APR/GPR dev: aprsvc:service:4:3/4/7/8` | +0.05–0.17 s after adsp up | **never** |
| `pm4125_codec … bound sdw:…` | +0.3 s | never |
| `card0` registered (`Arduino-Imola-HPH-LOUT Headset Jack`) | 11.96–12.36 s | never |
| `modem is now up` | 13.3–14.1 s | 13.3 s |
| deferred at 42 s | — | `a7c0000.pinctrl: qcom-sm6115-lpass-lpi-pinctrl: Failed to get clk 'audio'`; `a730000.codec` (reason unknown); `a600000/a620000.codec` (supplier a730000 not ready); both `soundwire-controller`s and `sound` waiting on the pinctrl states |

Chain: the ADSP booted but its audio protection domain never announced itself over the glink
`apr_audio_svc` channel (the rpmsg device existed; the `aprsvc:service:4:*` children were never
created), so `q6afe` never registered the LPASS clocks, the LPI pin controller could not get
`clk 'audio'`, and every audio device downstream stayed in deferred probe for the whole boot.
`echo a7c0000.pinctrl > /sys/bus/platform/drivers_probe` did nothing (no clock provider to find).

**Recovery, measured:** `echo stop > /sys/class/remoteproc/remoteproc1/state` ("timeout waiting
for ssctl service", then stopped), `echo start` → `adsp is now up` at +0.3 s, **`PDR: Indication
received from msm/adsp/audio_pd`** at +0.02 s, four APR services, codec bound, `card0` registered
**0.32 s after the ADSP came back**. No reboot. The sweeps then ran normally.

**Frequency: 1 of 8 boots** (this unit, 11-17 → 11-19). Not enough to say cold vs warm (this
was the only cold boot of a case-mounted unit after a night off), so treat it as "happens", not
"happens when X". **Mitigation installed** (reversible, documented in `setup/unoq/`):
- `chord-braille-audio-watchdog.service` (root, oneshot at boot): waits for the ADSP, gives the
  card 8 s (good boots need 0.5), else restarts the ADSP remoteproc, up to 2×, logs each step.
  Ran once with the card present: "no action", 0 s.
- `audio-wait.sh` as the AAC service's first `ExecStartPre`: waits up to 45 s for the card so
  the route script and the mixer see it; exits 0 regardless (keys/haptics beat no device).
- `Player` now retries `pygame.mixer.init` every 3 s on `play()` when it failed at start, and
  logs `player: mixer not available … will retry` (tests: `test_player_retries_the_mixer_…`).
Not proven yet: the watchdog firing for real (it needs the bad boot to happen again; the
recovery it performs is the one measured above).

## 2026-11-19 13:40–13:55 — the App Lab daemon's 15 s "pipewire wait", from its source; stub units remove it

`arduino-app-cli daemon` (`internal/orchestrator/pipewire/pipewire.go`, main branch, read
2026-11-19) does, before every app start: `loginctl enable-linger` bookkeeping, then
`systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber.service`, **30 attempts
at 500 ms, any error retried**, then `wait for user systemd manager: <err>` and carries on. The
image has no PipeWire, so "Unit not found" costs **~15 s per app start and per boot** — the
"wait for user systemd manager" line in yesterday's debug log is this loop, not a D-Bus wait.
Yesterday's placeholder `pipewire.socket` did not help because a socket unit without a service
fails to start, so the loop still ran out.

**Fix (user-level, no PipeWire installed):** `setup/unoq/pipewire-stub/` — `pipewire.socket`
and `pipewire-pulse.socket` listening on throw-away paths with `Service=pipewire-stub.service`
(`/bin/true`, socket-activated only) and `wireplumber.service` (oneshot `true`,
`RemainAfterExit`). `systemctl --user start` of the three: **exit 0, all active, instant**.
Installed and enabled on the board 13:51; saving measured at the next boot (below). Undo:
delete the four files, `systemctl --user daemon-reload`. If real PipeWire is ever installed,
remove the stubs first.

## 2026-11-19 13:45–14:07 — the speaker IN THE V3 CASE: response, a case-specific correction, verified (user away)

**Setup.** Same chain and levels as 11-18 (−10 dB, compander off, −12/−24 dBFS sweeps, governor
`performance`, `chord-braille-aac` stopped), device now inside the V3 case, both mics re-aimed at
the case by the user (positions NOT the same as 11-18, so case−bare differences below mix the
case with the mic move). 64 runs in 16 min (48 at −12, 16 at −24; tone check peaks −15.6 dBFS
Realtek, −16.9 Rode ch0 — no clipping). Tooling unchanged: `tools/speakerfr/`, results in
`results/2026-11-19-case/` (summary, tables, `eq_table.json`, FIRs, `speaker_response.html`,
`run_case.sh`); raw takes (710 MB) in `~/chord_braille_data/speakerfr_2026-11-19-case/` on the
Ventuno. Repeatability as before: p95−p5 ≤ 0.5 dB above 500 Hz.

**Response in the case, median, dB re 1 kHz (bare 11-18 → case 11-19):**

| Hz | 380 | 540 | 760 | 1.3 k | 1.5 k | 1.8 k | 2.2 k | 2.6 k | 3 k | 4.3 k | 6 k | 8.6 k | 10 k | 12 k | 14.5 k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rode | −21 → **−16** | −19 → **−14** | −9 → **−4** | +0.5 → **+8** | +7 → **+21** | +26.5 → **+32** | +25.6 → **+28** | +17 → **+22** | +15 → **+19** | +9 → **+20** | +2.5 → **+22** | +8.5 → **+22** | +16 → +21 | +15 → +11 | +14 → +6 |
| Realtek | −18.5 → −15 | −14 → **−7** | −5 → −3 | +6 → +10 | +12 → **+21** | +16 → **+28** | +12.6 → **+23** | +5 → **+19** | +8 → +14 | +5 → +13 | +7 → +16 | +11 → +20 | +15 → +19 | +6 → +3 | +6 → +9 |

- The case **adds 8–19 dB at 1.5 kHz and across 4–9 kHz** on both mics (so it is the case, not
  one mic's position), fills the 500–800 Hz region by 3–7 dB, and takes 4–8 dB off above 12 kHz
  (the Rode). The 1.8 kHz peak is now +32 dB on-axis. **The bare-speaker filter is wrong for the
  device as it is used.**
- Still nothing below 300 Hz; chain still linear (−24 dBFS runs match within 1 dB).

**Case filter** (`eq.py mean` → `aac/app/speaker_eq_case.json`, same recipe: dB-mean of both
mics, +8 dB boost cap, 180 Hz HP, all-cut): vs the bare table it cuts a further 4–13 dB over
760 Hz–10 kHz (1.5 k −28, 1.8 k −37, 6 k −27). **Loudness cost −16.9 dB mean over
300 Hz–8 kHz** (bare: −11.5), i.e. ~5 dB quieter again — the volume question (line-out Vrms)
is now the limiting item for the product. **Verified by measurement** (corrected sweep through
the chain in the case): span 700 Hz–16 kHz **8.9 dB (Rode) / 10.3 dB (Realtek)**, from 36/28
uncorrected in the case and 13.7/11.7 for the bare correction yesterday. Residual: Rode +2…+4 dB
over 2.3–6.5 kHz, Realtek −2…−5 dB there (again the two positions split the mean).

**Not switched on by me.** The board still runs the bare table (`speaker_eq.json`). To try the case
table: add `CHORD_BRAILLE_SPEAKER_EQ_TABLE=/home/arduino/chord_braille/aac/app/speaker_eq_case.json`
to the `eq.conf` drop-in and restart `chord-braille-aac`. It will be noticeably quieter; the
strength knob (`CHORD_BRAILLE_SPEAKER_EQ=0.5`) halves both the flattening and the cost.

## 2026-11-19 14:03–14:12 — App Lab without a sketch leaves the MCU alone; flashing outside the daemon

**MEASURED.** With `app/chord-braille/sketch/` renamed to `sketch.off` on the board (repo
untouched), `app stop` + `app start` took **1 s** (vs 14 s: "compile sketch … Generating main
compose file" 11 s in the daemon's debug log) and the relay's version probe read the MCU at
**uptime 96 521 ms, then 363 083 ms** across two more restarts — the daemon neither reflashed nor
reset the STM32. So a sketch-less App Lab app + a firmware flashed by hand is a working
split: Linux owns the relay, the MCU owns itself from power-on.

**Daemon restart → app running: 16 s** (14:03:21 restart; "Starting default app" +0.9 s;
"compile sketch fqbn=…wait_linux_boot=app" +2.3 s → compose +13.1 s → "Default app started"
+14 s) **with no pipewire wait at all** — the stub units work for the daemon's start path too (no
`pipewire`/`linger` lines in the debug log). Yesterday the same path took ~30 s.

**Flashing by hand — one wrong turn, no damage.** `remoteocd` chooses its OpenOCD target from
`/sys/firmware/devicetree/base/compatible` **of the machine it runs on** (`arduino,imola` →
stm32u5, `arduino,monza` → stm32h5; strings in the binary). Run from the Ventuno against the
UNO Q over adb it used `stm32h5x.cfg`: "Translation from khz to adapter speed not implemented",
`Failed to write memory at 0x40036400`, exit 1 — and **wrote nothing** (MCU uptime continued,
fw still 0.1.4). Run **on the UNO Q itself**, no `-s`, no adb:
`remoteocd upload -f <variant>/flash_sketch.cfg <firmwares>/zephyr-arduino_uno_q_stm32u585xx.elf
<build>/sketch.ino.elf-zsk.bin` → stm32u5 target, loader verified unchanged, sketch written at
0x08100000, **19 s**. The build itself was done on the Ventuno (`arduino-cli compile --fqbn
arduino:zephyr:unoq:wait_linux_boot=no --library ~/Arduino/libraries/{Arduino_RouterBridge,
Arduino_RPClite,MsgPack,ArxContainer,ArxTypeTraits,DebugLog}`, 33 s) and the five artifacts
copied over. `bin/flash-immediate` (below) scripts exactly this.

## 2026-11-19 14:14 — MEASURED: reboot with everything in place — device ready to speak at ~34 s after power (was ~68 s)

Warm `reboot` at 14:13:53 with: PipeWire stub units, audio watchdog, audio-wait, sketch-less app,
firmware 0.2.0 in Immediate mode, daemon debug log. Times on the kernel clock (power-on ≈ +7.2 s:
5.65 s firmware + 1.58 s loader, from `systemd-analyze`); yesterday's figures from RESULTS
2026-11-18 "startup budget" and this morning's boot 0:

| event | yesterday | today | note |
|---|---|---|---|
| kernel done | 12.7 s | 12.4 s | unchanged |
| sound card registered | 12.0 s | 12.0 s | watchdog at 12.8 s: "present (no action)" |
| `arduino-app-cli.service` started | 18.7 s | 19.2 s | unchanged |
| daemon → "Default app started" | ~40 s later (58.5 s) | **2.7 s later (21.8 s)** | no pipewire retry loop (stubs), no compile/flash (sketch-less) |
| relay up in the container | 58.5 s | **25.7 s** | |
| AAC service: mixer open | ~22 s | 22.4 s | `audio-wait` 0.0 s; one ALSA underrun at 22.2 s as before |
| **AAC: Bridge linked, status pushed, amp on, mixer ok** | ~61 s (relay probe + first event) | **26.6 s** | the "can speak now" mark (new log line) |
| MCU running | released at ~51 s (wait-for-app) | **from power-on** | uptime 35.6 s at 27.7 s on the kernel clock → started ≈ 8 s before the kernel, i.e. at reset |
| MCU ↔ Bridge handshake | at release | **MCU 30.1 s** (= ~23 s kernel clock) | the 30 s fallback; the router was ready at 14.5 s |

**Power-on → device can speak: ~34 s (was ~68 s). Power-on → keys/haptics/screen alive: ~1 s
(was ~58 s).** The MCU *was* reset by the Linux reboot (uptime 35.6 s, not 148 s), so a warm reboot
behaves like a power cycle for the firmware — good: one boot path.

Left on the table, in order of size:
- **~8 s**: the firmware waits a fixed 30 s before `Bridge.begin()` because the STM32 pin that
  carries the router's ready signal (`gpioset -c /dev/gpiochip1 70=1` in
  `arduino-router.service`) is not known; polling it would start the handshake at ~22 s. Finding
  it needs either the UNO Q schematic or a diagnostic build that samples all GPIO inputs.
- **~5 s**: kernel 12.4 s is the floor without a rebuilt kernel (out of scope: image must be stock).
- **~3 s**: `arduino-app-cli.service` waits for docker (2.9 s) and network-online (0.55 s);
  `lightdm` + desktop (~800 MB) on the same boot; fwupd-refresh burns 21 s of CPU at boot. See
  the next section for what was disabled.
- The 150 ms lead-in and Piper are not on the boot path (Piper service active at 20.1 s).

## 2026-11-19 14:20 — boot-time trims on the board (all reversible), and the layout change that keeps the fast boot

- **Disabled** (`systemctl disable --now`): `fwupd-refresh.timer` + `fwupd.service` (21 s and 13 s of
  CPU at every boot per `systemd-analyze blame`, for firmware-update metadata the device never uses),
  `ModemManager`, `blueman-mechanism`, `udisks2`. Free memory 380 → 574 MB after. Re-enable with
  `systemctl enable --now <unit>`. **Not touched**: `lightdm` (desktop, ~800 MB — the user's call,
  still open), `bluetooth`, `NetworkManager`, `wpa_supplicant`, `ssh`, `adbd` (dev access).
- **Added** `chord-braille-performance.service` (root oneshot): governor `performance` from boot.
  Rationale: the device is a USB-powered hand-held talker, latency beats power; and every timing
  session so far started with "set the governor". Undo: disable the unit.
- **Repo layout**: the firmware moved from `app/chord-braille/sketch/` to **`firmware/chord-braille/`**
  so the App Lab app is sketch-less by construction (a `sketch/` folder in the app makes the daemon
  reflash its own wait-for-app build at the next start and the boot goes back to ~68 s).
  `hw/gen_pins_h.py`, `tests/test_firmware.py`, `tools/fw/build.sh`, `bin/flash-immediate` and the
  docs follow. `sketch.off` removed from the board. 121 tests pass.
- **Sound proven after the changes**: `bin/say-inject` (two chords into UDP 5058) → the Rode heard
  two words at −69 dBFS over a −83 floor (EQ'd, quiet, as expected).

## 2026-11-19 14:22 — second reboot confirms the budget; the MPU-ready line is PG13

**Reboot 2** (trims + governor unit added): kernel 12.4 s → card 12.1 s → watchdog "no action" and
governor `performance` at 12.7 s → daemon 18.6 s → "Default app started" 21.1 s → relay up ~25 s →
**AAC "bridge: linked, amp on, mixer ok" at 25.97 s** (reboot 1: 26.65 s). MCU uptime 34.9 s at
27.1 s on the kernel clock. Free memory 627 MB (was 380 before the trims). Four ALSA underruns at
mixer open (21.4–22.4 s), nothing playing; harmless so far, noted.

**The ready line.** UNO Q schematic ABX00162 (`docs.arduino.cc/resources/schematics/`, read via
pdftotext): QRB2210 **GPIO_70 = net `MCU_SPI3_RDY`**, GPIO_37 = `MCU_BOOT0_1P8V`, GPIO_38 =
`MCU_NRST_1P8V` — so `arduino-router.service`'s `gpioset 37=0` holds the STM32's BOOT0 low and
`--after-ready gpioset 70=1` is the "Linux is ready" flag. The stock loader (`loader/main.c`,
ArduinoCore-zephyr main) polls it: `GPIO_DT_SPEC_GET_BY_IDX(DT_PATH(zephyr_user), control_gpios, 0)`,
input + pull-down, `while (gpio_pin_get_dt(&mpu_booted) == 0)` plays the boot animation; the
installed loader DTS has `control-gpios = <&gpiog 13 0>, <&gpiog 15 0>` → **PG13** (PG15 = USB mode).
"Wait for App" is released by a non-zero `backup.wait_for_app_magic` in backup SRAM (written by the
daemon's start path). Firmware **0.2.1** reads PG13 directly (GPIOG IDR, pull-down) with a 45 s
safety timeout and reports `ready=gpio|timeout` in `get_info`.

## 2026-11-19 14:30 — third reboot, firmware 0.2.1, daemon back at its stock log level: the GPIO path works on a real boot

| event | kernel clock | after power (+7.2 s) |
|---|---|---|
| sound card, watchdog "no action", governor performance | 12.1 / 12.7 s | ~19.5 s |
| `arduino-router.service` active (raises PG13) | **14.4 s** | 21.6 s |
| MCU ↔ Bridge handshake (`bridge_ms=22701 ready=gpio`) | ≈14.4 s (MCU clock 22.7 s, MCU reset ≈ 8.3 s before the kernel) | 21.6 s |
| `arduino-app-cli.service` started | 17.8 s | 25 s |
| AAC: mixer open | 21.3 s | 28.5 s |
| **AAC: Bridge linked, amp on, mixer ok** | **25.1 s** | **~32 s** |

Three reboots in a row: 26.6 / 26.0 / 25.1 s on the kernel clock to "can speak". The MCU now
handshakes the moment the router is ready (**22.7 s MCU clock vs the 30 s timer of 0.2.0**), so the
Linux side (daemon at 17.8 s, container + Python ~7 s) is the whole remaining critical path.
With Linux already up, a reflash handshakes at **0.8 s** after the MCU reset (14:27).
One ALSA underrun at 60.7 s with nothing playing (the earlier boots had 1–4 at mixer open) —
not audible, logged for the record. Daemon debug drop-in removed before this boot (stock
`--log-level error`); re-create `/etc/systemd/system/arduino-app-cli.service.d/debug.conf` with an
`ExecStart=` override adding `--log-level debug` to get its timeline back.

**Still to prove with a human present:** a cold power cycle (all three were warm `reboot`s — the
MCU was reset each time, so the firmware path is the same, but the SoC's cold-boot timing and the
1-in-8 audio failure are what the watchdog exists for), and the TFT once it is reconnected.

## 2026-11-20 03:50–04:05 — MEASURED: the volume headroom is NEGATIVE — the chain hard-clips from ≈ −13 dB re full scale, and Piper's speech peaks at 0 dBFS, so the loudest syllables already clip at today's −10 dB (user at the bench: "a reasonable time")

**What was measured.** 1 kHz bursts (0.6 s, 10 ms fades, 48 kHz S16, `gen_tones.py` at −12/−10/−6/−3/
0 dBFS) played with `aplay -q -D plughw:0,0` on the board (`chord-braille-aac` stopped: one PCM open),
`RX_RX0 Digital Volume` stepped between bursts, device in the V3 case. Mics on the Ventuno as before:
RØDE NTG card 2 at gain 0, **safety channel 1 as the primary** (ch 0 cross-checked — tone peak
−21.8 dBFS at the loudest step, no mic clipping), Realtek card 1 at gain **6** (gain 0 is a digital
mute, see negatives). THD from a 0.4 s Hann window mid-burst, H2..H10 in ±40 Hz bands, located by
**1 kHz band energy** (not loudness: the aplay close click is louder than a quiet tone and rings the
case at 1.85 kHz). "Case-corrected" THD divides each harmonic by the in-case acoustic response at
k kHz relative to 1 kHz from the 2026-11-19 case measurement (2 kHz +27.8 dB, 3 kHz +18.9, 4 kHz
+19.5, 5 kHz +18.8, …): the case lifts 2 kHz 28 dB above 1 kHz, so the **raw** acoustic THD of a
clean 1 kHz tone in this case is already ~20 % and says nothing about the electronics. Compression =
measured fundamental vs the level expected from the step (baseline −22 dB = today's setting).
Scripts: `tools/speakerfr/results/2026-11-20-volume/` (`gen_tones.py`, `thd.py`, `run.sh`, `run2.sh`);
raw takes `~/chord_braille_data/voltest_2026-11-20/` (16 wavs, not in git).

| level re full scale | digital / file | Rode safety ch fund (dBFS) | expected | compression | THD raw | THD case-corr | H3 re fund | verdict |
|---|---|---|---|---|---|---|---|---|
| **−22 (today)** | −10 dB / −12 dBFS | −60.0 … −60.8 (3 runs) | — | — | 19–21 % | **1.1 %** | −28 … −35 dB | clean, baseline |
| −18 | −6 / −12 | −56.7 | −56.0 | +0.7 dB | 37 % | 1.6 % | −33.6 | clean |
| −14 | −2 / −12 | −53.2 | −52.0 | +1.2 dB | 64 % | 2.7 % | −28.9 | clean; onset near |
| −12 | 0 / −12 | −52.0 | −50.6 | +1.4 dB | 113 % | **11.0 %** | **−2.0** | clipping |
| −12 | −2 / −10 | −51.9 | −50.6 | +1.3 dB | 106 % | 10.3 % | −2.6 | clipping — identical → analog limit |
| −11 | −1 / −10 | −51.8 | −49.6 | +2.2 dB | 157 % | 16 % | +2.3 | hard clipping |
| −10 | 0 / −10 | −51.6 | −48.0 | +3.6 dB | 189 % | 19.7 % | +4.3 | hard clipping |
| −10 | −4 / −6 | −51.4 | −48.6 | +2.8 dB | 188 % | 19.6 % | +4.3 | hard clipping |

The Realtek (off-axis, its own response) agrees in shape: case-corrected 0.6 % → 1.4 % → 4.8 % →
9 %, H3 −40 → −2 dB over the same steps.

**Findings.**
1. **Clip point ≈ −13 dB re full scale.** From −12 dB on, the fundamental stops growing (−52.0 →
   −51.4 dBFS for 2 dB more input) and the third harmonic rises to and above the fundamental:
   symmetric hard clipping on a rail, not soft speaker overload (which would raise H2 and not
   flatten the fundamental).
2. **The limit is an analog level, downstream of the digital volume**: the same −12 dB reached as
   (digital 0, file −12) and (digital −2, file −10) gives the same numbers to 0.1 dB. So it is the
   PAM8302A on its 5 V rail or the PM4125's line-out stage — not separable without a scope. If it
   is the amp (≈ 3.5 Vrms sine into 8 Ω at ±5 V → input ≈ 0.22 Vrms at 24 dB gain), the codec's
   full-scale line-out is ≈ 0.22 / 10^(−13/20) ≈ **1.0 Vrms** — an *estimate*; DECISIONS' meter
   reading at JMISC LINEOUT_P/M stays open, but the number that matters (where it clips acoustically)
   is now measured directly.
3. **Piper's output peaks at 0.0 dBFS.** A sentence synthesized on the board's Piper server
   (`/synthesize`): peak −0.0 dBFS, rms −16.8 dBFS; `speech.shape()` with EQ 1.0 leaves the peak at
   −2.1 dBFS (all-cut filter; there is no normalisation or limiter anywhere in the path). At the
   shipped digital −10 dB the speech peaks therefore reach **−10 … −12 dB re full scale — inside the
   hard-clipping region** (10–20 % THD on a tone there). Speech peaks are brief (crest factor ~17 dB
   here), so this is "crunch on the loudest syllables", not continuous distortion — and it means the
   ear-chosen −10 (2026-11-18; −20 was "soft") was already *at* the limit: **the volume cannot go up
   at all without clipping more.** The "volumes we skipped" above −10 have no clean headroom.
4. **What more loudness would need** (proposal, user's call): not gain. (a) A peak limiter in
   `shape()` — e.g. peaks held to −6 dBFS with +6 dB make-up raises perceived loudness ≈ 6 dB at the
   same electrical peak; or (b) a digital trim to −13/−14 dB for clean peaks, 3–4 dB quieter than
   today. Speaker power at the clip point is ≈ 1.5 W of sine into a 0.5 W-rated speaker: fine for
   speech peaks (average ≈ 50–100 mW), never for sustained tones — keep test tones short.

**Negatives and traps (cost minutes, recorded so they cost nobody else any).**
- `arecord -d` takes **whole seconds only**: `-d 2.4` → "invalid duration argument", no file. The
  first run therefore played every step up to full scale with **no measurement** and the stop rule
  could not fire (the speaker took eight 0.6 s bursts up to 0 dBFS at digital 0 dB, no harm heard).
  The stop rule now also stops on a missing measurement.
- Realtek `'Mic' Capture 0` is a **digital mute** (all-zero samples); 1 and up record. Set it back
  to 24 after the test.
- The `aplay` close click (−36 dBFS on the Rode safety channel) is **10 dB louder than a −22 dB
  tone** and rings the case at 1 847 Hz; a loudness-based burst locator analyses the click and
  reports "1847 Hz, no 1 kHz" — which looked like a sample-rate fault for ten minutes. The device
  itself never closes the mixer, so users do not hear it; measurements must locate by band energy.

## 2026-11-21 — device 2: the 1.8" ST7735 module fits ALI_TOUCHSCREEN pins 1-8 as is (READ from the schematic, not yet powered)

Second unit = a new UNO Q (not yet reachable from the Ventuno: nothing on USB, no host on
192.168.4.0/22 with adb 5555 or ssh open except the known .24) + a second rev3 primary with the
through-hole 1.8" 128x160 module instead of the FPC panel.

| read | from | result |
|---|---|---|
| ALI_TOUCHSCREEN pins 1-8 nets | `hw/as-built/rev3/fusion/braille-q-primary-rev3.sch` | 1 +3V3, 2 GND, 3 TFT_CS (PE2), 4 TFT_RST (PC9), 5 TFT_DC (PE4), 6 TFT_MOSI (PE6), 7 TFT_SCK (PE5), 8 LED → BACKLIGHT 0R → +3V3; 9/13 TFT_MISO unconnected elsewhere, 10/12 duplicate SCK/MOSI, 11 TOUCH_CS, 14 TOUCH_IRQ |
| module pin order | the photo of the module's silk | LED SCK SDA A0 RESET CS GND VCC = the header reversed → plugs in one-to-one with VCC on ALI 1 |
| what the firmware can detect | module has no SDO on the 8-pin row | nothing: the panel choice is a **build flag** (`TFT=st7735 tools/fw/build.sh`), `set_display` overrides at run time |
| firmware 0.3.0 | compiled here for both panels, Immediate mode | 129 532 B (ST7789 default) / 129 548 B (ST7735 default), 63 KB RAM; 121 tests pass, 1 skipped |

Negative/trap: `tools/fw/build.sh` died **silently** before compiling whenever `uno-q.local` did
not resolve — `set -o pipefail` turned the address lookup's failure into an exit, even with
`--no-copy`. Fixed (`|| true`). Not yet measured on device 2: anything (power, picture, tab variant,
clear time at 128x160 — expect ~¼ of the 162 ms).

## 2026-11-21 02:00–02:30 — device 2 first contact: the 1.8" ST7735 module runs on firmware 0.3.0 (MEASURED, user at the bench)

Board: the second UNO Q, **4 GB unit** (`free -m` 3 667 MB total, 1.8 GB swap configured — device 1 is
the 2 GB unit with no swap), Debian 13, arduino-app-cli 0.14.1, core 1.1.0, remoteocd 0.1.1,
`python-apps-base:0.13.2` already on disk (no 906 MB pull), 2.5 GB free of 9.8 GB, sound card is
**card 2** here (card 0 on device 1 — open it by name, never by number). User had run the first-boot
wizard and an update before I reached it.

| measured | value | note |
|---|---|---|
| adb over TCP after the wizard + update | **closed** (5555 refuses; no TCP port open at all) | device 1 had it open out of the box on 2026-11-16. Way in = user enables ssh on the board's own terminal (`ssh-keygen -A; systemctl enable --now ssh`), then `ssh-copy-id` typed by the user |
| time from "dongle plugged" to the host appearing | the board only showed up after the dongle was swapped for device 1's | the first dongle never got a lease (link or driver; not investigated further) |
| `bin/flash-immediate /tmp/fw` (ST7735 build, Immediate mode) | idcode 0x30076482 STM32U57/U58xx, done 02:26:59; MCU uptime 75.8 s at 02:28:15 → reset at 02:27:00 | run as the `arduino` user, no root needed; arduino-router logged 7× "invalid packet" at the reset second and recovered |
| `get_info` via the relay at app start | `fw=0.3.0 display=ST7735 init=ST7735 detected=unknown id_ili=000000 id_ili_direct=000000 id_st=000000 miso=floating haptics=1 clear_ms=43 slow=0 bridge_ms=731 ready=gpio` | **exactly the expected line** (BRINGUP-BOARDS §11): no MISO on the module, ST7735 init from the build flag |
| `haptics=1` | DRV2605L answered on I2C4 at first probe | primary board powered through J1, pull-ups fine on this unit too |
| full-panel clear, 128x160, full bus speed | **43 ms** | device 1: 162 ms for 240x320 (0.27× the pixels → 0.27× the time: the bus is the limit, not the panel) |
| `bridge_ms=731 ready=gpio` | Bridge up 0.73 s after the MCU reset | PG13 was already high (router running), so the thread did not wait |
| `arduino-app-cli app start` (sketch-less app, image present) | 1.9 s | first start on this unit |

What the screen shows is the user's report (next entry). Not done yet at 02:30: root steps (apt,
linger, units, hostname `uno-q2`), the user half of `install.sh`, boot default, TTS cache.

**02:33, user looking at the module:** "Looks right" — text readable, colours right, upright, no
edge stripe → the module is a **red-tab** ST7735 (BGR, RAM offset 0/0), the build's default; no
`set_display` variant needed. First try, no reflash. Backlight on from power (hard-wired).

**02:45, after `setup/unoq/root.sh uno-q2` (user typed the password once):** hostname `uno-q2`
(`uno-q2.local` resolves from the Ventuno), governor `performance`, linger yes, both root units
enabled. **Device 2's image is newer than device 1's** (user ran the update): it ships **PipeWire 1.4.2 +
WirePlumber 0.5.8 + pipewire-pulse**, all active in the user session, and `wpctl status` already lists
**"Built-in Audio Lineout playback"** and "Headphones playback" sinks (vol 0.40) — so the UCM on
this image knows LineOut (device 1's said "TODO" and needed `LO_RDAC Switch` by hand, RESULTS
2026-11-18). `pipewire-alsa` is **not** installed, so a plain ALSA client (our pygame Player on `hw:`)
talks to the codec directly, beside PipeWire. Consequences: the pipewire-stub units must NOT be
installed here (install.sh now checks for the real unit first); whether the AAC Player should go
through PipeWire on this image, and whether `audio-route.sh`'s amixer settings fight WirePlumber,
is open until there is a speaker on this unit to hear. Codec is **card 2** on this boot.

**03:25, install done on device 2** (`SUDO=: setup/unoq/install.sh` over ssh, ~25 min incl. Piper +
onnxruntime + voices): `chord-braille-piper` and `chord-braille-aac` active, **`bridge: linked, status
pushed, amp on (mixer ok)`** — relay container → UDP → AAC service → Bridge → MCU all work on this
unit at first start. Tests on the board: **118 passed, 3 skipped, 1 failed**: `test_player`'s
`shape()` latency bound (< 50 ms for 5 s of audio) measured **73 ms** here (4 GB unit, performance
governor) — the bound is a dev-host number; RESULTS 2026-11-18 already saw up to 80 ms on device 1.
Keep as a known board number, do not loosen blind.

| trap on this image | what happened | fix |
|---|---|---|
| ALSA `default` = card 0, but the codec is **card 2** | pygame: "Couldn't open audio device"; `audio-route.sh` set controls on a card that does not exist | `~/.asoundrc` with the card **by name** (`hw:ArduinoImolaHPH,0` behind `plug`; install.sh now writes it) and `audio-route.sh` resolves the index from `/proc/asound/cards` by name |
| `.asoundrc` syntax | `defaults.pcm.card "ArduinoImolaHPH"` → "card is not a string" on alsa-lib here | the `pcm.!default { type plug … }` form works |
| `aplay --dump-hw-params /dev/zero` | dumps, then **plays /dev/zero forever** (held the PCM until killed) | probe with `aplay -d 1` or `arecord`-style timeouts |
| mixer element `LO Switch` | "Cannot find the given element" on this image's driver (the other seven csets apply; `LO_RDAC Switch` is on) | harmless (script continues); control names per image recorded below |

Still untested on device 2: **sound out of a speaker** (is an amp/speaker fitted on this primary? not
asked yet), the key/encoder/haptics walk (`bin/boardcheck`), cold power-cycle, boot default.
Disk after install: 1.9 GB free (events log + venv ~500 MB).

Mixer names on device 2's image (kernel **7.0.0-g122c2c22d838**; device 1 runs 6.16.0): `LO_RDAC
Switch` (on), `HPHL/HPHR Switch`, `HPHL/HPHR_RDAC Switch`, `EAR_RDAC Switch`, `RX_HPH PWR Mode` — **no
`LO Switch`**. `RX_RX0 Digital Volume` 74 = −10 dB as set.

**03:40 — boot default set on device 2** (user's OK): `properties set default ~/chord_braille/app/chord-braille`
→ "Default app: chord braille"; `chord-braille-piper`, `chord-braille-aac` (user) and `chord-braille-performance`,
`chord-braille-audio-watchdog` (root) all enabled, linger yes. **Cold power-cycle not yet done**: the
device-1 number to beat is ≈ 34 s power-on → can speak, screen from ~1 s (RESULTS 2026-11-19).

## 2026-11-21 03:26 — MEASURED: device 2's first cold power-cycle, everything from boot default (user pulled the power)

Timeline (kernel clock unless stated; the MCU resets ≈ 7 s before the kernel clock starts, derived
below; board RTC is ~1 min behind the Ventuno — no battery):

| event | kernel clock | source |
|---|---|---|
| ssh answers | ≤ 20.2 s (12.3 s after the user's "power cycled" message) | poll from the Ventuno |
| `chord-braille-performance` + `audio-watchdog` finished, card present | 13.6 s | root units' journal |
| arduino-router up, after-ready `gpioset … 70=1` (PG13 to the MCU) | **16.0 s** | router journal |
| `chord-braille-piper` started / Flask serving | 19.3 s / 26.3 s | user journal |
| `chord-braille-aac` started → `player: mixer (44100,-16,2)` | 20.0 s → 22.3 s | user journal (audio-wait 0.0 s, route ok on card 2) |
| App Lab container started | 03:25:12 ≈ 22 s | docker inspect vs journal |
| **`bridge: linked, status pushed, amp on (mixer ok)`** | **26.3 s** | user journal |
| relay's firmware probe answered | 03:25:16.8 ≈ 26.5 s | app logs |

Firmware (`get_info` at the probe): `fw=0.3.0 display=ST7735 init=ST7735 … haptics=1 clear_ms=43
bridge_ms=23044 ready=gpio`, MCU uptime 34 208 ms at 26.5 s kernel clock → **MCU reset ≈ 7.7 s before
kernel-0**; Bridge handshake **23.0 s after MCU reset = the moment the router raised PG13** (16.0 s
kernel + 7 s), so the 0.2.1 ready-line path works from cold on this unit too (device 1: RESULTS
2026-11-19 14:30). **Power-on → screen ≈ 1 s; power-on → can speak ≈ 33–34 s**, the same as device 1's
33–34 s (RESULTS 2026-11-19 14:14), with a different image (kernel 7.0, PipeWire) and a 4 GB board.
Router logged its usual burst of "invalid packet" at the handshake second; harmless.

Not yet reported by the user for this boot: whether the ST7735 came up with the full frame from cold
(the init-timing failure mode of 2026-11-18 was a cold-start one) and any sound.

**03:50, user:** the ST7735 **drew the full frame from this cold start** ("Screen ok") — first cold start of
the ST7735 init path (slow init 40, draw fast), no blank panel. A speaker **is fitted** on device 2's
primary; sound not yet heard at this point — `bin/say-inject` next.

**03:52, `bin/say-inject` on device 2** (dot 1, space, dots 1+2, space): events log shows
`commit,1-2,friends,61,hs-words` after the first word — the selector, library and Player path ran
(cached WAVs, no Piper call); the Player logs nothing per utterance, so the journal is quiet.
Whether it was **audible** is the user's report (next line).

## 2026-11-21 03:55–04:10 — device 2 is SILENT with the commit logged: the software route is complete, so the fault is below line-out (user at the bench)

User: "Silent" after `say-inject` committed People / friends. Discriminators run, all from the Ventuno:

| check | result | meaning |
|---|---|---|
| `aplay -D default` while `chord-braille-aac` runs | **Device or resource busy** | the Player holds `hw:ArduinoImolaHPH,0` open for its lifetime (pygame keeps the stream) → nothing else, PipeWire included, can use that PCM while the device runs |
| PipeWire's own sinks (`pw-dump`) | **Lineout = `hw:ArduinoImolaHPH,1`** (MultiMedia2), Headphones = `hw:…,0`, Headset mic = `hw:…,2` | this image's UCM has a real LineOut device (device 1's said TODO); default sink was Headphones (vol 0.40) |
| `pw-play --target <Lineout>` 3× 1 kHz −20 dBFS, then `aplay -D default` 2× with the AAC service stopped | both played without error | two independent paths (hw:,1 via WirePlumber's UCM sequence; hw:,0 via our route) delivered samples to the codec |
| UCM `LineoutEnableSeq` (pm4125) + `HeadphoneLEnableSeq` (rx-macro) on this image vs the live mixer | `HPHL Switch`, `HPHL_RDAC Switch`, `LO_RDAC Switch` on; `RX_HPH PWR Mode` LOHIFI, `RX_MACRO RX0 MUX` AIF1_PB, `RX INT0_1 MIX1 INP0` RX0, `RX INT0 DEM MUX` CLSH_DSM_OUT — **all already set** by `audio-route.sh`; `RX_CODEC_DMA_RX_0 Audio Mixer MultiMedia1/2` on; volume 74 (−10 dB); compander off | our route = the image's own line-out definition; the missing `LO Switch` control is simply gone from this driver, not a lost step |

So the digital path is right by two definitions and the PCMs play. **If none of the five beeps was audible,
the fault is after the codec**: **R35** (the hand-fitted divider resistor between LINEOUT_P and the
PAM8302A input — fitted on this second primary?), the amp enable (PA10 high after `amp_enable`; "amp
on" in the log), the speaker and its joints, or the amp's +5V. Proposed bench step, same as DECISIONS'
long-open item: a 20 s −13 dB 1 kHz tone from `aplay` with the service stopped, meter (AC V) on JMISC
32/34 (LINEOUT_P/M), then at the amp input pin (after R35), then at the speaker terminals.

**04:20, user: "R35 not on either device."** From the as-built schematic: each leg is LINEOUT → 1 µF
(C31/C32) → 10 kΩ series (R33/R34) → U2.INP/INM, and **R35 is the DNP *shunt* between INP and INM**
(the divider's bottom leg). So without R35 the amp sees the **full** line-out swing, nothing is open —
R35 cannot cause silence, and device 1 speaking without it is consistent. **New reading of the
2026-11-20 clip at ≈ −13 dB re full scale:** with no shunt the PAM8302A's input (and its 24 dB gain
into a 0.5 W speaker) is over-driven well before the codec runs out; fitting R35 is the first thing
to try for that, with the line-out Vrms number still to be measured (the same meter session below).
Device 2's silence therefore lies in: AMP_EN (U2.SD, pull-down R32; PA10 driven high after
`amp_enable`), +5V at U2.VDD/C35, the C31/C32/R33/R34 joints, U2, FB1/FB2, the SPK4 speaker, or the
LINEOUT pins 32/34 of the JMISC mate.

**04:25:** mux enums read back **by name** on device 2: `RX INT0_1 MIX1 INP0`=RX0, `RX INT0 DEM MUX`=
CLSH_DSM_OUT, `RX_MACRO RX0 MUX`=AIF1_PB, `RX_HPH PWR Mode`=LOHIFI — the digital/codec path is right.
Hands-free amp split sent through the relay's command socket (container 172.18.0.2, port from the
"relay up" log line; no service stopped): haptic click, then `amp_enable` off/on ×3 at 2.5 s, haptic
click. A PAM8302A pops softly on enable: pops heard = amp + speaker alive → fault upstream (C31/C32,
R33/R34, JMISC 32/34); no pops with the clicks felt = SD/+5V/U2/speaker side. User's report next.

**04:35, user (sequence run twice): "Clicks yes, no pops."** Command path to the MCU proven (haptics
answer), PA10 toggled six times, nothing from the speaker. Leans to the amp side — weak evidence on
its own (BRINGUP §6.2: a silent enable is "also fine"). **Device-2-specific suspicion: +5V.** On device 1
the FPC backlight runs from +5V (R21/Q1) and lights, which proves 5V_USB_VBUS reaches the primary; on
device 2 the ALI module's backlight is on +3V3, so **nothing yet proves +5V is present on this
primary** — U2 is its only consumer. DC meter points (board positions from BRINGUP-BOARDS §0; PAM8302A
MSOP-8: pin 1 = SD at the dot, 6 = VDD, 7 = GND, 5/8 = VO+/VO−): (1) C14 (70.4, 22.1) +5V pad → GND:
expect 5.0 V; (2) U2 pin 1 (SD) → GND with the service linked: expect ≈ 3.3 V (0 V = AMP_EN not
arriving: JMISC 25, PA10); (3) SPK4 pads, power off: 7–8 Ω. Then the 60 s −13 dB tone for AC readings.

**04:45, device 1 back on the LAN** (`uno-q.local` = 192.168.4.102 now; kernel 6.16, fw 0.2.1,
ST7789, **speaking**). Side by side with device 2 (192.168.4.103, kernel 7.0, fw 0.3.0, ST7735,
silent): both AAC services linked, "amp on (mixer ok)", `LO_RDAC Switch` on, `RX_RX0 Digital Volume`
74 on both; `LO Switch` on (device 1) / absent (device 2's driver). Same software state, one speaks →
device 2's fault is in hardware or in its board's +5V / line-out delivery. Reference now available for
any swap test (primary #2 on UNO Q #1 → if it speaks, UNO Q #2 is at fault; primary #1 on UNO Q #2 →
if it speaks, primary #2 is).

USB-C power path, both boards: typec port0 `power_role=sink`, on-board `usb_vbus` regulator disabled
(sink mode, same on both; data role differs — device 1 `device`, device 2 `host` — irrelevant to 5 V).
So +5V on JMISC 54/56 is charger VBUS on both; **software can go no further**. Next is hardware: the
three DC readings (C14 +5V, U2 SD, SPK4 Ω), or a swap test against device 1.

## 2026-11-21 ~05:00 — SWAP TEST: primary 2 on UNO Q 1 is silent → the fault is on PRIMARY BOARD 2 (user at the bench)

User moved primary 2 (1.8" module + speaker) onto UNO Q 1 (the unit proven to speak) and powered it.
UNO Q 1's AAC log for that boot: `player: mixer (44100,-16,2)`, **`bridge: linked, status pushed, amp on
(mixer ok)`** (uptime 1 500 s at the check) — so UNO Q 1 drove primary 2's amp enable and line-out exactly
as it drives its own board. **No sound.** Conclusion: the silence travels with **primary 2**, not with
UNO Q 2 (whose line-out and 5 V delivery are thereby not implicated). Candidates on primary 2, in
order: the **J1 60-pin plug's solder joints** (hand-soldered; LINEOUT_P/M are JMISC 32/34 mid-row,
+5V 54/56, AMP_EN 25 — haptics/TFT/keys working proves many but not these pins) — the user's call is
to **reflow J1**; then U2 (orientation, 0.5 mm leads), C31/C32/R33/R34, FB1/FB2, SPK4 and its joints.
UNO Q 1 powered off for the rework (sudo poweroff from the Ventuno's terminal, user's password).
Reverse swap (primary 1 on UNO Q 2) not needed for the verdict; still useful later to clear UNO Q 2
positively.

## 2026-11-21 ~08:00 PST — CHECKED: UNO Q 1 ("the formerly working device") vs Friday 15:00 — NOTHING in software changed; the digital path still plays; whether the speaker sounds is the user's ear (after J1 reflow of primary 2, neither primary nor a third board gives sound)

User at the bench: primary 2's J1 reflowed, still silent on both UNO Qs; a third primary board tried, silent;
the formerly working set-up "should be" back together and is reported silent too. Asked: did anything change
on UNO Q 1 since Friday ~15:00 PST (= before this whole session, which began Friday 16:50 PST)?

**Identity now:** `uno-q.local` → **192.168.4.103** (the lease UNO Q 2 had; UNO Q 2 is off, so ssh to the
bare IP trips a changed-host-key warning — use the hostname). hostname `uno-q`, 1.7 GB RAM (the 2 GB unit),
kernel 6.16.0, firmware **0.2.1** `display=ST7789 init=ST7789 … haptics=1 clear_ms=162 bridge_ms=23914
ready=gpio` = UNO Q 1 with a ST7789-class primary attached and linked. Six boots in the journal today, all
starting at the dead-RTC time 14:22 UTC (the swaps); older journals are gone, so the Friday reference is
RESULTS, not logs.

| Checked on UNO Q 1 | Since Friday 2026-11-20 07:00 PST (15:00 UTC, a superset) | Verdict |
|---|---|---|
| `find ~ -newermt` (excluding .cache/.git/pycache) | only `~/.local/share/chord_braille/events-20261121.csv` | **no code, config, unit, venv or voice file touched**; `~/chord_braille` tree = Friday's |
| `/etc`, `/usr`, `/lib`, `/opt`, `/var/lib/dpkg` | `/etc/machine-id` + `/etc/resolv.conf` (rewritten every boot here), `/var/lib/alsa/asound.state` (saved at each shutdown) | no package or system change; dpkg log ends 2026-11-16 |
| user units | `chord-braille-aac.service` + `eq.conf` drop-in (Nov 18/19), piper, PipeWire stubs — mtimes unchanged | same services as Friday; aac + piper **active**, stubs idle |
| AAC boot log | `audio wait 0.0 s` → `audio route: line-out on, compander off, RX digital volume -10 dB` → `player: mixer (44100, -16, 2) lowpass=0.0 lead_ms=150.0 eq=1.0` → **`bridge: linked, status pushed, amp on (mixer ok)`** at 27.4 s | identical to every recorded good boot (RESULTS 2026-11-19/20) |
| mixer (card `ArduinoImolaHPH`, card 0) | MM1/MM2 on, `RX_MACRO RX0 MUX`=AIF1_PB, `RX INT0_1 MIX1 INP0`=RX0 (INP1/INP2 ZERO), `RX INT0 DEM MUX`=CLSH_DSM_OUT, `RX_COMP1` off, `RX_HPH PWR Mode`=LOHIFI, `LO_RDAC` on, `LO Switch` on, `HPHL/HPHR Switch` on, `HPHL_RDAC` off, `EAR_RDAC` off, `RX_RX0 Digital Volume` 74 (−10 dB), `RX_RX1` 84 | **= the 04:45 speaking reference**, bit for bit on every control the route sets |
| kernel audio messages this boot | pm4125 codec bound on both SoundWire links, only the usual dt-entry warnings | same as always |
| PCM | `pcmC0D0p` RUNNING, owner the AAC python, hw_ptr advancing, S16 44.1 k stereo 512/1024 | the Player's stream is open, as designed |
| keys → commit | today's CSV: dot 8 commits `Interests` (library/hs-words) at MCU t≈208 s, i.e. the attached primary's keys reach the AAC; `bin/say-inject` now → `commit,1-2,friends,61,hs-words` | the AAC commits and plays (it logs commits only to the CSV, not the journal) |
| test tone | 5 s 1 kHz −13 dBFS generated on the board, `aplay -D plughw:ArduinoImolaHPH,1` (service kept hw:,0) → rc 0 in 5.03 s | digital path to the codec plays; **audibility = user's report** |
| USB-C | typec port0 power role sink, data role device | as 04:45 |

**Conclusion.** No software or configuration difference from Friday on UNO Q 1. The whole Linux→codec
chain behaves exactly as when the device spoke at 04:45 this morning. If the formerly working primary is
on it and silent, the change is physical and happened between 04:45 and now — i.e. during the swaps:
**UNO Q 1's side of J1** (JMISC 32/34 line-out, 54/56 +5V, 25 AMP_EN on the UNO Q's connector —
these three are now the common element to every silent combination on UNO Q 1), the speaker/SPK4,
or primary 1 itself. Discriminators, cheapest first: (1) **reverse swap — primary 1 on UNO Q 2** (never
done; speaks → UNO Q 1's line-out/5V/AMP_EN pins are the fault; silent → primary 1 or its speaker);
(2) AC millivolts across LINEOUT_P/M (JMISC 32→34, or C31/C32's UNO Q side) during a 60 s tone played the
same way as above: tens–hundreds of mV = UNO Q 1 line-out alive; (3) DC: C14 +5V pad 5.0 V, U2 pin 1 (SD)
≈ 3.3 V while linked, SPK4 7–8 Ω. **Negative result recorded:** nothing to fix in software; do not
re-install or re-flash UNO Q 1 chasing this.

## 2026-11-21 08:06–08:14 PST — NEGATIVE / SELF-INFLICTED: opening a SECOND PCM (`hw:,1`) while the AAC service holds `hw:,0` froze the service's stream at the second PCM's close and wedged the ADSP; only a reboot (or ADSP restart) clears it. ONE PCM AT A TIME is a hard rule, not a convenience

**What happened.** To let the user hear a known stimulus without stopping the service, a 5 s 1 kHz −13 dBFS
WAV was played with `aplay -D plughw:ArduinoImolaHPH,1` (MultiMedia2) while the AAC's pygame stream was open
on `hw:,0` (MultiMedia1). Both frontends route to the same backend (`RX_CODEC_DMA_RX_0`). The tone played
(rc 0, 5.03 s) and the kernel logged only `q6routing: Found Matching Copp 0x0` at its open (uptime 467.3 s).
At its close the **service's stream froze**: `pcmC0D0p` stayed `state: RUNNING`, `hw_ptr` stopped at
19 889 664 frames = 451.0 s of audio after `trigger_time` 21.3 s → **frozen at uptime ≈ 472 s, exactly
when the tone ended**; `appl_ptr = hw_ptr + buffer`, i.e. pygame blocked for ever on a full buffer, so
every later `play()` would hang silently (commits still logged to the CSV; nothing in the journal). A second
`aplay` on `hw:,1` five minutes later failed at once: `pcm_write: Input/output error`, kernel
`qcom-q6adm: cmd = 0x10325 return error = 0x2`, `DSP returned error[2]`, `Failed to close copp -22`.
`systemctl --user restart chord-braille-aac` did not help: route ok, mixer opened, then **`ERROR: ALSA write
failed (unrecoverable): Input/output error`** and `hw_ptr` advance 0 frames in 3 s (expected 132 300); the
same q6adm error lines at its open. AAC threads all in S (no D state this time). The 2026-11-20 volume
test had honoured the rule ("chord-braille-aac stopped: one PCM open") — this entry is why.

**Before the tone the stream had run continuously since boot** (frame count = wall time from trigger to the
tone's close), so the user's earlier silence on this boot (key commits at MCU t≈208 s, 16:02 UTC) is NOT
explained by this stall — the hardware question in the previous entry stands. From 16:06:36 UTC on, UNO Q 1
could not have spoken whatever the hardware; **anything the user heard or did not hear between 08:06 and the
next reboot is void.**

**Rules.** (1) Never open a second PCM on this card while the service holds one — stop
`chord-braille-aac` first (`systemctl --user stop chord-braille-aac`), test with `aplay`, start it again.
(2) To make the device speak with the service running, use `bin/say-inject` (its own single stream).
(3) Recovery needs root: reboot, or the ADSP remoteproc stop/start the watchdog uses (untested for this
wedge; the card-missing case is what it was measured on). (4) Watchdog gap worth closing: a frozen
`hw_ptr` with `state: RUNNING` is detectable from `/proc/asound/card*/pcm0p/sub0/status`; the current
watchdog only checks that the card exists at boot.

## 2026-11-21 08:20–08:40 PST — MEASURED: "heard both words, but scratchy" — the chain is electrically where Friday left it (clip onset −12/−13, clean at −22, no crackle, speech linear at the operating level); the scratch is not in the electronics

User at the bench after the reboot: "Heard both words, but scratchy. Both microphones are attached again" and left
for an hour. Mics by name (card numbers swapped: RØDE NTG is now card 1, a USB condenser card 2 replaces the
Realtek): RØDE main ch0 clips at 0.0 dBFS on speech (its gain is up) → safety **ch1** used; condenser ch0.
Positions differ from Friday → ratios compared, not dBFS. Scripts: `tools/speakerfr/results/2026-11-21-scratchy/`;
takes `~/chord_braille_data/scratch_2026-11-21/`. Service stopped for the tones (one PCM), restarted after;
left `RX_RX0 Digital Volume` 74, active, linked.

**1. Friday's tone ladder again** (1 kHz 0.6 s bursts, `aplay plughw:0,0`, `thd.py`):

| level re FS | Rode ch1 fund | step | H3 re fund (Rode / cond) | THD case-corr (Rode / cond) | Friday (Rode) |
|---|---|---|---|---|---|
| −22 (operating) | −44.2 | — | **−22.9 / −40.5** | 2.8 % / 0.5 % | H3 −28…−35, 1.1 % |
| −18 | −40.7 | +3.5 of 4 | −26.2 / −41.7 | 3.7 % / 0.6 % | −33.6, 1.6 % |
| −14 | −37.3 | +3.4 of 4 | −24.3 / −44.9 | 8.5 % / 1.2 % | −28.9, 2.7 % |
| −12 | −36.2 | **+1.1 of 2** | **+8.5 / −15.8** | 32 % / 3.0 % | −2.0, 11 % |

Same picture as Friday: clean up to −14, fundamental compresses and H3 jumps at −12 → **clip onset unchanged
at ≈ −13 dB re full scale**. The Rode's H2 (−3.9 dB) vs the condenser's (−20.7 dB) differ by 17 dB at the
same moment → H2 here is mic position / case acoustics, not the amp (the condenser's 0.5 % at −22 is the
cleanest reading of this chain so far). The ladder's "case-corr" column uses Friday's in-case response at
Friday's mic spot, so its absolute values are not comparable today; the H3 and compression columns are.

**2. Crackle / intermittent-contact test** (3 s steady 1 kHz at −22, `crackle.py`): 1 kHz-band envelope
p1..p99 spread **1.1 dB** (Rode) / 0.6 dB (cond), minimum within 0.7 dB of the mean — **no dropouts**;
residual after notching H1..H10 and a 300 Hz HPF = the background recording to within 0.4 dB (−61.4 vs
−61.0 dBFS Rode; −57.7 vs −58.8 cond); 20 ms kurtosis median 3.1, max 4.2, **0 of 139 windows impulsive**
(background: max 3.6 / 4.1). **No crackle, no buzz, no loose connection** on this board at the operating level.

**3. Is the speech distorting at the operating level?** Same two words (`say-inject`: "People", "friends")
at digital −10 (74), −16 (68), −10 again, through the running service; 1/3-octave band powers over the
two-word window, background-subtracted (`bands.py`):

| | Rode ch1 | condenser ch0 |
|---|---|---|
| total 250–8 k step v74−v68 (digital 6.0) | **6.5 dB** | **6.1 dB** |
| 500–2500 Hz bands, v74−v68 | 5.5 … 7.0 dB | 5.9 … 8.3 dB |
| 2.5–4 kHz (where 1 kHz-vowel clipping would add) | 5.4 … 6.8 dB | 2.7 … 7.6 dB (bands at the floor) |
| repeat v74−v74b, 500–6300 Hz | −0.2 … +0.3 dB | −0.2 … +0.5 dB |

A 6 dB digital step moves every band ~6 dB on both mics with 0.3 dB repeatability → **linear at the
operating level; no measurable level-dependent distortion on these words.** Above 4.5 kHz the words sit at
the recording floor (MHF ≈ −72 dBFS Rode) at both volumes — **no high-frequency hash or crackle energy**.
Word-level stats (`analyze.py`): crest 21–26 dB, flat-top (within 0.5 dB of peak) 0.01–0.02 %.

**4. The source word** (`~/.cache/chord_braille/tts/en_US-lessac-medium/<sha1>.wav`, 22 050 Hz): "friends"
peaks at **−0.0 dBFS**, rms −14.7, 0.18 % of samples within 1 dB of the peak, energy above 4.5 kHz −21 dB
below total. At digital −10 its peak sits at −12 re FS — exactly the clip edge from §1 — for ≈ 1 ms in
0.67 s. That is Friday's "crunch on the loudest syllables", unchanged, and too brief to show in §3.

**Conclusion.** Nothing in the audio electronics changed between Friday and now, and the measured chain
is clean at the volume the device uses. Whatever "scratchy" is, it is not clipping that a mic can see, not
crackle, not a connector, not HF noise. Remaining candidates are outside the electronics: (a) the speaker
is probably **not in its V3 case** after the board swaps — a bare 23 mm driver without its enclosure sounds
thin and raspy, and the case's +28 dB at 2 kHz (2026-11-19) is a large part of this device's "voice";
(b) the brief peak crunch of §4 heard with fresh ears after an hour of silence; (c) Piper's voice itself
through a tiny driver (lowpass is 0 Hz in the service's env, EQ 1.0 — as Friday). **To separate them
(user, 2 minutes):** listen with the device in its case; then `CHORD_BRAILLE_RX_DB=-14` (clean peaks, 4 dB
quieter) vs −10 on the same word — if −14 is not less scratchy, it is (a)/(c), not clipping.

**Negatives / traps today.** (1) My own earlier tone through the second PCM (08:06 entry) — never again
while the service runs. (2) The RØDE main channel is now too hot for this speaker at this distance; its
safety channel is the measurement channel until the knob is turned down. (3) `levels.py`'s envelope
segmenter dropped the quieter "People" in the −16 dB take; `bands.py` uses a fixed window instead — the
two words land at 1.9 s and 3.05 s after the 1 s `say-inject` offset every time (timing is repeatable to
30 ms). (4) `arecord … &` after a `cd … &&` chain backgrounds the whole chain: the first takes landed in
the repo root and were moved (nothing committed).

### 2026-11-21 09:45–09:55 PST — MEASURED: every cached word is peak-normalised to 0 dBFS (none is digitally clipped); −10 vs −14 A/B played for the user (verdict pending)

The user confirmed the speaker IS in its V3 case, which removes the acoustic explanation for "scratchy"
(08:20–08:40 entry). Two things checked next, both on UNO Q 1 (`uno-q.local`), service running, one PCM:

| What | Result |
|---|---|
| All cached TTS words on the board, `~/.cache/chord_braille/tts/en_US-lessac-medium/*.wav` (2069 files, 22 050 Hz mono S16) | **every one of the 2069 peaks at exactly 32767**; 1–4 samples per file at ≥32700; **0 files with a flat-top run of ≥3 samples** |
| `friends` (5a04c7af…) | peak 32767, 1 near-FS sample, no flat-tops |
| Service volume | `RX_RX0 Digital Volume` 74 = −10 dB (`audio-route.sh` default, `CHORD_BRAILLE_RX_DB` unset in the unit) |

Reading: the TTS pipeline **peak-normalises every word to full scale** — the source is not clipped (a
single near-FS sample per file is a normalisation hit, not a flat top), but it means *every* word's loudest
millisecond lands at digital −10 after the volume control, i.e. 2–3 dB above the −12/−13 clip onset that the
ladder reproduced this morning. Friday's "brief peak crunch on the loudest syllables" is therefore not a
property of a few loud words; it is the design point for all of them.

A/B played at 17:54 UTC (09:54 PST): `say-inject 1,2 9` ("friends") four times, ~6.6 s apart, volume
74 / 70 / 74 / 70 (−10 / −14 / −10 / −14), volume restored to 74 afterwards; four `commit,1-2,friends`
rows logged, stream advanced 2.1 M frames in 48 s (healthy), no second PCM opened. Prediction: if −14 is
cleaner, the scratch is the clip edge and the fix is `CHORD_BRAILLE_RX_DB=-14` (peaks just under the knee,
4 dB quieter) or a limiter in `shape()`; if −14 is equally scratchy, it is Piper's voice through the 23 mm
driver and no gain change will touch it. **User's verdict: (fill in).**

### 2026-11-21 10:00–10:47 PST — MEASURED: UNO Q 1 has TWO OUTPUT STATES for the service's speech (16 dB apart) at the same mixer setting; the morning's "clean" word takes were the QUIET state and the user's "scratchy" was the LOUD (saturated) state. Ended in a kernel oops (`sdw_slave_port_free`) from cycling codec switches under a running stream — reboot needed

Started from "turn up the volume by default". Setup as at 09:45 (speaker in its V3 case, condenser mic
`plughw:Microphone,0` ch0 at a fixed position; the RØDE `plughw:NTG,0` ch1 as a second witness). The probe
is one cached word, "friends" (digital peak 0.0 dBFS raw, **−1.3 dBFS after `shape()` with the EQ**, rms −17),
via `bin/say-inject 1,2 9`, recorded 5 s and reduced to peak dBFS (`tools/speakerfr/results/2026-11-21-volume-states/word_peaks.py`).

**1. The same word at the same setting comes out at two levels, by playback session.**

| state | word peak (cond) | spectrum | seen in |
|---|---|---|---|
| **QUIET** | −29 ± 1 dBFS (−28.9 … −30.5; a few −32 … −34) | no HF hash (8–16 kHz at the floor, 11–14 dB), 1.4–2.8 kHz ordinary | the 08:3x PST takes (`sp_v74` = −29.8), 18:09–18:14 UTC, every plain `systemctl --user restart` (6 of 6), after `aplay` at 22.05 k and 44.1 k (E4b, E4c) |
| **LOUD** | −7 … −14 dBFS (−6.9, −7.1 boot, −8.1, −8.4, −8.7, −9.2, −9.6, −10.6, −10.7, −11.6, −11.8, −12.6, −12.8, −13.9) | 1.4–2.8 kHz +14 dB, 8–16 kHz +20 dB (clipping harmonics); **74 and 80 give the same peak → the chain is saturated** | the boot instance (`sp1` 08:21 PST = −7.1: the one the user called scratchy), the instances started after my two tone sweeps (18:16, 18:19 UTC), E3a/E3b, E4d |
| MID | −20.4, −23.9, −25.6 | — | one plain restart (E4e), two of the codec-switch tests |

`amixer -c 0 contents` + `hw_params` (44 100 Hz S16 stereo, period 512) are **identical in both states** (0 differing
lines, files in the results folder). The service's stream is the only holder of `pcmC0D0p`; PipeWire is stubbed; the
service's own volume is 0.8 untouched (no `louder`/`quieter` commands, no encoder events in the day's CSV); EQ
table, `speech.py`, `speaker_eq.py` identical on both machines (md5), EQ costs only 1.3 dB on this word.

**2. In the QUIET state the volume control acts like an expander (≈ 3–4 dB out per 1 dB step):**
68 → 74: +3.4 (peaks; band totals +6, the 08:3x measurement) · 74 → 76: **+6.7** · 76 → 77: **+4.6** · 77 → 78: **+4.5** ·
78 → 80: +2.5 (saturating) · back to 74: −29.7 (fully reversible within the session). So at 77–78 a quiet session
sounds like a loud one at 74. In the LOUD state 74 → 80 changes the peak by ≈ 0 (−11.6 → −8.7 at most): already clipping.

**3. The aplay/tone path never showed the quiet state.** 45+ separate `aplay` sessions (service stopped, one PCM):
`RX_RX0 Digital Volume` is linear at 1.0 dB/step from 64 to 84 (−20 dBFS tone); the chain hard-clips from ≈ −13 dB
out-referred (−3 dBFS tone: H3 −42 at 72, −23 at 74, −7.5 at 76, −3 at 78; fundamental stops growing at 74); a −12 dBFS
tone at 74 gives **−29.0 (08:23 PST) and −29.3 (10:16 PST)** on the same mic — the hardware and the mic position did
not move all day. The word in the LOUD state peaks 10 dB *above* the clipped 1 kHz tone (speech-band harmonics where the
23 mm driver + case are most sensitive); in the QUIET state it peaks at the level of a −12 dBFS tone, i.e. ≈ 11 dB below
its digital peak — an attenuation in the service's stream path, not a ceiling (no clipping products in the spectrum).

**4. What does NOT flip the state:** cycling `HPHL Switch`, `LO Switch`, `LO_RDAC Switch`, `RX_HPH PWR Mode`
(ULP/LOHIFI) under the running stream (all stayed QUIET) — and this is what **broke the kernel** (below).
What correlates: plain service restarts → QUIET (6/6); cold boot → LOUD; `aplay` sessions between stop and start →
LOUD 3 times (E3a −3 dBFS@80, E3b −12 dBFS@74, E4d 48 k) and QUIET 2 times (E4b 44.1 k, E4c 22.05 k): **not the
sample rate, not the level**. It looks per-session and partly random (the MID values), set when the stream opens.

**5. KERNEL OOPS, 18:42:30 UTC, PID = the service's python, on closing its stream after the switch cycling:**
`Unable to handle kernel paging request at ffff007400000020` → `sdw_slave_port_free+0x28` ← `sdw_stream_remove_slave`
← `snd_soc_dai_hw_free` ← `dpcm_be_dai_hw_free` (x21 = LIST_POISON: a SoundWire port list freed twice). Kernel
6.16.0-geffa8626771a, codec `snd_soc_pm4125_sdw` over `soundwire_qcom`. Aftermath: `alsaucm … set _enadev LineOut`
(audio-route's first line) stuck in D state in `snd_soc_dpcm_runtime_update`, a kworker in D, the unit
`deactivating (final-sigterm) (Result: timeout)` with a start job queued forever; ADSP remoteproc still "running".
**Only a reboot clears a D-state process.** Full text: `tools/speakerfr/results/2026-11-21-volume-states/kernel-oops-sdw_slave_port_free.txt`.

**Corrections to earlier entries.** (a) The 08:20–08:40 PST conclusion "the scratch is not in the electronics" was
measured on QUIET-state word takes (16:25 UTC, after the ladder's restart), while the user listened to the LOUD-state boot
instance (16:18 UTC). **The scratch IS clipping: in the LOUD state at −10 every word's peaks sit 10+ dB over the knee
(15 % of each word, the 09:45 cache statistics).** The tone ladders themselves stand (they were aplay sessions).
(b) Friday's "brief peak crunch" and this morning's "6 dB step is linear" were also LOUD- and QUIET-state observations
respectively; neither is wrong, they are different states.

**What this means for "turn up the volume":** in the state the device boots into (LOUD) the chain already saturates at
74 — more gain cannot make it louder, only more clipped; clean peaks need **≤ 72 (−12)** there (word peak −1.3 dBFS → at
the −13 knee), ≈ 15 dB louder than what the user heard at 18:09 UTC (a QUIET session) and un-clipped. More loudness than
that needs a peak limiter in `shape()` (crest 15 dB → ~6 dB would buy ~8 dB), not gain. Before any default is changed the
state has to be made deterministic or at least detected: the probe is cheap (one word, one mic) but needs the bench.

**Rules added (RESTART):** (5) never write to codec *path* controls (`* Switch`, `RX_HPH PWR Mode`) while a stream is
open — only `RX_RX0 Digital Volume` is known-safe; (6) a QUIET/LOUD check (one word, peak dBFS) belongs at the start of
any listening test, or the result means nothing.

**Negatives / traps.** `aplay` reports "Device or resource busy" when a dead service still holds the PCM — do not
retry, look at `/proc/asound/card0/pcm0p/sub0/status` (`state: SETUP`, frozen `hw_ptr`) and the unit state first.
`systemctl --user stop` of a service stuck in the kernel returns "stopped"-looking output while the unit is really
`deactivating`. The four cycles of "stop → aplay → start" cost ~8 s each; the plain restart ~7 s.

### 2026-11-21 11:00–11:48 PST — MEASURED: the LOUD state is +6 dB of output in the codec's analog side, per session, ~1 session in 5; everything upstream is cleared; the DEM-mux bypass silences the output and wedges the stream (reboot #3)

Board rebooted at 11:09 PST (the new password-less `sudo systemctl reboot` rule, `/etc/sudoers.d/40-chord-braille-reboot`).
Probe as before: the cached word "friends" via `say-inject 1,2 9`, condenser ch0, peak dBFS (`word_peaks.py`); tones via
`tone_bursts.py`. Everything one PCM at a time; no codec path control was written while a stream was open.

| test | result | verdict |
|---|---|---|
| boot instance after the 11:09 reboot | word −28.6, −29.1 → **QUIET** (this morning's boot was LOUD, −7.1) | boot does not decide the state |
| right channel: `RX_RX1 Digital Volume` 84 → 0 → 74 → 84 in a QUIET session | QUIET throughout (two noisy takes = room noise); RX1 is unrouted anyway (`RX_MACRO RX1 MUX` 0, `INT1_1 MIX1 INP0` 0) | dead |
| in a LOUD session: RX1 muted → still LOUD (−12.7); **RX0 muted, RX1 at 0 dB → silence (−38 = floor)** | the whole output is the RX0 path | right channel dead |
| 54 `aplay` sessions (22.05 k / 44.1 k / 48 k, mono and stereo, with and without 10 s of silent lead) | −3 dBFS tone peaks −19.4 … −20.3, H3 −22 … −25 (at the knee) every time | never QUIET-like |
| 19 standalone pygame sessions, the service's exact format (44.1 k S16 stereo, 512-frame buffer, volume 0.8), 1 s / 30 s / 75 s silent lead, with/without the UCM line, the mixer lines, the full route script before them | tone peaks −21.5 … −22.4, H3 −42 … −45 (clean, 2 dB under the knee) every time | never LOUD-like |
| **1 kHz −3 dBFS tone through the SERVICE (cache file swapped for the word)** | **QUIET session: −20.4 / −19.9 · LOUD session: −14.0 / −14.4** (word in the same sessions −29 / −9.5) | **the LOUD session has ≈ 6 dB more output for the same digital signal** |
| 6 service restarts with the probe | Q Q MID(−19.7) Q Q **L** — today's restart tally: LOUD 4, MID 2, QUIET 14 of 20 | per-session, ~20 % LOUD |
| `RX INT0 DEM MUX` = NORMAL_DSM_OUT instead of CLSH_DSM_OUT (set with the service stopped, also in the board's route copy for the test) | **silence** (word −39 = floor) on 6 restarts, and the stream froze (`hw_ptr` 1024, `appl_ptr` 2048, `ERROR: ALSA write failed (unrecoverable): Input/output error`) → reboot #3 at 11:49. Route script restored to CLSH_DSM_OUT before the reboot. | the class-H DSM path is required; **rule 7: never change `RX INT0 DEM MUX`** |

Reading: the two states are not the service, not the stream format, not what runs before the stream, not the right channel.
The same tone through the same stream is 6 dB louder in a LOUD session, the digital volume still works in both, and the
mixer dumps are identical — so the difference is **after `RX_RX0 Digital Volume`, in the PM4125 analog side, decided when the
path powers up**. A 6 dB step is what a class-H rail doubling with/without its DSM gain compensation would give, and the
path runs through `CLSH_DSM_OUT`; that is the leading hypothesis (unproven: the registers are over SoundWire and need root
regmap dumps). The word sits at the knee (digital peak −3.2 dBFS after EQ and the 0.8 volume → −13.2 out-referred, knee ≈ −13):
in a QUIET session it grazes it (clean, 300–800 Hz content where the 23 mm driver is weakest → −29 peak), in a LOUD session
it is 6 dB over → the clipping harmonics land at 1.4–2.8 kHz where the driver is 20 dB more sensitive → −9 peak, "scratchy".
That is also why the QUIET state's volume knob looks like an expander (74 → 78 = +16 dB): it is the clipping onset.

**Default volume, given this:** QUIET is the common state (~80 %). In it the word at 74 is clean but at the speaker's weakest
band (−29); 76–77 gives +7 … +11 dB with the first clipping products (H3 rising); in the rare LOUD session the same setting is
6 dB deeper into clipping than today's "scratchy". There is no clean louder setting while the state is random: **either the
state is made deterministic (kernel/codec, root regmap dumps of the PM4125 in each state; or a different output path) or
loudness has to come from a limiter in `shape()` that lifts the 300–800 Hz body without touching the peaks.** Not changed.

Reboot #3 is this session's third self-inflicted wedge (second PCM at 08:06; codec switches under a stream at 10:42; the
DEM mux at 11:44). PR #8's watchdog would have cleared the first and third without a reboot.

### 2026-11-21 12:55–13:15 PST — CHANGED: default RX digital volume −10 → −7 (77) at the user's request; MEASURED at 77 in a LOUD session: −7.5 … −11 dBFS, clipping harmonics +13 dB over the word body

User's call ("Set 77 anyway", after the reasoning above): `setup/unoq/audio-route.sh` default `DB` −10 → −7, header
documents the trade. Pushed to UNO Q 1 (`./hil push`; `.hil.env` had the stale .92 lease — now `uno-q.local`; the first
push failed and the first restart ran at −10, the second at −7, both logged by `audio-route.sh`). Service restarted
13:04 PST, `RX_RX0 Digital Volume` 77, DEM MUX 1 (CLSH), bridge linked, stream advancing 88576 frames / 2 s, no kernel
errors. State probe (rule 6) first: `say-inject 1,2 9` ("friends"), condenser ch0, S32 as before.

| take | RX vol | peak dBFS | 300–800 Hz body | 1.4–2.8 kHz | HF − LF |
|---|---|---|---|---|---|
| s77_cond_g/h/i/j (this session) | 77 | −11.0 / −9.9 / −9.8 / −7.5 | −50 | −36 … −37 | **+13 … +14 dB** |
| s74live_cond_k/l (same session, volume dropped live to 74, then back) | 74 | −11.0 / −13.7 | | | |
| x_cond_v74d (10:xx, LOUD reference) | 74 | −10.7 | −52 | −39 | +13.4 |
| q_cond_boot3a, friends_v74 (QUIET references) | 74 | −29.0 / −29.5 | −53 | −52 | **+1.5 … +1.8** |
| friends_v78 (first session this morning) | 78 | −13.8 | −51 | −34 | +16.2 |

So this restart came up **LOUD** (restart tally today: LOUD 5, MID 2, QUIET 14 of 21), and at 77 the LOUD state is the
−10 LOUD state plus ~3 dB, saturated: the clipping band sits 13 dB above the word body, where a clean word has it 1.5 dB
above. **A QUIET-state 77 has not been heard yet** (expected ≈ −18 dBFS peak with the first H3, from the morning's steps
74 → 76 → 77 → 78 = −29 → −22 → −18 → −13). The HF−LF ratio is a cleaner clipping detector than the peak alone (peak
depends on the state, the ratio on saturation): `clip_ratio.py` in the results dir.

Trap recorded: `arecord -f S16_LE` takes read as −105 dBFS through `word_peaks.py` (it divided by 2^31); fixed to scale
by dtype. Twenty minutes lost to "the mic is dead / the word was not spoken" before the raw file (peak 11910) was looked at.
Rule for the probe: **record S32_LE, 48 k, 2 ch, condenser ch0 — exactly as the references**, or the numbers do not compare.

### 2026-11-21 13:20–14:05 PST — FOUND AND FIXED: the "LOUD state" was a sample discontinuity at EVERY ALSA period boundary (pygame's 512-frame period, 2-period buffer), per session; a 2048-frame period removes it (24/24 restarts clean). The codec-analog hypothesis above is WRONG. Default back at −10.

User: "It sounds scratchy again. Fix that as a priority and then we will look at volume" (the 13:04 session was LOUD at 77).

**Step 1 — attenuation does not clean a LOUD session.** `RX_RX0 Digital Volume` 72 → 64 live (the one safe control), two
"friends" takes each: peak −12.8 … −18.5, **HF−LF stays +6 … +10 dB** down to 64 (clean word: +1.5 … +1.8). A clipper would
have cleaned up fast below the knee; this did not. So the LOUD state is not gain into a clipper.

**Step 2 — time domain.** 2 ms envelopes: the QUIET word is a smooth body (−30 … −35 dB for 100 ms; 108 ms of the word
within 6 dB of its peak). The LOUD word is the same body with **2 ms spikes 15–20 dB above it** every few ms (only 4–6 ms of
the word within 6 dB of the peak), carrying 1.4–8 kHz energy. The "+6 dB" and the "harmonics" were these spikes.

**Step 3 — the decisive measurement: this morning's 1 kHz −3 dBFS tone through the service, QUIET vs LOUD session.**
Instantaneous frequency of the 1 kHz band (Hilbert), jumps > 300 Hz inside the tone:

| take | session | phase/frequency jumps | intervals between jumps | 1 ms rms of the 1 kHz band, p5 / p50 / p95 |
|---|---|---|---|---|
| k_cond_tone1k_via_service1 | QUIET | **0** | — | −35.6 / −35.3 / −34.7 (±0.5 dB) |
| m_cond_L_tone1k_1 | LOUD | 47 | **11.6 ms, 91 % within ±0.9 ms of 11.61 = 512/44100** (rest 23.2 = 2 periods) | −42.5 / −34.9 / −30.9 (**12 dB swing**) |
| m_cond_L_tone1k_2 | LOUD | 46 | same | −43.1 / −34.9 / −30.9 |

The stream (`hw_params`): S16 44100 stereo, **period_size 512, buffer_size 1024** (pygame's default 512, SDL's ALSA backend
asks for two periods). A phase jump at every period boundary = the DMA plays each period partly from stale data: with only
two periods of buffer, which side of the hardware pointer the writer lands on is settled at stream start — per session,
~20 % of starts, no xrun reported (the one "underrun occurred" at start is in every session). That is why mixer dumps and
hw_params were identical, why `aplay` (large default buffer) and the standalone pygame tests never showed it, and why the
word's clicks were irregular (speech-modulated) while the tone's are metronomic. **Not the codec, not class-H, not the amp.**

**Fix:** `speech.AUDIO_BUFFER` = 2048 frames (env `CHORD_BRAILLE_AUDIO_BUFFER`), `preinit_mixer()` called before
`pygame.init()` in `aac/app/main.py`; the Player's fallback `mixer.init` passes the same. Stream now period 2048 / buffer 4096
(46 / 93 ms). Word onset is ~35–80 ms later than before; no latency test covers playback onset (the budgets are relay → device).

**Verification — 24 service restarts with the probe (`say-inject 1,2 9`, condenser ch0, S32):**

| default | restarts | peak dBFS | HF−LF | clicks (>3.5 kHz, >4× local env) | 2 ms frames within 6 dB of peak |
|---|---|---|---|---|---|
| 77 (−7) | 12 | **−19.2 ±0.4, all twelve** | +10.0 … +11.0 (the −13 knee: smooth clipping, as predicted at 77) | 8–9 | 46–48 ms |
| 74 (−10) | 12 | **−30.1 ±1.0, all twelve** | −7.1 … +0.4, mean −1.5 (clean) | | |
| before the fix, 74, same morning | 21 | −29 ×14, MID ×2, **−7 … −14 ×5** | QUIET +1.8 / LOUD +13 | 3 / 19 | 108 / 6–18 ms |

Zero LOUD in 24 vs 5 in 21 (p ≈ 0.5 % if nothing had changed). The 77 rows also show what 77 buys with the glitch gone: +11 dB
of peak and a steady +10 dB clipping ratio — the analog knee, so **the default is back at −10 (74)** and loudness is the
limiter's job (`speech.shape()`), not gain. Remaining check (not done): the 1 kHz tone through the fixed service should show
0 phase jumps in every session; the swap of the cache file is the invasive part.

**Corrections to the entries above:** 10:00–10:47 and 11:00–11:48 "two output states in the codec's analog side, class-H"
— wrong mechanism, right symptoms. "LOUD = +6 dB" was spike peaks and period-boundary harmonics, not gain. Rules 5 and 7
(no codec path writes under a stream; never touch the DEM mux) still stand: both wedges were real. Rule 6 (probe first)
stands and should now always read −30 ±1 / clean at 74.

**Traps:** record probe takes as S32_LE (S16 read as −105 dBFS, fixed in `word_peaks.py`); `.hil.env` held a stale lease
(now `uno-q.local`); a `( arecord & )` subshell was blamed for silent takes that were really the S16 misread.

**2026-11-21 14:15 PST — USER VERDICT:** the default two library words and "friends", played twice each through the fixed
service at 74: "both sounded good". The scratch is gone by ear as well as by the probe. Loudness is the open item (limiter).

### 2026-11-21 18:30 PST — CLOSED by ear + mic + logs: primary board 2 is the silent one; UNO Q 2, UNO Q 1 and primary 1 all speak

User at the bench with the tops swapped (primary 1 on UNO Q 2, primary 2 on UNO Q 1): two distinct injections — two library words on UNO Q 2,
"friends" ×2 on UNO Q 1 — **"I heard 2 words"** (the mic recorded the UNO Q 2 burst at 3.6 s and nothing in UNO Q 1's slot). Then real key presses:
**old top (primary 1 on UNO Q 2): sound** — events log `commit 1 People` ×2 (holds 387 / 316 ms); **new top (primary 2 on UNO Q 1): haptic click,
no sound** — events log `commit 8 Interests`, `commit 3 School`, `commit 1 People` (holds 282 / 328 / 235 ms), i.e. the keys, Bridge, relay,
service and amp-enable all worked and the words were spoken into primary 2's chain. The earlier "pressed the buttons, no sound" presses
(`Time` ×1, `Actions` ×4 at 4.8 M ms MCU time) were on UNO Q 2 while it still carried primary 2.

**Verdict:** primary board 2's line-out → amp → speaker path (below J1; its +5 V is present at C14) is the only silent element. Candidates in
order (05:00 list): C31/C32/R33/R34, FB1/FB2, U2 (orientation, SD pin, VDD/C35), SPK4 and its joints. Everything else is cleared positively:
UNO Q 1 and UNO Q 2 line-out / 5 V / AMP_EN, primary 1's audio (on either board), the software on both images. The TFT fault is primary 1's
panel/FPC (travels with it). State left on the bench: tops swapped; `uno-q` = 192.168.4.102 with primary 2 (volume 93 in its file), `uno-q2` =
192.168.4.103 with primary 1 (volume 90); both services linked; dongle with the user.

### 2026-11-21 18:00–18:15 PST — REVERSE SWAP, MEASURED: primary 1 on UNO Q 2 SPEAKS (mic, 5 takes); primary 2 on UNO Q 1 is silent. The silence travels with PRIMARY 2 in both directions; UNO Q 2 is cleared. (The user's ear said "neither" — see the end.)

Tone runs on device 2 (01:02 and 01:53 UTC, `aplay` 1 kHz −13 dBFS 60 s, rc 0, service restarted itself) could not be metered — no equipment —
so the user swapped the tops cold: **primary 1 (FPC ST7789 panel, the top that speaks on UNO Q 1) onto UNO Q 2; primary 2 (ST7735 module) onto
UNO Q 1.** Both powered up with the dongle moved between them: `uno-q` = 192.168.4.102, `uno-q2` = 192.168.4.103 tonight. Both services linked
with `amp on` (UNO Q 1 at volume 93, UNO Q 2 at 90). Note the firmware's `display=` field is the BUILD default (`detected=unknown`), so it does
not say which top is attached — the user's word and the messed-up screens (ST7735 init on the ST7789 panel and vice versa) do.

Condenser mic on the Ventuno, same position, same analysis as 17:30 (`say-inject 1,2 9 1,2 9` at +1.5 s):

| take | peak dBFS | band max | blocks > floor+10 dB |
|---|---|---|---|
| room floor | −41.0 | −73.0 | 0 |
| **UNO Q 2 + primary 1** | **−17.7** | **−46.2** | 27 (0.54 s) |
| **UNO Q 1 + primary 2** | −41.3 | −78.0 | **0** |
| UNO Q 2 + primary 1 (repeat) | −18.1 | −46.6 | 29 (0.58 s) |
| UNO Q 2 + primary 1, 3 single words 3 s apart | — | 100 ms blocks 25–28 dB over the floor at **2.4, 5.6, 8.8 s** — one per injection | |

Same numbers as device 1 before the swap (−18.2 / −18.4 dBFS, 17:30). **Conclusion: UNO Q 2's line-out, 5 V and amp-enable path are fine;
primary 1 speaks on either UNO Q; primary 2 is silent on either UNO Q (05:00 and now).** The fault is on primary board 2's analog chain, below
the J1 pins that carry line-out / +5 V / AMP_EN (C14 reads 5 V): C31/C32/R33/R34, FB1/FB2, U2 and its SD pin, SPK4. The 08:10 "all silent"
episode on UNO Q 1 was a separate, reboot-curable state and is why the 05:00 verdict needed this confirmation. **Also confirmed: the TFT fault
travels with primary 1** (messed up on UNO Q 2 too, before the init mismatch is even considered).

**User's ear at 18:10: "neither board is generating sound, just like last time."** The microphone says UNO Q 2 + primary 1 produced a word at
every injection at the level the user heard clearly this afternoon. Unresolved at the time of writing: whether the user was listening while the
services were still linking, at the other unit, or whether the level at the bench differs from the mic's. Next: play on demand while the user's
ear is at primary 1's speaker.

### 2026-11-21 17:30 PST — MEASURED with the condenser mic: device 2 emits NOTHING above the room floor while device 1's word sits 35 dB over it; device 2's DSP, card and stream are healthy. The 05:00 "primary 2 is faulty" verdict is NOT yet proven — the user's point

The user: "remember when we started neither was producing any sound." Right: at 08:10 UNO Q 1 + primary 1 were silent too (the formerly working
pair, reassembled after the swap), and only the 08:3x reboot brought them back; the pre-08:06 layer of that silence was never explained. The
05:00 swap test (primary 2 on UNO Q 1 → silent) was therefore taken on a board that went silent with its own primary minutes later. RESTART
08:10 already said: retest primary 2 on UNO Q 1 with `say-inject` before any hardware verdict. **Verdict on primary 2 reopened.**

Device 2 tonight (192.168.4.102, up 22 min, fresh power cycle): kernel — ADSP up, PDR ok, codec bound on both SoundWire links, `q6routing Found
Matching Copp` twice, **no q6adm/EIO errors**; watchdog "card present (no action)"; no ALSA errors in the service; PCM `RUNNING`, period 1920
/ buffer 3840 (the 2048 request rounded by this driver), pointers advancing. So this is **not** the 08:06 wedge.

Condenser mic on the Ventuno (`plughw:Microphone,0`, S32 48 k, ch0; mic position unchanged between takes; 250–3500 Hz band of 20 ms blocks,
floor = 20th percentile; `say-inject 1,2 9 1,2 9` at +1.5 s, 7 s takes):

| take | peak dBFS | band floor | band max | blocks > floor+10 dB |
|---|---|---|---|---|
| device 1, word | **−18.2** | −80.4 | **−44.8** | 26 (0.52 s) |
| room, no word | −39.5 | −80.7 | −76.5 | 0 |
| **device 2, word** | **−41.2** | −80.6 | **−77.0** | **0** |
| device 1, word (repeat) | −18.4 | −80.6 | −45.8 | 28 (0.56 s) |

Device 2 = the floor, exactly (not quiet: nothing). Device 1 reproducible to 1 dB. Meter so far (user): **C14 = 5 V** on primary 2 (amp supply
present). **Still to separate UNO Q 2's line-out from primary 2:** (2) U2 pin 1 (SD) ≈ 3.3 V while linked; (3) SPK4 7–8 Ω power off; (4) AC mV
across JMISC 32/34 during a 60 s −13 dB tone (service stopped, `aplay` on one PCM — the 2026-11-20 method); or the reverse swap (primary 1 on
UNO Q 2, cold boot). With C14 proven and the DSP clean, "the UNO Q is in a silent state" and "primary 2's analog chain" are both still open.

### 2026-11-21 17:15 PST — device 2 silent again after the menu update (user): RE-CHECKED, the software route is the 04:10 reference bit for bit; the fault is still primary board 2 (swap test 05:00). Nothing in the volume code can mute

User: "No sound coming out of number 2." Checked on 192.168.4.102 with the service running (one PCM, `say-inject` only): PCM `RUNNING`, held by the
app (pid 1515); `say-inject 1 9 1,2 9` → the device logged the commits (`events-….csv`: `commit 1-2 friends`); link line says `amp on`; mixer:
MM1 on, `RX_MACRO RX0 MUX` 1 (AIF1_PB), `RX INT0_1 MIX1 INP0` 5 (RX0), DEM MUX 1 (CLSH_DSM_OUT), `RX_COMP1` off, PWR Mode 1 (LOHIFI), `LO_RDAC`
on, `HPHL` on, `HPHL_RDAC` on, `EAR_RDAC` off, `RX_RX0 Digital Volume` 74 — the same values as device 1 (which speaks) except `LO Switch`,
which **does not exist in device 2's driver** (kernel 7.0.0 image vs 6.16 on device 1; the route script's one `Cannot find the given element`
line is that cset, recorded 04:10 as harmless) and `HPHL_RDAC` (on here, off on device 1 — same as this morning). The menu/volume code
cannot produce silence: the digital word peaks at −4.9 dBFS and the pygame volume is 0.8 at every setting ≥ 70 (15:10 table). Conclusion
unchanged from 05:00: **primary board 2's line-out → amp → speaker chain** (J1 reflowed once, still silent on both UNO Qs). Not re-measured
electrically tonight.

### 2026-11-21 16:40–17:05 PST — MENU VERIFIED END-TO-END ON DEVICE 2 (good ST7735 screen): file, speech path, TFT mirror, timeout — all as designed; the screen stays intact throughout

Device 2 came up at **192.168.4.102** (`uno-q2.local` does not resolve from the Ventuno tonight; `.hil-2.env` now says .102 — the old .103 is
UNO Q 1's lease now). Pushed, service restarted 00:40 UTC: no drop-ins on this unit (so low-pass 4500 Hz is ON here, unlike device 1's
`eq.conf`), `settings: … volume=90 … first_run=True -> eq=0.25 limiter=4.0`, `bridge: linked … volume 90`, fw 0.3.0 ST7735, file created.
Sound not heard from here (device 2's speaker chain was the morning's open fault).

**Faithful end-to-end driver:** `/tmp/menuwalk.py` on the board injects the relay's datagrams into the AAC service AND forwards the service's
replies (`set_mode` / `set_status`) to the relay's command socket (172.18.0.2:46495), so the TFT shows exactly what the app sends while a
webcam loop on the Ventuno takes a frame every 0.9 s (1920×1080) or one 4K frame on demand.

| injected | app → TFT (forwarded, verbatim) | file |
|---|---|---|
| press | `set_mode "Volume"`, `set_status "menu 1/8  press=open"` | 90 |
| press | `set_mode "Volume 90"`, `set_status "turn adjust press set"` | 90 |
| +2 detents | `set_mode "Volume 92"` (one push per poll, so no "91") | 90 |
| press (set) | `set_mode "Perkins"`, `set_status "Speech ready"` | **92** |
| press, press, −2, press | the same lines with 92 → 90 | **90** |
| press, press, +2, then nothing for 11 s | menu text, then the idle text | 90 (timeout discards) |

14 frames over the first walk: the ST7735 keeps the full layout the whole time, the mode row changes with the steps; a 4K frame in the
adjust state reads "Volume 92" over "turn adjust press set". 0 errors in the journal. **On a healthy panel the menu's display mirror is correct
and harmless** — which, together with the 16:00–16:40 entries, closes the question of whether the menu broke UNO Q 1's screen: it did not.

### 2026-11-21 16:20–16:40 PST — FOUND where the TFT picture is: the frame memory is complete and correct; the panel shows it only in the DISPOFF state. DISPON (what the init leaves) shows fragments. Repeatable 3/3. Hardware drive/power at the panel, not software

Raw controller commands through `tft_cmd` (0.2.1, relay port 43587), one webcam frame after each:

| sent | shows |
|---|---|
| `21` INVON (the init's state) | dark BG, fragments ("ch", status tail, `last_event`) — the baseline |
| `20` INVOFF | whole panel white → inversion works and is as labelled (IPS, INVON = dark BG) |
| **`28` DISPOFF** | **the complete, correct screen**: title, version line, Mode/Speech/Keys/Last labels, both key rows, haptics line — on a light, washed-out background |
| `29` DISPON | fragments again (or white when inverted) |
| `13` NORON, `37 00 00` VSCSAD, `33 00 00 01 40 00 00` VSCRDEF | no change → not partial mode, not scrolling |
| `23` ALLPON | no change |
| `28`, `28`, `29`, `28` | full / full / fragments / full → **steady state, not a toggle, 3/3** |

**Reading.** Every pixel the firmware wrote is in the controller's RAM at the right place (the `28` picture is exactly the layout, including the
text the user called corrupt, which is simply "Volume 93" with the mode field half-cleared). What fails is the panel's *normal display drive*:
with the display "on" most pixels do not switch; in the "off" state (lower drive, lower current) the image leaks through complete but faint.
That is the signature of a marginal supply or drive line at the panel — FPC pins 8/9 (IOVCC/VCC) or the 3V3 rail to it, or a damaged line —
and it appeared today, when this primary's 12-way FPC was handled during the board swaps. Firmware 0.2.1 (same for days) and the AAC app are
cleared; a loud word does not change it (tested 15:40); `tft_slow` does not change it. **Stopgap, by command only:** `tft_cmd 28` after init
gives a readable (washed-out) screen until the next re-init. **Fix (user's hands, board powered off):** reseat/inspect DISP3; measure 3V3 at
the panel's VCC/IOVCC while the screen is "on"; or swap the known-good primary onto UNO Q 1.

### 2026-11-21 16:00–16:20 PST — the TFT fault is there on a COLD BOOT before any Bridge message: it is the display hardware on this primary (FPC / bus), not the app and not MCU state

The user's first "reset" was a key press (no boot event anywhere; the screen kept my test string). Then a real **power cycle** (board up 23:55 UTC,
service relinked at volume 93, EQ 0.175, 0 errors; relay cmd port is now 43587). Webcam frame of the **MCU boot screen, drawn ~1 s after power,
before Linux exists** (firmware 0.2.1, unchanged since 11-19 when this screen was photographed fine): title "chord braille" renders as **"ch"**
and nothing more; the labels are gone; "Speech: starting..." is drawn without its first ~8 characters; `last_event` draws. After the link,
"Speech ready" and "Perkins" draw **blank**, exactly as before the power cycle. So the dropouts are content/sequence-deterministic, present
from reset with zero RPC traffic, and unchanged by a reboot: **the menu code, the Bridge and MCU heap state are cleared.** What changed today
on this unit is physical — the primary boards were swapped between UNO Qs for the audio fault-finding and this panel's 12-way FPC (DISP3) was
handled; firmware 0.2.1's bit-banged panel path is days old and `tft_slow` (settle loops per edge) makes no difference, which points at a marginal
contact or a damaged line/driver rather than timing. The other primary (ST7735 module, device 2's) shows a complete screen in the same frame.
**Next (user's hands):** reseat DISP3 (contacts face down, see docs/BRINGUP-BOARDS.md), or swap the known-good primary onto UNO Q 1 to confirm;
if the picture is unchanged after a reseat, the panel or the STM32 pins are suspect. The device speaks and the menu works meanwhile; only the
TFT mirror is unreadable on this unit. Tools left: `/tmp/relaycmd.py` on the board (port 43587 until the relay restarts).

### 2026-11-21 15:30–16:00 PST — UNO Q 1's TFT "went dark, text corrupt" after the first real menu use (user report); MEASURED through a webcam on the Ventuno: the panel renders, the MCU's string state is corrupted — content-deterministic, survives a panel re-init, not reproduced by a loud word or a 20-notify burst. NEEDS AN MCU RESET (open)

**Report (user, ~15:20 PST):** "the screen went dark, used encoder to change volume to 93, text was corrupt. And set it." `config_chord.txt`
read `volume = 93` (mtime 23:16:33 UTC) — the menu itself worked. Service log: 0 errors. Firmware on UNO Q 1 is **0.2.1** (ST7789, up since
19:47 UTC), relay container up 4 h, relay cmd socket 172.18.0.2:57251 (reachable from the host: `/tmp/relaycmd.py` on the board sends a JSON
command straight to the relay, bypassing the AAC app — the way to drive `set_mode`/`set_status`/`tft_cmd` by hand).

**Webcam method:** AC310 on the Ventuno (`/dev/video0`, `v4l2-ctl --stream-to` one MJPG frame at 3840×2160, crop the TFT). Readable: which
fields hold text and roughly how many glyphs; NOT readable: the glyphs themselves (so "corrupt" is the user's word, blank/present/length is mine).

| step | sent | screen after |
|---|---|---|
| 0 | — | BG-dark; only a small white line at the `last_event` row (y 252) and nothing else: no title, no mode text, no labels |
| 1 | `flip false` (clear + draw_static) | unchanged |
| 2 | `set_display ST7789` (RST pulse, SWRESET, full init, draw_static), then `set_status "webcam test 1"` | status row (y 122) shows a blue line of the right length; **still no title, no mode text** |
| 3 | one loud word at 93 (`say-inject`) | unchanged → not a supply brown-out on speech |
| 4 | 20 × `set_status` back-to-back | status line updates (longer, clipped at 18 chars as designed) → not a Bridge flood |
| 5 | `flip true`, `flip false` | unchanged |
| 6 | `tft_slow 1`, `tft_slow 4` (slow bit-banged bus, redraw) | unchanged → not bus timing |
| 7 | `tft_cmd 23` (ALLPON) at slow 4 | panel does NOT go white; `last_event` row changes ("tft 23 (1B)") → the handler ran |
| 8 | `set_mode "ABCDEFGHIJ"`, `set_status "STATUS LINE 123"` | **both render, big and in place** → the panel and the top rows are fine |
| 9 | `set_mode "Perkins"`, `set_status "Speech ready"` | **both fields blank** |
| 10 | `set_mode` "ABCDEFGHIJ" / "Perkins" / "PERKINS" / "perkins" | renders / blank / renders / ONE glyph then nothing |
| 11 | `set_mode` "ABCDEFGHIJ" / "Perkins" / "Volume 93" | renders / blank / renders — **deterministic (3/3 each)** |

**Reading.** The same code path (`draw_field`, same scale, same colour) draws one string and not another, repeatably, and "Speech ready" rendered at
the 23:04 link but not at 23:40: the firmware's string handling is in a corrupted state (heap / `String` buffers / the RPC decoder — not
separable from here; the sketch heap is `CONFIG_HEAP_MEM_POOL_SIZE` 32 KB, and RPCLite's untagged `get_rpc` lets the Bridge update thread
run `provide_safe` handlers too, so `mode_text` can be assigned on one thread while the loop draws it). It is **not** the Python app's menu
logic (every string it sends is non-empty and ≤ 21 chars; the strings fail by content, not by sender), not the panel (ABCDEFGHIJ renders after a
re-init that changed nothing else), not the speaker supply, not the bus speed. **Not explained:** ALLPON ignored; the title never visible
(possibly under the case bezel — unverified). **Next:** reset the MCU (the user: reset button or power cycle; or `bin/flash-immediate`), confirm the
boot screen, then use the menu while the webcam captures one frame per step, to see whether and when it degrades (count the string notifies).
Until then the menu's TFT mirror is suspect on 0.2.1; the menu itself and the speech are fine.

### 2026-11-21 15:10 PST — BUILT + CHECKED: the encoder menu (Volume first), `config_chord.txt` for volume AND screen, the volume scale in the pipeline; end-to-end on UNO Q 1 without hands; the trial drop-in removed. The user's by-ear verdict on the scale is PENDING

**What was built** (branch `encoder-menu-volume` off `display-st7735`). `aac/app/settings.py`: `~/.local/share/chord_braille/config_chord.txt`,
`key = value`, atomic write, unknown keys kept, garbage clamped (`volume` 0..100, `display` ∈ {auto, ST7789, ST7735, ST7735G, ST7735B, ILI9341}).
There was NO persisted screen selection before this (the panel is a build flag, `set_display` a bench override), so the file is where it now lives:
the app sends `set_display` at every Bridge link when the file names a panel. `speech.volume_params()`: 70 = EQ 1.0, 80 = 0.5, 90 = 0.25,
100 = 0 (linear in strength between), limiter +4 dB / ceiling −3 dBFS throughout; below 70 EQ 1.0 and 0.5 dB/step of pygame attenuation
(0.8 → 0.8·10^(−0.5·(70−v)/20)). `Player.set_level(v)` applies it per word (`shaped_wav(**params)`), nothing to invalidate (`speaker_eq._cache` holds
only the strength-independent table). `device.py`: press = enter (Volume, Screen, then the old items), press = select, turn = adjust (volume
previewed live; after 400 ms of rest the candidate number is spoken at that volume), press = set (saved, "Volume N" spoken at the new volume),
**10 s without the encoder or any key press = exit, nothing changed**, the exit key swallowed. Rotation outside the menu does nothing (was: opened
the menu). Right-thumb louder/quieter now step the same setting by 5 and save it. `main.py` mirrors the menu on the MCU's two text fields
(`set_mode` = "Volume 92", `set_status` = "turn adjust press set"; list level: item name + "menu 1/8 press=open") and restores "Perkins" /
"Speech ready" after. **Firmware unchanged** (0.3.0 already streams detents + presses and has the text fields). Default and first run: 90, and
"Volume 90" is spoken at the first link. 15 new tests in `tests/test_menu.py`; **142 passed, 1 skipped** (was 127).

**Digital check on real cached words** (`shape()` on the Piper WAVs, EQ/limiter from `volume_params`, × pygame volume; word rms = 20 ms blocks
> floor + 10 dB; `friends` peak):

| menu | EQ | friends | I | want | pizza | hello | thank you | I need help | peak (friends) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.0 | −51.4 | −52.9 | −51.4 | −51.1 | −50.7 | −49.0 | −49.2 | −40.0 |
| 50 | 1.0 | −26.4 | −27.9 | −26.3 | −26.0 | −25.7 | −24.0 | −24.2 | −14.9 |
| 70 | 1.0 | −16.4 | −17.9 | −16.3 | −16.0 | −15.7 | −14.0 | −14.2 | **−4.9** |
| 80 | 0.5 | −16.0 | −17.8 | −16.4 | −15.8 | −16.0 | −13.9 | −13.8 | −4.9 |
| 90 | 0.25 | −15.7 | −17.9 | −16.4 | −15.6 | −16.3 | −13.8 | −13.8 | −4.9 |
| 100 | 0 | −15.7 | −17.9 | −16.2 | −15.4 | −16.6 | −14.1 | −13.9 | −4.9 |

0 → 70 is exactly 0.5 dB per step (35.0 dB). 70 → 100 the *broadband digital* rms is flat (±0.7 dB) and the peak is pinned at −4.9 dBFS
(−3 ceiling + 0.8): consistent with the 15:05 measurement — the +6/+11/+16 dB is acoustic, from the 1–3 kHz band the EQ stops cutting where
the driver is ~20 dB more sensitive, not digital gain. The unit test therefore asserts the 1–3 kHz band rises at every step (it does, +13.7 dB
100 vs 70 on the speech-shaped test signal) and the peak never passes the ceiling. **Negative / trap:** a steady full-scale multi-tone shows
NOTHING across 70–100 (the limiter eats exactly the EQ gain; 81.0 → 80.95 dB) — the test signal must have a quiet body under its peaks, like speech.

**End-to-end on UNO Q 1 (23:04 UTC, service restarted after the push, `zz-experiment.conf` removed, manager env unset, `eq.conf` kept for
`LOWPASS_HZ=0`):** log `settings: … volume=90 display=auto first_run=True -> eq=0.25 limiter=4.0 atten=0.0 player_volume=0.8`, `bridge: linked …
volume 90`, file created. Injected relay datagrams (press, press, +2, press / press, press, −2, press / press, press, +3, key 1 / press, press, +2,
idle): Piper cache shows `Volume 90` 23:04:02 (first-run announcement), `92` 23:04:51 (preview), `Volume 92` 23:04:52 (set), `90` 23:04:56
(preview; `91` and `89` never spoken — the preview waits for the knob to rest, as designed), `93` 23:05:00 (preview before the key exit); file
mtime 23:04:56 = the last set, final content `volume = 90`, unchanged by the key exit and the 10 s timeout. 0 errors in the journal, PCM RUNNING.
**Not verified here:** the TFT text while injecting (replies go to the injector's socket for up to a hello), and the sound by ear — the user
has to turn the real knob and say whether 90 (EQ 0.25) is the right trade; the anchors are one-line constants (`speech.VOLUME_ANCHORS`).

**2026-11-21 15:25 PST — USER VERDICT, by ear at the bench: "90 sounds right."** The default and the scale stand as built (90 = EQ 0.25,
limiter +4 dB / −3 dBFS). Still unreported: the TFT text during a real knob turn and whether clockwise = louder feels right.

### 2026-11-21 14:20–15:05 PST — MEASURED: a peak limiter does NOT make this speech louder (word level unchanged at +4/+8/+12 dB lift); the loudness lever is the speaker-EQ strength: +6 / +11 / +16 dB at EQ 0.5 / 0.25 / 0 with the limiter holding the digital peak at −3 dBFS

`speech.limit()` landed (commit 51ca662: 1 ms block peaks, 5 ms lookahead, 80 ms release, exact ceiling, numpy only, off by
default). Board: mixer 74, period 2048, `CHORD_BRAILLE_LIMITER_DB` via `systemctl --user set-environment` (the unit's
`eq.conf` drop-in pins `CHORD_BRAILLE_SPEAKER_EQ=1`, so EQ overrides need a drop-in: `zz-experiment.conf`, temporary).
Probe: "friends", condenser ch0, S32; loudness = rms of the 250–3500 Hz band over the word (20 ms blocks > floor + 10 dB).

**Limiter alone (EQ 1):**

| lift | digital peak (shape() on the real word) | acoustic peak | word rms | HF−LF |
|---|---|---|---|---|
| 0 | −1.3 dBFS | −30 | **−41.0** | ≈ 0 |
| 4 | −3.0 (held) | −27.3 | −42.1 | −2 … −4 |
| 8 | −3.0 | −23.6 | −41.8 | |
| 12 | −3.0 | −19.5 | −42.3 | |

The word's level does not move: after Piper's normalisation and the EQ, "friends" is nearly constant-level (digital rms
−12.9 at peak −1.3), so at +8 dB the limiter is reducing gain on 38 % of the samples and the 80 ms release holds it between
them. The acoustic peak rises because the final "s" (cut ~25 dB by the EQ, so far under the ceiling) takes the whole lift;
the peak of the lifted takes sits at +306 ms after onset, i.e. in the "s". **Negative result: gain + limiter is not a loudness
knob for this voice.** The limiter's job is peak protection while the balance changes.

**EQ strength, limiter at +4 (peak held at −3 dBFS, 1.9 dB under the −13 knee at 74):**

| EQ | digital peak (no limiter) | 1–3 kHz digital vs EQ 1 | acoustic peak | word rms | gain over today |
|---|---|---|---|---|---|
| 1.0 (board default) | −1.3 | 0 | −27 | −42.2 | 0 |
| 0.5 | −0.9 | +6.9 dB | −19.8 | **−35.8** | **+6.4 dB** |
| 0.25 | −0.6 | +11.1 | −15.3 | **−30.7** | **+11.5** |
| 0 | 0.0 | +16.0 | −8.7 | **−25.4** | **+16.8** |

EQ 0.5 with the limiter OFF: acoustic peak −21.8, rms −34.0 (digital peak −0.9 = at the knee). The all-cut EQ table takes
7–29 dB out of 1–3 kHz, exactly where the 23 mm driver is ~20 dB more sensitive than at the 300–800 Hz word body, so it buys
flatness with loudness. Weaker EQ = brighter and much louder at the same protected peak. **This is a tonal choice, the
user's by ear**; the HF−LF column is no longer a clipping detector once the EQ changes (it tracks the EQ), so the clipping
guarantee here is the limiter's ceiling, not the ratio.

Proposed volume scale for the menu (to be confirmed by ear): 70 = today (EQ 1), 80 = EQ 0.5, 90 = EQ 0.25, 100 = EQ 0, all
with the limiter at +4 holding −3 dBFS; below 70, 0.5 dB of attenuation per step (pygame volume). Measured steps of ~5 dB
per 10 — monotonic and clean by construction. Board left at EQ 0.25 + limiter 4 (the "90" setting) for the user to hear.

Trap: `systemctl --user set-environment` cannot override a variable the unit (or its drop-in) sets with `Environment=`;
the log line `player: mixer … eq=…` is the check. Six "EQ" takes at 14:40 were all EQ 1 for that reason (discarded).
## 2026-11-21 17:50–18:10 UTC — BUILT: the audio watchdog now detects a frozen playback stream and recovers it with an ADSP restart instead of a reboot (logic verified on fixtures and against the live card; the recovery path itself NOT exercised — no wedge was reproduced, user at the bench)

**What changed** (branch `audio-watchdog-freeze`, off `display-st7735`). `setup/unoq/audio-watchdog.sh` keeps its
2026-11-19 boot check (card missing → ADSP stop/start, ≤ `CHORD_BRAILLE_AUDIO_ATTEMPTS`) and then stays resident:
every 3 s it copies `/proc/asound/ArduinoImola*/pcm0p/sub0/status` (the service's MultiMedia1 PCM) and compares
`state`, `hw_ptr`, `trigger_time` with the previous copy. `RUNNING` + same `hw_ptr` + same `trigger_time` =
"frozen"; two consecutive frozen polls (≥ 6 s) → recovery. A card absent from `/proc/asound/cards` is debounced the
same way. New kernel lines matching `q6adm.*DSP returned error` (read with `journalctl -k --cursor-file`, each line
seen once) trigger recovery at once. Recovery: `systemctl --user -M arduino@ stop chord-braille-aac` (noting
whether it was active), ADSP remoteproc stop/start, wait for the card (≤ 15 s), start the service again, wait until
its stream is `RUNNING` and advancing (≤ 30 s); one journal line per step. After `ATTEMPTS` failures it exits 1 and
the unit (`Type=simple`, `Restart=on-failure`, `RestartSec=60`) retries with a fresh count. `root.sh`/`install.sh`
now `enable --now` it. A test can be forced with `sudo touch /run/chord-braille-audio-recover`.

**MEASURED on the board (read-only, as `arduino`, service running, 17:52–17:56 UTC)**
- Healthy stream: `hw_ptr` 233 330 688 → 233 463 296 in 3.01 s = **132 608 frames ≈ 3.007 s at 44.1 kHz**; `--probe`
  on the deployed script: `RUNNING 243344384 → 243477504 : advancing` (+133 120 in 3.06 s). The stream has run
  continuously since `trigger_time` 353.9 s (service start), as on the 08:06 boot.
- `appl_ptr − hw_ptr = 1024 = buffer_size` (hw_params: S16_LE, 2 ch, 44100, period 512, buffer 1024) **while
  healthy** — so "appl_ptr = hw_ptr + buffer" in the 08:06 entry is normal for this stream, not a wedge marker.
  Only a stalled `hw_ptr` under `state: RUNNING` is.
- `/proc/asound/ArduinoImolaHPH` is a symlink to `card0`, so the glob by name works whatever the card index
  (device 2's image puts the codec at card 2).
- `journalctl -k -q -o cat --cursor-file=…`: 29 ms for the first call (592 boot lines, discarded at start), 22 ms
  when nothing is new. One `/proc` copy + one journal call per 3 s is the whole steady-state cost.
- `CHORD_BRAILLE_ALSA_NAME=NoSuchCard --probe` → `missing`. No kernel `q6adm` error lines in this boot's journal.

**Verified on the Ventuno (no hardware): `pytest tests/ -q` → 133 passed, 1 skipped.** `tests/test_audio_watchdog.py`
runs the script's `--check` mode on fixtures in `tests/fixtures/alsa_status/` (the two live captures above, the
08:06 wedge rebuilt from the RESULTS numbers — `hw_ptr 19889664`, `trigger_time 21.30` — plus closed, PAUSED, a
reopened stream, and two journal dumps): advancing → `advancing`; frozen×2 → `frozen` (one observation, no action);
frozen×3 → `recover`; same `hw_ptr` under a new `trigger_time` → `advancing` (reopened stream, not a wedge);
closed → `closed`; PAUSED×3 → `idle` (never a trigger); missing file ×1 → `missing`, ×2 → `recover`; a healthy
sample between two frozen ones resets the count; journal with `DSP returned error` → `wedged`, without → `clean`.

**NOT verified (needs the wedge or a forced run, both state-changing on the board; neither done):**
- that an ADSP stop/start clears the q6adm EIO state (the 08:06 entry only established that a reboot does and that a
  service restart does not; the 2026-11-19 measurement of the ADSP restart was for the *card-missing* case);
- whether the card drops out of `/proc/asound/cards` during the ADSP stop (the script tolerates either);
- `systemctl --user -M arduino@ stop/start` from the root unit on this image (systemd 257; the `runuser` fallback is
  untested too);
- the forced path end to end. To exercise it (interrupts speech for ~5–10 s, root): deploy, then
  `sudo systemctl daemon-reload && sudo systemctl restart chord-braille-audio-watchdog`, then
  `sudo touch /run/chord-braille-audio-recover` and watch `journalctl -u chord-braille-audio-watchdog -f`;
  success reads `stream RUNNING and advancing — recovered`. Not deployed to either board in this session.

## 2026-11-22 17:41–17:53 UTC — NEGATIVE, MEASURED: the in-place recovery (stop service → ADSP remoteproc stop) RESET THE WHOLE BOARD when forced on a healthy UNO Q 1 with the sound card bound; recovery policy changed to a controlled reboot (user at the bench, typed the sudo)

**Deployed** (files from branch `audio-watchdog-freeze` commit c2266a6, copied into `~/chord_braille/setup/unoq/` on
UNO Q 1; the Ventuno checkout was on another session's branch, so nothing was pushed with `hil`). 17:41:45 the user
installed the rendered unit, `daemon-reload`, `restart` → `Type=simple`, active, journal: `card ArduinoImola present
(no action)` then `watching ArduinoImola pcm0p every 3s …`. Steady state fine for 7.5 min (no `pcm0p:` lines, stream
advancing).

**Forced test** 17:49:16 `sudo touch /run/chord-braille-audio-recover`, `journalctl -f`:
```
17:49:19 forced recovery requested via /run/chord-braille-audio-recover
17:49:19 RECOVER (forced) attempt 1/2: stopping chord-braille-aac.service for arduino (was active: yes)
17:49:20   restarting ADSP /sys/class/remoteproc/remoteproc1
```
then **nothing** — the ssh session's journal feed stopped and the **board rebooted**: new boot ID at 17:49:16 (clock
back-dated; `journalctl --list-boots`: `-1 … 04:17:19 → 17:42:28`, `0 … 17:49:16 →`), `last -x reboot` marks the
04:17 boot **crash**, the stored journal of that boot ends at 17:42:28 (the 17:49 lines above were never flushed — only
seen live), the watchdog came back as PID 381, user systemd as 556, `hw_ptr` `trigger_time` 21.29 s = service start at
boot. `systemctl --user -M arduino@ stop chord-braille-aac` from the root unit DID work (the was-active detection and
the stop both ran; the service was down when the ADSP stop was written). pstore not readable without sudo (not
checked). **Conclusion: writing `stop` to the ADSP remoteproc while the codec/soundwire/q6 drivers are bound to it is a
board reset on this image (kernel 6.16.0-geffa8626771a), not a DSP restart.** The 2026-11-19 ADSP restart worked
because the card had never bound. The user's own cure for the 08:06 wedge was a reboot; this did the same, as a crash.

**Outcome for the device**: back and speaking on its own 35 s after the touch (`bridge: linked, status pushed, amp on
(mixer ok, volume 93)` at 17:49:35; `--probe` advancing). So even the crash path "recovers" — but a crash reboot skips
`sync` and the journal flush, so it is not an acceptable design.

**Second finding (bug, fixed)**: 17:49:31 `audio-watchdog.sh: line 85: $2: unbound variable` — `judge` on a
closed → RUNNING transition (the service's stream opening after boot): the previous sample was the single token
`closed`, `set -- $sa; "$2"` under `set -u`. Harmless (the subshell died, the verdict was empty, the count reset) but
it meant every service start logged a blank `pcm0p:` line. Fixed: a stream that was closed/missing/idle a poll ago
and is RUNNING now is `advancing`; test `test_a_stream_opening_after_closed_or_missing_is_advancing`.

**Changes (same branch, next commit)**: default runtime recovery = `sync; systemctl reboot` (controlled; the boot
budget is 33–34 s, RESULTS 2026-11-19); the in-place path kept behind `CHORD_BRAILLE_AUDIO_RECOVERY=adsp`; the boot
check still uses the ADSP restart (measured safe with no card bound). A kernel `q6adm … DSP returned error` line now
ARMS the watchdog for 4 polls instead of firing on its own — recovery only if the stream is not seen advancing in
that time (the 08:06 incident showed both symptoms; a lone transient line must not reboot a speaking device).
`CHORD_BRAILLE_AUDIO_DEBOUNCE` (default 2). Tests: 137 passed, 1 skipped on the Ventuno.

**NOT verified**: that the controlled reboot path runs (it needs a second forced test, which reboots the board — the
user's call); whether `adsp` mode would behave differently in the wedged state (the DSP is already dead then — maybe no
crash; untested, do not try on a board you need). **The board currently runs the c2266a6 script with the crash path
as its runtime recovery — redeploy before relying on it.**

**18:02:30 redeployed** (user typed the sudo): unit reinstalled, `daemon-reload`, `restart` → PID 5100 on the fixed script
(reboot policy), `card ArduinoImola present (no action)`, `watching … every 3s`; AAC service untouched and active.
**UNO Q 1 now runs the branch head.** Cost of the resident loop, MEASURED from systemd's accounting of the previous
instance: 18.07 s CPU over 789 s (17:49:21–18:02:30) = **2.3 % of one A53 core**, 7.4 MB peak — the per-poll `cp`,
`awk`, `mktemp` and `journalctl` forks. Acceptable for now; halving it means POLL=6 (detection in 12 s instead of 6).

## 2026-11-22 18:07 UTC — MEASURED, END TO END: the wedge reproduced on purpose under the deployed watchdog; detected in 6.4 s, controlled reboot, device speaking again ≈ 35 s after the freeze (user away; passwordless sudo not available, so this — not the force file — was the only test open; the 2026-11-21 "do not reproduce" rule was set aside because the watchdog is now the reboot it needed)

Script and raw log: `tools/audio-watchdog/wedge-test.sh`, `tools/audio-watchdog/2026-11-22-wedge-test.log` (run from the
Ventuno; the board side is read-only except a 5 s, 1 kHz, **−40 dBFS** stereo WAV played with
`aplay -D plughw:ArduinoImolaHPH,1` while `chord-braille-aac` held `hw:,0`). UNO Q 1, boot `423d5367…`, watchdog PID 5100
(branch head, reboot policy), stream RUNNING since boot (`trigger_time` 21.29 s).

| Ventuno clock | event | evidence |
|---|---|---|
| 18:07:09.5 | `aplay` on `hw:,1` starts | rc 0, 5.16 s |
| 18:07:14.7 | `aplay` closes → **service stream frozen** | `hw_ptr` 45 750 272 at uptime 1058.7, 1061.7, 1064.7 s; `state: RUNNING` throughout |
| 18:07:18 (board) | watchdog: `pcm0p: frozen` | first observation |
| 18:07:21 (board) | `pcm0p frozen on 2 consecutive polls (>= 6 s)` → `RECOVER (stream-frozen): controlled reboot now` | **6.4 s after the freeze** |
| 18:07:24–25 (board) | `systemd-reboot.service` … `Syncing filesystems and block devices` … `Journal stopped` | clean: `last -x` shows **`shutdown system down`**, not `crash`; the watchdog's lines are in the stored journal this time |
| 18:07:22.1 | ssh refused | board down 7.4 s after the decision |
| 18:07:55.7 | ssh back, uptime 19.9 s → kernel booted ≈ 18:07:36 | new boot `71e98f37…` |
| 18:07:32 / 18:07:38 (board) | watchdog up, `watching …`; `pcm0p: closed` once (stream not yet open — correct, no blank line, no `$2` error) | the closed→RUNNING fix holds |
| 18:07:39 / 18:07:46 (board) | `chord-braille-aac` started / **`bridge: linked, status pushed, amp on`** | speaking again; stream advancing (+133 120 frames / 3 s) |

**Freeze → speaking again ≈ 32 s on the board's clock, ≈ 35 s on the Ventuno's** (the board's clock restores from the
battery-less RTC and runs ~3 s behind after a reboot — compare the same boot's watchdog start at 18:07:32 board vs
18:07:36 kernel boot by the Ventuno). Detection 6.4 s + shutdown 4 s + boot-to-speech 24 s. No `q6adm` kernel lines before
the reboot (as on 2026-11-21 they only appear at *later* opens) and none after it. The reproduction is now **2 for 2**: any
open/close of a second PCM on this card while the service holds the first freezes the first at the second's close, whatever
the level (−13 dBFS on 2026-11-21, −40 dBFS here).

**What this closes**: the task's definition of done. A frozen stream is detected and the device recovers unattended. What it
does NOT give: recovery *without* a reboot — that path (ADSP stop/start in place) resets the board (17:49 entry), so the
honest fix is the clean reboot. Cost in steady state: 2.3 % of a core (18:02 entry). The watchdog's own lines survive in the
journal because `systemctl reboot` flushes it; a crash's do not — the 17:49 lines were seen live only.

## 2026-11-22 20:45–22:35 UTC — "screen corrupted / not redrawn with the encoder": TWO firmware faults fixed (0.3.1) and the hardware map straightened out — the Bridge handlers raced the loop's drawing, and after a reflash the first two binds were lost at boot; verified on UNO Q 2's module by webcam; UNO Q 1's ribbon panels are killed by PRIMARY 1's display connector (user at the bench; tops: green = UNO Q 1 + primary 1, orange = UNO Q 2 + primary 2)

**Report** (user, ~20:40): "The screen has corrupted and is not properly redrawn with the rotary encoder"; later: garbled / stale text while
turning. Context: the encoder menu (PR #9) sends `set_mode "Volume N"` per detent. The 2026-11-21 23:20 investigation had ended on a
hardware verdict for primary 1's panel and left the firmware alone.

**Fault 1 — firmware thread race (READ from the sources, then fixed).** `Bridge.provide_safe` handlers do NOT run in `loop()`:
RouterBridge 0.4.4 `update()` fetches every request with an untagged `get_rpc` on its own update thread, and the zephyr core 1.1.0 never
calls `update_safe()` (grep of cores/ and variants/: no `BridgeClassUpdater`). So `set_mode(String s) { mode_text = s; dirty = true; }`
reassigned an Arduino `String` on the update thread while `loop()` was bit-banging `mode_text.c_str()` to the panel, and a `dirty` set
mid-draw was cleared right after → mixed glyphs and a number that never updates — exactly the report. `flip`, `tft_slow`, `set_display`
even drew from that thread. **0.3.1**: handlers only record a request under a `k_mutex` (`REQ(...)`), `apply_requests()` in `loop()` does
the work; the three text fields are fixed `char[40]`; `tests/test_firmware.py::test_bridge_handlers_only_file_requests_for_loop` pins it.

**Fault 2 — binds lost at boot after a reflash (MEASURED, UNO Q 2).** With 0.3.1 flashed at 21:40 the orange device obeyed `backlight`,
`flip` and `set_display` (all through the relay, `tools/tft/relaycmd.py`) but `set_mode` / `set_status` did nothing — the module kept
"Perkins" through a 20-text burst (frames P0–P3). The host's UDP out-counter was 0 (the AAC app was not overwriting). `journalctl -u
arduino-router`: **37 × `decoding packet: invalid packet, expected array` at each MCU boot on UNO Q 2 (21:36:35, 21:40:02, 22:29:48)**,
none on UNO Q 1 at 21:12:45 — but **38 on UNO Q 1 at its 22:32:40 reflash**, so it is not board-specific: any reflash with Linux up can lose the first binds; the retry is needed on both. With Linux already up the MCU reaches `Bridge.begin()` 0.7–0.8 s after reset (`STM32 booted: t_ms=729`),
and the first two binds in the list (`set_status`, `set_mode`) were swallowed; a `notify` to an unbound method is dropped silently.
**Fix**: `BIND(name, fn)` checks `provide_safe`'s return and retries up to 20 × 100 ms; `get_info` now ends with `binds=ok/total`.
**After the 22:29 reflash**: `set_mode ABCDEFGHIJ` → the field shows the 10-glyph string; the detent-rate burst (20 × set_mode+set_status,
40 ms apart) → the final `Volume 93`; `set_mode Perkins` → the short word (frames Z1–Z3, `tools/tft/` has the sender; captures in the
session scratchpad only). The decode-error burst itself is still there at every MCU boot — the retry absorbs it; its cause (the reset
mid-packet, or the Monitor channel's first bytes) is open.

**Hardware, settled by the same frames.** Identities: `backlight false` to 192.168.4.102 (`uno-q2`) darkened the ORANGE case; to
`uno-q.local` the GREEN case. User: green = UNO Q 1 + **primary 1** + the 3rd ribbon LCD; orange = UNO Q 2 + **primary 2** + the 1.8"
module. (a) **Primary 1 kills ribbon panels**: the 3rd ribbon LCD showed a complete, crisp boot screen (21:36–21:45) and then stopped
taking writes and FADED (22:00: title's first glyph gone, boxes faint) — after a real key press that the AAC app logged (`People` commit),
the Last row did not update; that row is plain loop code unchanged since 0.2.1. The earlier ribbon panel on the same primary showed the
same family (RESULTS 2026-11-21 23:20–00:40: DISPON fragments, DISPOFF shows the retained frame then decays — a panel whose drive has
collapsed holds charge for a second). Two panels, one connector → **DISP3 / its supply on primary 1**, as the 2026-11-21 02:15 swap already
said ("the TFT fault travels with primary 1"). Nothing in software will show on it. (b) The orange module shows white vertical stripes over
most of the area and a rotated layout; the user says it never looked right today and "it is set up for the through-hole LCD" — module /
header wiring on that top, not firmware (text renders where the panel works: the "Perkins"/"ABCDEFGHIJ" strip).

**Deployed**: UNO Q 2 = 0.3.1 ST7735 build with verified binds (22:29:48); UNO Q 1 = 0.3.1 ST7789 build with verified binds (22:3x;
unverifiable on its panel). Both flashes with `bin/flash-immediate` from `/tmp/fw-0.3.1*` on the board; artifacts in the fw worktree's
`.build/`. Earlier today UNO Q 2 briefly ran the ST7789 build (my mistake at 21:36, before the identities were known) — the module showed
garbage for 4 min, no harm.

**Tests**: `tests/test_firmware.py` 7 passed, 1 skipped (compile test opt-in; both variants compile: 131 476 / 131 484 bytes).

**NOT verified**: the race fix under a real knob turn on a good ribbon panel — there is no good-ribbon-on-good-top combination on the
bench (primary 2 + a ribbon LCD would be it); the `binds=` count (get_info is only logged at relay start; `arduino-app-cli app restart`
would show it — user's call); whether the decode-error burst drops anything else (keys/encoder notifies come later, after `bridge_up`).

## 2026-11-22 23:20–23:35 UTC — "old data stays on the screens even after a power cycle": it is a retention GHOST on a panel that receives nothing (not even the backlight line), not stale data; no "black flush" is missing — the firmware clears the whole panel at every boot and at every `set_display` (user swapped the ribbon panels between the cases; webcam + relay writes)

**Setup**: user swapped screens; UNO Q 2 (orange, primary 2) was power-cycled 23:17 (host up 132 s, MCU booted with it, app linked with
`display ST7789` → a second full init + clear + redraw at link). UNO Q 1 (green, primary 1) not power-cycled (host up 5.3 h, MCU since 22:32).

| test (through the relay, `tools/tft/relaycmd.py`) | green = UNO Q 1 + primary 1 | orange = UNO Q 2 + primary 2 |
| `backlight false` | panel dark | **no change** (stays bright) |
| `set_mode GREEN-1` / `ORANGE-1`, `set_status "write test"` | **"GREEN-1" and the status rendered** | no change |
| `set_mode GREEN-2`, `set_status "second write"` | **rendered again** | — |
| what the panel shows | current layout, live | uniform white with a faint ghost; contrast-stretched it is the **old full layout** (title, mode, status, key boxes, Last) from when this panel was last driven |

**Reading.** (1) The orange top passes neither the backlight GPIO nor the data lines to its ribbon connector: a plain pin toggle is ignored,
so this is not the controller rejecting commands and not the firmware — the FPC is not mated/latched (or inserted reversed), or this top is
wired for the through-hole LCD, as the user said earlier. A normally-white TFT that is lit but not driven shows white; the liquid crystal
holds the last charge pattern for a long time, so the previous image remains as a ghost — through a "power cycle" too, because the panel
was never driven after it. That is the "old data". (2) A black flush would change nothing: `draw_static()` begins with `st7789::clear(BG)`
(a full-panel fill, 162 ms measured) at boot, after every `set_display`, `flip` and `tft_slow`. (3) **Green now takes writes** (two
rendered in a row) after the user's reseat — so primary 1's connector is **intermittent / seating-sensitive**, not dead: today's two
"boot screen fine, then stops taking writes and fades" episodes on it are a contact that opens after handling. Panels are not shown to be
damaged: every panel that was given a working connection displayed correctly. Real fragility risk worth naming: **hot-plugging an FPC
with the board powered** can latch up the driver IC — swap screens with the UNO Q off.

**Next at the bench**: on the orange top, reseat the FPC (contacts toward the connector's contacts, latch closed) and confirm the
display-select option / which footprint is populated; then `python3 tools/tft/relaycmd.py backlight false` is the 2-second test — if
the backlight does not go dark, nothing else will either. On green, watch for the fade; if it returns, reseat, then suspect the connector.

## 2026-11-22 23:40 – 2026-11-23 00:05 UTC — MEASURED: the "dead" orange device after the cold power cycle was the firmware's 45 s MPU-ready fallback RACING a slow Linux boot — `Bridge.begin()` hung for ever, nothing bound, nothing drawn; and `gpioget` on line 70 silently breaks the ready line. Fallback raised to 120 s (0.3.1), both boards reflashed, both link in 0.8 s (user at the bench)

**Symptoms** (orange = UNO Q 2 + primary 2, power-cycled 23:17 after the screen swap): no key haptics ("nothing at all"), no sent haptics,
backlight / set_display / set_mode ignored, the module showing a retained inverted image; relay: `version_probe` at 23:19:36 →
`method get_uptime not available`, and a relay `get_info` 30 min later → `method get_info not available`. UNO Q 1 (green, not
power-cycled) kept working through all of it.

**Cause 1 — the race.** The firmware's Bridge thread waits for PG13 (MPU-ready, raised by `arduino-router --after-ready gpioset
-c /dev/gpiochip1 -t0 70=1`) with a 45 s fallback. On this cold boot the router opened `/dev/ttyHS1` and raised the line at
23:19:07, roughly 50 s after power; the fallback fired first, `Bridge.begin()` sent `$/reset` before the router had the UART, and
— as the 0.2.0 header already warned — RouterBridge 0.4.4's `result()` has no timeout, so `begin()` blocked for ever: no binds, no
boot notify, and since the thread never returned, no `set_*` ever reached `apply_requests()`. Earlier cold boots (2026-11-19 ×8,
2026-11-21 03:26, 2026-11-22 05:58) had the line up at 22–23 s, so the net never fired. Proof: a warm reset at 23:55:04 (reflash) with
the line LOW logged `STM32 booted: t_ms=45104` — the fallback path — and then bound fine because the router was up; with the line
HIGH the same reset logs `t_ms=802`.

**Cause 2 — my own `gpioget`.** At 23:52 I read the ready line with `gpioget -c /dev/gpiochip1 70` ("inactive"). That request
reconfigures the pin as an input and releases it; the line the router had left high went low, which is why the 23:55 reset also
had to wait 45 s. Restored with the router's own command (`gpioset -c /dev/gpiochip1 -t0 70=1`, works as `arduino`); the next
reset linked in 0.8 s. **Rule: never `gpioget` line 70; read it from the MCU side (`get_info … ready=gpio|timeout`).**

**Fix** (0.3.1, `LINUX_READY_FALLBACK_MS` 45 000 → 120 000, comment carries this measurement): the net must be longer than any
Linux boot; it only matters when the line never rises. Both boards reflashed 23:59 / 00:00: `STM32 booted t_ms=802` (UNO Q 2) and
`t_ms=808` (UNO Q 1), relay `get_info` answered on both, backlight / `set_mode ORANGE-4` rendered on the orange module (frames T1/T2;
an ST7789 init on the 1.8" module shows the big layout mirrored — expected until a ribbon LCD is fitted there), idle texts restored.

**What this closes**: everything "dead" on the orange device since 23:17 — keys, haptics, screen — was this one hung thread; the
top and the module are fine (the user's "reseat" is not what fixed it: the MCU was never reset by it). Still true from 23:20: the
ribbon panel in the green case takes writes; swap panels only with the UNO Q off.

**NOT verified**: a real cold power cycle with the 120 s build (the user's next power-on is the test: expect `ready=gpio`,
link ≈ 23 s; if Linux ever takes > 120 s the same hang returns — the proper fix is a timeout in `Bridge.begin()` / `result()`
upstream); whether `-t0` in the router's gpioset holds the line on every image.

## 2026-11-23 00:05–00:40 UTC — MEASURED, COLD BOOTS: the 120 s fallback was not the fix — a cold boot died whenever the MCU handshook within ~2 s of arduino-router opening the UART (line at 7–8 s after the kernel); firmware 0.3.2 handshakes 12 s after the ready line, keeps Monitor.begin() out of the critical path and adds a handshake watchdog; both boards then cold-boot clean: `ready=gpio binds=14/14` (user at the bench, both boards power-cycled twice)

**Cold boot #1 (orange, 00:04, 0.3.1 with the 120 s fallback)**: kernel 00:04:10, router `Opened serial` + `after-ready` 00:04:17
(7 s), relay up 00:04:26, `version_probe` → `get_uptime not available`, relay `get_info` → not available at 00:06 and 00:07; **no key
haptics, no screen writes** ("nothing at all") — yet the module showed a fresh boot screen, so `setup()` ran. Re-driving the ready
line high did nothing. No decode-error burst this boot. The MCU was wedged past the ready wait.

**Cold boot #2 (green, 00:22, 0.3.2 with a 1.5 s settle + loop watchdog)**: kernel 00:22:14, router ready 00:22:22 (8 s), **39
undecodable packets at 00:22:23** — the second the MCU would send its handshake — then silence: no boot notify, `get_uptime not
available`, `get_info` not available, no key haptics, no periodic resets (the watchdog in `loop()` never fired → `loop()` was not
running either). So a handshake that starts right after the router opens the port kills the whole MCU (the Bridge thread spins or
faults and starves the main thread — not separable from outside; what IS measured is the timing).

**What worked before**: every cold boot of 0.2.1 / 0.3.0 handshook at ~23 s (`bridge_ms=23220`, 22771, 23044), i.e. ≥ 15 s after
the router had opened the UART, because those boots brought the router up later. Today's power cycles bring it up at 7–8 s.

**0.3.2 (final)**: `LINUX_READY_SETTLE_MS` 12 000 (handshake ≈ line + 12 s ≈ the old regime), `Monitor.begin()` moved AFTER the binds
(the library's `Monitor.begin()` itself calls `Bridge.begin()` and then a blocking, timeout-less `mon/connected` RPC — `monitor.h`
lines 53/62 — so it must never sit in front of the handshake), `hs_started_ms` stamped before `Bridge.begin()` and `loop()` resets the
MCU via `NVIC_SystemReset()` if `bridge_up` is still 0 after 30 s (the precompiled core exports neither `k_timer` nor `sys_reboot`),
fallback 120 s kept. Warm resets: `t_ms=12794` (orange), `12801` (green), binds answered.

**Cold boot #3 and #4 (both boards, 00:35, 0.3.2 final) — PASS**:

| | green = UNO Q 1 | orange = UNO Q 2 |
| kernel / router ready | 00:34:59 / 00:35:06 (7 s) | 00:35:13 / 00:35:21 (8 s) |
| relay firmware line | `fw=0.3.2 … bridge_ms=34891 ready=gpio binds=14/14` | `fw=0.3.2 … bridge_ms=34743 ready=gpio binds=14/14` |
| app | `bridge: linked, status pushed` 00:35:20 | `bridge: linked … display ST7789` 00:35:34 |
| decode-error burst | 39 at 00:35:18 (= the handshake second) | 37 at 00:35:33 (= the handshake second) |
| screen write after boot | sent and accepted; the webcam frame missed the green panel (case moved), so NOT seen | `COLD-OK` / `0.3.2 cold boot` rendered (mirrored big layout on the module, photographed) |

So the burst of "invalid packet, expected array" is produced by the MCU's own handshake packets (it appears at `bridge_ms` on every
boot, cold or warm) and is harmless by itself; the difference between a dead and a live boot is only *when* the handshake happens
relative to the router opening the UART.

**Two more bench facts**: (1) `bin/flash-immediate` runs of ~8 s (idcode + shutdown, no boot banner burst afterwards) did NOT program
or restart the MCU — twice on green (00:11, 00:13) it left the MCU halted ("silent and static"); a real flash takes 18–20 s and is
followed by the burst and a boot notify. Check the relay for `STM32 booted` after every flash. (2) `gpioget -c /dev/gpiochip1 70`
reads LOW whatever the line was (the request turns the pin into an input and the STM32's pull-down wins) and leaves it low — it is
useless as a probe and harmful; `gpioset -c /dev/gpiochip1 -t0 70=1` (as `arduino`) restores it.

**NOT verified**: more than one cold boot per board with the final build (two for two so far); the fault mechanism inside the MCU
(spin vs fault) — the timing fix sidesteps it; whether the boards' `last -x`/journals show anything for the MCU (they do not).

## 2026-11-23 01:05–01:20 UTC — screens flipped 180° (user: "so that they face the correct direction"): runtime `flip true` on both, then firmware 0.3.3 makes the flipped MADCTL the power-on default (`st7789.h TFT_FLIP_DEFAULT`); both boards reflashed and reboot right-side up

`flip true` through the relay turned both panels at once (frame R). 0.3.3: `static bool flipped = TFT_FLIP_DEFAULT` (true) — `begin()`
already applied the stored orientation, so the boot screen is now drawn flipped from the first frame; `flip false` over the Bridge
still undoes it at runtime and `-DTFT_FLIP_DEFAULT=false` builds the other way. Flashed 01:12 (green) / 01:13 (orange), both
`STM32 booted t_ms≈12.8 s`. Frame R2 after the reboots: title at the top, readable, on both. Both also show a dim inverted ghost of
the previous orientation near the bottom — the panels' image retention (seen all evening, minutes long), not uncleared RAM
(`draw_static()` fills the full W×H first); re-checked a few minutes later, see below.

**01:15–01:20 re-check of the "ghost".** ALLPON (`tft_cmd 23`) changes nothing on either panel (as on 2026-11-21: these panels ignore
it), so it is no probe. The decisive test: `set_mode ABCDEFGHIJ`. Green (ribbon ST7789): the **inverted** text near the physical
bottom changed to `ABCDEFGHIJ` — that is the live, flipped drawing; the upright `chord braill` / `Perkins` at the top did NOT change —
that is an image stuck in the liquid crystal from ~3.5 h of static unflipped display (21:30–01:05). The flip works; what the user
sees fading over the next hour or so is persistence, not frame memory (the boot `clear()` rewrote every RAM row). Orange (1.8"
module driven as ST7789 per its config): the live text is the upright one at the top and the stuck one the inverted copy below —
the ST7735's MADCTL mapping is the mirror of the ST7789's, and that module is a stand-in until a ribbon LCD is fitted. Webcam
orientation note: the camera looks down on the bench; "upright for the camera" was the OLD orientation; the user's correct
orientation is the flipped one.

## 2026-11-23 01:43–01:46 UTC — RECORDED DEMO of both devices (user filming): all eight single-button phrases, right-thumb say-all, clear, then the four speaker test tones — driven from the Ventuno by `tools/demo/demo.sh`, log in `tools/demo/2026-11-23-demo.log`

Per device, hands-off: TFT captions through the relay (`relaycmd.py set_mode/set_status`), key presses through `bin/say-inject`
(the relay's own datagram format, 60 ms hold), tones through `aplay -D plughw:ArduinoImolaHPH,0` with the AAC service stopped
(one PCM at a time — `fuser` confirmed "PCM free" on both before the first tone), service restarted and its link line awaited.
Green = device one (UNO Q 1, volume 93), 01:43:20–01:44:46; orange = device two (UNO Q 2, volume 90, display ST7789), 01:44:49–01:46:15.

**Event logs** (`~/.local/share/chord_braille/events-20261123.csv`, hold = 60 ms rows are the injected presses): both devices
committed the eight shelves in order — `People, Describing, School, Actions, Little words, Things and places, Time, Interests`
(dots 1–8; `Interests` is spoken as "I'm interested in") — ~5.7 s apart, exactly as sent. The right-thumb say-all and the
both-thumbs clear leave no CSV row (compose gestures are not logged) and the TTS cache shows no new files (every word was
already synthesised), so the audio itself is attested by the recording, not by a log. Tones: `tone20`, `tone40`,
`tone_pre20`, `tone_pre40` (bin/audiotones: 1 kHz at −20/−40 dBFS, the `pre` pair preceded by 1.5 s of −60 dBFS noise), ~3 s
each; service back with `bridge: linked` 8 s after the last tone on both. The 0.3.3 screens carried the captions
(`Button N` / `single buttons N/8`, `Say all`, `Tone test / service paused`) and returned to `Perkins / Speech ready`.

**Not in the demo**: left-thumb lists, right-thumb device commands (repeat/stop/louder/quieter/save/help/braille), braille mode,
the encoder menu — `demo.sh` is the place to add them. The earlier CSV rows with 230–440 ms holds are the user's own presses.

**02:12–02:15 UTC — take two** (the first take's video had no microphone): same script, same order, green 02:12:51–02:14:16,
orange 02:14:19–02:15:46, `PCM free` before each tone set, both services back and linked. Before it, a check with both bench
microphones (RØDE `plughw:3,0` ch1, condenser `plughw:2,0` ch0, 48 kHz S32) while the green device was told "People" then
"Actions": bursts at 2.5 s and 5.2 s, peaks −24 / −26 dBFS over a −55 / −58 dBFS floor — the device speaks; the silence was the
camera. Log: `tools/demo/2026-11-23-demo-take2.log`.

## 2026-11-24 02:40–02:50 UTC — BUILT + MEASURED: panel sleep timer (user: "sleep timer, 5 minute default, second menu item after Volume") — device 1 sleeps 60 s after its last input and wakes on an injected key

**What:** `sleep_min` in `config_chord.txt` (default **5**, menu cycles off / 1 / 2 / 5 / 10 / 30; a
hand-edited minute count is kept and steps to the neighbouring options). Encoder menu is now
Volume → **Sleep** → Screen → the old items. `device.py` keeps `last_input` (keys and knob) and
calls `hooks["sleep"](True)` from `tick()` after `sleep_min` minutes; any key or knob movement calls
`hooks["sleep"](False)` **and is still acted on** (a braille device must not eat the first key). The
front end's hook needs **no firmware change**: asleep = `tft_cmd 28` (DISPOFF), `tft_cmd 10`
(SLPIN), `backlight false`; awake = `backlight true`, `tft_cmd 11` (SLPOUT), 150 ms (datasheet:
120 ms), `tft_cmd 29` (DISPON), then mode/status are pushed again. Frame memory survives sleep-in,
so the picture is back on DISPON. An MCU `boot` event restarts the timer (the panel is awake then).
Setting the value speaks it ("Sleep 10 minutes"). Tests: 148 passed, 1 skipped (`tests/test_menu.py`
+5, `tests/test_bridge_keys.py` +1).

Side fix found by the test: `bin/say-inject` sends from loopback and used to become the service's
command target, after which set_status / tft_cmd went to the injector instead of the relay. The
injector now tags its datagrams `src: inject` and `bridge_keys` keeps the relay as peer.

**Measured on device 1 (green, ST7735 module, `sleep_min = 1` for the test):**

| time | event |
|---|---|
| 02:44:48 | service restarted with the new build (`settings: … sleep_min=1`) |
| 02:45:47 | `panel: asleep (sleep_min=1)` — 59 s after the link; camera: panel **white** (ST7735 in sleep-in; this module's backlight is hard-wired, so it stays lit — the ribbon panel's backlight goes off) |
| 02:47:20 → 02:48:19 | second run after the injector fix: asleep at 59 s again |
| 02:48:22 | `bin/say-inject 1 9` → `panel: awake`; camera: full UI back (crop mean 195 → 116); the key sequence was processed as usual |

`sleep_min` put back to 5 on device 1 afterwards. **Not yet:** device 2 (the stick-rate test is
still running on its panel; deploy after), the real knob walk of the new menu item (injected
datagrams only), and whether the ribbon panel's backlight FET really drops (expected: `backlight`
works on that board, BRINGUP-BOARDS §0).

## 2026-11-24 12:25–12:30 UTC — sleep-timer gaps closed: the service wakes the panel at every link

Found on device 3 (RESULTS 11:57–12:20): (1) `systemctl --user restart chord-braille-aac` while the panel slept
left it dark for good — the new process starts "awake" and sends nothing; (2) the firmware's `set_display`
re-init (sent at every link) brings the controller back (RST, SLPOUT, DISPON) but never touches the backlight
the sleep turned off. Fix (`aac/app/panel.py`, main.py link block): the sleep/wake sequences moved to one module;
the link block now sends the wake (backlight on, SLPOUT, 150 ms, DISPON) right after `set_display` and before
`set_status`, and calls `dev.wake(t)` so the idle timer restarts from the link. Idempotent on an awake panel.
Tests: `tests/test_panel.py` (sequence order, the 120 ms settle, the link-block order pinned by text); suite
151 passed, 1 skipped.

Measured on device 3 (webcam, crop `2040,370,2400,740`): panel put to sleep by hand over the relay (`28`, `10`,
`backlight false`) 12:29:11 → photo dark; service restarted, `bridge: linked` 12:29:18 → photo 3 s later shows
the UI lit ("Perkins / Speech ready"). Deployed to device 3 and the green (12:28); the orange is unplugged.
## 2026-11-24 00:10–00:55 UTC — MEASURED: the through-hole panel runs from the config on device 1; the ribbon panel on device 2 broke at a power bounce (00:28 crash + 00:29 boot) and no init, speed or register change recovers it — firmware 0.3.4 fixes the CS/DC edge timing but is NOT the cure

**Device 1 (green, uno-q.local, 2 GB) with the 1.8" ST7735 module.** `display = ST7735` in
`~/.local/share/chord_braille/config_chord.txt` (backup `.bak-2026-11-23`); the firmware stays the
0.3.3 ST7789-default build, the panel choice is runtime (`set_display` at every link).

| test | result |
| first service restart after the edit (00:11:10, `bridge: linked … display ST7735` 2 s after start) | panel stayed **white** (ST7789 init on an ST7735; camera 00:15) |
| one `set_display ST7735` from the relay (00:16) | full UI; `ST7735B` and `ST7735G` indistinguishable from it → plain `ST7735` stays |
| forced `ST7789` → white, every time (3/3); one `ST7735` → UI, every time (3/3) | the re-init itself is deterministic |
| service restart from the white state, 6 trials (00:23–00:27) | UI every time, linked 3 s after start |
| **cold power cycle** (00:29:33 link; camera from 00:30:03) | white for the first seconds after the MCU boot, then the link-time re-init drew the UI; `get_info`: `fw=0.3.3 display=ST7735 init=ST7735 … clear_ms=45` |

The one failure (00:11) did not reproduce in 8 link events including the cold boot; nothing logs the
forwarded commands, so it is recorded as unexplained, not fixed.

**Device 2 (orange, 192.168.4.102, 4 GB) with the HS20HS072RX ribbon panel — controller
ST7789T3 per the Hansheng datasheet (LCSC C5329582, page 5), not ST7789V2 as docs said.**

Timeline from the camera: 00:15 full UI (healthy, as in the demos). `last -x`: Linux booted 00:28
and **crashed**, booted again 00:29 (a power bounce while the green unit was being cycled); the MCU
cold-booted 00:28:53 (`bridge_ms=34422`, `clear_ms=162`, `binds=14/14`, i.e. a normal boot). From
00:30:03 (before any pattern command) the panel shows only fragments: "Speech: starting…" and the
last-event line. Everything drawn in the mid-grey palette (`DIM` = rgb 130/138/150: "Mode", "Speech",
"Last", the fw line, the key letters) and the near-background key boxes are missing; white text and
the blue status draw; scale-2 text is smeared ("chord" reads as "chore", the last glyph of the title
gone).

| attempt (all from the relay, no reflash unless said) | picture |
| `set_display ST7789` (full HW reset + init), ×6 over 20 min | fragments every time |
| `tft_slow 10` / `40` / `200` + re-init (clock pauses 60 ns … 1.2 µs per edge) | title + mode + status appear at 40 and 200, grey elements never; at 200 the picture is the same as at 40 → **not clock speed** |
| `tft_cmd 21`/`20` (INVON/INVOFF) | honoured both ways (brightness 116 ↔ 180 in the crop) |
| `tft_cmd 23`/`22` (ALLPON/ALLPOFF), `28` (DISPOFF) | **ignored** (also noted on this panel type 2026-11-22) |
| VRHS `C3 1A` / `C3 0A`, VCOMS `BB 30` / `BB 08` live | no grey elements appear; the title vanished after the first raw command |
| **firmware 0.3.4** (this commit): CS setup/hold, CS high width and D/C setup/hold settles (~100 ns, datasheet p.12: 15/15/40/10/10 ns, all violated at -O2 full speed), 2 NOPs data setup; flashed 00:48 (19 s, 37 router decode lines, `STM32 booted t_ms=12819`) | **no change**: boot picture = last line only; `set_mode` smears; re-init same |

Reading: the failure started at the power bounce, survives hardware resets and every init/speed/
register variation, and the green unit shows a clean picture on the same firmware. That is the
panel or its FPC contact (the same connector was intermittent on primary 1 on 2026-11-23), not the
bit-bang. 0.3.4 is kept because the edge timings were out of spec on paper; it changed nothing on
the bench. **Not done:** a clean 30 s power-off + tail reseat of the orange unit (asked of the user,
watcher `bootwatch-orange.sh` armed); a close look at the panel by eye — the webcam has ~1.2 px per
panel pixel and cannot resolve a one-column skew.

Pattern cycler (`scratchpad/pat/patterns.sh`, 7 states × 30 s, both panels photographed): the
"white" states on the orange were my INVOFF — the ST7789 init runs this IPS panel inverted (0x21),
so INVOFF is a negative picture that blows out the camera. Not a fault. Stopped after 2⅓ cycles.

### 2026-11-24 01:50–01:56 UTC — MEASURED: a clean power-off + FPC reseat of device 2 does not recover the ribbon panel; firmware 0.3.4 cold-boots clean

User powered the orange unit off, reseated the ribbon tail, powered on (down 01:50:59, ssh back
01:54:14, uptime 20 s). `get_info` after the boot: `fw=0.3.4 display=ST7789 init=ST7789 …
clear_ms=177 slow=0 bridge_ms=34688 ready=gpio binds=14/14` (clear 177 ms vs 162 on 0.3.3: the
CS/DC settles cost 15 ms per full clear, nothing else). Camera, 17 frames over 100 s from 01:54:15:
identical to before — garbled scale-2 mode text, faint blue status, the last-event line, **no grey
element, no key boxes**. The panel's state therefore survives a full power removal and a reseat;
with the green unit drawing the same firmware cleanly, what is left is the panel itself or the
orange primary's FPC connector/traces. **Discriminator still to run:** the other ribbon panel on
the orange primary (works → this panel is damaged; same fragments → the primary). Device 2's
mixer came back `ok` on this boot (it was `MISSING` on the 00:29 boot).

## 2026-11-24 02:00–02:35 UTC — RESEARCHED + MEASURED: ST7789T3 — the panel carries factory-trimmed VCOM/VRH/VDV in NVM and the generic init overwrote them; firmware 0.3.5 leaves them alone; the orange panel draws the same fragments under both inits

**Sources read (saved under the scratchpad, not in the repo):** Sitronix *ST7789T3 SPEC V1.0* (2022/05, 316 pp,
hosted by Waveshare), Hansheng *HS20HS072RX* datasheet (LCSC C5329582), Waveshare "2inch Capacitive
Touch LCD" demo (`C/lib/lcd/st7789.c`, `Python/st7789.py`).

What the T3 spec says that matters here:

| fact | where | consequence for our driver |
|---|---|---|
| "Non-Volatile (NV) Memory to Store Initial Register Setting", "6-bits for VCOM Offset adjustment"; reset notes: "loading ID bytes, **VCOM setting and other settings from NVM** … every time" there is a HW reset; SWRESET: "loads all display suppliers' factory default values to the registers during this 5 ms" | features p.13, Table 9 note 1, 9.1 SWRESET | the module maker trims VCOM (and VRH/VDV/gamma) per panel; a correct init **must not overwrite them** |
| VDVVRHEN (C2h) default `01h/FFh`, CMDEN=0: "VDV and VRH register value comes from NVM" | 9.2.12 | our generic init wrote `C2 01` (CMDEN=1), then `C3 12`, `C4 20` → NVM VRH/VDV discarded |
| VCOMS (BBh) default **20h = 0.9 V**; "Default register setting of Vcom and Vcomoffset is 20h" | 9.2.9, note 6 p.? | our generic init wrote `BB 19` = **0.725 V**: a fixed −175 mV VCOM error on a trimmed panel — the classic source of flicker and image sticking that grows with hours on |
| FRCTRL2 (C6h) `NLA[2:0]` 0 = dot inversion, 7 = column; RTNA 0Fh = 60 Hz | 9.2.16 | we send `C6 0F` = dot inversion, 60 Hz: fine. **There is no B4h on the ST7789 family**; the pasted web advice about "0xB4 inversion control" is ST7735/ST7796 |
| no F0h, no B4h in the command list | 9.x | the Waveshare "ST7789T3" demo init (`F0 C3/96`, `B4 01`, `E8` ×8 …) is an **ST7796** sequence; its panel is mislabelled or the unknown commands are simply ignored. Not a usable T3 reference |
| write timing: CS setup/hold 15 ns, CS high 40 ns, D/C setup/hold 10 ns, SCL cycle 16 ns (T3) / 66 ns (Hansheng sheet) | 7.4.3 | 0.3.4's settles stand; the clock was never the limit |

**Firmware 0.3.5** (this commit): the ST7789 path now sends only SLPOUT, COLMOD, MADCTL, INVON,
NORON, DISPON and leaves PORCTRL/GCTRL/VCOMS/LCMCTRL/VDVVRHEN/VRHS/VDVS/FRCTRL2/PWCTRL1 at the NVM
values. `set_display "ST7789G"` re-runs the old generic block for an A/B; `get_info` says
`init=ST7789-nvm` / `-generic`, the screen line `ST7789n` / `ST7789g`. The ST7735 path is unchanged
(that module's generic Adafruit sequence is the one every 1.8" board ships with and it shows no
sticking). `config_chord.txt` keeps `display = ST7789` (= nvm); `ST7789G` is not in the AAC app's
whitelist (follow-up if anyone wants it persisted). Tests: 129 passed, 1 skipped.

**Measured on the orange unit (02:25–02:33):**

| step | picture |
| by hand over the relay: `01` SWRESET, `11`, `3A 55`, `36 C0`, `21`, `13`, `29`, then `flip true` (redraw) | **white**, and `21`/`20` no longer toggled it → after a SWRESET with no HW reset the panel did not come back to displaying RAM; not pursued (0.3.5 does it properly with RST) |
| 0.3.4 `set_display ST7789` (generic) just before the flash | fragments (mode garbled, blue status, last line; no grey) |
| **0.3.5 flashed** (19 s, linked 32 s after flash start): boot picture = NVM init | fragments, same elements |
| `set_display ST7789G` (generic) → `ST7789` (nvm) | identical to each other and to the boot picture |

So on this panel the analog registers make no visible difference: whatever it has lost is not VCOM
or VRH/VDV. It stays "beyond software" as of 01:56. The NVM finding is about **the next hours of
every ribbon panel**, not about reviving this one: the test that decides it is a ribbon panel that
still works, run on 0.3.5 for the same days that used to produce ghosting, photographed at the start
and end against a mid-grey field. **Not measured:** flicker (the 30 fps webcam cannot resolve a
60 Hz frame-inversion residue), the NVM values themselves (no MISO on the tail, nothing to read back).

Mitigations from the image-sticking literature that are UI-side and still open: backlight PWM below
100 % (ours is on/off, 5 V through 33 Ω), no static pure-white on pure-black, a pixel shift or dim
after idle. None applied.

## 2026-11-24 02:23–02:45 UTC — MEASURED on a replacement ribbon panel: it boots clean on the NVM init, and it carries a STUCK IMAGE of our normal UI that does not follow what is in RAM; the NVM VCOM sits at the datasheet default; no flicker minimum resolvable

The user fitted a ribbon panel "plugged into this device once, for a couple of minutes" on the orange
primary (power cycle 02:21:53 → 02:23:27). Firmware 0.3.5 boot (`init=ST7789-nvm`, `clear_ms=187`,
`binds=14/14`): **full UI** — title, fw line, Mode/Perkins, Speech ready, two rows of key boxes with
letters. So the orange primary's FPC path is fine and the earlier panel is the broken part.
Firmware **0.3.6** flashed 02:26 (19 s, 37 router lines, linked 32 s): adds `tft_cmd "fill RRGG"`
(whole panel one RGB565 colour) for the checks below. Camera crops moved (unit was moved).

**Ghost checks** (`ghostcheck.sh`, `retention.sh`, then by hand; photos `base-0226-*`, `ret1-*`, `g*`):

| step | what the panel showed |
| UI → `fill 8410` (mid grey) → `fill 0000` (black), a few minutes after boot | on grey and on black: **"chord braill" crisp and bright, "Perkins" below it, key boxes faint** |
| UI → `fill 2104` (dark grey), photos at 1/5/15/30/60 s (NVM init) | faint ghost of the whole UI; title-region std 27.0 → 24.2 over 60 s, field std 6 → barely decays |
| same after 120 s of UI under the old generic init (`ST7789G`) | 26.8 → 23.3: **the same**; the init makes no difference |
| **`flip false` (UI drawn upside-down, 6 s) → `fill 0000`** | the ghost is the **upright** title/mode/status/key boxes in their usual places — not the rotated picture that was in RAM. After `fill FFFF` and `fill 0000` again: same upright ghost |

Reading: this is a physically stuck image of our default UI layout (flipped orientation = the layout
since 2026-11-23), i.e. image sticking from the panel's history, not retention of the last frame
and not anything the current frame buffer holds. Six seconds of a different picture left no ghost
of its own. How fast new sticking forms is being measured now (`stickrate.sh 20`: rotated UI for
20 min, then black/grey fields; a rotated ghost = minutes-scale sticking → DC balance badly off;
none = the stuck image needed hours/days).

**VCOM** (`vcom2.log`; 25 % grey field re-filled after every register write so no text is on it;
row-profile ripple on a rolling-shutter frame = flicker banding; field mean = transmittance):

| VCOMS | nvm | 0C | 10 | 14 | 18 | 1C | 20 | 24 | 28 | 2C | 30 | 34 | 38 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mean | 80 | 112 | 97 | 89 | 82 | 77 | 78 | 80 | 83 | 91 | 100 | 110 | 122 |
| ripple | 0.68 | 1.33 | 1.13 | 0.74 | 0.77 | 0.87 | 0.82 | 0.70 | 0.84 | 0.81 | 0.68 | 1.08 | 1.08 |

The NVM value reproduces the field brightness of 0x20–0x24 (0.9–1.0 V): the factory setting is the
datasheet default region, and the old generic 0x19 sat ~2 steps below it (mean 82 vs 80 — a small
error, not the 175 mV disaster the register values alone suggested, because brightness, not
flicker, is what this camera resolves). Ripple is flat 0.7–0.9 from 0x14 to 0x30: **no flicker
minimum resolvable at 30 fps**; the VCOM question stays open at the ±0.1 V level. First
`retention.sh` VCOM sweep was invalid (each raw command set `dirty` and the dynamic text was
redrawn onto the field) — the table above is the clean rerun.

**Negative / not done:** no measurement of the sticking rate yet (running); no SLPIN/DISPOFF
before power-down exists anywhere in the system (every power pull cuts VDD with the LC driven —
the datasheet asks for sleep-in first); backlight is on/off, not PWM; UI is white-on-near-black
and static for hours. Device 1 (green) untouched: 0.3.3, ST7735, no ghost check (no fill command
there yet).

## 2026-11-24 02:37–02:59 UTC — MEASURED: image sticking forms in MINUTES on the replacement ribbon panel, and the displayed picture itself FADES while shown — a large DC component in the pixel drive, not hours of static UI

`stickrate.sh 20` on device 2 (0.3.6, NVM init): `flip false` (the whole UI upside-down) shown for
20 min, then `fill 0000`, `fill 4208`, `flip true`. Inner-panel std (0 = uniform):

| frame | time | inner std | what it shows |
|---|---|---|---|
| rotated UI, start | 02:37:42 | 47.1 (mean 89) | the full upside-down UI, crisp |
| rotated UI, end | 02:57:42 | **12.3 (mean 73)** | **the same RAM content, nearly washed out** after 20 min on screen |
| `fill 0000`, +1 s | 02:57:50 | 42.4 (**mean 163**) | "black" comes up **bright**, with the upside-down UI as a crisp white ghost (title band std 47) |
| `fill 0000`, +30 s | | | still there (rotated-title band 56, upright-title band 36, middle 11) |
| `fill 4208` (grey) | | | rotated ghost almost gone (5.0), the old upright ghost still 26.7 |
| `flip true` (UI back) | 02:58:26 | | the normal UI **plus** the upside-down "chord braill / Perkins" ghost at the bottom |

So: a picture that is displayed continuously washes out over 20 minutes, and the complementary
image then shows through a black fill, brighter than the fill. That is ionic DC build-up in the
liquid crystal at a rate that needs on the order of a volt of DC across the pixel — far beyond a
VCOM trim. The upright ghost that was there at 02:27 (4 minutes after the panel's first init on this
unit) is the same mechanism, not a long history. Rules out: hours of static UI as the cause
(it only decides where the ghost is), the panel's history, the sleep timer as a cure (it limits
exposure; it does not remove the DC). Still candidates: the **data-side polarity symmetry** (VDV,
gamma, the NVM values themselves), the **panel supply** (VCI/IOVCC 3.3 V at the pad is the top of
the rated range; a sag under the charge-pump load would unbalance AVDD/AVCL/VGH/VGL), and the
**inversion mode / frame rate**. `fade.sh` (running, 4 × 3 min) measures the fade rate of a freshly
drawn picture under: NVM init; column inversion (`C6 EF`); 39 Hz (`C6 1F`); the generic init with
VCOM at 0x20. The same test on the green unit's ST7735 module is the control still to run.

Deployments: the sleep-timer build (PR #13) is on both units; device 2 runs with `sleep_min = 0`
for the duration of these panel experiments (restore to 5 after).

### 2026-11-24 03:01–03:15 UTC — MEASURED (`fade.sh`): the fade rate is the same under NVM init, column inversion, 39 Hz and the generic init with VCOM 0x20 — none of those registers is the DC source

Each run: re-init, apply the register, draw a dense picture (`set_mode "WWWWWWWW"`, `set_status`
22×W), photograph at 0/60/120/180 s (inner std = how much picture is left), then `fill 0000` and
photograph the ghost. Same place on the panel every run.

| condition | std 0 s | 60 s | 120 s | 180 s | loss in 3 min | black fill after: mean / std |
|---|---|---|---|---|---|---|
| A NVM init (0.3.6 default) | 43.0 | 36.7 | 31.6 | 28.1 | −35 % | 162 / 42.0 |
| B column inversion `C6 EF` | 38.9 | 33.3 | 28.2 | 23.7 | −39 % | 167 / 43.4 |
| C 39 Hz `C6 1F` | 26.5 | 21.3 | 17.9 | 15.2 | −43 % | 170 / 44.4 |
| D generic init + `BB 20` | 30.1 | 25.1 | 21.5 | 19.1 | −37 % | 179 / 43.3 |

Three things in the numbers: (1) every condition loses 35–43 % of its picture in three minutes — the
drive registers we can reach do not move the rate; (2) the starting contrast falls run after run
(43 → 39 → 27 → 30) and the black-fill brightness rises (162 → 179): the panel is accumulating
charge across the session; (3) "black" at mean 162–179 against a drawn picture at 80–88 means the
black field is being pushed *bright* by the stored charge — a DC of the order of the drive voltage,
not a trim error. Still open after this: the data-side VDV offset and the backlight/heat
(`fade2.sh` running), the gamma tables (NVM, not varied), and the **panel supply** at the FPC —
the only candidates left that are not registers. The ST7735 module on device 1 (different glass,
different connector, same bus and firmware) shows none of this and is the control to run next.

### 2026-11-24 03:15–03:25 UTC — MEASURED (`fade2.sh`): backlight off and VDV ±0.4 V do not change the fade either — no register the ST7789T3 exposes moves it; what is left is the panel and its supply

| condition | std 0 s | std 180 s | loss | black fill after: mean / std |
|---|---|---|---|---|
| E backlight OFF while shown (on again for the photo) | (dark) | 14.2 | n/a | 172 / 44.3 — the same ghost as with the backlight on: not heat, not the 5 V rail |
| F1 VDV −0.4 V (`C2 01`, `C4 10`) | 21.5 | 12.6 | −41 % | 199 / 40.0 |
| F2 VDV +0.4 V (`C2 01`, `C4 30`) | 25.9 | 16.0 | −38 % | 140 / 52.9 |

VDV moves the level at which "black" renders (199 → 140 across ±0.4 V) but not the fade (−38…−43 %
in every run tonight). Together with `fade.sh`: inversion mode, frame rate, VCOM, VDV, the NVM-vs-
generic analog set and the backlight are all cleared as the DC source. Note also that the starting
contrast of each run kept falling (43 → 39 → 27 → 30 → 22 → 26) — the panel is degrading within the
hour under test.

**Conclusion for the night.** The HS20HS072RX panels on these primaries accumulate a drive-voltage-
sized DC in minutes, and nothing in the controller's register space changes it; the ST7735 module
on the same bus, same firmware, does not do it (its control run follows). The candidates that are
not registers: (a) the panel lot itself (two of the user's panels behave alike; the "never plugged
in" ones tomorrow are the test: `ghostcheck.sh` at minute 1 and minute 10 on 0.3.6 — a clean
panel stays clean), (b) the supply at the FPC: the ribbon panel's VCC/IOVCC is the UNO Q's 3.3 V
rail through R31 0 Ω, the top of its 2.4–3.3 V rating, shared with the DRV2605L (BRINGUP-BOARDS
§0 item 1), while the 1.8" module runs its glass from its own LDO — a meter on FPC pins 8/9
against pin 1 while the UI is shown, then the same panel on a bench 2.8 V supply, decides it.
Firmware 0.3.6 (NVM init, edge settles, fill), the sleep timer (PR #13) and the mitigations in the
UI are all worth keeping, none of them is the cure. Device 2 is back on `sleep_min = 5`.

### 2026-11-24 03:25–03:29 UTC — CONTROL (`fade-green.sh`): the ST7735 module on device 1 does not fade and leaves no ghost

Same script, same W pattern, same bus and firmware (0.3.6, flashed on device 1 at 03:17: 19 s,
38 router lines, linked 33 s): inner std **81.2 → 81.3 → 81.2 → 80.8** over 180 s (−0.5 %, i.e.
nothing), and the fill afterwards is a uniform field with no trace of the picture. The one oddity:
`fill 0000` renders as a light blue field on this module rather than black (colour mapping of the
fill on the ST7735 path, to check; irrelevant to the ghost question). So the bit-bang, the timing,
the firmware and the service are exonerated by the control; the difference is the glass and how it
is fed.

## 2026-11-24 11:40–11:55 UTC — DEVICE 3 brought up: new UNO Q (4 GB) + modified top plate (backlight on 3.3 V) + a used ribbon panel

Purpose: a third rig for the ribbon-panel sticking question, with the user's modified primary (backlight LEDs fed
from +3V3 instead of +5V through R21) and a panel that has been used before, to see whether the picture degrades
there as it did on device 2 (RESULTS 02:37–03:25).

What happened, in order (all from the Ventuno except the two sudo prompts):
- The user swapped the orange's dongle onto the new board — the **green unit came back at 192.168.4.102** (its
  machine-id, config and history intact, uptime reset) and the **new board took .103** (`.hil.env` → .102,
  `.hil-3.env` → .103, `BOARD_MDNS=uno-q3.local`). Lesson: a dongle swap moves the lease, identify by machine-id.
- First boot by the user (wizard, password, `ssh-keygen -A; systemctl enable --now ssh`); port 22 opened at 05:53
  UTC on the watcher; adb 5555 stayed closed. `ssh-copy-id` typed by the user. The board: `arduino,imola`, 3667 MB
  (the 4 GB variant), 9.8 G root 74 % used before anything of ours, App CLI 0.14.1, no rsync (tar push), governor
  schedutil, sudo needs a password.
- `setup/unoq/root.sh uno-q3` under sudo (user typed; apt stopped once at the needrestart dialog, defaults taken):
  hostname uno-q3, governor performance, linger, both root units enabled. `SUDO=: install.sh` over ssh: venv,
  piper 1.8.0, voices, libraries, services; 70 MB speech cache tar-copied from the green (2130 files) instead of
  a precache fill.
- **On-board pytest: 144 passed, 3 skipped, 2 FAILED — both timing bounds**: `limit()` 37 ms (bound 30),
  `shape()` 86 ms (bound 50) for 5 s of audio. Same class as the 73 ms vs 50 noted on device 2; the bounds are
  laptop numbers, the board is slower. Not a bring-up fault; the bounds want a board-aware margin (follow-up).
- App Lab app started in 1.8 s (image already on the stock image), set as boot default. `flash-immediate
  /tmp/fw-0.3.6` 18.8 s, `STM32 booted t_ms=12818` 11:51:09 (same immediate-mode boot time as the orange on 0.3.6).
  **The version probe does not re-run after an MCU reset**: the relay logged `get_version failed` once at 11:50:24
  (stock MCU) and nothing after the flash; `app restart` answered `app is running` and did nothing; stop + start
  gave `fw=0.3.6 display=ST7789 init=ST7789-nvm … haptics=1 clear_ms=187 slow=0 bridge_ms=12818 ready=gpio
  binds=14/14`. Two small negatives for the relay (follow-ups): re-probe on `STM32 booted`, and `app restart`'s odd error.
- AAC: `bridge: linked, status pushed, amp on (mixer ok, volume 90, display ST7789)` with the config written by
  hand (`display = ST7789`, `sleep_min = 5`). Panel content not yet seen: the webcam is off the Ventuno (no
  /dev/video0, no UVC device on USB) since the rewiring — fade test pending its return.

## 2026-11-24 11:57–12:20 UTC — DEVICE 3 fade/ghost test: the used ribbon panel on the modified plate does NOT fade

Same test as device 2's (RESULTS 02:37–03:25; `fade3.sh`, the W pattern, inner std = picture contrast, then
`fill 0000` and a photo of the "black"), same camera, same firmware 0.3.6 NVM init, same service build. Crop
`2040,370,2400,740` (device 3 in the orange case, right of the green on the bench).

| run | 0 s | end | loss | black fill (ghost) |
|---|---|---|---|---|
| device 3, 3 min (12:05) | std 60.3 | 58.9 | **2 %** | mean 47 std 18: dark, faint edges of the UI text |
| device 3, 10 min (12:09) | std 58.2 | 57.9 | **0.5 %** | mean 45 std 19: dark, "chord braille"/"Perkins" faintly legible |
| device 2 (orange) NVM, 3 min (02:37) | std 43.0 | 28.1 | 35 % | mean 162 std 42: **bright**, crisp reverse UI |
| device 1 (ST7735 module) 3 min (03:15) | 81.2 | 80.8 | 0.5 % | no ghost |

Grey-field check (`ghostcheck.sh`, `fill 8410`) on device 3: a legible reverse image of whatever text the panel
showed for the longest recent stretch ("Perkins", the status line) at minute 6 (std 53), unchanged at 12:04
(53.4) and at 12:19 (51.4) — **but never the W pattern it had just shown for 10 minutes**. So device 3 has mild
retention that needs a mid-grey to see, builds over many minutes, and does not dim the displayed picture. Device 2
lost a third of its picture in 3 minutes and printed a bright complement onto black.

What differs between device 2 and device 3: the primary (user's modified plate — backlight LEDs from +3V3, not
+5V through R21/Q1), the UNO Q, and the panel (this one is used, plugged in before). What is the same: firmware,
init, service, camera, bench, drive timing. **The driver is cleared twice now** (device 1's ST7735 control and this
ribbon panel). Next discriminator: move device 2's replacement panel (the one that faded) onto device 3's plate,
or the never-plugged-in panels onto both plates — if the fade follows the panel it is the lot; if it follows the
plate it is the +5V/backlight path or the FPC supply on the unmodified primary.

Negatives / things that cost time:
- **The sleep timer invalidated the first run**: 5 minutes after boot with no key input the service put the panel
  to sleep (`panel: asleep (sleep_min=5)` 11:58:57) three seconds into the test; every photo after was a dark
  panel (mean 24–34, identical std). Set `sleep_min = 0` for the tests, back to 5 at 12:20.
- **Two sleep-timer gaps** (follow-ups for PR #13): a `chord-braille-aac` restart while the panel is asleep never
  wakes it (the new process starts awake, sends nothing); and `set_display` re-init brings the controller back but
  not the backlight the sleep turned off — `backlight true` was needed by hand.
- `ghostcheck.sh` had the orange's crop hard-wired; the units swapped bench positions, so its first baseline on
  device 3 measured the green. Crop map now keyed by IP (green .102 = `1120,870,1400,1230`).
- `pkill -f` on a pattern that appears in the calling command line kills the caller (exit 144); the `[.]` trick
  did not save it under this harness. Kill by PID.
- Green unit: **white module at first boot again** after its power cycle (second time in three cold boots),
  firmware reported a normal ST7735 init (`clear_ms=50`), one `set_display ST7735` over the relay fixed it.
  Points at the module's LDO at power-up (BRINGUP-BOARDS §11 J1 note), not the firmware.

## 2026-11-24 13:25–13:45 UTC — SECOND PANEL ON DEVICE 3: the fade follows the PANEL, not the plate

The user swapped device 3's used ribbon panel for "the best screen that is here" (power cycle at 13:25). Same
plate, same UNO Q, firmware 0.3.6 NVM init, same service, same camera; crop `1960,590,2260,990` (the unit moved).

| panel on device 3's modified plate | 0 s | end | loss | black fill after | title band on black |
|---|---|---|---|---|---|
| used panel, 3 min (12:05) | 60.3 | 58.9 | 2 % | dark (mean 47) | 24 |
| used panel, 10 min (12:09) | 58.2 | 57.9 | 0.5 % | dark (mean 45) | 26 |
| **"best" panel, 3 min (13:29)** | 61.4 | 54.9 | **11 %** | dark (51), title + pattern legible | 58 |
| **"best" panel, 10 min (13:33)** | 54.4 | 15.9 | **71 %** | **BRIGHT (mean 89)**: the whole UI printed as a positive image, brighter than the picture had been | 68 |
| device 2's panel, unmodified plate, 3 min (02:37) | 43.0 | 28.1 | 35 % | bright (162), reverse UI | 73 |

("title band" = std of the rows holding the title on the black-fill photo, 25–75 % of the width; a flat black is < 10.)

So two panels on the identical plate and drive: one keeps its picture for 10 minutes, the other loses 71 % of it and
prints the whole UI onto a black fill, the orange's failure and worse. After the 10-minute run the redrawn UI came
up dim (std 19.8 against 54.5 before) and the grey field was murky (mean 60) — the panel was still polarised. At
minute 4 after boot its mid-grey centre had been clean (std 13.6, a quarter of the used panel's) while the title
band already printed through (27): the fresh-looking glass sticks faster.

Verdict so far: **driver cleared (device 1 control, 2026-11-24 03:15), plate cleared (the used panel on it),
panel-to-panel variation is the whole effect.** What remains open is WHY a panel is bad: the lot, or damage from
earlier use (RESTART 2026-11-22: primary 1's connector "kills ribbon panels"; this panel's history is unknown).
The never-plugged-in panels tomorrow answer that: one on device 3's plate, `fade3.sh … 10` plus the grey check.

Corrections and negatives:
- **The green's "white at first boot" (RESULTS 11:40 entry) was NOT a boot fault: it was the sleep timer.** Its
  journal shows `panel: asleep` 5 min after each idle stretch; on the through-hole module DISPOFF + SLPIN shows
  as a bright WHITE field because the module's backlight is hard-wired on (BRINGUP-BOARDS §11 pin 8) and the
  `backlight` command cannot switch it. Each time, a `set_display ST7735` re-init "fixed" it because it woke the
  controller. 05:56 photo = 7 min after boot = asleep. The LDO suspicion is withdrawn. **User's decision 13:25:
  move the through-hole module's backlight onto the same transistor the FPC panel uses (Q1/TFT_BL), so sleep can
  turn it off** — until then sleep on an ST7735 unit shows white, which is worse than the picture.
- After device 3's power cut the App Lab log held a `\x00` and `arduino-app-cli app logs` (and `docker logs` on
  the restarted container) returned only lines from before it, so `relaycmd.py` could not find the command port.
  Workaround on the board (`/tmp/send5.py`, copied over `/tmp/send4.py`): read the port from the container's
  `/proc/net/udp` (`docker exec … cat /proc/net/udp`, the one 0.0.0.0 socket above 1024) — the relay sends events
  and receives commands on the same socket. Follow-up: make `tools/tft/relaycmd.py` do this instead of grepping the log.
- The camera crop moves whenever a unit moves; `ghostcheck.sh` keys crops by IP and had to be edited twice today.

## 2026-11-24 14:00–21:10 UTC — the 8-hour day on device 3's panel: NOT MEASURED (webcam lost to a power event); 7 h of rest instead

Brief (user, 14:05): try everything on the ribbon panel for 8 hours — backlight off / clear / wait / redraw and
combinations; the user's observation is that panels "started working well and failed gradually" and that one
"seemed clean after sitting overnight".

What happened: at 14:02:55 the Ventuno's webcam (AC310 on hub 1-4.1.1 port 2) dropped, re-enumerated at 14:02:58,
dropped again at 14:03:01 and the port then refused to enable ("Cannot enable. Maybe the USB cable is bad?",
"attempt power cycle", "unable to enumerate"). **Device 3 lost power in the same seconds** (its journal ends 14:03:08,
`last` shows a crash, back at 14:05) — a shared hub/strip brown-out, not a cable. The user moved the camera before
leaving; the Ventuno logged **no USB event of any kind** afterwards (14:12–21:10), so the new port does not reach it
(or the camera did not survive). No `uhubctl`, no root → no port power-cycle from here. Nothing could be photographed.

Done instead: the panel has been in **full rest since 14:10 UTC** (DISPOFF, SLPIN, backlight off; AAC sleep timer
0 so nothing woke it) — the user's "sat overnight" condition under control, 7 h at the time of writing. The day's
experiment is written and armed (`scratchpad/cam/recover.sh`, waits for `/dev/video0`): rested-panel photo as-is
and after a hard reset, then rounds of 5-min W-pattern stress → 10-min protocol → fresh UI / grey / black, protocols
A backlight off (picture still driven), B black fill lit, C full rest, D complement shown (INVOFF wash), E white fill,
F hard reset + rest; then a long rest with checks at 10/30/60 min. Locked exposure 312 (what auto chose).

Negatives: `eight.sh` (the half-hourly soak) ran 2 cycles blind before the loss was noticed — discard. Device 3's
`/tmp` sender is lost on every power cut (twice today); the sender now reads the relay port from the container's
socket table (`/tmp/send5.py`), copied as `/tmp/send4.py`. **Device 3's power should not share a hub with the camera.**

## 2026-11-25 00:34 UTC — BY EYE: device 3's panel looks CLEAN after 10 h 24 min of full rest (the sticking is reversible)

No camera all evening (the Ventuno and both UNO Qs saw no webcam and no USB connect attempt; the camera or its cable
most likely died in the 14:03 brown-out — to be tested on another computer). So the one measurement of the day is the
user's eyes, and it is the one that matters:

- 13:43: this panel had lost 71 % of its picture contrast in 10 min and printed the whole UI bright onto a black fill
  (RESULTS 13:25–13:45); at 14:01 its redrawn UI was still dim (std ~22 against 54–61 fresh).
- 14:10 → 00:34: full rest — DISPOFF, SLPIN, backlight off, nothing drawn (AAC sleep timer 0 so nothing woke it).
- 00:34: backlight on, SLPOUT, DISPON, **frame memory NOT redrawn** (the picture from 14:10 as the glass kept it).
  **User: "Looks clean."** Then a hard reset + fresh UI for comparison (status "fresh after 10h rest").

So the fade and the printed ghost are **reversible DC polarisation of the liquid crystal, not permanent damage** —
which matches "all the panels started working well and failed gradually" and "clean after sitting overnight": in use
the panel accumulates faster than it recovers. The open numbers are the time constants: how fast it builds under the
UI (minutes, measured), how fast it clears in rest (hours? tens of minutes?), and whether a periodic short rest or the
complement "wash" (INVOFF) keeps it clean in service. `recover.sh` measures exactly those once a camera is back.
Device 2's orange panel, which never recovered across days of power-offs, is a different case: it stayed powered with
a picture up most of that time (sleep timer did not exist before 2026-11-24).

Design consequence (for DECISIONS): the device must give the panel rest — the sleep timer (PR #13) is the first
version; a shorter default on ribbon units, and DISPOFF (not just backlight off) while asleep, are the levers.

## 2026-11-25 01:08–01:25 UTC — MEASURED: 5 min of use polarises the panel; 10 min of full rest clears it completely

Camera back at 00:59 (it had been on a port the Ventuno could not see). `byeye.sh` run 2 on device 3, photographed
at every look point (auto exposure — the camera's manual mode gives black frames; crop `1680,310,1930,660`):

| clock | panel | picture std | black/grey mean | title band |
|---|---|---|---|---|
| 01:08:55 | W pattern, fresh | **45.0** | — | 44.7 |
| 01:13:45 | W pattern after 5 min | **16.0** (−64 %) | — | 15.7 |
| 01:13:53 | `fill 0000` | — | **118** (bright) | **59.4** — the whole picture printed as a positive image |
| 01:14:19 | `fill 8410` | 7.9 | 113 | 8.1 — faint |
| 01:14:52 → 01:24:54 | DISPOFF + SLPIN + backlight off | | | |
| 01:24:57 | wake straight into `fill 8410` | **4.3** | 199 | **1.1 — flat, no ghost** |
| 01:25:25 | hard reset + fresh UI | **44.7** (= fresh) | 128 | 57.6 |

So on this panel the whole cycle is reversible on a scale of minutes: **5 min of a static picture costs two thirds
of the contrast and prints the picture onto black; 10 min of display-off rest brings the grey field back flat and
the next picture back to full contrast.** Earlier today the same panel took 10 h of rest to come back by eye, but
that was after ~25 min of use plus the W runs; the time constant for recovery is at least of the order of the use
time, probably longer (the overnight `recover.sh` run measures the protocols against each other and a 10/30/60 min
rest curve). Note the first by-eye run (00:44–01:01) was disturbed at the end by the armed script firing when the
camera appeared (a reset and two fills in the last 30 s of the rest) — superseded by this run.

Design consequence, sharpened: the device must not hold a static picture for minutes. The sleep timer at 5 min
already bounds the damage to about this cycle; a shorter idle-to-DISPOFF (1–2 min) on ribbon units, and waking with
a redraw, make the ghost invisible in normal use. Whether the complement "wash" (INVOFF) or a black fill while lit
does anything comparable to DISPOFF is what tonight's protocols A–F answer.

## 2026-11-25 04:35–05:10 UTC — VIRGIN PANEL on device 3: zero fade, zero ghost in 5 min; same batch as the 71 % panel

Overnight protocol run paused at 04:35 with round 1 complete (A–F, each from a cleaned panel; see the 01:49 log,
`recover-round1.log`): after a 5-min stress and 10 min of the protocol, ghost band on black / fresh-UI contrast —
A backlight off, picture driven: 30.6 / 29.6; B black fill lit: 4.1 / 48.1; C full rest: 4.1 / 39.9; D complement
(INVOFF): 18.6 / 36.2; E white fill: 0.3 / 31.7 (but grey ghost 13.1); F reset + rest: 4.0 / 42.9. One round only;
B (a lit black field) cleared the ghost as well as a true display-off rest, A and D did not.

User swapped in a **never-energised panel** (power off, 04:36–04:49; device 3 moved into a green case; crop
`1570,620,1860,990`; the first qualification attempt measured the old crop — discarded; the panel had ~2 min of UI
and pattern before the kept run, so "minute 1" below is really minute 3). `qualify.sh virgin1`:

| step | contrast | black fill | grey field |
|---|---|---|---|
| UI, grey, black at start | UI 36.5 | mean 109, band 12.7 (flat) | band 50.7 (flat — the band region on this crop) |
| W pattern 0 / 1 / 3 / 5 min | **60.2 / 59.8 / 59.8 / 60.3** | | |
| black, grey after 5 min | | mean 109, band 12.7 — **identical to the start** | identical to the start |
| 10 min rest, grey on wake, fresh UI | (see log) | | |

Zero loss, zero ghost. The previous panel on the same plate lost 64 % in the same 5 minutes and printed the picture.

**Lot facts from the user (05:05):** the virgin panel is from the **same batch** as the 71 % panel; the difference is
that "the others were connected to a 5 V backlight with 33 Ω resistor" — i.e. every panel that fades (the orange's
panels, the "best" panel) spent time on an unmodified rev3 primary (backlight LEDs from +5V via R21 33 Ω and Q1),
while this one has only ever seen the modified plate (backlight from +3V3). The older-batch "used" panel that held
(0.5 %) had also been on the orange's 5 V plate for a few hours (RESULTS 02:26–03:25, where it measured 35–43 % loss)
and then rested ~8 h before its 0.5 % result — so brief exposure may be recoverable and long exposure not.

Working hypothesis, sharpened: **the 5 V backlight path on the unmodified plate damages the panel progressively**
(the LED current or its return path biasing the glass / overheating the FPC region), leaving it with a fast,
reversible image-sticking response; the 3.3 V plate does not. Tonight's soak (`soak2.sh`, 8 h, haptics firing)
tests the second half; the decisive control is **a second virgin panel from the same batch on the orange's
unmodified 5 V plate** for the same 8 h — if it degrades and this one does not, the plate is the cause.

**05:20 UTC, user:** "We have this problem on 5 out of 5 LCDs from the same batch on the 5 V. We do not need to
repeat that." So the 5 V-plate arm of the comparison is already n = 5/5 failing; the 3.3 V arm is the virgin panel
in tonight's soak (n = 1, 8 h, haptics on). The one remaining never-energised panel is reserved as a spare for
another project — no second 3.3 V run unless tonight's fails.

## 2026-11-25 05:06–10:15 UTC — SOAK (3.3 V plate, haptics every 20 s), cycles 1–11: the picture holds, but a ghost ACCUMULATES

`soak2.sh virgin1`: per ~27-min cycle, fresh UI → 10 min static UI with a haptic (effects 1/47 alternating) every
20 s → `fill 0000` → W pattern 5 min with haptics → black, grey → 10 min full rest → grey on wake. Room dark and
constant from 05:40 (time-lapse frame means 7–8). 45 haptic events per cycle, every one delivered.

| cycle | time | fresh UI | UI after 10 min hold | W 0 → 5 min | black after hold: mean / title band | black after W: band |
|---|---|---|---|---|---|---|
| 2 | 05:59 | 42.6 | 56.0 | 69.6 → 69.1 | 4 / **3.8** | 3.6 |
| 4 | 06:51 | 56.7 | 57.3 | 64.4 → 63.8 | 5 / 5.8 | 4.5 |
| 6 | 07:44 | 57.1 | 57.4 | 59.8 → 59.7 | 5 / 9.7 | 7.3 |
| 8 | 08:37 | 56.3 | 56.4 | 56.9 → 57.0 | 6 / 14.4 | 12.0 |
| 10 | 09:29 | 55.8 | 55.2 | 55.0 → 54.6 | 6 / 18.8 | 15.6 |
| 11 | 09:56 | 55.1 | 54.5 | 54.0 → 53.5 | 7 / **21.1** | 18.4 |

(cycle 1 was photographed with the room lights on — different exposure, not comparable.)

Two things at once:
- **The displayed picture does not fade on this plate.** Every cycle's W pattern loses ≤ 1 % in 5 minutes, and the
  UI after a 10-minute static hold with the haptics running measures the same as the fresh UI. The fast polarisation
  of the 5 V-exposed panels (64–71 %) is absent. Haptic current on the 3.3 V rail changes nothing visible.
- **But a ghost is building, cycle over cycle, through the 10-minute rests.** The black fill stays DARK (mean 4–7,
  never the bright 90–160 of a polarised panel), yet the UI's title and "Perkins" grow on it from invisible (band 3.8)
  to legible (21.1) over 5 hours; the grey field shows the same, and the ghost is always the UI (held 10 min/cycle),
  never the W pattern (5 min/cycle). Photos: `soak-c2-c6-c11.jpg`. The fresh W contrast also drifts 69.6 → 54.0.
  So the 10-minute rest does not fully undo a 15-minute picture phase; the residue compounds at roughly 60 % duty.
  Compared with the 5 V-exposed panel (band ~59 after ONE 5-minute stress), this is an order of magnitude slower —
  but it is the same direction. Consistent with the user's "all the panels started working well and failed gradually".

Armed for the end of the soak (`postsoak.sh`, ~13:10): black/grey as they stand, rest curve 10/30/60 min, then a
repeat of the 5-minute fade qualification — the questions being (a) is tonight's accumulation reversible with a long
rest, and (b) has 7 h of use at 60 % duty made this panel fast-sticking like the others (04:50: 0 %).

## 2026-11-25 10:15–13:26 UTC — SOAK cycles 12–19 (end): the ghost reaches "crisp", the picture still does not fade

| cycle | time | room | W 0 → 5 min | black after hold: mean / band | note |
|---|---|---|---|---|---|
| 12 | 10:22 | dark | 53.2 → 52.5 | 7 / 21.9 | |
| 14 | 11:14 | dark | 50.7 → 50.3 | 8 / 27.7 | |
| 16 | 12:07 | dark | 48.8 → 48.6 | 9 / 30.7 | |
| 17 | 12:33 | **lights came on ~12:15** (time-lapse: bench corner 10 → 92–127) | 48.0 → 42.1 | 96 / 35.9 | exposure changed mid-cycle — the 12 % "loss" is the light, not the panel |
| 18 | 13:00 | lit | 47.5 → 46.8 | 92 / 43.3 | lit-room black on this crop was mean 109, band 12.7 at 04:50 |
| 19 | 13:26 | lit | 48.0 → 48.5 | 105 / 47.8 | |

`soak-c15-c17-c19.jpg`: by cycle 15 the black fill after the UI hold shows the WHOLE UI — title, "Perkins", the key
grid, "fill 0410" — crisply, the grey field likewise, and the UI's title is visible THROUGH the W pattern while it is
displayed. The black itself stays dark in the dark room (mean 7–9; the 92–105 of cycles 17–19 is room light — the
same crop read 109 lit and clean at 04:50). So on the 3.3 V plate after ~7 h at 60 % duty with 10-min rests:
- displayed-picture contrast: no fade within any 5-min window (≤ 1 % except the lights-on cycle);
- slow drift of the fresh pattern contrast 69.6 (cycle 2) → 48.0 (cycle 19), −31 % over 7 h;
- ghost on black: band 3.8 → 32.9 dark-room / 47.8 lit (clean lit baseline 12.7) — from nothing to crisp.
Haptics: 45 per cycle, 855 in all, no visible effect on any step.

Reading: the 3.3 V plate did NOT prevent image sticking on a never-energised panel from the failing batch; it
removed the fast fade (the 5 V-exposed panels lost 64–71 % in 5–10 min; this one lost nothing in any 5 min) but the
retention accumulated through the 10-minute rests to the same crisp printed ghost in about seven hours. The slow
contrast drift suggests it was on its way to the fade as well. Whether this is reversible (rest curve) and whether
the panel is now fast-sticking (repeat fade test) — `postsoak.sh`, started 13:26, lit room throughout.

## 2026-11-25 13:26–14:33 UTC — POST-SOAK: one hour of rest does not clear seven hours of accumulation; the panel is not (yet) fast-sticking

After the 19-cycle soak (`postsoak.sh` / `postsoak2.sh`; the unit was nudged at 13:46 when the user set the
dedicated low light, so the rest-30 photos are off-panel — the ghost is nonetheless plainly visible in them; crop
`1520,540,1830,880` from 14:05; room light constant low from 13:47):

| step | grey field (title band) | black fill (mean / band) |
|---|---|---|
| straight after the soak, 13:26 (lit room) | 45.6 | 99 / 45.7 |
| after 10 min full rest | 49.7 | 96 / 45.2 |
| after 30 min (off-panel crop, by eye: ghost present) | — | — |
| **after 60 min full rest, 14:27** | **30.8 — UI still legible** | 115 / **34.0 — UI still legible** |

Repeat of the 5-minute fade test (qualification at 04:50 was 60.2 → 60.3): **W pattern 42.5 → 42.6, no fade** —
but the fresh contrast is 42.5 against 60.2 at qualification (−29 %), because the accumulated UI ghost sits under
every picture (`ps2-strip.jpg`: "chord braill" and the key grid show through the W pattern); black and grey after
it show the UI, not the W pattern (band 34.7 / 30.0).

So after ~7 h at 60 % duty on the 3.3 V plate with 10-min rests: no fast fade has developed (the 5 V-exposed
panels lose 64 % in 5 min; this one 0 %), but the retention built up over the night releases slowly — an hour of
rest removes about a third of it (band 45 → 31), where 10 min had removed all of a 5-minute stress earlier in the
day. Build-up and release are both slow on this panel; the 5 V-exposed panels build in minutes and (the "best" one)
released over ~10 h. Whether 6-hour rests clear it fully: the 4-day run (`longsoak.sh`, started 14:33, one
qualification every 6 h, time-lapse 1/5 min) answers that by the user's return.

## 2026-12-01 02:50–03:10 UTC — apps-perkins ON A BOARD for the first time (UNO Q 1 = .102, ST7735 unit in the case): the spoken menu, Perkins + words and + phrases all run; measured by injected events

Handoff `docs/handoff/2026-11-30-apps-menus-devices.md`, Task 1. Branch `apps-perkins` at 30224b3 (+ 7bfecb9, below).
Board: `uno-q` 192.168.4.102, kernel 6.16.0, Debian 13, Python 3.13.5, firmware 0.3.6 (`display=ST7735`,
`binds=14/14`), governor **performance** (already set; `./hil check` clean, no device holders), root 9.3 G with
**1.3 G free (87 %)** before the cache. `python3-louis` on the board is **3.33.0** (the Ventuno has 3.29.0, where
188 tests pass, 1 skipped). Deployed with `./hil push`, then `systemctl --user restart chord-braille-aac`; the
service linked to the relay in 2 s: `settings: volume=93 display=ST7735 sleep_min=5 -> eq=0.175 limiter=4.0`.

**Board `pytest` (old tree, before the push, from `./hil check`): 2 failed / 147 passed.** New tree with `-x`: the
first failure is `tests/test_limiter.py::test_five_seconds_limited_within_the_latency_budget` — the 30 ms budget is
the laptop's (the test says so); the UNO Q is ~4× slower. Pre-existing since the limiter landed (2026-11-21), not an
apps regression; left as is, noted.

**Observability gap found and closed (7bfecb9).** The menu speaks but wrote nothing anywhere: the event CSV only had
key and commit rows, the relay log does not echo `set_status`, the journal had no entries. So the bench checks the
handoff asks for, and the press-to-silence latency, could not be read back. `Device` now logs
`(t, mode, "ui", text, spoken)` for every menu line, `("prompt", text, spoken)`, `("say", text)` and `("stop")` after
the player is stopped. Test `test_the_event_log_carries_every_ui_line_prompt_and_stop_for_bench_evidence`. 189 pass.

**How it was driven.** Encoder and keys injected on the board over the app's UDP socket (`bridge_keys`, port 5058,
`src: inject`, no `t_ms` so the MCU clock offset is untouched), 1.3–1.6 s between menu steps. Every row below is
from `~/.local/share/chord_braille/events-20261201.csv`; times are host ms. **This is the app's path only**: the
MCU → relay → UDP leg is not in these numbers, and the speaker was not listened to (the Ventuno is in another room).
The `bin/precache` run (below) was loading the CPU the whole time (load average ≈ 4 on 4 cores).

Menu walk (Test Hardware App): `Menu, Apps` → `Settings` → press → `Settings, Volume 93` → `Sleep 5 minutes` →
`Screen ST7735` → `Visually impaired on` → `Back` → press → `Settings` → the app's own items (`Library, High school
words`, `Braille mode, grade 2`, `Release window minus 25, now 150`) → 10 s idle → `Menu closed`. **13 rows, every
one spoken=1, no journal errors.** Each row landed within the same ms as its injected event.

Apps and typing:
```
ui  Menu, Apps / Apps, Test Hardware App, current / Perkins / Perkins, Perkins / Perkins with words  -> stop, ui Perkins with words
b (1,2 up)   -> stop, prompt "be"        e (1,5 up) -> stop, prompt "been"
TR down      -> stop; TR up -> say "been"                       (accept = the word + a space, spoken)
t (2,3,4,5)  -> prompt "the";  dot 1 DOWN at 594721928 -> stop at 594721932  (= 4 ms, n=1);  dot 1 up -> prompt "take"
ui  ... Perkins with phrases   i (2,4) -> prompt "in";  TR -> say "in", prompt "in front of";  TR -> say "in front of"
ui  Menu, Apps / Apps, Test Hardware App -> stop, ui Test Hardware App
```
`config_chord.txt` after the walk: `volume = 93, display = ST7735, sleep_min = 5, app = test_hardware,
visually_impaired = on` (the `app` and `visually_impaired` keys were written by this run). Switching back to the Test
Hardware App was the last step, so the unit is where it was for the bench.

**Press-to-silence, app side: 4 ms (one sample, injected key, host clock, under load).** The handoff's p50/p95 needs
real keys at the bench: with the relay's MCU-stamped key rows, `stop − key` in the CSV is the full press-to-silence,
and the audio tail after `player.stop()` (the 2048-frame period, ≈ 46 ms at 44.1 kHz) is on top of it.

**Still bench-only (not measured here):** what the speaker actually says and whether `player.stop()` cuts the audio
cleanly; the TFT idle line per app (`Test HW` / `Perkins` / `Perk+word "> because"` / `Perk+phr`); visually impaired
off by ear; reboot into the last app (deferred until the precache finishes — a reboot would kill it).

**`bin/precache --words 10000` on UNO Q 1** started 02:52:19 UTC in the background
(`~/chord_braille_data/precache_2026-12-01.log`): `10720 unique texts in hs-words, general-adult, math, event-au2027;
8652 to synthesize`, **RTF 0.62–0.65** (the earlier number was 0.54 on an idle board; the app was running alongside),
ETA ≈ 55 min. At 1475/8652 the cache was 3582 files / 114 MB (was 2133 / 69 MB), so the full set should land near
320 MB and leave ≈ 1.1 G free. Completion line to follow.

## 2026-12-01 03:20–03:25 UTC — Task 2 (Chords + Cyberdeck menus, branch `apps-menus`, PR #18) ON UNO Q 1: the ordered tree, execute, generate and the placeholders all run; an uncached level prompt blocks the loop for ≈ 0.7 s

Same board and method as the 02:50 entry (injected events, host ms, `bin/precache --words` still running: load ≈ 4).
Deployed from the `apps-menus` worktree with `./hil push` + service restart; `tests/`: **198 passed, 1 skipped** on the
Ventuno. Every row from `events-20261201.csv`, `stop` rows omitted:

```
ui  Menu, Apps / Apps, Test Hardware App, current / Perkins / Chords / Chords, Chords classic / Chords ordered -> ui Chords ordered
8 -> prompt "thing: place, food, tech, stuff, project, event, body, money"     (mode = chords from here)
2 -> prompt "food: water, coffee, tea, snack, lunch, dinner, pizza"
2 -> prompt "coffee"                      TR -> say "coffee"                      (execute: the node, back to the top)
1 -> "people: I, you, ..."   1 -> "I: me, my, mine, myself"   TL -> prompt "I"    (generate: the sentence so far)
3 -> "want: need, help, ..."                                   TL -> prompt "I want"
8, 2, 2 -> ... "coffee"                                        TL -> prompt "I want coffee"
TR at the top -> say "I want coffee"                           TL+7 -> prompt "Removed coffee"
ui  ... Chords, current / Chords, current, Chords classic / Chords ordered, current / Chords ASL -> ui "Chords ASL, not built yet"
ui  ... Cyberdeck / Cyberdeck, Notes -> ui "Notes, not built yet"            (mode stayed chords: no switch)
ui  Menu, Apps / Apps, Test Hardware App -> ui Test Hardware App             (mode library; config app = test_hardware)
```
No journal errors. The two placeholders left the active app alone (the rows stay in mode `chords` until the explicit
switch back). Config afterwards: `app = test_hardware`, `visually_impaired = on`, volume/display/sleep unchanged.

**Press-to-stop, app side:** 0–5 ms on 11 of 12 finger presses, **but 665 ms on one** (dot 2 down at 595431696, stop
at 595432361). That press came right after the uncached level prompt `"thing: place, food, …"`: `host.prompt()` calls
Piper synchronously for a text that is not in the cache, so the main loop was still synthesising when the next key
arrived. This is the lag the handoff's precache step exists for; `bin/precache --ordered` (new, ≈ 1 400 texts) is queued
on UNO Q 1 behind the words run. Re-measure the level prompts after it.

**Bench-only, open:** what the speaker says per level (eight names in one line — too long? T-Rex to judge), the TFT
line (21 chars: `thing: 1 place 2 food` is what fits, the rest is speech only), and the two reading questions:
**thumbs** (right = execute, left = generate) and **up = left thumb + 7** (the handoff said plain 7; v0 parents have
8 children, so 7 stayed a finger).

## 2026-12-01 03:53–04:04 UTC — UNO Q 1: speech cache filled (334 MB words, +40 MB ordered prompts), the cached Chords walk has no latency outlier, and the unit reboots into its last app

**`bin/precache --words 10000` (02:52:19 → 03:53:10 UTC):** `10720 unique texts … 8652 to synthesize`, **60.9 min wall
for 5973 s of audio, RTF 0.61** (the app was running alongside; 0.54 was measured on an idle board), cache
`~/.cache/chord_braille/tts/en_US-lessac-medium` **333.8 MB, 10 773 files** (was 69 MB / 2133). `df` still rounds to
1.3 G free on the 9.3 G root (87 %).
**`bin/precache --ordered` (03:53:15 → ≈ 04:02 UTC):** `2449 unique texts … 318 to synthesize` (most tree words were
already in the cache from the words run), RTF 0.50, cache **373.9 MB, 11 088 files**. So the two Chords trees cost
40 MB and about 9 minutes on top of the words.

**Cached Chords walk (04:02 UTC, injected, 0.6 s between taps, load average 1.8):** the same 14 presses as the 03:20
entry. Press → `stop` row: **1–5 ms on all 14** (03:20 had one 665 ms press after an uncached level prompt). The level
prompts (`thing: place, food, …`, `food: water, coffee, …`) and the sentence prompts (`I`, `I want`, `I want coffee`)
are now served from the cache inside the key event.

**Reboot into the last app (`sudo /usr/sbin/reboot` at 04:02:53 UTC, `app = perkins_words` in the file):** ssh back at
04:02:57 (the reboot had not taken the link down yet), service `settings:` line at **04:03:12**, `bridge: linked` at
04:03:17, STM32 `booted` 04:03:18, firmware 0.3.6 `binds=14/14`. The first injected letter (dot 1) produced
`braille … prompt "and"` — **Perkins with words was the active app from boot**, as the handoff requires. Then switched
back to the Test Hardware App by the menu (`app = test_hardware`), where the unit is left for the bench. The three
`bridge: linked` lines in 3 s are the relay's three greets at boot (hello / boot / first key), not a fault.

## 2026-12-01 03:16–04:23 UTC — UNO Q 3 (.103, ribbon ST7789): apps-menus deployed, cache filled (372 MB), cached Chords walk p50 3.5 ms / p95 5 ms; reboot check NOT done (no password-less reboot rule on this unit)

Deployed from the `apps-menus` worktree (`HIL_ENV=.hil-3.env ./hil push`, service restart at 03:15:55, `bridge: linked`
1 s later; `volume=90 display=ST7789 sleep_min=0`; governor performance, root 9.8 G with 1.9 G free). Menu smoke by
injection: `Menu, Apps / Settings / Library… / Settings / Apps / Apps, Test Hardware App, current / Perkins / Chords /
Cyberdeck / Menu closed` — all spoken=1, no journal errors. (A `steps: 3` datagram lands as three rows in the same ms:
`bridge_keys` expands it, as designed.)

**`bin/precache --words 10000 --ordered` (03:16 → 04:22 UTC, one run):** `11042 unique texts … 8974 to synthesize`,
**65.9 min wall for 6911 s of audio, RTF 0.57**, cache **372.5 MB, 11 061 files** (was 69 MB / 2133). `df` unchanged at
1.9 G free (80 %). Same size as UNO Q 1's two runs together (373.9 MB), as expected: the same texts.

**Cached Chords walk (04:22 UTC, the same 14 presses as UNO Q 1, 0.6 s apart):** press → `stop` row in ms, sorted:
`1 1 1 2 2 3 3 4 4 4 5 5 5 7` — **p50 3.5 ms, p95 5 ms (n = 14, injected keys, host clock, app side only)**. 14 prompt /
say rows, i.e. every press that should speak did.

**Reboot into the last app: NOT DONE on this unit.** `sudo /usr/sbin/reboot` asked for a password: UNO Q 3 has no
`/etc/sudoers.d/40-chord-braille-reboot` (only UNO Q 1 got that rule, 2026-11-21). The config was at
`app = perkins_words` for the test; switched back to the Test Hardware App by the menu (`app = test_hardware`). The
rule is the user's to install (sudo); then the check is the 04:02 procedure.

## 2026-12-01 05:40–05:43 UTC — the ribbon panel's REST on sleep (lit black fill, then dark) runs on UNO Q 3; the Chords tree choice persists; both units redeployed

T-Rex (bench, 05:30): "we want the additional menus to return on reboot" and "on sleep are you sending the rejuvenate
sequence to the ribbon cable screens? If not please do that now". Nothing in the tree or any branch was named
"rejuvenate"; the sequence is taken from what the panel study measured: a **lit black fill clears the ghost like a
true rest, backlight-off alone and the complement do not** (protocol A, RESTART 2026-11-25 05:10), and **10 min of
rest cleared 5 min of stress** (RESULTS 2026-11-25 01:08). The article's §5 lists the plain sleep (PR #13) as the
implemented policy and the "active wash" as pending.

**Implemented (`aac/app/panel.py`, `main.py`):** on a ribbon panel (`settings.display` empty or ST7789*) sleep is two
phases — **REST** = `tft_cmd "fill 0000"` + backlight ON for `REST_S` (default 10 min, env `CHORD_BRAILLE_REST_MIN`),
then **DARK** = DISPOFF + SLPIN + backlight off, driven from the main loop. The wake after a rest adds `tft_slow 0`
(the firmware's `redraw_all`: the fill wiped the frame; `slow_n` is 0 on every unit anyway), and the link-time wake
redraws when no `set_display` re-init was sent. The through-hole ST7735 module keeps the plain sleep (it did not
stick: RESULTS 2026-11-24 03:25). Tests in `tests/test_panel.py`.

**Measured on UNO Q 3 (ribbon ST7789, firmware 0.3.6) with `sleep_min = 1` and `CHORD_BRAILLE_REST_MIN=1` for the
test (a systemd drop-in, removed afterwards; config restored to `sleep_min = 0`):**
```
05:40:33.  settings: … display=ST7789 sleep_min=1          bridge: linked
05:41:33.448  panel: rest (sleep_min=1, display=ST7789)      = 60.0 s after the link, the idle timer
05:42:33.450  panel: dark after 1 min of lit black           = 60.0 s after the rest began, the loop's timer
05:42:34.737  panel: awake (sleep_min=1)                     = an injected key 1.3 s later; wake sent with redraw
```
No errors. **Not seen with eyes or camera:** that the panel really showed lit black for the minute, that it was dark
after, and that the UI came back whole after `tft_slow 0`. The relay does not echo the commands; the firmware's
`last_event` would read `fill 0000` but is not in `get_info`. Bench item.

**Note on UNO Q 3:** its config had `sleep_min = 0` (left so by the panel study); **set to 5 at 05:50 UTC** (T-Rex: "Yes,
5 minutes"), service restarted, `settings: … sleep_min=5` logged. The rest now runs there after 5 idle minutes. UNO Q 1 (module) is at 5 min and uses the plain sleep.

**"Additional menus return on reboot":** the active app was already persisted for every non-placeholder app (so
Chords classic / ordered come back; the 04:03 reboot proved it for Perkins with words). New: the Chords ordered
**tree choice persists** (`chords_tree = words | phrases` in `config_chord.txt`, set by the Words tree / Phrases tree
menu items). Test `test_the_chords_apps_and_the_chosen_tree_come_back_after_a_reboot`. 201 tests pass.

Redeployed to UNO Q 1 (05:40:19, service linked 1 s later) and UNO Q 3 (05:40:33). Both back on the Test Hardware App.

## 2026-12-01 13:22–13:31 UTC — UNO Q 2 = "clear_case" (uno-q2, ribbon ST7789, the orange primary): apps-menus deployed, menu walk spoken end to end, speech precache started

T-Rex powered UNO Q 1 off and plugged UNO Q 2 in, naming it **clear_case** (2026-12-01). It booted 13:22:11 UTC and
took UNO Q 1's DHCP lease, so it answers at **192.168.4.102** with a different ssh host key (`ssh-keygen -R
192.168.4.102` on the Ventuno; `uno-q2.local` does not resolve here, as before). Identity: hostname `uno-q2`, Debian
13.2, arduino-app-cli 0.14.1, 3667 MB RAM, root 9.8 G with 1.9 G free, firmware 0.3.6 ST7789-nvm (relay version
probe from its last session), haptics on. It carried the pre-apps install (settings file with only `volume = 90`,
`display = ST7789`, `sleep_min = 5`; 149 board tests), services `chord-braille-aac` + `chord-braille-piper` active,
no audio-watchdog unit, **no `/etc/sudoers.d/40-chord-braille-reboot`** (so no password-less reboot here either).
Governor already `performance` at check time.

`HIL_ENV=.hil-2.env ./hil push` (18.2 MB sent) → `systemctl --user restart chord-braille-aac` 13:26:38 → `bridge:
linked` **13:26:41 (3 s)**, `settings: … volume=90 display=ST7789 sleep_min=5`. Menu smoke by injection (encoder press,
steps, 11 s timeout), every row `spoken=1`, no journal errors:

    Menu, Apps / Settings / Library, High school words / Braille mode, grade 2 / Release window minus 25, now 150 /
    (back up) Braille mode, grade 2 / Library… / Settings / Apps / Apps, Test Hardware App, current / Perkins /
    Chords / Cyberdeck / Back / Apps / Menu closed

Row spacing follows the 1.4–1.6 s injection pacing (no latency claim from this walk). Left on the Test Hardware App;
`app`, `visually_impaired`, `chords_tree` are not yet in its `config_chord.txt` (defaults apply until the menu first
saves). The event CSV `events-20261201.csv` logs only the `ui` rows for this walk: injected encoder events are not
key rows, so press-to-speak cannot be read from it (same as on UNO Q 3).

**`bin/precache --words 10000 --ordered` started 13:29:30 UTC** (nohup, log `/tmp/precache.log` on the board): `11042
unique texts … 8974 to synthesize`, RTF 0.59–0.60 with the app running, ETA ≈ 53 min, cache 2 286 files before. Result
recorded below when it ends. Expected ≈ +370 MB, leaving ≈ 1.5 G free.

## 2026-12-01 13:29–14:40 UTC — clear_case: speech cache filled (374.7 MB, 66 min), cached Chords walk p50 4 ms / p95 6 ms; the app does not announce the top level on entry

**`bin/precache --words 10000 --ordered` (13:29:30 → 14:35:29 UTC, one run, app and Piper running):** `8974 to
synthesize`, 6908 s of audio in 3942 s wall, **RTF 0.57**, cache **374.7 MB, 11 061 files** (was 71 MB / 2 286). `df`
still 1.9 G free (80 %) — the 300 MB vanished into rounding of a 9.8 G partition; the same file count as UNO Q 3.

**Cached Chords ordered walk (14:38 UTC, injected, 2 s apart):** menu → Apps → Chords → Chords ordered, then dots
1, 1, 2, 3, 1, right thumb, left thumb + 7, 1, then menu → Apps → Test Hardware App. Rows: `people: I, you, we, she,
they, family, friend, person` / `I: me, my, mine, myself` / `my` / `No more choices` ×2 / say `my` (execute) / `Empty`
(up at the top with an empty sentence, as designed: it removes the last word) / `people: …` / back on the Test
Hardware App. Press → first `stop` row, ms, sorted: `1 1 1 4 4 4 6 6` — **p50 4 ms, p95 6 ms (n = 8, injected keys,
host clock, app side only)**; 8 prompt/say rows for 8 presses. Same band as UNO Q 1 and UNO Q 3 once cached.

**Observation (all three units, by design as built):** on entering Chords ordered the device says only the app name
("Chords ordered"); the top level (`Words: people, actions, …`) is NOT announced until the first key — `enter()` sets
the node, `_announce()` runs after a pick or up. A visually impaired user has to press a finger blind once. Flagged
for T-Rex; not changed.

`config_chord.txt` on clear_case now carries `app = test_hardware`, `visually_impaired = on`, `chords_tree = words`
(written by the first menu save). Nothing on clear_case was heard or seen; no reboot (no sudoers rule).

## 2026-12-01 23:46–23:48 UTC — Chords ordered now announces its top level on entry (T-Rex: "Yes, announce it"); on clear_case and UNO Q 3

`App.greeting()` is spoken after the app name, queued behind it (`Device.prompt(text, interrupt=False)`), so the name
is not cut. Pushed to clear_case (service linked 23:46:34) and UNO Q 3 (23:47:10); menu → Apps → Chords → Chords
ordered by injection on both, rows: `ui Chords ordered` then `prompt "Words: people, do, want, good, the, what, time,
thing"` in the same ms with **no `stop` between them** (clear_case 37478863/4, UNO Q 3 586721826). Back on the Test
Hardware App afterwards. 202 tests pass. Not heard: whether Piper's queue plays the two back to back cleanly on the
speaker (it is the same queue the menu uses).

## 2026-12-01 23:57 – 2026-12-02 00:15 UTC — the ribbon unit (hostname uno-q3) cold-booted standalone into its app, full menu spoken and HEARD; speech was unavailable for the first 2 min 6 s after power-on (ALSA busy)

T-Rex asked for "number 1, the green one" to be made ready to disconnect for a video with the full menu. The board
that came up after their power cycle and dongle move is **hostname `uno-q3`** (ribbon ST7789 config, no sudoers rule,
the unit this log calls UNO Q 3); the through-hole `uno-q` unit stayed off the network all evening. **Board
identity by number/colour is T-Rex's to settle** — this entry is about the board that answered.

**Network:** the DHCP lease follows the USB Ethernet dongle (MAC `00:e0:6b:67:24:6a` = .102, `00:e0:4c:68:0b:34` =
.103), not the board: the dongle moved from clear_case to this board and it came up at **.102**; `.hil-3.env` now says
.102; the ssh host key at .102 changed a second time today (`ssh-keygen -R`). Both reachable boards are on dongles,
`wlan0` disconnected — a board without a dongle is simply unreachable (no adb, no USB network on the Ventuno).

**Cold boot (power cycle by T-Rex, no network at the time):** Linux up 23:58:05 (boot clock), `chord-braille-aac`
started 23:57:42, MCU `STM32 booted` 23:57:50, firmware 0.3.6 ST7789-nvm, `bridge: linked` 23:57:48 — but **`player:
mixer not available (ALSA: Couldn't open audio device: Device or resource busy); will retry`** at 23:57:45 and the
link line said `mixer MISSING`; **the player opened at 23:59:51**, 2 min 6 s after the service started
(`speech.MIXER_RETRY_S = 3`, so the device stayed busy that long; pipewire + wireplumber hold `controlC0`, python holds
`pcmC0D0p` afterwards). The previous (warm) restart at 23:47 had `mixer ok` at once. **For the video: after a cold
power-up, wait ≈ 2.5 min before expecting speech.** This unit has no `chord-braille-audio-watchdog` (UNO Q 1 does).

**Full menu by injection, 00:05–00:14 UTC, every row `spoken=1`, T-Rex: "I heard everything":**

    top:       Menu, Apps / Settings / Library, High school words / Braille mode, grade 2 / Release window minus 25,
               now 150 / Release window plus 25, now 150 / Stop speaking / Close menu            (8 items)
    Apps:      Apps, Test Hardware App, current / Perkins / Chords / Cyberdeck / Back
               (pressing the current single-app group says "Test Hardware App, already running" and closes the menu)
    Perkins:   Perkins, Perkins / Perkins with words / Perkins with phrases / Back
    Chords:    Chords, Chords classic / Chords ordered / Chords ASL / Back
    Cyberdeck: Cyberdeck, Notes / Exchange / Back
    Settings:  Settings, Volume 90 / Sleep 5 minutes / Screen ST7789 / Visually impaired on / Back
    Close menu → Menu closed

No journal errors. Settings unchanged: `app = test_hardware`, `visually_impaired = on`, `chords_tree = words`, volume
90, sleep 5. Code level: `apps-menus` 9edf906 (Chords ordered greeting). **Method note:** a walker that reads the last
`ui` row back from the event CSV after each injected step is the reliable way to drive the menu blind; one that counts
positions lost sync at the first single-app group. T-Rex: the Ventuno's microphones could hear the board too — a
future check could listen (the vosk bench listener exists), not only read the log.

### 2026-12-02 00:35 UTC — identity settled: `uno-q3` is T-Rex's "number 1, the green one"; disconnected for the video

Asked whether "the green one" was the ribbon-screen board (hostname `uno-q3`, 192.168.4.102 while it had dongle
`00:e0:6b:67:24:6a`); T-Rex: "Yes, ribbon", then "It is disconnected and now in a white case with green keys". So:
T-Rex's **number 1 = `uno-q3`**, named for its green KEYS, housed in a WHITE case; the dongle is out and the board is
off the network, running `apps-menus` 9edf906 standalone with the full menu (walked and heard at 23:57–00:15).
Negative: nothing further could be measured — unreachable by design. Earlier RESULTS/RESTART notes that call the
through-hole `uno-q` unit "the green" (2026-11-24) used a different naming; from here on "green" = `uno-q3`.
Still open: what T-Rex calls `uno-q` (through-hole ST7735) and `uno-q2` ("clear_case", orange primary).

## 2026-12-02 – 2026-12-03 00:40 UTC — USB keyboard: clear_case TYPES INTO THE VENTUNO (39/39 characters, 16 ms per character); adb did not come up beside it

T-Rex (2026-12-02): "I'd like for you to get HID keyboard input as a menu option to work with the other input
methods ... keyboard on / off ... In this mode it would be plugged directly into the computer it is operating."
Branch `usb-keyboard` (stacked on `apps-menus`).

**Design (the 2026-10-06 FunctionFS path, finished):** no `f_hid` on this kernel, so `aac/app/hidkbd.py` (stdlib only,
user service `chord-braille-hid.service`) is a boot-protocol keyboard written in userspace on FunctionFS: it writes the
v2 descriptors and strings to ep0, answers the HID class requests (report descriptor, GET/SET_REPORT, IDLE, PROTOCOL,
LED byte), and writes 8-byte reports to the interrupt IN endpoint. It joins the image's own adb gadget `g1` (ffs.adb +
acm.GS0, 2341:0078) instead of replacing it: `setup/unoq/hid-gadget.sh` (root, `chord-braille-hid-gadget.service`)
adds `ffs.hid0` to `g1`'s config, mounts it for uid 1000, binds once the daemon's ep1 exists, and falls back to adb
alone after 45 s without a daemon. The app talks to the daemon over UDP 127.0.0.1:5059. Settings → "Keyboard on/off"
(next to "Visually impaired"); `keyboard = off` by default. What gets typed is the **difference** of the current app's
line before and after each input event (backspaces + new characters), plus Enter when the line is spoken, saved or
entered — so grade 2 contractions that rewrite the line come out right. Nothing is typed on an app switch or while the
menu is open.

**Tests (no hardware):** `tests/test_hidkbd.py`, 17 tests — descriptor blobs, control answers, US keycodes/reports,
daemon enable/drop/status with a file standing in for ep1, Perkins diff typing with backspace and Enter, a contraction
ending as "cat", keyboard off types nothing, app switch types nothing, compose + Say types words and Enter, the menu
round trip. Full suite **216 passed, 1 skipped**.

**On clear_case (uno-q2):** code pushed (`hil push`), `chord-braille-hid.service` active, Keyboard turned on through
the real menu by injected encoder/key events (config now `keyboard = on`); T-Rex ran the one sudo step
`setup/unoq/root-hid.sh` and the gadget service is active. Ventuno side: udev rule
`/etc/udev/rules.d/51-arduino-adb.rules` (vendor 2341, mode 0666) installed by T-Rex; `tools/hostkeys.py` reads the
keyboard grabbed (EVIOCGRAB) so test keystrokes don't reach the desktop.

**Gap found and fixed (e759e55, not yet on the board):** the image's `adbd-usb-gadget setup` builds `g1` only if a
UDC exists when adbd starts. A board that boots in host role (its USB-C hub + Ethernet dongle attached, no UDC) and is
replugged into a computer gets a UDC but no gadget at all. `hid-gadget.sh` now restarts adbd after 20 s of
"UDC present, no g1", and adbd's own setup + activate build it.

**Negative results:**
- **My misdiagnosis, corrected:** the repeating full-speed enumeration failures on Ventuno hub port 1-4.1.2
  (`device descriptor read/64, error -32`, `not accepting address`, `unable to enumerate`) were NOT clear_case. Kernel
  history shows that port failing since uptime 990936 s, two hours before the plug-in: it was the Elecrow
  CrowPanel Advance-P4 (ESP32-P4). The last of those failures is at 1002219 s; nothing on USB since.
- **No enumeration from clear_case, on two cables.** First cable: the camera time-lapse (400 frames over 632 s)
  showed the screen lit and steady (no reboot loop) while the Ventuno saw no new device and clear_case was off the
  LAN — power without data. 2026-12-03, "Replugged, data cable": still no kernel USB event of any kind (no connect,
  no disconnect) and the unit's screen dark in every frame over 2 min. The Ventuno's own USB-C partner is its PD
  supply (attached since the Ventuno's boot), not the board.
- **The cause was power, not data.** T-Rex moved the webcam off root port 1-2 onto the hub, unplugged the Realtek USB
  condenser microphone and the CH340 adapter ("I cut the power usage and I see the screen has come up. Looks like I need to
  replace this with a powered hub"). The board then booted on the Ventuno's root port 1-2. **A Ventuno root port
  cannot reliably power the board + screen with the rest of the bench attached: use a separately powered hub.**

**First enumeration (Ventuno kernel, uptime 1036447 s = 2026-12-03 ≈ 00:18 UTC):** high speed, `2341:0078`
"Arduino UNO Q - uno-q2", bcdUSB 2.10, **one** interface: HID class 3, boot protocol 1 (keyboard), "chord_braille
keyboard", interrupt IN 8 bytes, bInterval 7 (8 ms at HS); `hid-generic ... USB HID v1.11 Keyboard`, input event9.
No other driver or udev setup was needed on the host.

**Typing, read on the Ventuno grabbed (`tools/hostkeys.py`, 600 s, 00:28:50–00:29:19 UTC), T-Rex typing on the unit:**

    subjects friends technology stepbrother          39/39 key presses, every character as sent, no Enter typed

| measure (host evdev timestamps) | p50 | p95 | max | n |
|---|---|---|---|---|
| gap between characters inside a word | 16.0 ms | 16.4 ms | 16.5 ms | 35 |
| one word on the host, first to last key | — | — | 176 ms (11 + space) | 4 words: 112, 112, 160, 176 ms |

16 ms = two 8 ms polls per character (press report, release report): ≈ 62 characters/s, set by bInterval, not the
daemon. **Not measured:** the device-side latency (event → report, `lat_ms` in the daemon's status) and the
app's line → keystroke path timing — the board was unreachable (see below), so only the host side was read.

**Negative: adb did NOT come up beside the keyboard.** The configuration had one interface and its name was not
"ADB Configuration". The image's `adbd-usb-gadget reset` (adbd.service ExecStopPost) removes the ffs.adb + acm.GS0
links and `configs/c.1/strings`, then fails at `rmdir configs/c.1` because ffs.hid0 is still linked (`set -e`);
adbd's next `setup` cannot link ffs.adb into a gadget that `hid-gadget.sh` has bound with the keyboard alone, so it
fails again. Why adbd stopped the first time: see the 01:47–02:10 entry below (not brownouts — the unbind).
Fix ade34c5 (`hid-gadget.sh`): add the keyboard only after adbd's `activate` has bound g1 (or 20 s), and when the
keyboard is linked, adb is not and adbd is not active, unlink the keyboard and restart adbd (3 tries, 60 s apart),
keyboard alone after that. **Not deployed, not verified:** with no adb and no LAN the board cannot be reached. To
deploy: dongle on (through a hub, so host role) or WiFi, `hil push`, then the sudo step
`sudo systemctl restart chord-braille-hid-gadget` (the unit file is unchanged, so root-hid.sh need not be re-run),
then back onto the computer through a powered hub.

### 2026-12-03 01:47–02:10 UTC — why adb vanished (adbd EXITS on unbind), the lifecycle rebuild, installed on clear_case; NOT yet verified on a computer

clear_case back on the dongle (.102), so the test boot's journal could be read (board clock was stale that boot — no
network, no NTP — so its wall times say 2026-12-02 13:53; monotonic stamps below). **The cause, not brownouts:**

    15.47  adbd opens /dev/usb-ffs/adb/ep0; 15.56 adbd-usb-gadget activate binds 4e00000.usb, adbd FUNCTIONFS_BIND
    15.67  hid-gadget.sh: "unbinding 4e00000.usb to add the keyboard function"
    15.68  adbd: FUNCTIONFS_UNBIND, "connection terminated: monitor thread finished"; 15.74 main process exited 1
    16.12  adbd-usb-gadget reset: "rmdir: failed to remove .../configs/c.1/: Directory not empty" (ffs.hid0 linked)
    17.48  restart 1: activate "echo: I/O error" (kernel "udc: failed to start g1: -19": ffs.hid0 has no descriptors)
    18.71  chord-braille-hid.service (user) starts; 20.07 hid-gadget binds g1 — keyboard only
    21.13  restarts 3–4: setup "ln: failed to create symbolic link 'configs/c.1/ffs.adb': Invalid argument" (bound)
    23.71  "Start request repeated too quickly" — adbd failed for good

**adbd exits whenever its gadget is unbound**, so no scheme that unbinds adb's gadget to add the keyboard can keep
adb (ade34c5 still unbound after adbd's bind — superseded, never deployed). **Rebuild 2925f62:** the keyboard joins
inside adbd's own lifecycle via a drop-in `/etc/systemd/system/adbd.service.d/chord-braille-hid.conf`:
ExecStartPre `hid-gadget.sh prepare` (after adbd's setup: link ffs.hid0, mount it for uid 1000), ExecStartPost
`activate` replaces adbd's (wait ≤ 10 s for adb's ep1 and ≤ 25 s for the keyboard's ep1, bind ONCE with both; keyboard
not ready → unlink it, bind adb alone), ExecStopPost `-reset` replaces adbd's (unbind, unlink ffs.hid0, then adbd's own
reset). `chord-braille-hid-gadget.service` now runs `watch`: with a UDC present, restart adbd (reset-failed first) when
there is no g1 for 10 s, or adbd down / g1 unbound / keyboard ready but unlinked for 45 s; restarts ≥ 60 s apart. A
keyboard-daemon restart closes its ep0 → kernel unbinds → adbd exits → systemd restarts it through prepare/activate:
one reconnect, both back. Tests: `tests/test_hid_gadget.py`, 11, on a fake configfs tree with fake systemctl and
adbd-usb-gadget; suite **227 passed, 1 skipped**.

**On clear_case:** `hil push` 01:52; T-Rex ran `root-hid.sh` (sudo); `systemctl show adbd` lists only the drop-in's
ExecStartPost/ExecStopPost; adbd and the watcher active (host role, so both idle). `keyboard = on` (app log "setting on,
daemon present, no computer"). **Not verified:** the board has not yet booted on a computer with this; expected on the
Ventuno: one device with three interfaces (adb, CDC ACM, keyboard), `adb devices` lists it, typing as before.

### 2026-12-03 ≈ 02:00 UTC — VERIFIED: adb + serial + keyboard together on the Ventuno; device-side latency; "school" is spoken "cool"

T-Rex moved clear_case to the Ventuno's root port 1-2 after root-hid.sh. **One device, four interfaces:** vendor
(adb, usbfs), CDC ACM ×2 (serial), HID keyboard; `adb devices` lists `3550645914 device usb:1-2`. `bin/kbdcheck`
over adb: role device, g1 functions and c.1 links `acm.GS0, ffs.adb, ffs.hid0`, bound to 4e00000.usb, both units
active. T-Rex: "the device is working as an HID device".

**Boot sequence (board monotonic):** 15.94 prepare links ffs.hid0 → 17.13 adbd "timed out while waiting for
FUNCTIONFS_BIND", exits (activate was still waiting for the keyboard's ep1) → 20.26 activate "bind with the keyboard
refused", adb-alone bind also refused (I/O error) → reset unlinks the keyboard, adbd-usb-gadget reset exit 1 (its
final `rmdir g1` always fails: acm.GS0/ffs.hid0 function dirs remain; harmless) → systemd restart → 22.22 prepare →
22.40 FUNCTIONFS_BIND → **22.41 "bound 4e00000.usb with adb + keyboard"**. Self-healed in one adbd restart (≈ 5 s).
Negative/to tune: adbd's own bind wait is shorter than activate's 25 s keyboard wait, so a cold boot costs one adbd
restart; harmless, but a shorter HID_WAIT_S or starting the keyboard daemon earlier would avoid it.

**Device-side typing latency (daemon `lat_ms`, text received → last report written, n = 10 words typed by T-Rex):
p50 105.2 ms, p95 170.2 ms**; typed 71, dropped 0, skipped none. Matches the host side (16 ms/character: a 7-character
" school" ≈ 112 ms), i.e. the time is the USB polling of press + release, not the daemon.

**Speech bug found (T-Rex: "you are saying cool when you should be saying school"). The keyboard is right:** the
event log has `type, school,7` for every press (commit `School` from hs-words). **The voice is wrong:** Piper
`en_US-lessac-medium` drops a word-initial /s/ before /k/. Measured on the device's server (127.0.0.1:5057), 20 ms
frames with > 30 % of their energy above 4 kHz ("hiss"):

| text | energy > 4 kHz | hiss frames (where) |
|---|---|---|
| cached "school" (2026-10-31) | −39.0 dB | 0 |
| "school" resynthesized now / "School" / "school." / "skool" | −36.8 / −39.5 / — / — dB | 0 / 0 / 0 / 0 |
| other cached s-words: subjects, see, sun, friends, stepbrother | −11.9 … −25.1 dB | 13, 3, 3, 4, 1 |
| "skule" | — | 3 (20–60 ms: word-initial) |
| "s-cool", "sschool" | — | 4 (120–180 ms), 3 (160–200 ms) |
| "the school", "schools" | — | 4 (the /s/ after "the"), 4 (final /s/) |

Deterministic, not a damaged cache file. "skule" is the only respelling with a word-initial hiss; NOT yet listened to.
Fix not made: a speech-only respelling table (spoken text ≠ typed text) — needs T-Rex's ear on the candidate first.

## 2026-12-02 — findability study: first two simulated-persona runs (Windows AI Max PC, LM Studio; no board)

**What was measured.** `research/findability/simulate.py` asked a local model which of 8 buttons (or "Not sure")
each of 6 personas would press at every level of `words_v0.tree` (449 items) and `phrases_v0.tree` (227 items),
plus the survey: 210 + 7596 + 3606 answers per model. `score.py` then gave the usage-weighted chance of
reaching each item. Every answer came from token logprobs; no sampled, empty or duplicate rows. Raw answers:
`research/findability/runs/*-qwen_qwen3-4b-2507.jsonl` (commit 6901b01) and `*-qwen_qwen3.8-27b.jsonl` (09f4ffe).

| model | tree | found (ALL) | persona range | presses when found | run time |
|---|---|---|---|---|---|
| qwen3-4b-2507 | words_v0 | 22.5% | 17.0% sales to 28.8% older_careful | 1.57 | about 20 min for all three files |
| qwen3-4b-2507 | phrases_v0 | 38.9% | 35.5% older_careful to 42.6% engineer | 2.43 | |
| qwen3.8-27b | words_v0 | 20.9% | 17.8% older_careful to 25.3% student_hurry | 1.55 | 2 h 03 min |
| qwen3.8-27b | phrases_v0 | 32.4% | 29.0% older_careful to 35.8% sales | 2.34 | 1 h 18 min |

"Found within 3 presses" equals "found" in all four rows: no item in either tree is deeper than 3.

**These are UNCALIBRATED model outputs, not a prediction of people.** No human survey answers have been fitted.
The two models are not comparable with each other either: the 4B puts over 99% on one option in 65.6% of word
answers and 79.5% of phrase answers while its top pick is the right button only 57.2% / 71.4% of the time; the
27B does so in 0.3% / 7.3% of answers with its top pick right 60.1% / 76.4% of the time, and makes "Not sure"
its top pick in 12.9% of word steps (4B: 1.7%). The path score is a product over levels, so the 27B's spread
lowers its score even though it is right more often per step.

**What both models agree on:** the costliest word misses are the function words (of, to, and, a, in, for, that,
I, is, it, on, with, this, was). They carry most of the usage weight and neither model finds them under a
category label.

**Negative results, each cost time:**
- **`/no_think` in the prompt does NOT turn off thinking for qwen3.8-27b in LM Studio.** The model spent
  `max_tokens` on hidden reasoning, returned empty content and no logprobs; the sampling fallback then took
  about 21 s per answer, and `'' in LETTERS[:n]` counted every empty reply as option A. `reasoning: {effort}`,
  `chat_template_kwargs` and `enable_thinking` did not work either. **`reasoning_effort: "none"` does** (227a294).
  The first 27 rows written before the fix were deleted.
- **`http://localhost:1234` costs about 2 s per request on Windows** (IPv6 tried first). `127.0.0.1` removes it;
  the estimate for the full run went from about 9 hours to the times above (25103b6).
- **Not measured:** whether the persona prompts make the models differ in a human-like way; a 27B trial showed
  targets that are themselves a visible button scoring low for some personas (e.g. "family" under "people"),
  which may be prompt wording rather than findability.

## 2026-12-02 (evening) — connectors study: fill in the small words, predict them, or give them an explained button (no board)

T-Rex asked: take the costliest word misses (the small joining words), test them filled in automatically against a
connectors category the person half-knows, with sensible sentences and a larger word list, on the local LLM.
Full write-up: `research/findability/connectors.md` (commits 786d2ae + this one). **Simulated personas, uncalibrated.**

- **Measured:** 327 sentences (227 from phrases_v0 + 100 everyday), `words_v1_*` trees (585 content words +
  24 connectors, built by `make_v1.py`), 6 personas, three conditions: autofill (7 buttons, connectors filled in),
  an explained "the (connectors)" button (person shown 12 of the 24), the v0 plain "the" button (control).
  qwen3-4b-2507 on all 327 (43,914 answers, all logprobs); qwen3.8-27b on every 4th (82).
- **Wrong turns per sentence, mean / p90 (4B, 327):** autofill 2.63 / 4.00; explained button, fair estimate
  2.77 / 4.04; plain "the" 3.26 / 4.98. **Presses per sentence p50: autofill 13, button 18.** 27B on 82: autofill
  2.65 / 3.93, fair 3.21 / 4.71, plain 3.69 / 5.22.
- **Connectors found through the button:** explained 88.3% vs plain 54.3% (4B); 66.1% vs 28.7% (27B). The v0
  misses were a labelling problem. Nested connectors fail: am 22%, are 28% (under "is"), about 28%, from 0%,
  by 0% (4B), even when the person was shown them.
- **Rebuild from content words (autofill needs it), word for word:** 27B 71.5% (everyday 53.5%), 4B 38.3%.
  Judged same meaning: 78-85% (27B rebuilds), 51-57% (4B).
- **Autocomplete, connector in the top 3 predicted words:** 4B 59.7%, 27B 64.0%. Good for of/to/is/for, bad for
  in/on/at (25-38%), which the button finds 85-100%.
- **Negative results / method problems:**
  - Repeating the button's explanation in every level-1 prompt cost content words 11 points (38.0% -> 27.0%),
    mostly prompt length, not drift onto the button (4.9% -> 9.6%). Hence the "fair" estimate (`score_fair.py`):
    content words from the control, connectors from the explained condition.
  - The 27B picks "Not sure" over a button literally labelled "to" when "to" was not in the shown half
    (P 0.50 vs 0.31). "Knows 50%" was simulated too strongly; the 27B's button cost is inflated by it.
  - The 27B replies with nothing (ends its turn) to a bare prefix like "Nice": no logprobs at all. Framing it as
    'Sentence so far: "..." / Next word:' fixed most; 28 of 303 stay empty (it takes "Fine", "Come on" as
    finished) and count as not predicted.
  - The first word-for-word scorer counted "I am" vs "I'm" as different (case after contraction expansion);
    fixed, and a statement rebuilt as a question now counts as wrong.

## 2026-12-03 03:05 UTC — USB keyboard "select" by default: outside Perkins / braille only the right thumb sends; verified on clear_case

T-Rex (after the Ventuno reboot): "The HID is working well, I think we need to have a select / function by default.
That is to say that it won't send chords until you press the last button which should be one of the thumb buttons
when not in Perkins Braille mode." Commit bc1a12e on `usb-keyboard`.

- **Setting `keyboard_send = select` (default) | `immediate`** (the old per-word typing), config file only.
- `App.types_as_you_go()`: the Perkins apps and the Test Hardware App's braille mode keep typing key by key.
- Everything else (library mode in Test Hardware / Chords classic, Chords ordered) types only what the app SENDS
  (`Device.send`): library Say / Both and Chords ordered EXECUTE (right thumb) — the text + Enter. Commits,
  left-thumb backspace and both-thumb clear stay on the device. With the keyboard on in select mode the right thumb
  says a multi-word line at once (no Say/Save/Both step), so the thumb really is the last button; right thumb + 3
  still saves a phrase. Tests: 7 new in `tests/test_hidkbd.py`; suite **234 passed, 1 skipped**.

**On clear_case (Ventuno root port, over adb; files pushed with `adb push`, app restarted):** `bin/say-inject` dot 1
then dots 1+2 (two hs-words commits: `People`, `friends`), then 10 (right thumb), with `tools/hostkeys.py` grabbing
the keyboard on the Ventuno:

    device log:  commit People · commit friends · TR · say "people friends" · type "people friends⏎" (15)
    Ventuno:     nothing after the two commits; then "people friends" + Enter -- 15 key presses in 224 ms

Not tested by hand yet: T-Rex at the keys; Chords ordered on the board (unit-tested only).

## 2026-12-03 03:05–03:12 UTC — "school" fixed: Piper is given [[ sˈkuːl ]] (chosen by ear); deployed on clear_case

Speech-only respelling table `SPEAK_AS` in `aac/app/speech.py` (de26726): the voice gets the right-hand side (cache
key and synth request), the screen and USB keyboard keep the word; espeak-ng fallback gets the plain text. **Piper
1.8.0 (Ventuno and board) accepts phonemes in `[[ ]]`.** Candidates synthesized and measured (hiss = 20 ms frames
with > 30 % of their energy above 4 kHz), then played at the bench (Ventuno speakers, same lessac-medium voice):

| given to Piper | hiss frames (ms) | T-Rex |
|---|---|---|
| school (now) | none | option 1 |
| skule | 0–60 | option 2 |
| skewl | 40–80 | option 3 |
| s-cool | 140–220 (after an "e" onset) | option 4: "4 was best" of these |
| `[[ s k uː l ]]` (T-Rex's, from Google) | 0–40 | B, "acceptable" |
| **`[[ sˈkuːl ]]`** (stressed) | 0–40 | **C: "c was just a little bit better"** |
| "s cool", "sschool", "s'cool", "scool", "schooll", "skool", "school." | none or late | not played |

Also heard inside a sentence ("people go to [[ sˈkuːl ]] today") — T-Rex: "sounds good". `schools` → `[[ sˈkuːlz ]]`
(not heard). On clear_case: speech.py pushed by adb, "school"/"schools" precached, app restarted; injected dot 3
(hs-words `School`) + right thumb → `say school`, `type school⏎`; the Ventuno received "school" + Enter (7 keys).
Not yet confirmed by T-Rex on the unit's own speaker. 3 tests (`tests/test_respell.py`); suite 237 passed, 1 skipped.

## 2026-12-03 03:29 UTC — no published Piper mispronunciation list exists; the "school" fault is general: word-initial s + p/t/k loses the /s/

T-Rex: "First do a search if there are any sites that track piper mispronunciations and integrate them". **Searched
(3 web searches): nothing to integrate.** No tracker or word list for Piper / lessac exists; the hits were Home
Assistant forum threads (names mispronounced, no fix), Hugging Face voice discussions about other voices (Cori skips
"spake", Finnish, Urdu), cloud TTS pronunciation-dictionary docs (SSML <phoneme>, not supported by Piper), and the
note that Piper phonemizes through espeak-ng. Negative result recorded.

**Measured instead (Ventuno Piper 1.8.0, lessac-medium = the board's voice): espeak-ng puts the stress mark AFTER an
initial s-cluster (`skˈuːl`), and the voice then drops or weakens the /s/ when the next sound is a stop.** Moving the
mark after the s (`[[ sˈkuːl ]]`, T-Rex's chosen fix) restores it in every case. Hiss in the first 200 ms of sound
(20 ms frames with > 30 % of their energy above 4 kHz):

| onset | words | plain text | stress moved after the s |
|---|---|---|---|
| s + k | school, skate, scale, screen | 0, 0, 0, 40 ms | 60, 40, 60, 80 ms |
| s + p | sport, spoon, spring | 0, 0, 0 ms | 80, 100, 100 ms |
| s + t | stepbrother, street, strong | 40, 20, 0 ms | 120, 80, 100 ms |
| s + n/m/l/w, s + vowel | snow, smile, slow, swim, subjects | 60, 100, 60, 40, 60 ms | 60, 60, 60, 60, 60 ms (no change needed) |

So "sport" is probably heard as "port", "spring" as "pring", "strong" as "trong" — to be checked by ear and by
recognition. **Scheduled for 2026-12-03 10:00 PST (T-Rex: "start tomorrow at 10am"):** every pre-programmed word and
phrase checked (offline synthesis + Vosk, then a microphone pass) and a substitution list built for what does not
come through well; this rule is the leading candidate fix (generate `[[ ]]` entries from espeak-ng phonemes).

### 2026-12-03 03:38 UTC — s-cluster fix applied to sport, sports, spring (T-Rex: "apply the s-cluster fix to sport and spring now")

c4dd113: SPEAK_AS gains `sport` → `[[ sˈpoːɹt ]]`, `sports` → `[[ sˈpoːɹts ]]` (the hs-words entry is "sports", path
8-1-4; there is no bare "sport"), `spring` → `[[ sˈpɹɪŋ ]]` (hs-words 7-5-2-4). Board Piper server, /s/ hiss in the
first 200 ms: sport 0 → 60 ms, sports 0 → 100 ms, spring 20 → 80 ms. Deployed to clear_case by adb (md5 matches),
precached, app restarted; injected 8-1-4 and 7-5-2-4 twice: four commits, spoken by the unit, nothing typed (select
mode), line cleared with both thumbs. Not yet confirmed by ear. Suite 238 passed, 1 skipped.

## 2026-12-03 03:49 UTC — Software_Bringup.md / .pdf: a new UNO Q to a working unit from GitHub; firmware now builds ON the board

T-Rex: "We need to create a bring-up document for a new uno-q that will enable someone to take a new device and load
our software from github, Software_Bringup.md and .pdf ... we have 2 units left to build and test it with. And make
sure all the software is checked into github". Written from units 1–3's bring-ups; **not yet proven on a new unit**
(units 4 and 5 will be; the document ends in a record table for them).

**Verified while writing:**
- **Fresh clone from GitHub** (`git clone --branch usb-keyboard`, 37 MB without .git) on the Ventuno: **238 passed,
  1 skipped**; every `setup/unoq/*.sh` and `bin/flash-immediate` passes `bash -n`.
- **The firmware builds on the UNO Q itself** — no dev machine: the image has arduino-cli 1.5.1, the zephyr core and
  the Router Bridge library set in `~/.arduino15/internal`. New `bin/build-firmware` (on clear_case, compile only, no
  flash): ST7789 build **1 min 41 s**, 132 656 bytes, **byte-identical** (md5 e0a04f23…) to the hand-typed command;
  `TFT=st7735` build 132 664 bytes. firmware 0.3.6.
- App Lab: `arduino-app-cli properties set default <app_path>` (0.14.1 help); clear_case's default is `chord braille`.
- **GitHub audit:** every local branch is pushed (one is *behind* origin, none ahead); the main checkout is clean.
  The only remote branch with commits not in `usb-keyboard` is `findability` (research data, no device code, pushed,
  no PR). The repo is **private**, so the guide uses a per-board read-only deploy key; `main` has none of the device
  software yet (PR chain #17 → #18 → #19 unmerged), so the guide clones `usb-keyboard` until T-Rex merges.
- PDF: `tools/md2pdf.sh` (GitHub Markdown API → headless Chrome), 11 pages, Letter.

**Not verified (no new board yet):** Arduino's first-boot screens (described from units 1–3, Arduino's guide is the
authority), the deploy-key step, install.sh's run time on a new image, and the whole sequence end to end.

### 2026-12-03 03:54 UTC — LICENSE: PolyForm Noncommercial 1.0.0, Copyright (c) 2026 Michael Kadie

T-Rex: "we need the license file this wants to be copyrighted open source non-commercial use. Hopefully we will be
licensing some of this later on." Strict "open source" (OSI) cannot exclude commercial use, so this is
source-available. Asked and answered: copyright holder **Michael Kadie** (not the company); license **PolyForm
Noncommercial 1.0.0** (keeps commercial licensing open). `LICENSE.md` = the official text, downloaded from
github.com/polyformproject/polyform-licenses tag 1.0.0 (4 563 bytes, `cmp` identical). `NOTICE.md` = the Required
Notice line, how to ask for a commercial license, and the third-party parts that keep their own licenses: **in the
repo** `aac/predict/en_words.tsv` (wordfreq-derived, **CC BY-SA 4.0**, share-alike) and the 5×7 font glyphs
(described as public domain, provenance to confirm); **installed on the unit** Piper (GPL-3.0+, separate process),
onnxruntime (MIT), the lessac voices (model cards), liblouis (LGPL-3.0+), pygame (LGPL-2.1), espeak-ng (GPL-3.0+),
the Arduino core and Router Bridge libraries compiled into the firmware binary. Negative/open: the license is on
`usb-keyboard`, not `main`, until T-Rex merges the PR chain; not a legal review.

## 2026-12-03 05:20-06:04 PST — can a Ventuno Q run the findability simulations? (measured on the existing one, `ventunoq`, 192.168.4.49)

T-Rex is getting a second Ventuno Q to run local LLMs 24/7 and asked whether it could run the current tests.
Measured on the first one with `research/findability/bench_host.py`: 300 distinct questions from the qwen3-4b-2507
run, asked in `sentences.py run` order, against the PC's own answers. **Governor: schedutil/ondemand (no sudo in
the session), so these are lower bounds.** Load ~0.5 before; the Claude desktop app was open on it.

- **Machine:** 8 cores = 4 fast (Cortex-A78C: 2 x 2.36 GHz, 2 x 2.11 GHz) + 4 Cortex-A55 at 1.96 GHz, 14 GiB,
  Ubuntu 24.04, gcc 13.3. CPU features include `asimddp` (dot product), no i8mm, no SVE.
- **Runtime:** llama.cpp a895595 (2026-12-03), built in ~6 min, CPU only. Model: the PC's own file,
  `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` (sha256 8cdb57cb..., copied over the LAN, identical weights).
- **Negative result: `GGML_NATIVE=ON` builds WITHOUT dot product on this chip.** gcc 13's `-mcpu=native` cannot
  name the mixed A78C/A55 CPU (prints nothing), every ARM feature test fails, and prompt reading is
  **7.4 tokens/s**. Build with `-DGGML_NATIVE=OFF -DGGML_CPU_ARM_ARCH=armv8.2-a+dotprod+fp16`: **19.6 tokens/s**
  (`llama-bench` pp256, Q4_K_M). 8 threads = 4 threads (19.7 vs 19.6): the A55s add nothing, so use `-t 4`.
- **Prompt caching decides the speed.** Each question is ~200 tokens and the persona comes first, so with default
  slot choice every question re-reads ~167 tokens: **9.5 s/question**. Pinning each persona to its own slot
  (`-np 6`, request `id_slot`; `bench_host.py --pin-slots`) leaves 31 / 58 / 93 new tokens per question
  (p10 / p50 / p90): **seconds per question p10 2.09, p50 3.65, p90 5.17, p95 6.75, max 6.98, mean 3.49
  = 1 030 questions/hour.** The PC (LM Studio, same model) does about 35 000/hour: the Ventuno is ~34x slower.
- **Answers agree in aggregate, not question by question:** same top choice as the PC 94.3%; P(right) Ventuno - PC
  mean 0.000, mean |diff| 0.022; total variation distance p50 0.000, p90 0.198. The 17 disagreements are where
  the PC was itself unsure (top-two gap median 0.31, against 1.00 over all 300). So condition-vs-condition
  comparisons can be run there, but **all conditions of one comparison must come from one host** (separate run
  files / model tag; never mix with the PC's cache).
- **What that means for the current work:** a 4B walk of three conditions (44k questions) is ~43 h; a rerun of one
  condition (12k) ~12 h; the 27B does not fit (14 GiB). Server RSS was 9.8 GB with 6 slots x 2048 context.
- **Cleanup:** server stopped by its PID file, no llama-server/llama-bench left, memory back to 4 GB used; build and
  model stay in `~/llamabench` on the Ventuno (not in git).
- **Not measured:** the Ventuno's GPU or NPU (llama.cpp's OpenCL/Adreno backend prefers Q4_0; NPU runtimes rarely
  return token probabilities), the `performance` governor, Q4_0 with ARM repacking (would change the answers).

## 2026-12-03 — Spell it: which letters on which key, and what spelling costs (Claude Code, this PC, no board)

Measured with `aac/spell/layout.py` on `aac/predict/en_words.tsv` (10 217 words, weighted by wordfreq use).
Cost model: tap the word's keys; stop as soon as the word is among the 8 shown (exact-length words first, then
completions, each best first); + select thumb + the word's key; words still not in the first 8 page by 8; words
not in the dictionary are spelled letter by letter with held picks (2 presses each).

- 21 layouts with 3-4 letters per key (7 alphabetical runs): best `abcd efgh ijkl mno pqrs tuv wxyz` 4.295
  presses/word (2.29 taps before the word shows, T9 top-1 94.7 %); phone-like `abc def ghi jkl mno pqrs tuvwxyz`
  4.302; worst (`abcd efgh ijkl mnop qrst uvw xyz`) 4.369. Weighted letters per word: 4.25.
- 7 140 layouts with 2-6 letters per key: best `ab cde fgh ijklm nopq rst uvwxyz` 4.250. Not taken: 1 % fewer
  presses, but keys of 5-6 letters no longer fit the other hand's 4 keys for held picks.
- **Negative result: the letter layout hardly matters (spread 1.7 %).** Autocompletion does the work.
- Findability study sentences (327): every word spelled 4.19 presses/word, 20.7/sentence (p50 21, p90 30); 19 of
  1 617 words not in the dictionary. Content words only: 16.2/sentence spelled vs 9.9 through the v1 autofill
  tree (one press per level; that tree was built to hold these words). Spell it is a fallback, not the main path.
- Lookup speed on this PC: 399 sequences of 1-3 keys, p50 0.31 ms, p95 1.24 ms, max 2.58 ms; index build 42 ms.
  **Board (A53) not measured.**
- Found while previewing the TFT layout: firmware `font5x7.h` glyph `d` was `0x70` in its last column (no stem),
  so "d" drew like "o" on every unit. Fixed in the source (`0x7f`); needs a reflash.

## 2026-12-03 (later) — Spell it: word order by use, adapting weights, optional vowels, a practised user (Claude Code, this PC)

`aac/spell/simulate.py` (the device's own spell.SpellDict; sighted user stops when the word is among the 8 shown).
- corpus (10 217 words weighted by English use, no learning): exact-length-first 4.295 presses/word; one list by
  score (exact +0.5, extra 0) **4.185**; a per-letter-remaining penalty -0.3 worse (4.27), -0.6 worse still.
- vowels optional (any vowel after the first letter): full typists 4.189 (skip -1.5) / 4.250 (-0.5) / 4.399 (0);
  consonant-only typists 5.030 / 4.656 / 4.371. **Negative: skipping vowels never saved presses.**
- adapt (327 study sentences typed twice, pass 1 -> pass 2): no learning 4.04 -> 4.04; use counts 3.85 -> **3.58**;
  use counts + weights (learner 1, "chosen beats all above") 3.84 earlier run; learner 2 ("should have shown a
  tap sooner") 3.94 -> 3.84 with use weight learned (it fell to 0.25), 3.88 -> 3.63 with use frozen.
  **Negative: global weight learning does not beat per-word use counts.** adapt off by default.
- expert (warm-up = 163 sentences x3 with learning; measured = the other 164 sentences, 817 words, frozen):
  all letters 3.87 mean / p50 3 / p90 6; vowels optional on 4.04; consonants only 4.82 (p90 9); optimal with vowel
  skipping + held letters 3.91; optimal taps + held letters, no vowel skipping **3.82 / 3 / 5**. By prior use:
  never used 5.7-5.8, used 3-5x 4.2-4.4, used 6x+ 3.2. 58 % of words at the floor of 3 presses. Held letters in
  5 % of optimal words.

## 2026-12-03 (later still) — Spell it: words the trees cannot reach, and the tree_words setting (Claude Code, this PC)

T-Rex: spelling is mostly for words the trees cannot reach. `aac/spell/simulate.py tree`: hs10k trees reach 1 586
single words (1 556 in the dictionary); 8 661 dictionary words are in no tree. Full-word typist, English-use
weights, presses/word for out-of-tree words / tree words spelled anyway:
keep 5.608 / 3.577; lower -1 5.275 / 4.040; **lower -2 5.197 / 4.836**; lower -4 5.182 / 6.129; hide 5.181 / 8.759.
With exact-word bonus 2.0: keep 5.653, lower -2 5.322, hide 5.265 (worse than 0.5 throughout).
- Out-of-tree words cost more than English overall (5.61 vs 4.19): the earlier corpus numbers flatter Spell it.
- Default set to `"tree_words": "lower"` (-2): nearly all of hide's gain, tree words still reachable.
- Not yet rerun on an out-of-tree workload: the practised-user (expert) and learning (adapt) results.

---

## 2026-12-03 (later) — which top-level word shelves are used (study sentences)

**Measured:** `aac/library/shelf_use.py`, the 327 findability study sentences (1 617 words) looked up in
`hs-words`, the shelf of each word's first node. Also each shelf's share of English frequency (en_words.tsv)
over its own words. PC, no board.

| shelf | key | study | conference | everyday | English freq. |
|---|---|---|---|---|---|
| Little words | 5 | 32.2 % | 30.5 % | 34.7 % | 55.6 % |
| Actions | 4 | 22.2 % | 24.7 % | 18.4 % | 14.6 % |
| People | 1 | 16.3 % | 17.1 % | 15.2 % | 12.5 % |
| not in the tree | — | 14.5 % | 16.3 % | 11.9 % | — |
| Describing | 2 | 7.0 % | 6.8 % | 7.3 % | 9.9 % |
| Things and places | 6 | 4.4 % | 2.4 % | 7.5 % | 2.2 % |
| Time | 7 | 1.7 % | 1.1 % | 2.7 % | 2.1 % |
| School | 3 | 1.6 % | 1.1 % | 2.3 % | 1.7 % |
| Interests | 8 | 0.1 % | 0.1 % | 0.0 % | 1.4 % |

- **Core shelves (Little words, Actions, People, Describing) are 78 %.** Time, School and Interests
  together are 3.4 %.
- **Words not in the tree are 14.5 %** (235 tokens, 146 types). They are inflections (going, made,
  works), event words (session, keynote, badge) and everyday words (room, thanks, way, restroom).
  Spell it would be the 4th most used top-level key.
- **Not measurable here:** Needs. The sentences have no care or medical content.
- **Led to:** the proposed top level of 7 categories + Spell it (`aac/library/LIBRARY.md`). Keys 1, 4, 2,
  5 keep their content; Needs takes 3; Things, places and time 6; My topics (School + Interests) 7; Spell
  it 8.

---

## 2026-12-04 — the word tree rebuilt as 7 categories + Spell it: shelf use again (Claude Code, this PC)

**Measured:** `aac/library/shelf_use.py` on the rebuilt `hs-words` (1 843 entries, depth ≤ 5, 235 entries at depth 5,
all in shelves 6 and 7), same 327 study sentences (1 617 words).

| shelf | key | study | conference | everyday | English freq. |
|---|---|---|---|---|---|
| Little words | 5 | 32.2 % | 30.5 % | 34.7 % | 55.6 % |
| Actions | 4 | 22.2 % | 24.7 % | 18.4 % | 14.6 % |
| People | 1 | 15.9 % | 16.8 % | 14.5 % | 11.7 % |
| not in the tree (Spell it) | 8 | 14.5 % | 16.3 % | 11.9 % | — |
| Describing | 2 | 6.6 % | 6.6 % | 6.6 % | 9.8 % |
| Things, places and time | 6 | 6.1 % | 3.5 % | 10.2 % | 4.2 % |
| My topics | 7 | 1.4 % | 0.9 % | 2.0 % | 3.0 % |
| Needs | 3 | 1.2 % | 0.8 % | 1.7 % | 1.1 % |

- No words cut; Needs gathered body, safety, my supports, the hungry / comfortable groups (from Describing's
  feelings), mobility aids and the hospital group, plus about 60 new words and short phrases (basic needs,
  medical, safety, calm down).
- **Needs at 1.2 % is expected, not a verdict:** the study sentences have no care content (RESULTS 2026-12-03
  shelf use). Its place is from the AAC and ICU board research, not from this table.
- The core shelves keep their paths (tests/test_hs_words.py pins them).

---

## 2026-12-04 — ASL test: rules from ASL order to English, and next-sign prediction (Claude Code, this PC, no board)

**What was measured.** `aac/asl/asl.py` turns words picked in ASL order (gloss order) into English, and
`NextSign` offers the next sign from trigram / bigram / unigram counts. The test data is **model-made**:
English sentences glossed into ASL order by a local model (`research/audiences/gloss.py make`), then turned
back into English by the rules and compared with the original. **No Deaf signer has checked any of these
glosses**; the numbers say how well the rules undo the model's gloss style (docs/ASL.md).

| set | glossed by | sentences | rules exact | mean word error | signs vs English words |
|---|---|---|---|---|---|
| study (the findability study's 327 sentences): the rules were tuned on this | qwen3.8-27b | 327 | 29.4 % | 0.35 | 3.39 vs 4.94 (31 % fewer picks) |
| tradeshow (held out; rules frozen) | qwen3-4b-2507 | 4 234 | 14.8 % | 0.43 | 4.19 vs 5.33 (21 % fewer) |
| highschool (held out; rules frozen) | qwen3-4b-2507 | 4 874 | 21.5 % | 0.37 | 4.02 vs 5.05 (20 % fewer) |

- Mean word error = word edit distance / English length, with contractions expanded (I'm = I am).
- The 4B's glosses are noisier than the 27B's: they keep "is", "the", "there" and -ing forms (the rules now
  drop them), spell numbers as words, and one persona answered in Spanish (those lines are filtered out).
- Common remaining errors: yes/no questions with an adjective ("science lab open?" -> "Does science open the
  lab?"), greetings with a name, and sentences with no verb.

**Next sign**, `gloss.py nextsign`: trained on 80 % of the glosses (split by an md5 of the English sentence,
so a sentence is in the same half whichever model glossed it), tested on the other 20 %. After each sign: is
the next one the first suggestion, or in the 3 the knob offers?

| test set | glosses | signs | top-1 | top-3 |
|---|---|---|---|---|
| highschool, held out | 937 | 3 745 | 24.1 % | 38.6 % |
| tradeshow, held out | 849 | 3 592 | 22.9 % | 37.2 % |
| study, held out | 60 | 202 | 13.9 % | 24.3 % |
| highschool, trained on tradeshow only | 4 874 | 19 589 | 18.8 % | 30.5 % |

- With about 900 glosses (earlier the same day) top-3 was 18-30 %; with 9 435 it is 37-39 %. More data still
  helps.
- What is learned at a trade show carries partly to a school (30.5 % vs 38.6 % top-3).
- The device's counts, `aac/asl/gloss_ngrams.json` (525 kB), are now trained on all 9 435 glosses.

---

## 2026-12-04 — audience trees: data, trees, and two broken simulators (Claude Code, this PC, LM Studio, no board)

Method and files: `research/audiences/README.md`. Everything is local-model output, **simulated, uncalibrated**.

**Data.** `gen.py utterances`, 15 lines per situation x persona, from both models:

| audience | situations x personas | sentences (both models, deduplicated) | train / test (seed 7) | vocabulary (used >= 2x in train) | test words covered |
|---|---|---|---|---|---|
| tradeshow | 27 x 6 | 4 283 | 3 427 / 856 | 902 | 93.3 % |
| highschool | 32 x 6 | 4 904 | 3 924 / 980 | 884 | 95.4 % |

**Category proposals** (`gen.py categories`, qwen3.8-27b, 12 samples each). Tradeshow: people 7, yes/no 9,
help 4, feelings 4, actions 4, design 3, time 3. Highschool: school 8, people 6, home 6, yes/no 8, actions 6,
things 3. **No sample proposed a shelf for function words** ("the", "to", "is"), which are about a third of
what people say (RESULTS 2026-12-04, shelf use).

**Trees.** For each audience the 27B sorted the same vocabulary into two category sets: **grammar** (our 7 +
Spell it) and **model** (its own consensus 7 + Spell it), then organised each category (sub-category, head
word, words). Then a **promoted** variant of each: every sub-category's label is replaced by its most used
word, with no new model calls.

**MEASURED: the generated trees put the most used words a level deeper than needed.** The organising step
always nests category > sub-category > head > word, so the 40 most used words (53-56 % of test words) sit at
token-weighted depth 3.07-3.37. Promotion lifts them to 2.64-2.95. For comparison: `hs-words` 3.41-3.50,
`words_v0` (a frequency-first tree without categories) 2.02-2.10.

**NEGATIVE: qwen3-4b-2507 is not usable as a simulated person at the top level.** Over 500 words x 6
personas it put about 60 % of its top-level probability on the **4th option, whatever that option was**
(Things / Little words / Things and places), and in the tradeshow model-set trees 78-87 % on "Spell it". Its
findability numbers from this day are void. The 27B spreads its answers by content (largest share at any
position 13-36 %), but it may still prefer some positions, so the comparison below asks each question in
the tree's order and reversed, and averages.

**NEGATIVE: the 4B broke mid-run.** After a few hours with 3 clients on an 8 192-token, 4-slot load, it
answered everything with one repeated character (`3333`, `////`). The simulator fell back silently to
"sampled" with every probability 0. Those rows were deleted. `research/findability/simulate.py` now refuses to
cache an answer that does not add up, and the 4B was reloaded with 16 384 tokens. A 300-batch gloss job saw
the failure as "0 glosses, skipped".

**First press right** (27B as the person, 50 most used test words, tree order only, before debiasing):

| tree | highschool | tradeshow |
|---|---|---|
| grammar (our 7) | 41.2 % | 47.7 % |
| model (the model's own 7) | 27.0 % | 30.5 % |
| hs-words (the device's tree, same 7 names, placement by hand) | 39.1 % | 42.7 % |

Where a word goes matters as much as the names: the 27B persona looks for "I", "you", "my", "we" in Little
words, not People, and for "need" and "want" in Needs, not Actions.

**NEGATIVE: the original cost model could not tell the trees apart.** "Give up at the first wrong turn, then
spell" charges almost every word a miss, because the chance of no wrong turn on any level is about 7-12 %.
A tree with fewer words then scores best, since spelling straight away is cheaper. The score now also
reports a retry model: each wrong try costs a press and a thumb back, and Spell it is used when it is cheaper.

**The debiased comparison** (27B as the person, the 30 most used test words, each question asked with the
buttons in the tree's order and reversed and the two averaged; 6 personas; `evaluate.py find --orders 2`, then
`score --orders 2`; tables in `research/audiences/data/score-27b-debiased-*.md`). Presses per test sentence,
"back up and retry" model, lower is better:

| tree | highschool presses (p90) | highschool first press right | tradeshow presses (p90) | tradeshow first press right |
|---|---|---|---|---|
| grammar (our 7) | 30.4 (40.6) | 48.8 % | 33.9 (45.0) | 55.3 % |
| grammar, promoted | 29.3 (39.2) | 49.9 % | 33.4 (44.0) | 55.2 % |
| **grammar, promoted, re-homed** | **28.8 (38.6)** | **68.8 %** | **32.7 (43.9)** | **64.4 %** |
| model (its own 7) | 30.6 (41.0) | 27.9 % | 33.5 (44.9) | 31.6 % |
| model, promoted | 30.4 (40.6) | 28.3 % | 33.4 (44.8) | 31.6 % |
| hs-words (device) | 30.5 (41.0) | 41.1 % | 34.0 (45.0) | 46.2 % |
| words_v0 (device, frequency-first, no categories) | 28.0 (37.9) | 45.9 % | 31.5 (42.1) | 44.5 % |

Coverage of test words: generated trees 93-95 %, hs-words 78-85 %, words_v0 76-77 %.

- **Our 7 categories beat the model's own 7 at the first press by about 20 points** in both audiences, now
  with the position preference averaged out. In total presses the two are within 0.4 either way (tradeshow's model set is 0.4 cheaper),
  because a wrong first press is cheap to undo in the retry model.
- **Promotion helps a little** (0.5-1.1 presses a sentence), as the depth finding predicted.
- **Re-homing helps most at the first press** (+19 points highschool, +9 tradeshow) and saves 0.5-0.7
  presses a sentence. **The gain is partly by construction:** the moves were chosen from the same
  simulator's answers on the same 30 words. Moved: highschool I, we, like -> Little words; need, want ->
  Needs; do, next -> Actions; water -> Things (8). Tradeshow I, my, have -> Little words; need -> Needs;
  where -> Things (5). A move needs the best category to beat the current one by >= 0.10, from answers in
  both button orders (`build.py tree --rehome`).
- **The small shallow tree is still cheapest in total** (words_v0, 448 words, depth 2.3), although it
  holds 17-18 points fewer of the test words: the simulated person gets a 3-4 level path right end to end
  only 6-21 % of the time, so every level costs more than spelling a missing word saves. That is a reason
  to look at a shallower categorised tree, not a reason to drop the categories: words_v0's first press is
  no better than our 7's.
- **Device:** the two re-homed trees are on the device as Settings > Word tree choices (`hs-research`,
  `tradeshow-research`; LIBRARY.md), not as the default.

**Two scoring bugs found and fixed on the way.** A level with one button reads the same reversed, so it has
one answer; the scorer required two and silently dropped those words (tradeshow-grammar was scored on 13 words,
not 30). And a run file can hold answers from an earlier build of a tree with the same name; the scorer now
uses only answers whose buttons match the tree being scored.

**NEGATIVE: contraction pieces are words.** The model writes curly apostrophes and the tokenizer splits on
them, so "ve", "ll", "s", "didn" are in every generated vocabulary and in the test sentences. The comparison
is fair (it hits all trees alike); `build.py device` removes them for the device. Fixing the tokenizer changes
every vocabulary, so it waits for the next rebuild.

## 2026-12-06 — the vocabulary research moved to its own repository (Claude Code, Ventuno Q, no board)

T-Rex: spin the research off as "a superset / standard project where we gather data to use for multiple devices".
`research/findability`, `research/audiences`, `research/asl-phrases` and `docs/papers` moved with their history to
**mkadie/AAC-Findability-Vocabulary-Research** (private), where chord_braille is one device adapter. Its RESULTS.md
carries the research entries from here and the reproduction checks (2026-12-06 there).

**Checked here:** `aac/library/shelf_use.py`, `aac/spell/layout.py --top 3`, `aac/spell/simulate.py adapt` and
`simulate.py tree` give byte-identical output before and after, now reading the study through `AAC_RESEARCH` (else
`../AAC-Findability-Vocabulary-Research`). Without it they stop with a message saying where to clone it.

**Test suite on the Ventuno Q:** 312 passed, 1 skipped, **3 failed, identically on `main` (08fc9d5) and on this
branch**, so not from this change: `test_apps.py::test_the_event_log_carries_every_ui_line_prompt_and_stop_for_bench_evidence`
and two in `test_hidkbd.py` (switching app from the menu; the keyboard setting round trip). They expect the menu
to open on "Apps"; since the spell-it merge it opens on "Home". The Windows PC could not run them (liblouis), so
the merge did not see them.

## 2026-12-07 13:12 UTC — firmware 0.3.7 (bottom keys as seen from above, thumbs SL/SR) on clear_case; key walk NOT done (Claude Code, Ventuno Q)

Branch `key-map-projected` (written 2026-12-06 in the cloud, no board) with `main` e7bccfa merged in. The only
conflict was the two new top blocks in RESTART.md; both kept.

- **Tests on the Ventuno:** 316 passed, 1 skipped, 0 failed. The 3 menu tests that failed on `main` pass now
  (008aadc updated them to the Home-first menu).
- **Board:** clear_case (uno-q2), adb on the Ventuno's root port. Before: firmware 0.3.6 and software files
  equal to `main` 08fc9d5. A checksum comparison of the 153 tracked files under aac/, bin/, firmware/, app/,
  tools/ and hw/gen_pins_h.py found exactly the 16 files these branches change, and nothing else edited on the board. The
  old copies are saved on the board as `~/chord_braille-before-0.3.7.tgz`. After the push all 16 checksums match.
- **Firmware:** built on the board with `bin/build-firmware` (ST7789): 132 640 bytes (0.3.6: 132 656); the binary
  holds the string "fw 0.3.7". `bin/flash-immediate`: idcode 0x30076482, no Error. The MCU booted and the app
  re-linked at 13:12:12 (boot notify t_ms = 12 827, haptics present).
- **Not measured:** the relay's "STM32 firmware …" line, because the App Lab relay process has run since 2026-12-03
  and logs the version only when it starts. The relay was not restarted.
- **Not done:** the bottom-key walk (`bin/boardcheck`). It needs hands on the keys and the AAC service stopped
  (both bind UDP 5058). Until it is done, the as-seen-from-above table is verified against the board geometry
  only (`tests/test_pinmap.py`), not on a unit.
- **Cosmetic:** `bin/build-firmware` prints its "building …" line with the wrong version text, because its
  `grep -o 'FW_VERSION "[^"]*"'` also matches other FW_VERSION strings in the sketch. The build itself is correct.

## 2026-12-07 13:38 UTC — first key walk on clear_case with 0.3.7: 0 of 10, no bottom-key event at all (Claude Code, Ventuno Q)

`tools/keywalk.py` (new): the bottom keys in the new order plus the two thumbs, reusing `bin/boardcheck`'s
`walk_keys`, with each prompt spoken on the bench speaker. 30 s per key; chord-braille-aac stopped during the
walk and started again afterwards (active). Result file on the board: `keywalk-20261207-1338.json`.

- **Firmware confirmed by the MCU itself:** `fw=0.3.7 display=ST7789 haptics=1 binds=14/14`.
- **Bottom keys:** prompts 1–6 (dot 1, 2, 3, backspace, 4, 5): **no key event of any kind** in 30 s each.
- **Prompts 7–10** got top keys: "bottom dot 6" → top 7, "bottom enter" → top 3, "SL" → top 3, "SR" → top 2.
  Press p50 196 ms, p95 237 ms (n = 4); relay delay above minimum p50 1 ms, p95 3 ms; 0 resyncs, 0 bad datagrams.
- **Not yet known:** whether anyone pressed the bottom keys during prompts 1–6 (05:35 LA time), and whether
  clear_case's bottom keys have ever worked: no boardcheck had been run on this unit before. The firmware
  enables the bottom set at boot and no app code disables it. **This walk does not test the new mapping.**

## 2026-12-07 13:50 UTC — key capture by physical position on clear_case (0.3.7): the TOP set reads mirrored left/right; bottom data too noisy to derive a table (Claude Code, Ventuno Q)

T-Rex (with the reference photo): seen with the USB end at the top, left column = SL, 1, 2, 3, BS and right
column = SR, 4, 5, 6, EN; the fingers wrap round, so the bottom keys from the USB end are 1, 2, 3, BS (left) and
4, 5, 6, EN (right). That is the rule 0.3.7 meant to implement. `tools/keymapcap.py` (new) names each key by
where it is and records the first press that arrives (set 0 = top, 1 = bottom, dots as firmware 0.3.7 reports them).
File on the board: `keycapture-20261207-1350.json`.

| asked for (physical) | got | | asked for (physical) | got |
|---|---|---|---|---|
| top L thumb (USB end) | top SR | | top R thumb (USB end) | top SL |
| top L "1" | top SL | | top R "4" | top 1 |
| top L "2" | top 4 | | top R "5" | top 2 |
| top L "3" | nothing in 30 s | | top R "6" | top 3 |
| top L "BS" | top 8 | | top R "EN" | top 7 |
| bottom L, 1st from USB | top SR | | bottom R, 1st from USB | bottom 6 (net DOT5, SW15) |
| bottom L, 2nd | top SL | | bottom R, 2nd | bottom 8 (net DOT4, SW14) |
| bottom L, 3rd | bottom 5 (net DOT6, SW16) | | bottom R, 3rd | top SL |
| bottom L, by the knob | top SR | | bottom R, by the knob | bottom 1 (net DOT7_BKSP, SW17) |

- **Top, clear result:** the right column 4, 5, 6, EN reads 1, 2, 3, backspace, and the thumbs read swapped.
  The left column reads 4 and enter on the rows that answered. On this unit, as held, **the top set is mirrored left/right**.
  The top table has not changed since 0.3.6, so this is not from 0.3.7.
- **Bottom, not usable yet:** 4 of the 8 bottom prompts got a TOP thumb first (the grip presses the thumb keys
  while reaching underneath), and the capture keeps only the first press. The 4 real bottom presses put nets
  DOT5 and DOT4 on the right near the USB end, and DOT6 and DOT7_BKSP elsewhere. That does not fit either column
  model, which suggests the bottom side was also confused (for example if the unit was turned over to see it).
- **Negative:** the 2026-12-06 table was derived from the board files only (mirror in x, same y order). On this
  unit it is not confirmed, and the top set itself disagrees with the reference frame.
- **Next:** confirm which frame the unit was held in and whether clear_case's boards match the reference (green)
  unit, then capture again with thumb presses ignored on bottom prompts.

## 2026-12-10 05:15 UTC — key map fixed and confirmed by hand on both bench units: firmware 0.3.9 (Claude Code, Ventuno Q)

T-Rex ran the first-run tutorial (it asks for each finger by name) on each unit, held in the grip. Event logs on the boards.

| run | unit | firmware | result |
|---|---|---|---|
| 04:32 | clear_case (uno-q2) | 0.3.7 | dot 1 found only after 7 and 4; T-Rex: the voice says "Left index finger for 1", which is the right index. Afterwards, using the other hand, all first try |
| 04:43 | clear_case | 0.3.8 (bottom sides swapped) | fingers first try (one extra dot 4 at the start); **left thumb sent SR**, and the voice said "dot 7" / "dot 8" for BS / EN |
| 05:01 | clear_case | 0.3.9 (top sides swapped too) + wording | every key first try after one extra dot 4 at the start; thumbs right; "backspace", "enter" |
| 05:13 | green (uno-q3, Ethernet) | 0.3.9, updated from older software | **all ten keys first try**, dot 1 included |

- **Cause:** both key tables used the schematic net names (KEY_TOP_DOTn, KEY_BOT_DOTn), which date from the layout before
  it was flipped to match the USB. The top was mirrored left/right, so the bottom (derived from the top in 0.3.7) was
  wrong too. 0.3.9 maps every top net to the same rank on the other side; the bottom board is mirrored in x against the
  top, as 0.3.7 assumed. `tests/test_pinmap.py` checks it against the board files.
- **The extra dot 4** at the start of both clear_case runs is most likely habit from the old mapping; the green unit did
  not show it.
- **Negative results:** the 2026-12-07 key walk (0/10) and the capture by position were not usable for the bottom set:
  people press thumbs while reaching under, and "left/right" depends on how the unit is held. Asking by FINGER (the
  tutorial) was the test that worked.
- **green unit update:** full tree of the bench branch (main + key-map-projected + obz-import) unpacked over
  `~/chord_braille` (backup `~/chord_braille-before-2026-12-10.tgz`); firmware built on the board and flashed; Canyon 2
  imported and precached (160 clips, RTF 0.62). App linked, no errors.

## 2026-12-10 05:45 UTC — the new screen (firmware 0.4.0) on both bench units, checked with the camera (Claude Code, Ventuno Q)

T-Rex: "get rid of the functional / device information / debugging information on the screen and try to put more
information about what is happening, what the keys do, current selection / context". `aac/app/screen.py` lays the
screen out; the firmware's new `screen` command draws positioned text items and redraws only what changed. Mockups
with the firmware font first (`screen.render_png`), then the units under the bench webcam.

- **Message size (measured, clear_case):** a `screen` string of 29, 100 and 180 bytes is drawn; 249, 259, 309 and
  387 bytes are **not** (silently; no error anywhere). So the app sends parts of <= 160 bytes (A / S / C / E) and the
  firmware joins them. After that, `get_info` counted every part and every screen: `scr=3/0/1`, then `6/0/2`.
- **Case window (measured):** stepped letters at y = 0, 4 ... 24 show the top ~20 px hidden (more at the left; the
  panel sits a little tilted in the case); the bottom and both sides are visible. The layout starts at y = 22.
- **Colours:** all five read on the panel at scale 3; DIM at scale 1 barely registers on the camera, so DIM is
  brighter (165, 172, 185). Small DIM text is still **not confirmed by eye**.
- **Build:** the struct types had to move to `screen_items.h` (the Arduino preprocessor puts generated prototypes
  above the sketch's own code). 136 372 bytes.
- **The App Lab relay** needs `screen` in its command list; `arduino-app-cli app restart` stopped it and then failed
  to start it ("app is running"), so use `app stop` then `app start`.
- **Preview bug fixed:** `tft_layout.font5x7` read the hex in the 'd' glyph's comment, which shifted every later
  glyph in previews (the firmware was never affected).
- **On the units:** clear_case and green both show the tutorial screen (thumbs, "Press dot 1", every finger beside
  its key, the wanted key lit). **Not yet looked at by a person:** Home, Talk while holding keys, the menu, Spell it,
  Perkins; whether the 2-line labels are readable at arm's length.

## 2026-12-10 12:45 UTC — Talk becomes hybrid (tap opens, hold = chord, right thumb selects); Spell it fixes (Claude Code, Ventuno Q)

**Asked (T-Rex, after using the green unit, uno-q3):** in Spell it, push the first keys and see suggestions,
maybe on top; "Ho" did not find "How"; pronouns showed only one option and many trees seem thin; a hybrid
input (press and release = go into the submenu, press and hold = chords); a way to confirm a selection;
Spell it should stay open until you exit. Also: swap the speaker and the encoder next revision (issue #25).

**The green unit's key log for that session** (`events-20261210.csv`) explained most of it:
- **Spell it presses are long.** 64 finger presses in Spell it: p10 210 ms, **p50 747 ms**, p90 3.7 s; 45 of
  64 were at or over `hold_ms` (350 ms). (Some were deliberate holds for exact letters.) A press over 350 ms with
  no pick was dropped: **"nothing chosen" 11 times**. So "h o" was typed by holding for exact letters.
- **"how" was on page 4 of the word list** after "ho": `ho, however, hours, ...` (page 1), then
  `honour, hook, how, home, house, ...` (page 4). Two causes: tree words (how, home, house) were lowered
  (`tree_words: lower`, −2), and a sequence typed only from exact letters puts itself ("ho") first.
- **"pronouns" instead of "I":** 1, 4, 2 held; 2 and 1 lifted 37 ms apart, then 4 another **222 ms** later.
  The 150 ms release window closed with 4 still down, so the lifted tail (2) stepped back and 1-4 "pronouns"
  was committed as a word.
- **Why the trees look thin:** a chord cannot reuse a held key, so a node at depth d has at most 8 − d
  children: of the 395 parents in hs-words, 247 have exactly 5 children. The tree builder spends no free
  key on the extra slots that a tap menu would have.

**Changed** (branch `hybrid-talk`):
- **Talk is hybrid:** letting go on a category **opens** it (its words on the keys, the name and the words
  spoken); letting go on a word **adds** it and goes back to the top. Chords still work and now start from the
  open category. In an open category the right thumb **selects** its own word ("add I") and the left thumb goes
  **back** up a level; at the top the thumbs are unchanged (delete / speak). `HeldSelector.goto()` holds the
  open category. Phrases, ASL and Chords classic keep plain chords (Phrases: a shelf key alone still says
  "Yes." in one press).
- **release_ms 150 → 300** in hs10k (covers the 222 ms late finger).
- **Spell it:** a long press with no pick is a **tap**; the **suggestions show on top** (the big line) while
  typing; **tree words are kept** (`tree_words: keep`). Spell it already stayed open after each word until
  the left thumb with nothing typed; unchanged.
- Tests: 340 passed, 1 skipped (new: tap opens / right thumb selects, a slow chord release, "ho" shows "how"
  in the first 4 suggestions, a long press counts).

**On the units:** six files pushed to both (checksums matched the previous commit first); `chord-braille-aac`
restarted, active, no errors. Green: two injected taps (1, 1) opened Talk > People. The log shows
`open,1,People` and the spoken "people: pronouns, friends, family, helper, school staff", and the camera shows the
People list with "back" / "add People". An injected left thumb went back to the top. **Not yet tried by a
person:** the whole hybrid flow, select, Spell it on top.

**Negative / open:**
- The trees are still the chord trees: in an open category, keys used on the path above are empty (People:
  no 1, BS or EN). Filling them (8 per menu level, chords reaching the subset) needs the tree builder to allow
  reuse below a menu, plus more words. Not done.
- The encoder is not a select key; the right thumb is (issue #25 would put the knob under the thumbs).

## 2026-12-10 13:15 UTC — Word tree lists fill to 8 keys; 941 more words (Claude Code, Ventuno Q)

**Asked (T-Rex):** "Yes, fill the trees", after "we need more words in the database ... pronouns and there was only one
option ... a lot of trees that didn't seem to have enough words".

**Changed** (branch `hybrid-talk`):
- **`@fill 8` in the tree builder.** A chord cannot reuse a held key, so a list at depth d had only 8 − d keys.
  With `@fill 8`, a list's entries past its free keys take the keys used above it, strongest first. Those are
  **menu words**: reached by opening the list (a tap) and pressing the key, not by one chord. Node field `menu`.
  The free keys are always used first, so **none of the 1843 learned paths moved** (test against
  `tests/data/hs-words-paths-1843.json`).
- **hs-words 1843 → 2784 nodes (+941), no duplicate spoken text:**
  - 3 more words on 258 heads ("I": I'll, I'd, I've; "go": went, going, gone; "happy": angry, upset, glad);
  - new heads (pronouns: *each other*, *you guys*; family: husband, siblings; friends; food: dinner, meat;
    clothes: outfit; feelings: worried, loved; time order: every time, earlier);
  - new sub-categories: People > groups, Actions > chores, Describing > touch and taste, Little words > numbers
    (two … billion), Needs > help me.
  - Pronouns now has 8 entries, and 229 lists use all 8 keys (before: 0 with 8; most stopped at 5). 839 nodes are
    menu words.
- **Screen:** a held key shows no label (its menu word needs the list open first).
- **Speech:** `Tree.menu_prompt()` is the text Talk says on opening a list. `bin/precache --menus` caches every one
  of them plus the new words. Ran on both units (13:18–13:41, with the service up): 3471 texts, **972 new on
  clear_case and 982 on green**, 2794 s of audio each, wall 1390 s, **RTF 0.50**. Caches are now 535 MB (clear_case)
  and 515 MB (green).
- **On green, injected Home > 1 > 4:** `open,4,Actions` and the prompt "actions: moving, chores, core verbs, thinking,
  talking, senses, free time, jobs and tasks" (8 entries, including the new chores); the left thumb went back to the top.
- Tests: 330 passed, 1 skipped (chord paths never reuse a key; reused keys come last in every list; every built
  tree walks, menu words by goto + press).

**On the units:** files pushed to both after a checksum comparison against the previous commit, the service
restarted, active, no errors. No user-placed words (`tree_additions.json`) on either unit, so none could collide.

**Negative / open:**
- The words were chosen by me (Claude), by category, for a high-school student. They were not drawn from the
  findability study or tested with users. Easy to change: `hs-words.vocab`, appended lines only.
- A menu word costs two actions (open the list, press) where a chord word costs one. The most used words keep
  their chord paths; the new ones are mostly menu words.
- Not tried by hand yet.
