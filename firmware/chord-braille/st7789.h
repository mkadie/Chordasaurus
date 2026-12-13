// 240x320 TFT on a BIT-BANGED 4-wire SPI: no SPI alternate function reaches any JMISC pin
// (docs/PINMAP.md finding 1). All five bus lines sit on GPIOE, so a clock edge is one BSRR
// write. ~3-4 MHz with -O2; a full 240x320 clear is measured on the bench (RESULTS.md),
// text/regions are what the UI redraws.
//
// Two panels can be on this bus (rev3 as built): the HS20HS072RX ST7789V2 on the DISP3 FPC
// (FITTED; 12-way tail, no MISO, backlight under TFT_BL), or a 14-pin module on the
// ALI_TOUCHSCREEN header, normally an ILI9341 (BGR panel, no inversion, MISO present). begin()
// reads the controller id over MISO (ILI9341 RDID4 via the 0xD9 index trick, else ST7789
// RDDID) and picks the init; nothing answering = the build's default (TFT_DEFAULT_ST7735 set by
// tools/fw/build.sh TFT=st7735, else ST7789). info() says what it found. The namespace keeps its
// old name; everything above the init is controller-agnostic.
//
// Device 2 (2026-11-21): a 1.8" 128x160 ST7735 module ("1.8 TFT SPI 128*160 V1.1", 8-pin row
// LED SCK SDA A0 RESET CS GND VCC) on ALI_TOUCHSCREEN pins 1-8 (VCC GND CS RESET DC MOSI SCK LED:
// the same order, so the row plugs straight in). No MISO on its 8-pin row either, so it cannot
// be detected: that device's firmware is built with the ST7735 default. 3V3 rail, backlight
// hard-wired through the BACKLIGHT 0R jumper (the `backlight` command does nothing there).
// The panel is 128x160 (W/H below are runtime); the .ino picks a compact layout from H.
//
// Runtime notes: pinMode() first (Zephyr enables the GPIOE clock there); after that this
// file writes GPIOE->BSRR directly. Set ST7789_SLOW to use digitalWrite() everywhere
// (10x slower, for bring-up when something is wrong).
#pragma once
#include <Arduino.h>
#include "pins.h"
#include "font5x7.h"
#ifndef ST7789_SLOW
#include <stm32u5xx.h>
#endif

#define TFT_W 240   // the largest panel (ST7789V2 / ILI9341 240x320); the ST7735 module is 128x160 -> W/H below
#define TFT_H 320

namespace st7789 {

// Bench knob (0.1.3): extra settle loops after each clock edge. 0 = full speed (~11.5 Mbit/s,
// clear 107 ms). Set from the relay with `tft_slow N` to test whether a blank panel is a
// timing problem without reflashing. ~6 ns per count at 160 MHz.
static int slow_n = 0;
// Init runs with this many settle loops regardless of slow_n (0.1.4). 2026-11-18: on a cold
// power-on the ST7789 FPC panel came up blank with one stray glyph; a re-init at full speed
// (slow 0) did not fix it, the same re-init at slow 40 did, and drawing at full speed after
// that was fine. So the command sequence after reset is timing-sensitive, the pixel writes are
// not: init slowly, draw fast. 40 loops ~ 0.25 us per edge, init cost is milliseconds.
static const int INIT_SLOW = 40;
static void pause_loop() { for (volatile int i = 0; i < slow_n; i++) {} }
static inline void pause() { if (slow_n) pause_loop(); }   // one load+branch at full speed (0.1.3 paid 107 -> 332 ms with the volatile loop inline)

static inline void sck(bool v) {
#ifdef ST7789_SLOW
  digitalWrite(PIN_TFT_SCK, v);
#else
  GPIOE->BSRR = v ? (1u << BIT_TFT_SCK) : (1u << (BIT_TFT_SCK + 16));
#endif
}
static inline void mosi(bool v) {
#ifdef ST7789_SLOW
  digitalWrite(PIN_TFT_MOSI, v);
#else
  GPIOE->BSRR = v ? (1u << BIT_TFT_MOSI) : (1u << (BIT_TFT_MOSI + 16));
#endif
}
// 0.3.4: CS and D/C edges get their own settle. The panel's datasheet (HS20HS072RX, ST7789T3:
// Hansheng sheet p.12, same numbers as the ST7789V) wants CS setup/hold 15 ns, CS high 40 ns and
// D/C setup/hold 10 ns around the clock; at -O2 two back-to-back BSRR stores are ~6-12 ns apart, so
// at full speed every one of those was violated. MEASURED 2026-11-24 00:45 (RESULTS): on the ribbon
// panel the static part of the UI vanished after a re-init and a set_mode overwrote the status line,
// i.e. command bytes were being framed wrong; `tft_slow 40` (clock pauses only) did not cure it, which
// is what singles out the CS/DC edges. CS_SETTLE loops ~6 ns each: ~100 ns, once per transaction and
// once per command byte, so pixel throughput is untouched.
static const int CS_SETTLE = 16;
static inline void settle() { for (volatile int i = 0; i < CS_SETTLE; i++) {} }
static inline void cs(bool v) {
  if (v) settle();                                  // CS hold after the last clock edge
#ifdef ST7789_SLOW
  digitalWrite(PIN_TFT_CS, v);
#else
  GPIOE->BSRR = v ? (1u << BIT_TFT_CS) : (1u << (BIT_TFT_CS + 16));
#endif
  settle();                                         // CS setup before the first edge / CS high width
}
static inline void dc(bool v) {
  settle();                                         // D/C hold: the previous byte's last edge
#ifdef ST7789_SLOW
  digitalWrite(PIN_TFT_DC, v);
#else
  GPIOE->BSRR = v ? (1u << BIT_TFT_DC) : (1u << (BIT_TFT_DC + 16));
#endif
  settle();                                         // D/C setup before the next byte's first edge
}

static inline void tx8(uint8_t b) {
  for (int i = 7; i >= 0; i--) { mosi(b & (1 << i)); __asm__ volatile("nop\n\tnop"); sck(true); pause(); sck(false); pause(); }   // 0.3.4: data setup 10 ns
}
static inline void tx16(uint16_t v) { tx8(v >> 8); tx8(v & 0xff); }
static inline void cmd(uint8_t c) { dc(false); tx8(c); dc(true); }
static inline void data(uint8_t d) { tx8(d); }

// Reads are slow on purpose: the panel needs up to ~340 ns (ILI9341 tACC) after its falling
// edge before the bit is valid, and a few id bytes cost nothing. ~1 us per half clock.
static inline void rd_pause() { for (volatile int d = 0; d < 40; d++) {} }
static inline void rx_clk_dummy() { rd_pause(); sck(true); rd_pause(); sck(false); }
static inline uint8_t rx8() {
  uint8_t b = 0;
  for (int i = 0; i < 8; i++) {
    rd_pause();
    sck(true);
    rd_pause();
#ifdef ST7789_SLOW
    b = (b << 1) | (digitalRead(PIN_TFT_MISO) ? 1 : 0);
#else
    b = (b << 1) | ((GPIOE->IDR >> BIT_TFT_MISO) & 1);
#endif
    sck(false);
  }
  return b;
}

enum Controller { CTRL_UNKNOWN = 0, CTRL_ST7789 = 1, CTRL_ILI9341 = 2, CTRL_ST7735 = 3 };
// What to init when nothing answers on MISO. Neither fitted panel has MISO wired (FPC tail: no
// SDO; 1.8" module: SDA only), so this is the per-device choice, made at build time.
#ifdef TFT_DEFAULT_ST7735
static const Controller DEFAULT_CTRL = CTRL_ST7735;
#else
static const Controller DEFAULT_CTRL = CTRL_ST7789;
#endif
static Controller controller = CTRL_UNKNOWN;   // what the id read said
static Controller forced = CTRL_UNKNOWN;       // set_display from the bench overrides it
static Controller in_use = DEFAULT_CTRL;       // the init actually sent (unknown -> DEFAULT_CTRL)
// ST7735 128x160 modules come in three "tabs" (Adafruit's names): 0 = red (BGR, RAM offset 0/0),
// 1 = green (BGR, offset 2/1), 2 = black (RGB, 0/0). Wrong tab = swapped red/blue or a one-pixel
// noise stripe at an edge; set_display "ST7735" / "ST7735G" / "ST7735B" tries each without a reflash.
static int st7735_tab = 0;
// ST7789 analog registers (0.3.5). The ST7789T3 on the HS20HS072RX loads the module maker's VCOM,
// VRH, VDV and gamma from its NVM at every reset (ST7789T3 spec: reset notes 1, SWRESET restriction,
// VDVVRHEN CMDEN=0 "VDV and VRH register value comes from NVM", default VCOMS 20h = 0.9 V). The
// generic Adafruit-style init we shipped until 0.3.4 then overwrote them: CMDEN=1, VRH 12h, VDV 20h,
// VCOMS 19h = 0.725 V, i.e. a fixed 175 mV VCOM error on a factory-trimmed panel -- the textbook
// cause of flicker and image sticking that worsens with hours on (the ribbon panels' history).
// Default now: leave the NVM values alone (only SLPOUT, COLMOD, MADCTL, INVON, NORON, DISPON).
// `set_display "ST7789G"` re-runs the old generic init for an A/B on the bench.
static bool st7789_generic = false;
static int W = TFT_W, H = TFT_H;               // the panel in use (set by begin())
static int x_off = 0, y_off = 0;               // RAM offset of pixel (0,0) on the panel in use
static uint32_t id_bytes = 0;                  // the three id bytes as read, for the bench
static uint32_t id_ili = 0, id_ili_direct = 0, id_st = 0;   // every read attempt, for the bench

static const char *name_of(Controller c) {
  return c == CTRL_ILI9341 ? "ILI9341" : c == CTRL_ST7789 ? "ST7789" : c == CTRL_ST7735 ? "ST7735" : "unknown";
}
static const char *name() { return name_of(controller); }

// ILI9341: RDID4 (0xD3) is 3 bytes after a dummy; in 4-wire SPI the panel cannot pace the dummy
// clocks, so use the undocumented-but-universal 0xD9 index register to read them one at a time
// (what Adafruit_ILI9341::readcommand8 does). Expect 00 93 41.
static uint8_t rd_ili(uint8_t reg, uint8_t idx) {
  cs(false); cmd(0xD9); data(0x10 + idx); cmd(reg); const uint8_t v = rx8(); cs(true);
  return v;
}
// ST7789: RDDID (0x04) returns a dummy bit then 3 bytes (85 85 52 on an ST7789V2). The dummy
// is ONE clock, so clock it in explicitly before the bytes.
static uint32_t rd_st7789_id() {
  cs(false); cmd(0x04);
  sck(true); sck(false);
  const uint32_t v = ((uint32_t)rx8() << 16) | ((uint32_t)rx8() << 8) | rx8();
  cs(true);
  return v;
}

// ILI9341 the plain way: RDID4 straight after the command, one dummy clock, then 3 bytes.
static uint32_t rd_ili_direct() {
  cs(false); cmd(0xD3);
  rx_clk_dummy();
  const uint32_t v = ((uint32_t)rx8() << 16) | ((uint32_t)rx8() << 8) | rx8();
  cs(true);
  return v;
}

// Is anything driving MISO at all? Read it idle (CS high) with the pull-down and then the
// pull-up: 0 then 1 = floating (SDO not wired through), 0/0 = held low, 1/1 = held high.
static uint8_t miso_idle = 0;   // bit0: with pull-down, bit1: with pull-up
static void probe_miso() {
  cs(true);
  pinMode(PIN_TFT_MISO, INPUT_PULLDOWN); delayMicroseconds(50);
  miso_idle = digitalRead(PIN_TFT_MISO) ? 1 : 0;
  pinMode(PIN_TFT_MISO, INPUT_PULLUP); delayMicroseconds(50);
  miso_idle |= digitalRead(PIN_TFT_MISO) ? 2 : 0;
  pinMode(PIN_TFT_MISO, INPUT_PULLDOWN);
}

static void detect() {
  probe_miso();
  id_ili = ((uint32_t)rd_ili(0xD3, 1) << 16) | ((uint32_t)rd_ili(0xD3, 2) << 8) | rd_ili(0xD3, 3);
  id_ili_direct = rd_ili_direct();
  id_st = rd_st7789_id();
  if ((id_ili & 0xFFFF) == 0x9341)        { controller = CTRL_ILI9341; id_bytes = id_ili; }
  else if ((id_ili_direct & 0xFFFF) == 0x9341) { controller = CTRL_ILI9341; id_bytes = id_ili_direct; }
  else if (id_st == 0x858552)             { controller = CTRL_ST7789;  id_bytes = id_st; }
  else if ((id_st & 0xFFFF) == 0x89F0)    { controller = CTRL_ST7735;  id_bytes = id_st; }   // RDDID 7C/5C 89 F0 (ST7735S/R) — only with SDO wired
  else { controller = CTRL_UNKNOWN; id_bytes = id_ili ? id_ili : id_ili_direct ? id_ili_direct : id_st; }
  in_use = forced != CTRL_UNKNOWN ? forced : controller != CTRL_UNKNOWN ? controller : DEFAULT_CTRL;
  if (in_use == CTRL_ST7735) {
    W = 128; H = 160;
    x_off = st7735_tab == 1 ? 2 : 0; y_off = st7735_tab == 1 ? 1 : 0;
  } else { W = TFT_W; H = TFT_H; x_off = y_off = 0; }
}

// Power-on orientation. The panels sit upside down in the V3 cases (user, 2026-11-23: "flip both
// screens 180 degrees"), so the default is the flipped MADCTL; `flip false` over the Bridge undoes it
// at runtime, and a build can set -DTFT_FLIP_DEFAULT=false for a case that mounts the panel the other way.
#ifndef TFT_FLIP_DEFAULT
#define TFT_FLIP_DEFAULT true
#endif
static bool flipped = TFT_FLIP_DEFAULT;

static uint8_t madctl(bool flip) {
  // ST7789 (RGB): 0x00 portrait, 0xC0 flipped. ILI9341 modules are BGR and mirrored in X.
  // ST7735 1.8" (Adafruit rotation 0 = MX|MY): 0xC0 portrait, 0x00 flipped; red/green tabs are BGR (+0x08).
  if (in_use == CTRL_ILI9341) return flip ? 0x88 : 0x48;
  if (in_use == CTRL_ST7735) return (flip ? 0x00 : 0xC0) | (st7735_tab == 2 ? 0x00 : 0x08);
  return flip ? 0xC0 : 0x00;
}

static void set_rotation(bool flip) {
  flipped = flip;
  cs(false); cmd(0x36); data(madctl(flip)); cs(true);
}

static void window(int x, int y, int w, int h) {
  x += x_off; y += y_off;
  cmd(0x2A); tx16(x); tx16(x + w - 1);
  cmd(0x2B); tx16(y); tx16(y + h - 1);
  cmd(0x2C);
}

static void fill_rect(int x, int y, int w, int h, uint16_t color) {
  if (w <= 0 || h <= 0) return;
  cs(false); window(x, y, w, h);
  const uint8_t hi = color >> 8, lo = color & 0xff;
  for (long n = (long)w * h; n > 0; n--) { tx8(hi); tx8(lo); }
  cs(true);
}

static void clear(uint16_t color) { fill_rect(0, 0, W, H, color); }

// Draw one glyph scaled by s (5s x 7s px) plus a 1-column gap; returns the advance.
static int draw_char(int x, int y, char c, int s, uint16_t fg, uint16_t bg) {
  if (c < FONT_FIRST || c > FONT_LAST) c = '?';
  const uint8_t *g = FONT5X7 + (c - FONT_FIRST) * 5;
  cs(false); window(x, y, 6 * s, 7 * s);
  for (int row = 0; row < 7 * s; row++) {
    const int r = row / s;
    for (int col = 0; col < 6 * s; col++) {
      const int cc = col / s;
      const bool on = cc < 5 && (g[cc] >> r) & 1;
      const uint16_t p = on ? fg : bg;
      tx8(p >> 8); tx8(p & 0xff);
    }
  }
  cs(true);
  return 6 * s;
}

static int draw_text(int x, int y, const char *t, int s, uint16_t fg, uint16_t bg) {
  int cx = x;
  for (; *t; t++) {
    if (cx + 6 * s > W) break;
    cx += draw_char(cx, y, *t, s, fg, bg);
  }
  return cx - x;
}

// Text in a fixed-width field: clears the rest of the field so shorter text leaves no tail.
static void draw_field(int x, int y, int field_w, const char *t, int s, uint16_t fg, uint16_t bg) {
  const int used = draw_text(x, y, t, s, fg, bg);
  if (used < field_w) fill_rect(x + used, y, field_w - used, 7 * s, bg);
}

static void begin_at_current_speed();
static void begin() {
  const int fast = slow_n;
  if (slow_n < INIT_SLOW) slow_n = INIT_SLOW;         // never init faster than the panel was seen to accept
  begin_at_current_speed();
  slow_n = fast;
}
static void begin_at_current_speed() {
  pinMode(PIN_TFT_SCK, OUTPUT); pinMode(PIN_TFT_MOSI, OUTPUT); pinMode(PIN_TFT_CS, OUTPUT);
  pinMode(PIN_TFT_DC, OUTPUT);  pinMode(PIN_TFT_RST, OUTPUT);  pinMode(PIN_TFT_MISO, INPUT_PULLDOWN);   // FPC panel has no MISO: read 0, not noise
  pinMode(PIN_TOUCH_CS, OUTPUT); digitalWrite(PIN_TOUCH_CS, HIGH);   // keep the XPT2046 off the bus
  cs(true); sck(false); dc(true);
  digitalWrite(PIN_TFT_RST, HIGH); delay(10);
  digitalWrite(PIN_TFT_RST, LOW);  delay(20);
  digitalWrite(PIN_TFT_RST, HIGH); delay(120);
  cs(false);
  cmd(0x01); cs(true); delay(150);                   // SWRESET
  detect();
  cs(false);
  cmd(0x11); cs(true); delay(120); cs(false);        // SLPOUT
  cmd(0x3A); data(in_use == CTRL_ST7735 ? 0x05 : 0x55);   // COLMOD 16-bit RGB565 (ST7735: IFPF only)
  cmd(0x36); data(madctl(flipped));                  // MADCTL
  if (in_use == CTRL_ST7735) {
    // ST7735R/S 128x160, the sequence every 1.8" module ships with (Adafruit Rcmd1/Rcmd2red/Rcmd3).
    cmd(0xB1); data(0x01); data(0x2C); data(0x2D);   // FRMCTR1 normal mode: ~60 Hz
    cmd(0xB2); data(0x01); data(0x2C); data(0x2D);   // FRMCTR2 idle
    cmd(0xB3); data(0x01); data(0x2C); data(0x2D); data(0x01); data(0x2C); data(0x2D);   // FRMCTR3 partial
    cmd(0xB4); data(0x07);                           // INVCTR: no dot inversion
    cmd(0xC0); data(0xA2); data(0x02); data(0x84);   // PWCTR1
    cmd(0xC1); data(0xC5);                           // PWCTR2
    cmd(0xC2); data(0x0A); data(0x00);               // PWCTR3
    cmd(0xC3); data(0x8A); data(0x2A);               // PWCTR4
    cmd(0xC4); data(0x8A); data(0xEE);               // PWCTR5
    cmd(0xC5); data(0x0E);                           // VMCTR1
    cmd(0x20);                                       // INVOFF: TN panel, no inversion
    cmd(0x2A); tx16(x_off); tx16(x_off + 127);       // CASET / RASET: the whole panel
    cmd(0x2B); tx16(y_off); tx16(y_off + 159);
    static const uint8_t gp[16] = {0x02,0x1c,0x07,0x12,0x37,0x32,0x29,0x2d,0x29,0x25,0x2B,0x39,0x00,0x01,0x03,0x10};
    static const uint8_t gn[16] = {0x03,0x1d,0x07,0x06,0x2E,0x2C,0x29,0x2D,0x2E,0x2E,0x37,0x3F,0x00,0x00,0x02,0x10};
    cmd(0xE0); for (int i = 0; i < 16; i++) data(gp[i]);   // GMCTRP1
    cmd(0xE1); for (int i = 0; i < 16; i++) data(gn[i]);   // GMCTRN1
    cmd(0x13); cs(true); delay(10); cs(false);       // NORON
    cmd(0x29);                                       // DISPON
    cs(true); delay(100);
    return;
  }
  if (in_use == CTRL_ILI9341) {
    cmd(0xC0); data(0x23);                           // PWCTRL1
    cmd(0xC1); data(0x10);                           // PWCTRL2
    cmd(0xC5); data(0x3E); data(0x28);               // VMCTRL1
    cmd(0xC7); data(0x86);                           // VMCTRL2
    cmd(0xB1); data(0x00); data(0x18);               // FRMCTR1 ~79 Hz
    cmd(0xB6); data(0x08); data(0x82); data(0x27);   // DFUNCTR
    cmd(0x26); data(0x01);                           // GAMMASET
    cmd(0x13);                                       // NORON (no INVON: TN panel)
    cmd(0x29);                                       // DISPON
    cs(true); delay(20);
    return;
  }
  if (st7789_generic) {                              // 0.3.5: bench A/B only, see st7789_generic
    cmd(0xB2); data(0x0C); data(0x0C); data(0x00); data(0x33); data(0x33);   // PORCTRL
    cmd(0xB7); data(0x35);                           // GCTRL
    cmd(0xBB); data(0x19);                           // VCOMS 0.725 V (NVM default is 20h = 0.9 V)
    cmd(0xC0); data(0x2C);                           // LCMCTRL
    cmd(0xC2); data(0x01);                           // VDVVRHEN: CMDEN=1, ignore the NVM VRH/VDV
    cmd(0xC3); data(0x12);                           // VRHS
    cmd(0xC4); data(0x20);                           // VDVS
    cmd(0xC6); data(0x0F);                           // FRCTRL2 60 Hz, dot inversion
    cmd(0xD0); data(0xA4); data(0xA1);               // PWCTRL1
  }
  cmd(0x21);                                         // INVON: IPS panels want inversion on
  cmd(0x13);                                         // NORON
  cmd(0x29);                                         // DISPON
  cs(true); delay(20);
}

// Bench override: re-run the init as the named controller (ILI9341 / ST7789 / ST7735 + tab)
// without a reflash.
static void reinit(Controller c, int tab = 0, bool generic = false) { forced = c; st7735_tab = tab; st7789_generic = generic; begin(); }

// Bench (0.1.3): raw controller command from the relay, hex bytes "cmd [data ...]", e.g.
// "23" = ALLPON (every pixel white whatever RAM holds: proves CS/DC/SCK/SDA reach the chip),
// "13" = NORON back, "21"/"20" = inversion on/off, "28"/"29" = display off/on,
// "36 C0" = MADCTL. Returns the number of bytes sent, 0 if the string did not parse.
static int raw(const String &hex) {
  uint8_t bytes[32]; int n = 0, nib = -1;
  for (unsigned i = 0; i < hex.length() && n < 32; i++) {
    const char c = hex[i]; int v;
    if (c >= '0' && c <= '9') v = c - '0';
    else if (c >= 'a' && c <= 'f') v = c - 'a' + 10;
    else if (c >= 'A' && c <= 'F') v = c - 'A' + 10;
    else { if (nib >= 0) { bytes[n++] = nib; nib = -1; } continue; }
    if (nib < 0) nib = v; else { bytes[n++] = (nib << 4) | v; nib = -1; }
  }
  if (nib >= 0 && n < 32) bytes[n++] = nib;
  if (n == 0) return 0;
  cs(false); cmd(bytes[0]);
  for (int i = 1; i < n; i++) data(bytes[i]);
  cs(true);
  return n;
}

// Short line for the screen: the init in use and the id bytes read.
static String info() {
  char hex[8]; snprintf(hex, sizeof hex, "%06lx", (unsigned long)id_bytes);
  return String(name_of(in_use)) + (in_use == CTRL_ST7789 ? (st7789_generic ? "g" : "n") : "") + (controller == CTRL_UNKNOWN ? "?" : "") + " id=" + hex;
}
// Long form for get_info / Monitor: every read attempt, so a wrong guess can be diagnosed.
static String info_long() {
  char buf[128];
  snprintf(buf, sizeof buf, "init=%s%s detected=%s id_ili=%06lx id_ili_direct=%06lx id_st=%06lx miso=%s",
           name_of(in_use), in_use == CTRL_ST7789 ? (st7789_generic ? "-generic" : "-nvm") : "", name(), (unsigned long)id_ili, (unsigned long)id_ili_direct, (unsigned long)id_st,
           miso_idle == 2 ? "floating" : miso_idle == 0 ? "low" : miso_idle == 3 ? "high" : "odd");
  return String(buf);
}

static inline uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3);
}

} // namespace st7789
