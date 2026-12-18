# chord_braille — what has to be decided, and in what order

Created **2026-10-06**. Nothing here is measured yet. The job of this file is to
keep the unknowns visible as unknowns.

## What is actually known

- It is a **braille / steno / talker** device for a contest.
- It runs on the **Arduino UNO Q** already on the bench, the same one
  `unoq-gaze-spike` uses.
- The **T-Rex Talker** exists and works — an AAC grid app with dwell selection,
  built and run on this board. It is a starting point, not a blank page.
- Four A53 cores, no NPU, a GPU that loses to the CPU. **Not a constraint for
  text work.**

## UNKNOWN — answer these before building

**2026-10-07: several are now answered by the Drive design session — see
DECISIONS.md for the decisions, their sources, and where they collide with
what this repo measured.**

Marked as unknown on purpose. **Do not quietly pick one and proceed as though it
were given.**

1. ~~**Which contest, and what does it require?**~~ **ANSWERED 2026-10-07 —
   see CONTEST.md.** Build the Autodesk University 2027 Product (Hackster):
   submissions close 20 Dec 2026, **design freeze 29 Oct** because a PCBWay
   enclosure is a required deliverable. Judged on creativity 30 / documentation
   20 / BOM 20 / schematics 10 / Fusion 10 / code 10. The brief is "a smart
   accessory you can wear, attach, clip, or carry". **It also supplies the
   frame the sibling project had:** one gating measurement — does the STM32 run
   user code before Linux, and when — decides one PCB or two in the enclosure.
   The rig for it is at `/home/trex/claude/unoQ/chord_braille/unoq-boot-lab/`.
2. **ANSWERED 2026-10-07 (DECISIONS.md): input only** — pocket chord keyboard +
   AAC, Perkins 6+space, speech out via Piper, no refreshable cells.
   Original question kept below.
   **Braille: input, output, or both?** *(The Drive contest doc ranks a
   "braille keypad" as a strong fit — input — but its design document is "not
   yet in hand", so this stays open. It also calls it a "pocket BT HID"; BT is
   out under the scale constraint below, so read that as wired USB HID.)* A refreshable display is an output
   device with real per-cell cost; a braille keyboard is six to eight keys and
   nearly free. These are different projects.
3. **PARTLY ANSWERED 2026-10-07:** liblouis is the path, one table + one Piper
   voice per language. Grade 1 vs 2 and which table are still open.
   **Which braille code?** Grade 1 (uncontracted) vs Grade 2 (contracted) is the
   difference between a lookup table and a real translation engine. UEB vs other
   national codes matters too. **Liblouis** is the established answer and should
   be evaluated before anything is written.
4. **NOW A SCOPE QUESTION (2026-10-07):** Plover steno needs far more keys than
   6+space; decide whether steno is in v1 at all.
   **Steno: real stenographic theory, or chorded shorthand?** Plover-compatible
   steno with a standard layout and dictionary is a large, well-defined target.
   An ad-hoc chord scheme is small and non-transferable. Pick knowingly.
5. **PARTLY ANSWERED 2026-10-07:** the brief's user is any Autodesk customer;
   training mode has an audio-only path (blind) and a screen-led path (sighted).
   A named primary user is still not stated.
   **Who is the user?** The sibling project is for someone using a sip-n-puff.
   If this device serves the same person, braille output may be beside the point
   and steno input may be impossible — and that changes everything. **Ask.**
6. **ANSWERED IN SHAPE 2026-10-07:** no braille cells; UNO Q + primary board on
   JMISC/JMEDIA + bottom board on the UNO headers (DECISIONS.md).
   **What hardware exists or must be bought?** Braille cells are expensive and
   slow to source. Confirm before designing around them.

## OPEN 2026-10-31 — shelf layout and "words vs phrases" on the base layer

First hands-on session with the hs10k build (Ventuno Q, USB keyboard, mkadie):
**"we need to optimize the subjects better and maybe have it lead to phrases by
default, but that needs to be evaluated."** Two separate questions, both
unanswered, neither to be decided from an opinion:

1. **Shelf layout.** The 8 top-level shelves of `hs-words` (People, Actions,
   Describing, Little words, School, Things and places, Time, Interests) and
   their sub-shelves were written, not measured. Which get used, how deep the
   common paths go, and where the user backs out (a lift-and-re-press) is in
   `~/.local/share/chord_braille/events-YYYYMMDD.csv` — every key edge, every
   `commit` row with path, label, first-press-to-commit ms and tree. Evaluate
   from that log after real use, with percentiles, before moving anything:
   appended children never move a learned path, **moving a shelf does.**
2. **Phrases by default.** Today the base layer is single words that go to the
   compose buffer (`commit: compose`); whole phrases live on the thumb lists
   (`general-adult`, `event-au2027`, `commit: speak`). The alternative is a
   base tree whose leaves are phrases spoken at once. The trade is depth vs
   coverage: phrases need far more nodes for the same expressive range (the
   10k stress tree is what that looks like at depth 5–6), words need composing.
   The log answers it: ratio of compose commits to say-taps, buffer length at
   each say, and how often the same word sequence recurs (a recurring sequence
   is a phrase that wants its own leaf).

Neither is a bring-up blocker. Record the evaluation in RESULTS.md with the
date and the log it came from.

## The first real architectural decision: where does HID live?

This is settled in the sibling project and the reasoning transfers directly. It
streams coordinates over UART to a **separate CircuitPython board** that is the
**USB HID endpoint**. The UNO Q is a sensor, not the keyboard.

That was chosen so the new capability is a **bolt-on for people who already built
the device**, rather than a rewrite that orphans existing builds. Tidier was
rejected on purpose.

**For this project the same fork appears immediately:**

- a **steno keyboard is an HID input device** — chords in, keystrokes out
- a **braille display is an output device** — text in, pins out
- the UNO Q is good at the translation in the middle, and is not a tidy USB
  peripheral

So: **does the UNO Q emit HID itself (USB gadget, `/dev/hidg*`), or feed a
companion board that does?**

**MEASURED 2026-10-06 — and the answer constrains this, so read RESULTS.md.**
There is **no HID gadget function on this kernel**: `CONFIG_USB_CONFIGFS_F_HID is
not set` and `usb_f_hid` is absent from `/lib/modules` as well. The stock image
cannot present the board to a host as a keyboard by the normal route.

Dual-role USB, configfs, `libcomposite`, gadget serial, networking and mass
storage **are** all available — HID specifically is the gap. Three paths, cheapest
first:

1. **A companion board is the HID endpoint**, fed over serial. No kernel work,
   and it is already the sibling project's architecture. Current recommendation.
2. **FunctionFS** (`usb_f_fs.ko` is present) — an HID-class device implemented in
   **userspace, no kernel rebuild**. The non-obvious option, easy to miss once
   `F_HID is not set` reads like a dead end. **Untried.**
3. Rebuild the kernel with `F_HID`. Heaviest, and it makes the build
   non-reproducible for anyone else.

**Why path 2 is not finished, and it is NOT a capability limit.** `dr_mode = otg`
and a Type-C role switch exist, so device mode is available. But the board's
network is an **ASIX USB-3 Ethernet dongle on the very controller that would have
to switch** — NetworkManager calls it "Wired connection 1", type `ethernet`, so it
reads as Ethernet while the path is USB. That one controller also carries the
webcam and the keyboard. **Switching it strands the board until a power cycle.**

**Unblock it with an independent control path**: onboard `wlan0` (present, not
rfkill-blocked, disconnected, **no saved profile — needs an SSID and password**)
or a UART console. Then `bin/hidcheck` can bind and finish the proof.

**And note what device mode COSTS:** the USB-A ports go with it, which is where
the camera and keyboard live. A device that must give up its peripherals to become
a keyboard is a worse fit than one that talks to a companion board over serial.

**The obvious escape hatch is closed.** "Lose the USB host ports, use WiFi for
networking instead" does not survive the scale constraint below: **hundreds of
units in one conference hall**. So device mode's cost cannot be bought back with
a radio, and **path 1 now wins on a reason rather than a preference.**

**Path 3 is also out on the same constraint** — hundreds of units means the image
must be reproducible from stock, so a kernel rebuilt for `f_hid` is not shippable
even if it works.

(The Type-C port reporting its current data role as `device` while
`/sys/class/udc/` is empty remains **unexplained**. It is no longer the blocker,
but it is not resolved either — do not resolve it by picking the convenient half.)

**Still decide this on who has to keep working**, not on which is cleaner to
write.

## Latency, and the one place chording differs from the sibling project

The sibling project refused multi-press gestures on the fast path: recognising a
triple-press means **waiting after every press** to see whether another follows,
taxing every ordinary action forever for a rarely used gesture. A test exists
whose only job is to fail if someone adds a timeout to the idle path.

**A steno chord is different in a way that matters: it is resolved by key
RELEASE, not by a timeout.** The boundary is inherent in the gesture, so chording
itself costs nothing. The lesson still binds for anything that needs "was that
one press, or the start of two?" — **keep the inherent boundaries, refuse the
invented ones**, and write the latency expectation as a test.

## THE SCALE CONSTRAINT — hundreds of units in one hall

Stated 2026-10-06, and it is **load-bearing**: if this wins, **hundreds of these
will be operating at a conference**. That is not a nice-to-have, it is a
requirement that eliminates several otherwise-reasonable designs before they are
written.

**The device must work with NO NETWORK AT ALL.**

| ruled out | why |
|---|---|
| **WiFi**, for anything functional | hundreds of units contending for one hall's 2.4/5 GHz; captive portals; rotating credentials; no SSID to pre-seed; no per-unit setup that scales |
| **BLE HID** | same congestion problem, same room |
| **Any cloud or network service** | no reliable connectivity, and a demo that fails without it fails in front of the judges |
| **A rebuilt kernel** | the image has to be reproducible from stock by other people |
| **Per-unit manual configuration** | does not scale to hundreds, and nobody will be there to do it |

**What it argues FOR:** a **wired USB** connection is the only congestion-proof
path, and **zero-config** operation is a requirement rather than a polish item.

WiFi remains fine **for development** — it is how the USB role-switch experiment
gets unblocked. See RESTART.md, and note the credential is **not** stored in this
repo.

## Suggested order of work

0. **Answer unknown 1 — WHICH CONTEST, and what does it require?** Everything
   else is downstream of a deadline and a deliverable, and this project currently
   has neither. One conversation.
1. **Answer the rest of the unknowns above**, especially 2 (braille in or out)
   and 5 (who the user is). Several of them make large parts of the others
   irrelevant, so answering them is cheaper than working around them.
2. ~~**`bin/probe`**~~ **DONE 2026-10-06** — see RESULTS.md. `/dev/spidev0.0`,
   three i2c buses and three gpiochips are exposed, so a braille cell driver or
   a key matrix has somewhere to live. **No HID gadget function on this kernel.**
3. **Decide the HID question** and write down why.
4. **Smallest end-to-end path that does something real**, measured for latency on
   the `performance` governor. For the sibling project the equivalent step is
   what revealed its true bottleneck, and it did so two months late.
5. Only then build out.

## App backlog (user, 2026-11-24) — two apps for after the talker

Both are the user's, stated at the bench on 2026-11-24; written down here so they are not lost, not yet
designed. Each gets its own DECISIONS entry before any code.

### 1. Exchange — two units swap information, radios on only for the handshake

Turn WiFi or Bluetooth on **briefly**, handshake with the other unit, exchange the payload, turn the radio
off again. What is exchanged, and the trigger, are open (a contact card? the note just written? a library?).

- **Tension with the scale constraint above, to be resolved first:** WiFi and BLE are ruled out *for anything
  functional* because hundreds of units share one hall. A radio that is off except for a deliberate,
  seconds-long, two-party exchange is a different animal from always-on networking, but the hall is still the
  hall: pick the burst that survives it (BLE advertising + GATT at the lowest power that reaches a metre; or
  WiFi Direct with no AP), keep the radio-off state the default the device boots into, and let the exchange
  fail loudly and locally — nothing else on the device may depend on it.
- Pairing without a screen or a sighted helper: both users press the same gesture within a window, the two
  units announce each other by spoken name, both confirm. No PINs.
- Power and privacy: the radio must be *provably* off afterwards (`rfkill` state spoken on request); nothing
  is exchanged that the owner did not pick.

### 2. Note taker — fast chorded notes, several levels, encoder = document commands

A notes app on the same keys: **take notes fast**, start simple, grow in levels.

- **Level 1, letters:** the bottom (finger) keys are letters; the **two thumb buttons are shifts** that pick
  which letter a finger key means (none / left / right / both = four layers over the finger keys). The thumbs
  **by themselves** are editing keys: both thumbs = new line, etc. (full table to be decided and measured
  against the Perkins/compose gestures in `device.py` so the two modes never contradict each other).
- **Level 2, autocomplete:** word completion from what the user has typed before plus a base list; speak the
  candidate, one gesture accepts.
- **Rotary encoder = document commands:** end document, new, save, rename — in the existing menu idiom
  (rotate = open menu, press = select, timeout = nothing changed) so it costs no new gesture.
- Documents live on the device as plain text in the data dir, spoken back on request; exporting one is what
  app 1 would carry. Speech feedback per key, per word and per line follows DR-007's effect vocabulary.
- Open: whether level 1 uses the braille (Perkins) layer already in `aac/braille` for letters instead of a
  new shift scheme — the user asked for thumb-shifted finger keys; test both on the real keys for speed.

## Apps (user, 2026-11-28) — built and next

Built 2026-11-28 (DECISIONS "Apps and the encoder"): the host + **Test Hardware App** (the software as it
was) + the **Perkins** group: stock, + words (prediction spoken after every letter, right top thumb
accepts), + phrases (after an accepted word, the phrase that continues the line). The encoder speaks every
action. Not yet run on the board.

### Next: Chords (user's words at the bench, 2026-11-28 09:13, not yet designed)

- "In chords we need to go to an **order based selection** process so that a selection of **Places** only
  gives options related to places." Several apps:
  1. one conforming to **how it is now** (the library talker);
  2. one **order dependent** (category first, then only that category's options);
  3. one **based on ASL**: select words, and the words join into phrases following ASL. (Idea credited to Nova Mai.)
- "**The top thumb buttons generate and execute the current selection.**"
- "Get rid of the nice status screen we have and **show what each of the buttons are choosing**, maybe a
  **top line that tells what pressing the execute button will do**." The TFT today shows two text fields
  (`set_mode`, `set_status`) drawn by the STM32 firmware; per-button labels need a new firmware command
  (one line + a label per key position) and a reflash, so this is firmware work as well as app work.
- Open before designing: what "how it is now" keeps (held-sequence selection, release window); which
  thumb generates vs executes; where the ASL word-to-phrase rules come from (gloss order such as
  topic-comment and time-first, built into a table, or from the library); the TFT's label count and size
  on the 1.77" and 2.4" panels.

### Later: Cyberdeck (user, 2026-11-28 09:20) — a third group of apps, conference functions

- **Exchange:** devices come online briefly to exchange information with each other, e.g. contact details
  (the Exchange backlog item above: radio on only for the handshake, off by default, fails loudly).
- **Notes:** take notes efficiently in **any of the encodings** (Perkins, the chord apps) — the Note taker
  backlog item, generalised from thumb-shifted letters to whichever input app is active.
- **Maybe later:** a really basic, Gopher-like WiFi experience through a server, and an upload to that server.
  Under the scale constraint this is an optional extra that nothing else depends on, never a requirement.

### Later: computer input device (user, 2026-11-28 09:20)

"It should connect to a computer and act as an input device. Mostly about the Perkins, but if chording works
well enough it could become a more efficient input device, and an input device for differently abled people
with any configuration of inputs."

- **Re-open the HID question for the PRODUCT, not the dev bench.** The 2026-10-06 reasoning chose a companion
  board because USB device mode costs the UNO Q its USB-A side (camera, keyboard, the Ethernet dongle) and WiFi
  cannot replace that in a hall. The finished device needs none of those: as a product, **FunctionFS HID on the
  UNO Q's own USB-C** (RESULTS 2026-10-06 later: `ffs.hid0` instantiates; never bound) would make it a keyboard
  with **no added hardware**, powered by the computer, over a wired link that survives the hall.
  The hardware is final, so a companion board would now be an external dongle.
- **Measure before deciding** (board session, independent control path = WiFi on the dev SSID): finish
  `bin/hidcheck` by binding; a host sees a keyboard; Type-C role switching between "power bank" (standalone)
  and "computer" (device); whether a composite gadget (HID + serial) keeps a dev console on the same cable.

### Home and the first-run tutorial (user, 2026-12-04) — built, `docs/HOME.md`

Power-on runs a tutorial once (the ten keys by finger, the knob, voice prompts, Who I am), then lands on
**Home**: eight items on the finger keys (1 Talk, 4 Braille, 2 Phrases, 5 Notes, 3 Keyboard, 6 Exchange, 7 Help,
8 Settings); left thumb back, right thumb home; knob press reads every item with its dot. Setting `start = home |
last`. Notes, Exchange and Keyboard say "not built yet". **Exchange vs the scale constraint** is restated in
HOME.md and is still the user's call (radio, payload, filtering a hall of names).

### Who I am (user, 2026-12-03) — built; editing from a computer is "maybe later"

Settings > Who I am: name, email, a short about me (typed with Spell it), a share switch (off by default), read it
back, clear (asks first). Stored in `<data dir>/who_i_am.txt` (`aac/app/whoami.py`), one `key = value` per line, so
it is already editable by hand over SSH. **Later:** edit it from a computer over the wired USB link, without SSH:
a mass-storage or serial function in the same FunctionFS composite gadget as the HID keyboard (computer input
device, above), or a tiny form served over USB networking. The Exchange (Cyberdeck) sends only
`Profile.shared()`, which is empty unless share is on.

### Expression: how a phrase is said (2026-12-17, from T-Rex, after Christine Sun Kim's TED talk) — not built

Strength from how long the speaking thumb is held, with the knob as a tone picker to compare against. First test needs
no new hardware: the key times are already logged. Design and limits: `docs/EXPRESSION.md`. Force, posture and face go to
a separate project, `mkadie/capture_emotion` (private, created 2026-12-17). **This does not add a camera to this device.**

## Explicitly not doing yet

- No hardware purchases until 2, 4 and 6 are answered.
- No braille translation code until 3 is answered — liblouis may make it moot.
- No borrowing the gaze project's vision stack. **This device probably needs no
  camera at all**, and the sibling project's compute ceiling comes entirely from
  a face landmark model that nothing here needs.
