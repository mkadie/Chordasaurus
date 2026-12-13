// chord_braille STM32 firmware, stage 1 (2026-11-16): keys with timestamps, encoder,
// haptic click, TFT boot/status screen from power-on. 0.1.4: panel init at the slow bus
// setting (cold-boot blank screen, RESULTS 2026-11-18 14:50), drawing at full speed.
// 0.2.0 (2026-11-19): Bridge.begin() runs on its own Zephyr thread after Linux is ready, so the
// sketch can be flashed in "Immediate" startup mode (keys, screen, haptics from ~1 s after power)
// without the loop blocking on the handshake (RouterBridge 0.4.4 result() has no timeout; a
// $/reset sent before arduino-router has the UART open is lost, and begin() would hang forever).
// 0.2.1: the thread waits for the MPU-ready line (PG13, see linux_ready_begin) with a 45 s safety
// timeout, instead of a fixed 30 s. 0.3.0 (2026-11-21, device 2): ST7735 128x160 module on the
// ALI_TOUCHSCREEN header (st7789.h), chosen at build time (tools/fw/build.sh TFT=st7735), and a
// compact screen layout picked at runtime from the panel height. 0.3.1 (2026-11-22): Bridge handlers
// no longer touch the screen or its strings — they run on the RouterBridge update thread, not in
// loop() (see the handler block), which garbled / skipped redraws while the encoder menu sent a
// set_mode per detent. 0.3.2 (2026-11-23): the Bridge handshake is guarded — MEASURED on two cold
// boots (RESULTS 2026-11-22 23:40, 00:05) that arduino-router raises the MPU-ready line in the same
// second it opens the UART, the MCU answered within 20 ms, $/reset was lost and Bridge.begin() (no
// timeout in RouterBridge 0.4.4) hung for the whole boot: no binds, no notifies, a device that looks
// dead with a perfect boot screen. Now: a settle delay after the line rises, and a watchdog that resets
// the MCU if the Bridge is not up HANDSHAKE_TIMEOUT_MS after the handshake started. Built by
// tools/fw/build.sh, flashed by bin/flash-immediate. 0.3.3: screens default to the 180-degree orientation
// (st7789.h TFT_FLIP_DEFAULT; the cases mount the panel upside down). See
// ../README.md and docs/BRINGUP-BOARDS.md. Pins come ONLY from pins.h (generated from
// hw/pinmap.csv, which is extracted from the as-built schematics).
//
// Bridge contract (python/main.py mirrors it):
//   notify "key"        (set:int 0=top 1=bottom, dot:int 1-8 9=SL 10=SR, pressed:bool, t_ms:int)
//   notify "encoder"    (steps:int, t_ms:int)
//   notify "encoder_sw" (pressed:bool, t_ms:int)
//   notify "boot"       (t_ms:int, haptics_present:bool)
//   notify "screen"     (part:str)   0.4.0: x\x1fy\x1fscale\x1fcolour\x1ftext records joined by \x1e, sent in
//                                    parts of <= 160 bytes led by A (all) / S (start) / C (more) / E (end) (screen.py)
//   provide "set_status"(text)  "set_mode"(text)  "haptic"(effect)  "haptic_autocal"()
//           "backlight"(on)  "flip"(on)  "bottom_enable"(on)  "amp_enable"(on)  "get_uptime"() -> t_ms  "get_version"() -> "0.2.0"
//           "get_info"() -> "fw=0.1.2 display=<init in use> init=.. detected=.. id_ili=.. id_ili_direct=.. id_st=.. haptics=<0|1> clear_ms=N"
//           "set_display"("ILI9341"|"ST7789"|"ST7735"|"ST7735G"|"ST7735B")  re-init the panel as that controller (bench override, no reflash; G/B = green/black tab)
//           "tft_cmd"("23" | "36 C0" ...)  raw controller command, hex bytes (bench: ALLPON proves the data path)
//           "tft_slow"(n)  settle loops per clock edge, 0 = full speed (bench: is a blank panel a timing problem?)
#include <Arduino_RouterBridge.h>
#include <stm32u5xx.h>
#include <zephyr/kernel.h>
#include "pins.h"
#include "keys.h"
#include "encoder.h"
#include "drv2605.h"
#include "st7789.h"
#include "screen_items.h"                        // 0.4.0: the "screen" command's item list

#define FW_VERSION "0.4.0"      // 0.4.0: "screen" command, the app draws the screen (no debug lines);      // 0.3.9: top sides swapped (measured); 0.3.8: bottom sides swapped (measured); 0.3.7: bottom keys as seen from above, thumbs SL/SR

// ---- Bridge on its own thread (0.2.0) ----
// Safety net if the MPU-ready line never rises. It must be LONGER than any Linux boot: MEASURED 2026-11-22
// 23:19 (RESULTS), a cold power cycle of UNO Q 2 brought arduino-router up ~50 s after power; the 45 s net
// fired first, Bridge.begin() sent $/reset before the router had the UART open, and begin() hung for ever
// (no binds, no screen updates, "method not available" for the rest of the boot). 0.3.1: 120 s.
#ifndef LINUX_READY_FALLBACK_MS
#define LINUX_READY_FALLBACK_MS 120000UL
#endif
static atomic_t bridge_up = ATOMIC_INIT(0);
#ifndef LINUX_READY_SETTLE_MS
#define LINUX_READY_SETTLE_MS 12000UL       // after the line rises. MEASURED 2026-11-23 (RESULTS 00:05-00:30): every
                                            // cold boot that handshook within ~2 s of the router opening the UART (line at
                                            // 7-8 s after kernel start) died: the router logged a burst of undecodable
                                            // packets at that instant and Bridge.begin() never returned. Every boot that
                                            // handshook at ~23 s (0.2.1/0.3.0) worked. 12 s puts it back there.
#endif
#ifndef HANDSHAKE_TIMEOUT_MS
#define HANDSHAKE_TIMEOUT_MS 30000UL        // begin()+binds normally take < 3 s; past this the handshake is lost
#endif
// The watchdog itself runs in loop() (the precompiled core exports neither k_timer nor sys_reboot to
// the sketch): hs_started_ms is stamped by the Bridge thread just before begin(); loop() resets the MCU
// through NVIC_SystemReset() if bridge_up is still 0 HANDSHAKE_TIMEOUT_MS later. After the reset the
// line is already high, so the retry handshakes within a second.
static volatile uint32_t hs_started_ms = 0;
static uint32_t t_bridge_ms = 0;                  // millis() when the handshake completed (0 = not yet)
K_THREAD_STACK_DEFINE(bridge_stack, 8192);
static struct k_thread bridge_thread_data;
static inline bool bridge_ready() { return atomic_get(&bridge_up) != 0; }
#define BNOTIFY(...) do { if (bridge_ready()) Bridge.notify(__VA_ARGS__); } while (0)
// The MPU tells the MCU it is ready on STM32 pin PG13: net MCU_SPI3_RDY = QRB2210 GPIO_70 (UNO Q
// schematic ABX00162 p.25), raised by arduino-router.service ("--after-ready gpioset -c
// /dev/gpiochip1 70=1"), and the same line the stock loader polls as control-gpios[0]
// (zephyr,user node, loader DTS; input with pull-down). Not a pin of OUR board, so not in pins.h.
static const uint32_t LINUX_READY_PIN = 13;            // PG13
static bool linux_ready_by_gpio = false;
static void linux_ready_begin() {
  RCC->AHB2ENR1 |= RCC_AHB2ENR1_GPIOGEN;
  GPIOG->MODER &= ~(3u << (LINUX_READY_PIN * 2));                                   // input
  GPIOG->PUPDR = (GPIOG->PUPDR & ~(3u << (LINUX_READY_PIN * 2))) | (2u << (LINUX_READY_PIN * 2));   // pull-down
}
static bool linux_ready() {
  if (GPIOG->IDR & (1u << LINUX_READY_PIN)) { linux_ready_by_gpio = true; return true; }
  return millis() >= LINUX_READY_FALLBACK_MS;          // safety net if the line never rises
}

// ---- status screen state: owned by loop() (0.3.1); Bridge handlers only file requests, below ----
#define TEXT_MAX 40                              // the widest field shows 21 glyphs; draw_text clips at W anyway
static char mode_text[TEXT_MAX] = "Perkins";
static char status_text[TEXT_MAX] = "Speech: starting...";
static char last_event[TEXT_MAX] = "";
static bool haptics_ok = false;
static bool bottom_on = true;
static bool dirty = true;
static uint16_t shown_mask = 0xFFFF;
static uint32_t clear_ms = 0;        // one full-panel clear through the bit-banged bus (240x320 or 128x160)

// Two layouts, picked from the panel the init chose: the 240x320 one (FPC panel, device 1) and a
// compact one for the 128x160 ST7735 module (device 2). Glyphs are 6s x 7s px (5x7 + 1 gap).
static inline bool small_panel() { return st7789::H < 200; }

static const uint16_t BG = st7789::rgb(16, 18, 22);
static const uint16_t FG = st7789::rgb(235, 238, 242);
static const uint16_t DIM = st7789::rgb(165, 172, 185);   // 0.4.0: brighter (small text under the case window)
static const uint16_t ACCENT = st7789::rgb(40, 120, 220);
static const uint16_t HELD = st7789::rgb(240, 160, 40);
static const uint16_t KEYC = st7789::rgb(180, 210, 255);

// ---- 0.4.0 screen: the app (aac/app/screen.py) lays the screen out and sends positioned text items; this
// draws them and nothing else (T-Rex 2026-12-10: no device / debug information on the screen). Until the
// first "screen" arrives the boot screen below shows life. Only items that changed are erased and drawn.
static Scr scr_a, scr_b;
static Scr *scr_shown = &scr_a, *scr_next = &scr_b;
static bool screen_mode = false, scr_full = false;   // scr_full: the panel was cleared, draw every item
static uint16_t scr_colour(char c) {
  switch (c) { case 'd': return DIM; case 'a': return ACCENT; case 'h': return HELD; case 'k': return KEYC; default: return FG; }
}
// "x\x1fy\x1fs\x1fc\x1ftext" records joined by \x1e -> s (text stays in s->text, NUL-terminated per item)
static void scr_parse(const char *src, Scr *s) {
  s->n = 0; size_t o = 0; const char *p = src;
  while (*p && s->n < SCR_MAX) {
    const char *end = strchr(p, '\x1e'); if (!end) end = p + strlen(p);
    long v[3] = {0, 0, 1}; const char *q = p; int f = 0; char c = 'f';
    while (f < 4 && q < end) {                         // x, y, scale, colour
      const char *sep = (const char *)memchr(q, '\x1f', end - q); if (!sep) break;
      if (f < 3) v[f] = strtol(q, nullptr, 10); else c = *q;
      f++; q = sep + 1;
    }
    if (f == 4) {
      size_t len = end - q; if (o + len + 1 > SCR_BUF) break;
      memcpy(s->text + o, q, len); s->text[o + len] = 0;
      ScrItem &it = s->it[s->n++];
      it.x = (int16_t)v[0]; it.y = (int16_t)v[1]; it.s = (uint8_t)(v[2] < 1 ? 1 : v[2] > 4 ? 4 : v[2]); it.c = c;
      it.off = (uint16_t)o; it.len = (uint16_t)len; o += len + 1;
    }
    p = *end ? end + 1 : end;
  }
}
static bool scr_same(const Scr *a, const ScrItem &x, const Scr *b, const ScrItem &y) {
  return x.x == y.x && x.y == y.y && x.s == y.s && x.c == y.c && x.len == y.len && !memcmp(a->text + x.off, b->text + y.off, x.len);
}
static bool scr_hit(const ScrItem &a, const ScrItem &b) {   // bounding boxes overlap
  const int aw = a.len * 6 * a.s, ah = 7 * a.s, bw = b.len * 6 * b.s, bh = 7 * b.s;
  return a.x < b.x + bw && b.x < a.x + aw && a.y < b.y + bh && b.y < a.y + ah;
}
static void scr_show() {                              // scr_next -> panel, then it becomes scr_shown
  static bool keep_old[SCR_MAX], draw_new[SCR_MAX];
  Scr *o = scr_shown, *nw = scr_next;
  for (int i = 0; i < o->n; i++) { keep_old[i] = false; if (!scr_full) for (int j = 0; j < nw->n; j++) if (scr_same(o, o->it[i], nw, nw->it[j])) { keep_old[i] = true; break; } }
  for (int j = 0; j < nw->n; j++) {
    draw_new[j] = true;
    if (!scr_full) for (int i = 0; i < o->n; i++) if (keep_old[i] && scr_same(o, o->it[i], nw, nw->it[j])) { draw_new[j] = false; break; }
  }
  if (!scr_full) for (int i = 0; i < o->n; i++) if (!keep_old[i]) {
    const ScrItem &it = o->it[i];
    const int ew = min((int)(it.len * 6 * it.s), (int)st7789::W - it.x), eh = min(7 * (int)it.s, (int)st7789::H - it.y);
    if (it.x >= 0 && it.y >= 0) st7789::fill_rect(it.x, it.y, ew, eh, BG);   // clipped: the driver does not clip
    for (int j = 0; j < nw->n; j++) if (!draw_new[j] && scr_hit(it, nw->it[j])) draw_new[j] = true;   // repaint what the erase touched
  }
  for (int j = 0; j < nw->n; j++) if (draw_new[j]) {
    const ScrItem &it = nw->it[j];
    st7789::draw_text(it.x, it.y, nw->text + it.off, it.s, scr_colour(it.c), BG);
  }
  scr_shown = nw; scr_next = o; scr_full = false;
}

static void draw_static() {
  if (screen_mode) {                                  // a redraw (flip, set_display, wake after a fill): every item again
    st7789::clear(BG);
    for (int j = 0; j < scr_shown->n; j++) { const ScrItem &it = scr_shown->it[j];
      st7789::draw_text(it.x, it.y, scr_shown->text + it.off, it.s, scr_colour(it.c), BG); }
    scr_full = false; return;
  }
  const uint32_t t0 = millis();
  st7789::clear(BG);
  clear_ms = millis() - t0;
  if (small_panel()) {   // 128x160: 21 columns at scale 1
    st7789::draw_text(2, 2, "chord braille", 1, FG, BG);
    st7789::draw_text(2, 11, (String(FW_VERSION " ") + st7789::info() + " " + clear_ms + "ms").c_str(), 1, DIM, BG);
    st7789::draw_text(2, 24, "Mode", 1, DIM, BG);
    st7789::draw_text(2, 50, "Speech", 1, DIM, BG);
    st7789::draw_text(2, 70, "Keys  top / bottom", 1, DIM, BG);
    st7789::draw_text(2, 120, "Last", 1, DIM, BG);
    return;
  }
  st7789::draw_text(8, 8, "chord braille", 3, FG, BG);
  st7789::draw_text(8, 36, (String("fw " FW_VERSION " ") + st7789::info() + " clr " + clear_ms + "ms").c_str(), 1, DIM, BG);
  st7789::draw_text(8, 60, "Mode", 1, DIM, BG);
  st7789::draw_text(8, 110, "Speech", 1, DIM, BG);
  st7789::draw_text(8, 160, "Keys  (top row / bottom row)", 1, DIM, BG);
  st7789::draw_text(8, 240, "Last", 1, DIM, BG);
}

// 8 dots per set as boxes: dot order on screen 7 3 2 1 | 4 5 6 8 (Perkins hand order).
static void draw_keys(uint16_t mask) {
  if (screen_mode) return;
  static const uint8_t order[8] = {7, 3, 2, 1, 4, 5, 6, 8};
  const bool sm = small_panel();
  const int box = sm ? 13 : 26, pitch = sm ? 15 : 29, x0 = sm ? 2 : 8, y0 = sm ? 80 : 172, rowpitch = sm ? 16 : 30;
  for (int set = 0; set < 2; set++) {
    for (int i = 0; i < 8; i++) {
      int id = -1;
      for (int k = 0; k < KEY_COUNT; k++) if (KEYS[k].set == set && KEYS[k].dot == order[i]) id = k;
      const bool down = id >= 0 && (mask >> id) & 1;
      const int x = x0 + i * pitch + (i >= 4 ? 4 : 0), y = y0 + set * rowpitch;
      st7789::fill_rect(x, y, box, box, down ? HELD : st7789::rgb(30, 34, 42));
      const char c[2] = {(char)('0' + order[i]), 0};
      st7789::draw_text(x + (sm ? 4 : 8), y + (sm ? 3 : 8), c, 1, down ? BG : DIM, down ? HELD : st7789::rgb(30, 34, 42));
    }
  }
  // thumbs (top set only)
  const int ty = sm ? 114 : 232, tx = sm ? 2 : 8, tpitch = sm ? 64 : 120, tw = sm ? 60 : 112;
  for (int t = 0; t < 2; t++) {
    const int id = 8 + t;
    const bool down = (mask >> id) & 1;
    st7789::fill_rect(tx + t * tpitch, ty - 2, tw, 1, BG);
    st7789::fill_rect(tx + t * tpitch, ty, tw, 1, down ? HELD : st7789::rgb(60, 66, 78));
  }
}

static void draw_dynamic() {
  if (screen_mode) return;
  const char *h = haptics_ok ? "haptics ok" : "haptics: not found";
  if (small_panel()) {
    st7789::draw_field(2, 33, 124, mode_text, 2, FG, BG);
    st7789::draw_field(2, 59, 124, status_text, 1, ACCENT, BG);
    st7789::draw_field(2, 129, 124, last_event, 1, FG, BG);
    st7789::draw_field(2, 148, 124, h, 1, haptics_ok ? DIM : HELD, BG);
    return;
  }
  st7789::draw_field(8, 72, 224, mode_text, 3, FG, BG);
  st7789::draw_field(8, 122, 224, status_text, 2, ACCENT, BG);
  st7789::draw_field(8, 252, 224, last_event, 2, FG, BG);
  st7789::draw_field(8, 300, 224, h, 1, haptics_ok ? DIM : HELD, BG);
}

// ---- Bridge handlers. They run on the RouterBridge UPDATE THREAD, not in loop(): the library's
// update() fetches every request untagged, and the zephyr core (1.1.0) never calls update_safe(),
// so provide_safe() buys nothing here. MEASURED 2026-11-21 23:20 / 2026-11-22 (RESULTS): with the
// encoder menu sending set_mode per detent, the String was reassigned on that thread while loop()
// was drawing it, and `dirty` set mid-draw was cleared right after — garbled glyphs, text never
// redrawn. Since 0.3.1 a handler only RECORDS a request under req_lock; apply_requests() in loop()
// does the work. The lock is held for the copies only, never while the bus is busy. Handlers that
// just flip a GPIO or read state stay as they are.
static struct k_mutex req_lock;
static int binds_ok = 0, binds_failed = 0;         // get_info reports binds=ok/total (0.3.1)
static char req_mode[TEXT_MAX], req_status[TEXT_MAX], req_cmd[TEXT_MAX];
static bool req_mode_new = false, req_status_new = false;
static char req_screen[SCR_BUF];
static bool req_screen_new = false;
static int req_slow = -1, req_display = -1, req_display_tab = 0, req_flip = -1, req_haptic = -1;
#define REQ(body) do { k_mutex_lock(&req_lock, K_FOREVER); body; k_mutex_unlock(&req_lock); } while (0)
static void set_status(String s) { REQ(snprintf(req_status, sizeof req_status, "%s", s.c_str()); req_status_new = true); }
static void set_mode(String s)   { REQ(snprintf(req_mode, sizeof req_mode, "%s", s.c_str()); req_mode_new = true); }
// MEASURED 2026-12-10 (clear_case, camera): a "screen" string of 180 bytes arrives, 249 does not (the router path
// drops bigger messages). So the app sends the screen in parts of <= 160 bytes, each led by a flag: 'A' the whole
// screen, 'S' first part, 'C' more, 'E' last part. A 'C' or 'E' without its 'S' is dropped.
static char scr_acc[SCR_BUF]; static size_t scr_acc_n = 0; static bool scr_acc_on = false;   // bridge thread only
static volatile uint32_t scr_parts = 0, scr_dropped = 0, scr_shows = 0;                     // get_info: scr=parts/dropped/shows
static void set_screen(String s) {
  const char flag = s.length() ? s[0] : 0; const char *body = s.c_str() + (s.length() ? 1 : 0); const size_t len = strlen(body);
  if (flag == 'A' || flag == 'S') { scr_acc_n = 0; scr_acc_on = true; }
  else if (!scr_acc_on || (flag != 'C' && flag != 'E')) { scr_acc_on = false; scr_dropped++; return; }
  if (scr_acc_n + len >= SCR_BUF) { scr_acc_on = false; scr_dropped++; return; }
  scr_parts++;
  memcpy(scr_acc + scr_acc_n, body, len); scr_acc_n += len; scr_acc[scr_acc_n] = 0;
  if (flag == 'A' || flag == 'E') {
    scr_acc_on = false;
    REQ(memcpy(req_screen, scr_acc, scr_acc_n + 1); req_screen_new = true);
  }
}
static void haptic(int effect)   { REQ(req_haptic = effect); }                 // the DRV2605's I2C is loop()'s bus
static int haptic_autocal() { return drv2605::autocal(); }                      // bench only (blocking, returns a value): run it with the keys idle
static void backlight(bool on) { digitalWrite(PIN_TFT_BL, on ? HIGH : LOW); }
static void flip(bool on) { REQ(req_flip = on ? 1 : 0); }
static void bottom_enable(bool on) { keys::bottom_enabled = on; bottom_on = on; }
static void amp_enable(bool on) { digitalWrite(PIN_AMP_EN, on ? HIGH : LOW); }   // PAM8302A SD, active low
static int get_uptime() { return (int)millis(); }
static String get_version() { return String(FW_VERSION); }
static String get_info() {
  return String("fw=" FW_VERSION " display=") + st7789::name_of(st7789::in_use) + " " + st7789::info_long()
       + " haptics=" + (haptics_ok ? 1 : 0) + " clear_ms=" + clear_ms + " slow=" + st7789::slow_n
       + " bridge_ms=" + t_bridge_ms + " ready=" + (linux_ready_by_gpio ? "gpio" : "timeout")
       + " binds=" + binds_ok + "/" + (binds_ok + binds_failed)
       + " scr=" + scr_parts + "/" + scr_dropped + "/" + scr_shows;
}
static void tft_cmd(String s) { REQ(snprintf(req_cmd, sizeof req_cmd, "%s", s.c_str())); }
static void tft_slow(int n) { REQ(req_slow = n < 0 ? 0 : n); }                   // redraw re-measures clear_ms
static void set_display(String s) {
  int c = st7789::CTRL_ST7789, tab = 0;             // ST7789 = NVM analog values (0.3.5); ST7789G = the old generic init
  if (s == "ILI9341")               c = st7789::CTRL_ILI9341;
  else if (s.startsWith("ST7735")) { c = st7789::CTRL_ST7735; tab = s.endsWith("G") ? 1 : s.endsWith("B") ? 2 : 0; }
  else if (s == "ST7789G")          tab = 1;
  REQ(req_display = c; req_display_tab = tab);
}

static void redraw_all() { draw_static(); shown_mask = 0xFFFF; dirty = true; }
// loop(): take whatever the handlers filed, under the lock; act on it with the lock released. A
// request that arrives while this draws stays pending and is applied on the next pass, so the
// newest text is always the one that ends up on the panel.
static void apply_requests() {
  char m[TEXT_MAX], st[TEXT_MAX], cmd[TEXT_MAX]; bool mn, sn, scn; int slow, disp, tab, fl, hap;
  static char scr_src[SCR_BUF];
  k_mutex_lock(&req_lock, K_FOREVER);
  mn = req_mode_new; sn = req_status_new; scn = req_screen_new;
  if (scn) { memcpy(scr_src, req_screen, sizeof scr_src); req_screen_new = false; }
  memcpy(m, req_mode, sizeof m); memcpy(st, req_status, sizeof st); memcpy(cmd, req_cmd, sizeof cmd);
  slow = req_slow; disp = req_display; tab = req_display_tab; fl = req_flip; hap = req_haptic;
  req_mode_new = req_status_new = false; req_cmd[0] = 0;
  req_slow = req_display = req_flip = req_haptic = -1;
  k_mutex_unlock(&req_lock);
  if (hap >= 0) drv2605::play((uint8_t)hap);
  if (scn) {
    scr_parse(scr_src, scr_next); scr_shows++;
    if (!screen_mode) { screen_mode = true; st7789::clear(BG); scr_full = true; }
    scr_show();
  }
  if (mn) { memcpy(mode_text, m, sizeof mode_text); dirty = true; }
  if (sn) { memcpy(status_text, st, sizeof status_text); dirty = true; }
  if (disp >= 0) { st7789::reinit((st7789::Controller)disp, tab, disp == st7789::CTRL_ST7789 && tab == 1); redraw_all(); }
  if (fl >= 0) { st7789::set_rotation(fl != 0); redraw_all(); }
  if (slow >= 0) { st7789::slow_n = slow; redraw_all(); }
  if (cmd[0]) {
    if (!strncmp(cmd, "fill", 4)) {                 // 0.3.6: `tft_cmd "fill 8410"` = whole panel in one RGB565 colour (ghost / sticking
      const uint16_t c = (uint16_t)strtoul(cmd + 4, nullptr, 16);   // checks against a mid-grey field); flip true/false or set_display restores the UI
      st7789::clear(c); dirty = false; snprintf(last_event, sizeof last_event, "fill %04x", c);
      if (screen_mode) scr_full = true;              // the fill wiped every item: the next screen draws them all
    } else { const int n = st7789::raw(String(cmd)); snprintf(last_event, sizeof last_event, "tft %s (%dB)", cmd, n); dirty = true; }
  }
}

// provide_safe returns false when the router did not acknowledge the bind: retry up to 20 x 100 ms,
// count the outcome (a macro: the sketch preprocessor mangles function templates).
#define BIND(name, fn) do { int i_ = 0; while (i_ < 20 && !Bridge.provide_safe(name, fn)) { i_++; k_msleep(100); } \
                            if (i_ < 20) binds_ok++; else binds_failed++; } while (0)

// Handshake with Linux, off the loop thread. Everything that needs the Bridge waits for bridge_up.
static void bridge_entry(void *, void *, void *) {
  linux_ready_begin();
  while (!linux_ready()) k_msleep(20);
  k_msleep(LINUX_READY_SETTLE_MS);                  // 0.3.2: the router raises the line as it opens the UART
  hs_started_ms = millis() | 1;                     // 0.3.2: loop() resets the MCU if this never completes
  Bridge.begin();                                   // blocks until arduino-router answers $/reset
  // 0.3.1: every bind is checked and retried. MEASURED 2026-11-22 21:40 (RESULTS): after a reflash with
  // Linux already up the MCU reaches this point ~0.8 s after reset and arduino-router logged a burst
  // of "decoding packet: invalid packet, expected array" at that moment; the first binds
  // (set_status, set_mode) were lost and every notify to them was dropped silently.
  binds_ok = binds_failed = 0;
  BIND("set_status", set_status);
  BIND("set_mode", set_mode);
  BIND("haptic", haptic);
  BIND("haptic_autocal", haptic_autocal);
  BIND("backlight", backlight);
  BIND("flip", flip);
  BIND("bottom_enable", bottom_enable);
  BIND("amp_enable", amp_enable);
  BIND("get_uptime", get_uptime);
  BIND("get_version", get_version);
  BIND("get_info", get_info);
  BIND("set_display", set_display);
  BIND("tft_cmd", tft_cmd);
  BIND("tft_slow", tft_slow);
  BIND("screen", set_screen);
  t_bridge_ms = millis();
  atomic_set(&bridge_up, 1);
  Bridge.notify("boot", (int)millis(), haptics_ok);
  Monitor.begin(115200);                            // 0.3.2: AFTER the binds — its begin() makes a blocking mon/connected call
  Monitor.print("chord_braille "); Monitor.println(get_info());
  dirty = true;
}

static void mco1_off() {
  // PA8 carries MCO1 (12 MHz from HSI48/4) from boot: the touch IRQ shares that pin through a
  // series resistor. Select "no clock" on MCO before the pin becomes an input.
  RCC->CFGR1 &= ~RCC_CFGR1_MCOSEL;
  pinMode(PIN_TOUCH_IRQ_R, INPUT_PULLUP);
}

void setup() {
  k_mutex_init(&req_lock);
  // Screen first: the user must see life before Linux (23 s) and before the Bridge.
  pinMode(PIN_TFT_BL, OUTPUT); digitalWrite(PIN_TFT_BL, HIGH);
  pinMode(PIN_AMP_EN, OUTPUT); digitalWrite(PIN_AMP_EN, LOW);     // amp muted until Linux asks
  st7789::begin();
  draw_static();
  keys::begin();
  encoder::begin();
  mco1_off();
  haptics_ok = drv2605::begin();
  draw_dynamic();
  draw_keys(0); shown_mask = 0;

  if (haptics_ok) drv2605::play(FX_SELECT);
  k_thread_create(&bridge_thread_data, bridge_stack, K_THREAD_STACK_SIZEOF(bridge_stack),
                  bridge_entry, NULL, NULL, NULL, 7, 0, K_NO_WAIT);
  k_thread_name_set(&bridge_thread_data, "chord_bridge");
}

void loop() {
  // 0.3.2 handshake watchdog (see hs_started_ms)
  if (hs_started_ms && !bridge_ready() && (uint32_t)(millis() - hs_started_ms) > HANDSHAKE_TIMEOUT_MS) NVIC_SystemReset();
  // The DRV2605L is probed at boot; if the primary board was not there yet (stack inserted
  // later, or its 3V3 came up slowly) try again every 5 s until it answers.
  static uint32_t next_probe = 5000;
  if (!haptics_ok && (int32_t)(millis() - next_probe) >= 0) {
    next_probe = millis() + 5000;
    haptics_ok = drv2605::begin();
    if (haptics_ok) { dirty = true; Monitor.println("DRV2605L found late"); drv2605::play(FX_SELECT); }
  }
  KeyEvent ev[KEY_COUNT];
  const int n = keys::poll(ev, KEY_COUNT);
  for (int i = 0; i < n; i++) {
    const KeyDef &k = KEYS[ev[i].id];
    BNOTIFY("key", (int)k.set, (int)k.dot, ev[i].pressed, (int)ev[i].t_ms);
    if (ev[i].pressed) drv2605::play(FX_KEY_ACCEPTED);
    snprintf(last_event, sizeof last_event, "%s%s%s", k.set == KEY_SET_TOP ? "top " : "bot ", k.name, ev[i].pressed ? " dn" : " up");
    dirty = true;
  }
  const int steps = encoder::poll_steps();
  if (steps) { BNOTIFY("encoder", steps, (int)millis()); snprintf(last_event, sizeof last_event, "enc %d", steps); dirty = true; }
  uint32_t t;
  const int sw = encoder::poll_switch(&t);
  if (sw) { BNOTIFY("encoder_sw", sw > 0, (int)t); snprintf(last_event, sizeof last_event, "%s", sw > 0 ? "enc press" : "enc release"); dirty = true; }

  apply_requests();                                   // 0.3.1: Bridge requests are acted on here, on the loop thread
  if (keys::down_mask != shown_mask) { draw_keys(keys::down_mask); shown_mask = keys::down_mask; }
  if (dirty) { draw_dynamic(); dirty = false; }
}
