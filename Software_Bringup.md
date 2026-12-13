# chord_braille — Software bring-up for a new UNO Q

**Purpose.** Take a new Arduino UNO Q that has been built into a chord_braille unit (keys, knob, screen,
speaker board; see `docs/BRINGUP-BOARDS.md` for the hardware), and load all of our software onto it from
GitHub. At the end the unit boots on its own into the talker, speaks through its speaker, and can act as a
USB keyboard for a computer.

**Written** 2026-12-03 from the bring-ups of units 1–3 (RESULTS.md 2026-11-16, 2026-11-21, 2026-11-24) and
checked against the code on `main`. **To be proven on units 4 and 5.** Record what happens in
the table at the end, and fix this document wherever reality differs.

| Step | What | Who types | Time |
|---|---|---|---|
| 1 | First boot: Arduino's setup (name, password, Wi-Fi, updates) | you | 15–30 min |
| 2 | Get a terminal on the board, turn on SSH | you | 5 min |
| 3 | GitHub access and clone | you + repo owner | 5 min |
| 4 | Root setup (`root.sh`) | you (sudo) | 5–10 min |
| 5 | User setup (`install.sh`) | you | 10–20 min |
| 6 | Firmware: build and flash on the board | you | 3 min |
| 7 | The App Lab app: start it, make it the boot default | you | 1 min |
| 8 | Unit settings (screen type) | you | 1 min |
| 9 | Fill the speech cache | runs alone | about 66 min |
| 10 | Check everything | you | 10 min |
| 11 | USB keyboard check (optional) | you | 5 min |

Times for steps 6 and 9 were measured on unit 2 ("clear_case"). The others are estimates.

---

## 0. Before you start

**You need:**

- The UNO Q, built into the unit. The **4 GB** UNO Q is recommended. The 2 GB one works but has less headroom.
- **Which screen it has.** Either the 2.0" ribbon (FPC) panel, ST7789, or the 1.8" ST7735 module. The
  firmware build and one setting depend on this.
- A **USB-C hub with Power Delivery pass-through**, a **5 V / 3 A or larger** supply, and a **USB Ethernet
  dongle**, or Wi-Fi. The unit needs the internet once for packages, Piper and the voices.
- A computer on the same network with `ssh`. Any OS works.
- **GitHub access.** The repository `mkadie/chord_braille` is **private**. Ask the owner for access first
  (step 3).

**Conventions in this document**

- `On the board:` commands run in a terminal **on the UNO Q** as user `arduino`.
- `On your computer:` commands run on the computer you sit at.
- Commands with `sudo` ask for the board's password. **You** type it, nobody else.
- Replace `<name>` with the unit's hostname. Use `uno-q4`, `uno-q5`, … so no two units on a network share a
  name.

**Rules that keep the unit healthy**

- **Never play audio on the board** (`aplay`, `speaker-test`) **while the talker is running.** Only one
  program may use the sound card at a time. Use `bin/say-inject` to make the talker speak instead.
- **`arduino-app-cli app start` stops whatever App Lab app is running.** That is fine during bring-up, but
  know it.
- **Power:** a bare USB port on a computer may not power the board, screen and speaker. Unit 2 browned out
  on one. Use a powered hub.

---

## 1. First boot: Arduino's setup

Follow Arduino's first-boot setup for the UNO Q, either with **Arduino App Lab** on a computer over USB-C or
with a monitor and keyboard on the hub. It asks for:

1. A **board name**. Use the hostname you picked, for example `uno-q4`.
2. A **password** for the user `arduino`. Write it down where the owner can find it.
3. **Wi-Fi**. Optional if you use the Ethernet dongle.
4. **Updates.** Accept them.

Arduino's own guide is the authority for these screens: <https://docs.arduino.cc/hardware/uno-q/>.

**Done when** the board is on your network. With the dongle, the router's DHCP list shows the board.

---

## 2. Get a terminal on the board and turn on SSH

New images ship with SSH **installed but switched off, with no host keys** (unit 3, 2026-11-24). Get one
terminal on the board by any of these routes:

- **Monitor and keyboard** on the hub: open a terminal on the board's desktop.
- **adb over USB-C from your computer.** App Lab installs adb. Run `adb shell`.
- **App Lab's own terminal**, if your version offers one.

`On the board:`

```bash
cat /sys/firmware/devicetree/base/compatible | tr '\0' '\n' | head -1
```

It must print `arduino,imola`. That means this is an UNO Q. `arduino,monza` would be a VENTUNO Q, and this
guide does not cover it.

```bash
sudo ssh-keygen -A
sudo systemctl enable --now ssh
hostname -I
```

`On your computer:`

```bash
ssh-copy-id arduino@<name>.local
```

```bash
ssh arduino@<name>.local
```

If `<name>.local` does not resolve, use the IP from `hostname -I`. **The IP belongs to the Ethernet dongle,
not the board:** move the dongle to another unit and the IP moves with it. If ssh then warns about a changed
host key, run `ssh-keygen -R <ip>` on your computer.

**Done when** `ssh arduino@<name>.local` logs in without a password.

---

## 3. GitHub access and the code

The repository is private, so the board needs its own read-only key. The **repo owner** adds it as a
deploy key.

`On the board:`

```bash
ssh-keygen -t ed25519 -N "" -C "<name> chord_braille deploy" -f ~/.ssh/chord_braille_deploy
cat ~/.ssh/chord_braille_deploy.pub
```

```bash
cat >> ~/.ssh/config <<'EOF'
Host github.com
    IdentityFile ~/.ssh/chord_braille_deploy
    IdentitiesOnly yes
EOF
chmod 600 ~/.ssh/config
```

Send the line that starts `ssh-ed25519` to the repo owner.

**The repo owner** opens GitHub → `mkadie/chord_braille` → Settings → Deploy keys → **Add deploy key**,
pastes it, names it after the unit, and **leaves "Allow write access" off**.

`On the board`, once the owner says it is added:

```bash
ssh -T git@github.com
```

It answers `Hi mkadie/chord_braille! You've successfully authenticated…`.

```bash
git clone git@github.com:mkadie/Chordasaurus.git ~/chord_braille
cd ~/chord_braille && git log --oneline -1
```

- **The folder must be `~/chord_braille`** (`/home/arduino/chord_braille`). The services, the flash script
  and the App Lab default all use that path.
- **Which branch:** `main`, the default. The whole device-software chain (PRs #4 … #19) was merged into `main`
  on 2026-12-03. New work arrives on branches with pull requests, and a unit runs `main`.
- **Never put a GitHub token or password into the repo or a config file.** The deploy key lives only in
  `~/.ssh` on the board.

**Done when** `~/chord_braille/setup/unoq/install.sh` exists.

---

## 4. Root setup

This step does everything that needs `sudo`, in one go:

- apt packages
- user services that start at boot ("linger")
- the root units: audio watchdog, CPU performance governor, USB keyboard gadget, and the adbd drop-in
- switches off boot services the unit does not need
- sets the hostname

`On the board:`

```bash
sudo ~/chord_braille/setup/unoq/root.sh <name>
```

- If apt shows a purple **"needrestart" dialog**, accept the defaults (Enter).
- The last line reads
  `== done: hostname=<name> governor=performance linger=yes`.

**Done when** that last line shows your hostname, `performance` and `yes`.

---

## 5. User setup

This step does the rest:

- a Python environment with **Piper 1.8.0**
- the voices **en_US-lessac-medium** and **-low**
- builds the word libraries
- installs and starts the user services: Piper on 127.0.0.1:5057, the talker `chord-braille-aac`, and the USB keyboard daemon `chord-braille-hid`
- writes `~/.asoundrc`
- runs the test suite

`SUDO=:` skips the steps `root.sh` already did.

`On the board:`

```bash
cd ~/chord_braille && SUDO=: setup/unoq/install.sh
```

It needs the internet: pip downloads Piper, and the voices come from Hugging Face. At the end it runs the
tests.

- **Expected:** everything passes, except that up to **two timing tests may fail on the board**:
  `limit()` and `shape()`. Their time limits were set on a faster computer (unit 3, 2026-11-24). Any
  **other** failure is a real problem. Stop and report it.
- On the Ventuno dev machine the full suite is **238 passed, 1 skipped** (2026-12-03, fresh clone).

**Done when** the summary line shows only those two timing failures at most, and
`curl -s http://127.0.0.1:5057/info` prints JSON with `lessac`.

---

## 6. Firmware: build and flash, on the board

The STM32 on the UNO Q runs our firmware. It covers the keys, knob, haptics and the screen. The board can
build it itself: the image ships `arduino-cli`, the Zephyr core and the Router Bridge libraries.

`On the board:` pick the line for **your screen**.

```bash
cd ~/chord_braille && bin/build-firmware
```

```bash
cd ~/chord_braille && TFT=st7735 bin/build-firmware
```

The first line is the **ST7789 ribbon panel**. The second, with `TFT=st7735`, is the **1.8" ST7735 module**.

- It takes about **1 min 40 s**. It prints `Sketch uses 132656 bytes` for firmware 0.3.6 and ends with
  `== next: …/bin/flash-immediate /tmp/fw`.
- If it says a library is missing, start any App Lab app once, which installs them, then run it again.

```bash
ls ~/chord_braille/app/chord-braille/sketch 2>/dev/null && echo "STOP: remove that sketch folder first"
```

```bash
~/chord_braille/bin/flash-immediate /tmp/fw
```

- Flashing takes about **19 s** and prints an `idcode` line, then `== done`.
- The App Lab app must stay **without** a `sketch/` folder. Otherwise App Lab reflashes its own build
  every time the app starts.

**Done when** `flash-immediate` printed `== done` with no `Error`.

---

## 7. The App Lab app: start it, and make it the boot default

The App Lab app `app/chord-braille` is the relay between the firmware and the talker. It has no sketch.

`On the board:`

```bash
arduino-app-cli app stop ~/chord_braille/app/chord-braille 2>/dev/null
arduino-app-cli app start ~/chord_braille/app/chord-braille
arduino-app-cli properties set default ~/chord_braille/app/chord-braille
arduino-app-cli properties get default
```

Use **stop then start** after a flash, **not `app restart`**: the firmware-version check only runs at app
start (unit 3, 2026-11-24).

```bash
sleep 40; arduino-app-cli app logs ~/chord_braille/app/chord-braille --tail 400 | grep -E "STM32|fw=" | tail -3
```

**Done when** the log shows `STM32 booted` and a line with **`fw=0.3.6 display=…`**, and
`properties get default` names `chord braille`.

---

## 8. Unit settings

The talker keeps per-unit settings in `~/.local/share/chord_braille/config_chord.txt`. The encoder menu
writes this file, and you can also edit it by hand. The screen type is not in the menu at first boot, so
set it now.

`On the board:`

```bash
f=~/.local/share/chord_braille/config_chord.txt; touch "$f"
grep -q '^display' "$f" && sed -i 's/^display.*/display = ST7789/' "$f" || echo 'display = ST7789' >> "$f"
systemctl --user restart chord-braille-aac
cat "$f"
```

Use **`ST7735`** instead of `ST7789` for the 1.8" module.

Everything else has a sensible default and can be changed from the menu (press the knob → Settings):

| Setting | Default |
|---|---|
| volume | 90 |
| sleep | 5 min |
| visually impaired (voice prompts) | on |
| keyboard | off |
| keyboard_send | select (file only) |

**Done when** `journalctl --user -u chord-braille-aac -n 50 | grep bridge:` shows
`bridge: linked, status pushed, amp on (mixer ok, volume 90, display ST7789)`, or `ST7735`.

---

## 9. Fill the speech cache

Every word and phrase is synthesized once and kept. Without the cache, each new word is synthesized live,
which takes about half a second the first time.

`On the board:`

```bash
cd ~/chord_braille && nohup ~/.local/share/chord_braille/venv/bin/python bin/precache --words 10000 --ordered > ~/precache.log 2>&1 &
```

Measured on unit 2 (2026-12-01):

| What | Value |
|---|---|
| Texts synthesized | 8 974 |
| Time | **66 min** |
| Cache size | 375 MB, 11 061 files |
| Disk free after | 1.9 GB of 9.8 GB |

The talker can be used while it runs. Watch it with `tail -f ~/precache.log`.

**Done when** the log's last line shows the totals and the RTF, which is about 0.57.

---

## 10. Check everything

`On the board:`

```bash
systemctl --user is-active chord-braille-piper chord-braille-aac chord-braille-hid
```

```bash
systemctl is-active chord-braille-audio-watchdog chord-braille-performance chord-braille-hid-gadget
```

```bash
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

```bash
cd ~/chord_braille && python3 bin/say-inject
```

| Check | Expect |
|---|---|
| The two `is-active` lines | `active` six times |
| Governor | `performance` |
| `say-inject` | the unit **speaks two words**: it presses dot 1, space, dots 1+2, space |
| Press any finger key | the key's tile lights on the screen and a word is spoken |
| Press the knob | it says "Menu, Apps"; turning it names each item |
| Hardware walk | `~/.local/share/chord_braille/venv/bin/python bin/boardcheck` asks for every key, the encoder and the haptic. See `docs/BRINGUP-BOARDS.md` §6.2 |
| **Cold boot** | `sudo reboot`. The screen comes up; the first speech can take **about 2.5 min** after power-on (known: the sound card is busy at boot, unit 1, 2026-12-01) |

---

## 11. USB keyboard check (optional)

The unit can type into the computer it is plugged into. root.sh already installed the gadget and the adbd
drop-in.

1. Turn it on: press the knob → Settings → **Keyboard** → turn to **on** → press.
2. Plug the unit's **USB-C into the computer**, through a powered hub if you can. The UNO Q has one USB-C
   port, so the Ethernet dongle comes off, and the unit is no longer on the LAN while it is a keyboard.
3. On the computer, check that one device appears with **three interfaces**: adb, a serial port, and a
   keyboard named **"Arduino UNO Q - <name>"**. On Linux use `lsusb -t`; on Windows, Device Manager.
4. Choose a word with a chord, then tap the **right thumb**. The computer receives the line and an Enter.
   **Nothing is typed before the right thumb** outside Perkins and braille mode (`keyboard_send = select`).
   Perkins and braille mode type as you go.

From a Linux computer with the repo you can read the keystrokes without them landing in a window:
`python3 tools/hostkeys.py --seconds 60`. Over adb: `adb shell 'cd ~/chord_braille && python3 bin/kbdcheck'`.

---

## Updating a unit later

`On the board:`

```bash
cd ~/chord_braille && git pull && systemctl --user restart chord-braille-aac chord-braille-hid
```

Then check what the pull changed:

- **`firmware/` changed:** do step 6 again, then stop and start the App Lab app (step 7).
- **`setup/unoq/` changed:** run `sudo setup/unoq/root.sh <name>` and `SUDO=: setup/unoq/install.sh` again.
  Both are safe to re-run.
- **Word lists changed** (`aac/library`): run `bin/precache --words 10000 --ordered` again. Only new texts are
  synthesized.

---

## Troubleshooting (all seen on units 1–3; RESULTS.md has the details)

| Symptom | Cause, fix |
|---|---|
| No speech for 2 minutes after power-on | Known: the sound card is busy at boot. Wait about 2.5 min. The audio watchdog recovers a card that never appears |
| Screen dark, Linux unreachable, on a computer's USB port | Not enough power. Use a powered hub (unit 2, 2026-12-03) |
| ssh: "No route to host", or the host key changed | The IP follows the Ethernet dongle. Find it again with `hostname -I` on the board, then `ssh-keygen -R <ip>` on your computer |
| App log shows no `fw=` line after flashing | Run `app stop` + `app start`, not `app restart` (step 7) |
| Every word is slow to speak the first time | The cache is not filled yet (step 9) |
| The keyboard shows but adb does not, on a computer | root.sh not re-run since 2026-12-03. Re-run it; the adbd drop-in must exist: `ls /etc/systemd/system/adbd.service.d/` |
| Two timing tests fail in install.sh | Expected on the board (step 5) |
| "school" or another word sounds wrong | Add the word to `SPEAK_AS` in `aac/app/speech.py`. Piper phonemes in `[[ ]]` work |

---

## What is on GitHub, and what is made on the unit

| On GitHub (`mkadie/chord_braille`, branch `main`) | Made or downloaded on the unit |
|---|---|
| Talker, apps, speech, settings: `aac/` | Python environment, Piper 1.8.0 (pip) |
| Firmware source: `firmware/chord-braille/` | Voices en_US-lessac-medium / -low (Hugging Face) |
| App Lab relay app: `app/chord-braille/` | Firmware binary (`bin/build-firmware`) |
| Setup scripts and units: `setup/unoq/` | Speech cache `~/.cache/chord_braille/tts/` (`bin/precache`) |
| Board tools: `bin/` | Settings `~/.local/share/chord_braille/config_chord.txt` |
| Tests: `tests/`. Hardware: `hw/`, `mech/` | Event logs `~/.local/share/chord_braille/events-*.csv` |

No secrets are in the repository. The board's GitHub deploy key and its Wi-Fi password stay on the board.

---

## Bring-up record: fill in for units 4 and 5

| Step | Unit 4 (`uno-q4`) date / result / notes | Unit 5 (`uno-q5`) date / result / notes |
|---|---|---|
| UNO Q RAM (2 / 4 GB), screen (ST7789 / ST7735) | | |
| 1 First boot, image versions (`arduino-app-cli version`) | | |
| 2 SSH on | | |
| 3 Deploy key, clone, commit hash | | |
| 4 root.sh | | |
| 5 install.sh, test summary line | | |
| 6 Firmware build time, flash | | |
| 7 App Lab app, `fw=` line | | |
| 8 Display setting, `bridge: linked` line | | |
| 9 Cache: texts, minutes, MB | | |
| 10 Checks, cold-boot time to first speech | | |
| 11 USB keyboard: three interfaces, right thumb sends | | |
| Anything this document got wrong | | |
