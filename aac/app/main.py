#!/usr/bin/env python3
"""chord_braille bring-up front end: USB keyboard in, monitor + speaker out.

    python3 aac/app/main.py [--config aac/app/configs/hs10k.json] [--window]

Keyboard (Perkins convention, home row):
    A S D F   J K L ;      = dots 7 3 2 1 | 4 5 6 8   (pinky ring middle index)
    Space or V             = left thumb      Right Alt or N = right thumb
    Up / Down              = encoder rotate  Enter           = encoder press
    F1 Test Hardware  F2 Perkins  F3 Perkins+words  F4 Perkins+phrases  F11 fullscreen   F12 screenshot   Ctrl+Q quit
    `pkill -USR1 -f aac/app/main.py` (over SSH) also saves a screenshot to
    ~/.local/share/chord_braille/shot.png, so the screen can be checked remotely.

Holding 5+ keys needs an NKRO keyboard; many cheap keyboards drop or ghost
keys past 3-6. The key tiles light up for every key the app sees: if a tile
does not light while you hold it, the keyboard is the limit, not the app.
"""
import argparse, json, os, pathlib, signal, sys, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pygame                                  # noqa: E402
from device import Device, now_ms, DATA        # noqa: E402
from speech import Speech, Player, preinit_mixer  # noqa: E402
from bridge_keys import BridgeKeys            # noqa: E402
from hidkbd import KeyboardClient             # noqa: E402
from settings import Settings, FILENAME       # noqa: E402
import panel                                  # noqa: E402
from apps import APPS                          # noqa: E402

APP_KEYS = dict(zip((pygame.K_F1, pygame.K_F2, pygame.K_F3, pygame.K_F4),
                    ("test_hardware", "perkins", "perkins_words", "perkins_phrases")))   # dev shortcuts

KEYMAP = {
    pygame.K_f: 1, pygame.K_d: 2, pygame.K_s: 3, pygame.K_j: 4, pygame.K_k: 5, pygame.K_l: 6,
    pygame.K_a: 7, pygame.K_SEMICOLON: 8,
    pygame.K_SPACE: "SL", pygame.K_v: "SL", pygame.K_RALT: "SR", pygame.K_n: "SR",
}
LETTER = {1: "F", 2: "D", 3: "S", 4: "J", 5: "K", 6: "L", 7: "A", 8: ";"}
FINGER = {1: "L index", 2: "L middle", 3: "L ring", 7: "L pinky",
          4: "R index", 5: "R middle", 6: "R ring", 8: "R pinky"}
LEFT, RIGHT = (7, 3, 2, 1), (4, 5, 6, 8)

C = {"bg": (16, 18, 22), "panel": (30, 34, 42), "text": (235, 238, 242), "dim": (130, 138, 150),
     "faint": (70, 76, 88), "path": (40, 120, 220), "held": (240, 160, 40), "reject": (200, 60, 60),
     "ok": (60, 180, 110), "warn": (230, 180, 40)}


class Fonts:
    def __init__(self, h):
        path = pygame.font.match_font("dejavusans") or None
        self.f = {n: pygame.font.Font(path, max(12, int(h * r))) for n, r in
                  (("xl", .075), ("l", .05), ("m", .034), ("s", .024), ("xs", .019))}

    def __getitem__(self, k):
        return self.f[k]


def fit(font, text, w):
    """Trim text to width w."""
    if font.size(text)[0] <= w:
        return text
    while text and font.size(text + "…")[0] > w:
        text = text[:-1]
    return text + "…"


def draw(screen, F, v, speech, player):
    W, H = screen.get_size()
    screen.fill(C["bg"])
    pad = int(W * .02)

    def txt(s, font, col, x, y, w=None, center=False):
        s = fit(F[font], s, w) if w else s
        img = F[font].render(s, True, col)
        if center:
            x -= img.get_width() // 2
        screen.blit(img, (x, y))
        return img.get_height()

    # header
    mode = {"library": v["title"], "braille": "Braille", "browse": "List", "spell": "Spell it",
            "edit": "Place new words", "home": "Home", "tutorial": "Tutorial", "chords": "Chords"}.get(v["mode"], v["mode"])
    if v.get("app", "test_hardware") != "test_hardware":
        mode = v["app_name"]
    if v.get("spell_target"):                                  # Spell it typing into Who I am
        mode = f"Who I am · {v['spell_target'][0]}: {v['spell_target'][1] or '…'}"
    txt(f"{mode}  ·  {v['nodes']} nodes" if v["mode"] == "library" else mode, "m", C["text"], pad, pad)
    sp = speech.state if speech else "no speech"
    col = {"idle": C["ok"], "synth": C["warn"], "offline": C["reject"]}.get(sp, C["dim"])
    label = f"{speech.backend} {sp}" if speech else sp
    if speech and speech.last_synth_s:
        label += f"  ({speech.last_synth_s:.2f} s)"
    if player and player.busy():
        label = "speaking  ·  " + label
    img = F["s"].render(label + f"   release {v['release_ms']} ms", True, col)
    screen.blit(img, (W - pad - img.get_width(), pad + 4))

    # compose
    y = int(H * .09)
    pygame.draw.rect(screen, C["panel"], (pad, y, W - 2 * pad, int(H * .13)), border_radius=10)
    ctext = v["compose"] or "—"
    txt(ctext, "xl", C["text"] if v["compose"] else C["faint"], pad * 2, y + int(H * .025), W - 4 * pad)
    y += int(H * .15)

    if v["menu"]:
        m = v["menu"]
        for i, (label, selected) in enumerate(m["items"]):
            col = C["text"] if selected else C["dim"]
            if selected:
                pygame.draw.rect(screen, C["path"], (pad, y - 4, W - 2 * pad, int(H * .06)), border_radius=8)
            txt(label, "l", col, pad * 2, y, W - 4 * pad)
            y += int(H * .07)
        return

    if v["mode"] == "home" and v.get("home"):
        hv = v["home"]
        txt(f"{hv['title']}: press a key · knob press reads them all", "l", C["path"], pad, y, W - 2 * pad)
        kids = {k: {"label": label} for k, label in hv["items"].items()}
    elif v["mode"] == "tutorial" and v.get("tutorial"):
        tv = v["tutorial"]
        txt(f"Tutorial {tv['step']}/{tv['of']}", "l", C["path"], pad, y, W - 2 * pad)
        txt(tv["text"], "m", C["text"], pad, y + int(H * .06), W - 2 * pad)
        kids = {tv["want"]: {"label": "press me"}} if tv["want"] in LEFT + RIGHT else {}
    elif v["mode"] == "braille" and v["braille"]:
        b = v["braille"]
        txt("".join(b["cells"]) or "⠀", "l", C["text"], pad, y, W - 2 * pad)
        txt(b["text"] or "dots 1-6 · thumb = space · 7 backspace · 8 enter · thumb+letter = command",
            "m", C["path"] if b["text"] else C["dim"], pad, y + int(H * .075), W - 2 * pad)
        kids = {}
    elif v["mode"] == "spell" and v["spell"]:
        sv = v["spell"]
        head = sv["pattern"] or "tap a key per letter · hold a key to pick one letter"
        txt(head, "l", C["path"] if sv["pattern"] else C["dim"], pad, y, W - 2 * pad)
        if sv["mode"] == "choose":
            line = f"choose a word (page {sv['page'] + 1}): press its key"
        else:
            line = "   ".join(sv["cands"]) or ("no words: hold keys to spell letters" if sv["pattern"] else "")
        txt(line, "m", C["text"], pad, y + int(H * .06), W - 2 * pad)
        kids = {}
        for k, (top, bottom, live) in sv["labels"].items():
            kids[k] = {"label": f"{top} · {bottom}" if bottom else top, "live": live}
    elif v["mode"] == "edit":
        crumbs = " › ".join(v["crumbs"]) if v["crumbs"] else f"place “{v['edit']}”: hold keys to its category, release"
        txt(crumbs, "l", C["path"] if v["crumbs"] else C["warn"], pad, y, W - 2 * pad)
        kids = v["children"]
    elif v["mode"] == "chords":                       # Chords ordered: the tiles show what each finger picks
        c = v["chords"]
        crumbs = " › ".join([c["tree"]] + c["path"]) + (f"   ·   {c['sentence']}" if c["sentence"] else "")
        txt(crumbs, "l", C["path"], pad, y, W - 2 * pad)
        txt("finger = pick · right thumb = execute · left thumb = generate · left thumb + 7 = up", "s", C["dim"],
            pad, y + int(H * .06))
        kids = {i + 1: {"label": name} for i, name in enumerate(c["choices"])}
    elif v["mode"] == "browse":
        crumbs = "list: block keys 1 4 2 5 3 6 · 7 back · left thumb closes"
        txt(crumbs, "m", C["dim"], pad, y)
        kids = {k: {"label": label} for k, label, _ in v["browse"]}
    else:
        crumbs = " › ".join(v["crumbs"]) if v["crumbs"] else "hold keys in order · release to choose"
        txt(crumbs, "l", C["path"] if v["crumbs"] else C["dim"], pad, y, W - 2 * pad)
        here = v["here"]
        if here:
            txt(f"release → “{here.get('say') or here['label']}”", "s", C["dim"], pad, y + int(H * .06))
        kids = v["children"]
    y = int(H * .40)

    # key tiles: left hand | right hand
    gap = int(W * .012)
    tw = (W - 2 * pad - 9 * gap) // 8
    th = int(H * .30)
    for i, k in enumerate(LEFT + RIGHT):
        x = pad + i * (tw + gap) + (gap * 2 if i >= 4 else 0)
        node = kids.get(k)
        in_path = k in v["path"]
        if in_path:                                # show what this held key chose
            i_p = v["path"].index(k)
            node = {"label": v["crumbs"][i_p]} if i_p < len(v["crumbs"]) else None
        if v["pending"] and v["mode"] == "library":
            node = {"label": {1: "Say", 4: "Save", 2: "Both"}[k]} if k in (1, 4, 2) else None
        if k in v["rejected"]:
            bg = C["reject"]
        elif in_path:
            bg = C["path"]
        elif k in v["down"]:
            bg = C["held"]
        else:
            bg = C["panel"]
        pygame.draw.rect(screen, bg, (x, y, tw, th), border_radius=10)
        txt(f"{k}  [{LETTER[k]}]", "s", C["dim"] if bg == C["panel"] else C["text"], x + 8, y + 6)
        if node:
            words = node["label"].split()
            lines, cur = [], ""
            for wd in words:                       # wrap into the tile
                t = (cur + " " + wd).strip()
                if F["m"].size(t)[0] > tw - 12 and cur:
                    lines.append(cur); cur = wd
                else:
                    cur = t
            lines.append(cur)
            for j, ln in enumerate(lines[:4]):
                txt(ln, "m", C["text"], x + tw // 2, y + int(th * .25) + j * int(H * .045), tw - 10, center=True)
        txt(FINGER[k], "xs", C["faint"] if bg == C["panel"] else C["text"], x + tw // 2, y + th - int(H * .035), center=True)

    # thumbs
    y += th + gap
    tr = f"SR right thumb  [R-Alt]  accept: {v['prompt']}" if v.get("prompt") else "SR right thumb  [R-Alt]  space"
    labels = ((("SL", "SL left thumb  [Space]  space"), ("SR", tr))
              if v["mode"] == "braille" else
              tuple((k, f"{k} {'left' if k == 'SL' else 'right'} thumb  [{'Space' if k == 'SL' else 'R-Alt'}]  "
                        + v["spell"]["thumbs"][k] + ("   · both: cancel" if k == "SL" else ""))
                    for k in ("SL", "SR"))
              if v["mode"] == "spell" and v["spell"] else
              (("SL", "SL left thumb  [Space]  done"), ("SR", "SR right thumb  [R-Alt]  skip  · both: drop word"))
              if v["mode"] == "edit" else
              (("SL", "SL left thumb  [Space]  back"), ("SR", "SR right thumb  [R-Alt]  home"))
              if v["mode"] == "home" else
              (("SL", "SL left thumb  [Space]"), ("SR", "SR right thumb  [R-Alt]"))
              if v["mode"] == "tutorial" else
              (("SL", "SL left thumb  [Space]  tap ⌫ · + key: list"),
               ("SR", "SR right thumb  [R-Alt]  tap say · + key: device")))
    for i, (k, lab) in enumerate(labels):
        x = pad + i * (W - 2 * pad) // 2
        bg = C["held"] if k in v["down"] else C["panel"]
        pygame.draw.rect(screen, bg, (x, y, (W - 2 * pad) // 2 - gap, int(H * .07)), border_radius=10)
        txt(lab, "s", C["text"], x + 12, y + int(H * .02))

    # footer
    y = H - pad - int(H * .08)
    txt(v["status"] or "", "m", C["warn"], pad, y, W - 2 * pad)
    txt(f"said: {v['last']}" if v["last"] else "", "s", C["dim"], pad, y + int(H * .045), W - 2 * pad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "configs" / "hs10k.json"))
    ap.add_argument("--window", action="store_true", help="windowed 1280x720 instead of fullscreen")
    ap.add_argument("--no-speech", action="store_true")
    ap.add_argument("--no-bridge", action="store_true", help="do not listen for the STM32 relay (app/chord-braille)")
    ap.add_argument("--script", help="replay a key script (testing): lines 't_ms key 0|1' or 'shot file'")
    a = ap.parse_args()
    cfg = json.loads(pathlib.Path(a.config).read_text())

    preinit_mixer()                                         # 2048-frame period: see speech.AUDIO_BUFFER (clicks at 512)
    pygame.init()
    pygame.key.set_repeat()                                   # no autorepeat: a held key is one event
    flags = 0 if (a.window or a.script) else pygame.FULLSCREEN
    screen = pygame.display.set_mode((1280, 720) if flags == 0 else (0, 0), flags)
    pygame.display.set_caption("chord_braille")
    F = Fonts(screen.get_height())

    speech = None if a.no_speech else Speech(voice=cfg.get("voice", "en_US-lessac-medium"))
    player = Player()
    settings = Settings(DATA / FILENAME)                      # volume + screen, one file (config_chord.txt)
    params = player.set_level(settings.volume)
    print(f"settings: {settings.path} volume={settings.volume} display={settings.display or 'auto'} sleep_min={settings.sleep_min} "
          f"first_run={settings.first_run} -> eq={params['eq']} limiter={params['limiter_db']} "
          f"atten={params['atten_db']} player_volume={params['player_volume']}", flush=True)
    announce = settings.first_run                             # "start with volume 90 and let hear it"
    if settings.first_run:
        settings.save()
    dev = Device(cfg, speech=speech, settings=settings)
    dev.boot()                                                # first power-on: tutorial; then Home (docs/HOME.md)
    dev.player = player
    dev.keyboard = KeyboardClient()                           # USB keyboard daemon (hidkbd.py): typed only when the setting is on
    kb = dev.keyboard.status() if settings.keyboard else None
    print(f"keyboard: setting {'on' if settings.keyboard else 'off'}"
          + (f", daemon {'enabled (computer listening)' if kb and kb.get('enabled') else 'present, no computer' if kb else 'not answering'}"
             if settings.keyboard else ""), flush=True)
    if speech:
        name = speech.server_ok()
        dev.status = f"Piper voice {name}" if name else "Piper server not reachable — espeak-ng fallback"

    bridge = None
    if not a.no_bridge:
        try:
            bridge = BridgeKeys()
        except OSError as e:                                  # port taken: keyboard only
            print(f"bridge relay port busy ({e}); USB keyboard only")
    greeted = False                                           # status pushed to the TFT since the last boot/link
    tft = {"mode": None, "status": None, "screen": None}      # what the MCU shows now (None = unknown)
    import screen as screen_mod                               # 0.4.0 firmware: the app lays the screen out (screen.py)

    def push_tft(mode, status):
        """set_mode / set_status only when the text changed (the TFT redraw is the slow part)."""
        if bridge is None:
            return
        if mode != tft["mode"] and bridge.send("set_mode", mode):
            tft["mode"] = mode
        if status != tft["status"] and bridge.send("set_status", status):
            tft["status"] = status

    def push_screen():
        """The whole screen for 0.4.0+ firmware, only when it changed; older firmware ignores the command."""
        if bridge is None:
            return
        try:
            s = screen_mod.encode(screen_mod.layout(screen_mod.fields(dev), *screen_mod.panel_size(settings.display)))
        except Exception as e:                                # a layout bug must not stop the device
            print(f"screen: {e!r}", flush=True); return
        if s != tft["screen"] and all([bridge.send("screen", part) for part in screen_mod.parts(s)]):
            tft["screen"] = s

    rest = {"until": None, "filled": False}                  # ribbon panel: lit black fill until `until`, then dark

    def panel_sleep(on):
        """device.py idle timer (settings sleep_min, menu item Sleep). Module: asleep = DISPOFF + SLPIN + backlight
        off, through the firmware's raw tft_cmd. Ribbon panel (panel.is_ribbon): first the REST, a lit black fill
        for panel.REST_S (the measured rejuvenation, 2026-12-01), then the same dark sleep from the loop below.
        Awake = backlight on, SLPOUT, the datasheet's 120 ms, DISPON, a redraw if the fill wiped the frame, then
        the texts are pushed again."""
        if bridge is None:
            return
        if on:
            phase = panel.sleep(bridge, ribbon=panel.is_ribbon(settings.display))
            rest["filled"] = phase == "rest"
            rest["until"] = now_ms() + int(panel.REST_S * 1000) if phase == "rest" else None
            print(f"panel: {phase} (sleep_min={settings.sleep_min}, display={settings.display or 'auto'})", flush=True)
        else:
            panel.wake(bridge, redraw=rest["filled"])
            rest["until"] = None; rest["filled"] = False
            tft["mode"] = tft["status"] = tft["screen"] = None
            print(f"panel: awake (sleep_min={settings.sleep_min})", flush=True)
    dev.hooks["sleep"] = panel_sleep
    if announce and not bridge and speech:                    # desktop run: say it now; on the device, at the first link
        speech.say(f"Volume {settings.volume}"); announce = False

    shot = {"req": False}
    signal.signal(signal.SIGUSR1, lambda *_: shot.update(req=True))
    script = []
    if a.script:
        for ln in pathlib.Path(a.script).read_text().splitlines():
            if ln.strip() and not ln.startswith("#"):
                script.append(ln.split())
    t_start = now_ms()
    dirty, last_draw = True, 0
    while True:
        evs = pygame.event.get() if a.script else [pygame.event.wait(5)]
        for e in evs:
            if e.type == pygame.NOEVENT:
                continue
            dirty = True
            if e.type == pygame.QUIT:
                return
            if e.type in (pygame.KEYDOWN, pygame.KEYUP):
                down = e.type == pygame.KEYDOWN
                if down and e.key == pygame.K_q and e.mod & pygame.KMOD_CTRL:
                    return
                if down and e.key == pygame.K_F12:
                    shot["req"] = True; continue
                if down and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen(); continue
                if down and e.key in APP_KEYS:                # F1..F4: switch app (same as the encoder's Apps menu)
                    dev.switch_app(APP_KEYS[e.key]); continue
                if down and e.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_RETURN, pygame.K_KP_ENTER):
                    dev.encoder({pygame.K_UP: "ENC_UP", pygame.K_DOWN: "ENC_DOWN"}.get(e.key, "ENC_PRESS"))
                    continue
                k = KEYMAP.get(e.key)
                if k is not None:
                    dev.key(k, down)
        if script:                                            # replay with scripted timestamps
            t = now_ms() - t_start
            while script and int(script[0][0]) <= t:
                row = script.pop(0)
                if row[1] == "shot":
                    draw(screen, F, dev.view(), speech, player); pygame.image.save(screen, row[2])
                elif row[1] == "quit":
                    return
                elif row[1].startswith("ENC"):
                    dev.encoder(row[1])
                else:
                    k = row[1] if row[1] in ("SL", "SR") else int(row[1])
                    dev.key(k, row[2] == "1", t_start + int(row[0]))
                dirty = True
            time.sleep(0.002)
        if bridge:                                            # STM32 keys, MCU timestamps
            events = bridge.poll()
            if bridge.relinked():                             # relay restarted (every reflash): MCU state is unknown again
                greeted = False
                tft["screen"] = None
            for kind, payload, t in events:
                if kind == "key":
                    dev.key(payload["k"], payload["pressed"], t)
                elif kind == "encoder":
                    dev.encoder(payload["what"], t)
                elif kind == "boot":
                    dev.wake(t)                               # the MCU re-inited the panel: awake, timer restarts
                    greeted = False                           # the TFT was redrawn blank
                    tft["mode"] = tft["status"] = tft["screen"] = None
                if not greeted and kind in ("boot", "hello", "key"):
                    if settings.display:                      # persisted screen choice: re-init the panel first (it redraws)
                        bridge.send("set_display", settings.display)
                        tft["mode"] = tft["status"] = tft["screen"] = None
                    panel.wake(bridge, redraw=not settings.display)   # asleep or mid-rest when this process started; redraw unless set_display just did
                    dev.wake(t)                               # (service restart / relay return): lit from here, timer restarts
                    greeted = bridge.send("set_status", "Speech ready" if speech else "Speech: off")
                    bridge.send("amp_enable", bool(speech))         # PAM8302A out of shutdown only when something will speak
                    if greeted:                                      # the boot-timing mark: from here the device can speak
                        tft["status"] = "Speech ready" if speech else "Speech: off"
                        print(f"bridge: linked, status pushed, amp {'on' if speech else 'off'} (mixer {'ok' if player.mixer else 'MISSING'}, volume {settings.volume}{', display ' + settings.display if settings.display else ''})", flush=True)
                        if announce and speech:
                            speech.say(f"Volume {settings.volume}"); announce = False
                dirty = True
            if greeted:                                       # mirror the menu on the MCU's TFT, restore the idle text after
                mt = dev.menu_text()
                if mt:
                    push_tft(*mt)
                else:
                    mode, status = dev.tft_idle()            # the active app's name and line (apps.py)
                    push_tft(mode, status or ("Speech ready" if speech else "Speech: off"))
                if rest["until"] is None and not rest["filled"]:
                    push_screen()
        dev.tick()
        if rest["until"] is not None and now_ms() >= rest["until"] and bridge is not None:
            panel.dark(bridge); rest["until"] = None          # the ribbon panel's rest is over: dark sleep
            print(f"panel: dark after {panel.REST_S / 60:.0f} min of lit black", flush=True)
        if speech:
            while not speech.ready.empty():
                path, text = speech.ready.get_nowait()
                player.play(path); dirty = True
        t = now_ms()
        if (dirty or t - last_draw > 250) and t - last_draw > 16:
            draw(screen, F, dev.view(), speech, player)
            pygame.display.flip()
            dirty, last_draw = False, t
        if shot["req"]:
            shot["req"] = False
            pygame.image.save(screen, str(DATA / "shot.png"))


if __name__ == "__main__":
    main()
