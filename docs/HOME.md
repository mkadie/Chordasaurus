# Home, the first-run tutorial, and what power-on shows

T-Rex, 2026-12-04:

> "I think we want the device to start with a tutorial and enter your name and optional information.
> Maybe then go to a configuration screen, maybe not. If we are in visually impaired pressing the rotary
> encoder will cause the menu items to be read aloud with their corresponding buttons (based on the
> Braille). I think we go to a menu page first, maybe it remembers between power cycles? We have 8 or 10
> menu items with 8 the two thumbs can be a back and home."

Built 2026-12-04 on branch `spell-it` (`aac/app/apps.py` HomeApp, TutorialApp, TalkApp, PhrasesApp;
`Device.boot`, `go_home`, `open_settings`; `tests/test_home.py`). **Not yet run on the board.**

## Power-on

| state | what power-on shows |
|---|---|
| first power-on (`tutorial = due` in `config_chord.txt`) | the tutorial, then Home |
| after that, `start = home` (default) | Home |
| `start = last` (Settings > Start on) | the app in use at power-off, silently restored, its name spoken |

**Answer to "maybe it remembers between power cycles?":** both, as a setting. The default is Home. A
predictable start matters for a user who cannot see the screen: Home announces itself, and its items are
always on the same keys. Someone who uses one app all day can switch to `start = last`.

Home and the tutorial are never stored as "the last app", so `start = last` always resumes a real app.

## The tutorial (first power-on; again from Home > Help > Tutorial)

1. **The ten keys, one at a time:** dots 1 2 3 7 (left index to little finger), 4 5 6 8 (right), left
   thumb, right thumb. Each prompt names the key and the finger. **A wrong key is named, with its finger,
   and the prompt repeats.** That is how someone learns the layout by touch.
2. **The knob.** "Press the knob." On Home a press reads every item and its key; anywhere else it opens the
   menu.
3. **Voice prompts.** Left thumb keeps them on (the default); right thumb turns them off, so the screen
   carries them.
4. **Who I am:**
   - **name** with Spell it, left thumb to skip;
   - **email** and **about me** optional (right thumb yes, left skip);
   - **share** asked only if a name was entered.
5. **Home**, with its items read out. `tutorial = done` is written, so it runs once.

**"Maybe then go to a configuration screen, maybe not":** not a separate screen. The one setting a new
user must decide on (voice prompts) is a tutorial step; everything else has a sensible default and lives
in Home > Settings.

## Home

**One item per finger key.** The most used items go on the strongest fingers, in the order
1 4 2 5 3 6 7 8 (index, middle, ring, little; left and right alternating, as everywhere else on the device).

| key | finger | item | what it does |
|---|---|---|---|
| 1 | left index | **Talk** | Default chording: the word tree (7 categories + Spell it, `aac/library/LIBRARY.md`) |
| 4 | right index | **Braille** | Perkins. A page: plain braille / with word suggestions / with phrase suggestions |
| 2 | left middle | **Phrases** | whole sentences spoken at once (the Core phrases tree: Yes, No, Help, Wants…) |
| 5 | right middle | **Notes** | *not built*: says so and what is planned (PLAN "Note taker") |
| 3 | left ring | **Keyboard** | a page: Perkins / Chords / Spell it layout. *Layouts not built*: the choice is stored; the USB keyboard itself is Settings > Keyboard |
| 6 | right ring | **Exchange** | *not built*: says so and what is planned (below) |
| 7 | left little | **Help** | a page: Tutorial / Which finger is which key |
| 8 | right little | **Settings** | the knob menu, opened on its Settings list (volume, sleep, screen, voice prompts, start on, word tree, Who I am) |

**Controls:**
- **A key, on release, one at a time:** opens the item. Two keys together say "One key at a time".
- **Left thumb, back:**
  - on a page, back to the top;
  - on the top, back to the app you came from.
- **Right thumb, home:**
  - on a page, back to the top;
  - on the top, read every item again.
- **Knob press:** read every item with its key, in dot order ("Home. dot 1, Talk. dot 2, Phrases. …").
  This is heard even with voice prompts off, because the user asked for it.
- **Knob turn:** step through the items one at a time ("dot 4, Braille").
- **From anywhere:** the knob menu's first item is **Home**, so press, press is Home.

**Visually impaired mode on:** entering Home or a page reads every item with its key. **Off:** only the
page name is spoken, and the screen shows the items on the key tiles.

### Why these eight, and in this order

The user named four: **Keyboard** (USB keyboard mode, choosing chords or Perkins), **Exchange**,
**Braille** (Perkins, "pretty much straight Perkins with autocomplete option and voice prompting"), and
**Talk** (default chording).

The other four were chosen by one test: **would a new user know what the word means without
explanation?** Each label is a single everyday word, and none of them is device jargon.
- **Phrases:** the quickest way to say something common, and where Help and Pain live as sentences.
- **Notes:** already planned (PLAN "Note taker", "Cyberdeck").
- **Help:** the tutorial again, and which finger is which key. It must be findable by someone who is lost.
- **Settings:** everyone expects it, and it is where Who I am lives.

**Order:**
- **Talk on the strongest finger:** it is the device's main purpose.
- **Braille next:** it is the fast path for braille users.
- **Phrases and Notes on the middles.**
- **Help and Settings on the little fingers:** rare, but always in the same place.

**Not on Home:** Spell it (it is key 8 inside Talk, one press away), Math and the event booth list (lists
inside Talk), and the developer apps (Test Hardware; reached through the knob menu's Apps list).

## Exchange and the scale constraint: read before building it

CLAUDE.md rules out WiFi and BLE "for anything functional", because hundreds of units share one hall. PLAN
"App backlog → Exchange" already sets the line for this feature:
- **the radio is off by default** and on only for a deliberate, seconds-long exchange between two people;
- **it fails loudly and locally**, and nothing else depends on it;
- **pairing is by spoken names and both people agreeing**, with no PINs.

That matches T-Rex's description: both people open Exchange, each hears or sees the list of nearby names,
each selects the other, both agree, and several requests are handled one at a time.

**Open, and the user's call:**
1. **Radio:** BLE advertising carrying the name, then a short GATT exchange, or WiFi Direct with no access
   point. BLE advertising at the lowest power that reaches about a metre is the gentlest on a full hall.
2. **What is sent:** `Profile.shared()` (name, plus email and about me only if the owner turned share on),
   and nothing else.
3. **A list of hundreds of names in a hall:** filter by signal strength, so only units within a metre or
   two are listed.

## Keyboard (USB HID)

**The USB keyboard is built on `main`** (merged into this branch 2026-12-04; RESULTS 2026-12-02/03, `hidkbd.py`):
Settings > Keyboard on/off (`keyboard = on | off`, `keyboard_send = select | immediate`) types the composed
line into the computer on the USB-C cable. **The layouts on Home > Keyboard are not built:** the page stores
the choice as `layout = perkins | chords | spell` (it was `keyboard =` on this branch; renamed at the merge,
because `keyboard` is the on/off setting already on units) and says how to turn the USB keyboard on.

## Open points

- **The TFT shows only the first few letters of each item** in its 21-character status line. Per-key
  labels need the firmware command already planned for Spell it (PLAN "Chords": a label per key position).
- **Braille page:** whether "Braille" should remember the last variant and open it directly, skipping
  the page.
- **Tutorial pacing on the board:** whether a blind first-time user can follow the Spell it explanation
  for their name in one go, or whether it needs its own short practice step. This needs a person.
