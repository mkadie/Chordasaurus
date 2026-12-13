// 18 key switches: 100k pull-up + 100n on the board (tau 10 ms, release seen ~12 ms late,
// uniformly on every key -- DECISIONS.md "Keys, encoder, debounce"). Software debounce on
// top: a level must hold DEBOUNCE_MS consecutive 1 ms samples. Timestamps are millis() at
// the sample that confirmed the edge; the Linux side keeps them (MCU clock) and maps them
// to its own clock, so chord spread is measured here, not behind the Bridge.
//
// tests/test_firmware.py reads DEBOUNCE_MS from this file: the latency budget is a test.
#pragma once
#include <Arduino.h>
#include "pins.h"

#define DEBOUNCE_MS 4

struct KeyEvent { uint8_t id; bool pressed; uint32_t t_ms; };

namespace keys {

static bool level[KEY_COUNT];        // debounced level, true = pressed
static bool raw_last[KEY_COUNT];
static uint8_t stable[KEY_COUNT];
static uint32_t last_sample = 0;
static bool bottom_enabled = true;   // a desk user can disable the bottom set (DECISIONS: "key wiring")
static uint16_t down_mask = 0;       // bit per key id, debounced

static void begin() {
  for (int i = 0; i < KEY_COUNT; i++) {
    pinMode(KEYS[i].pin, INPUT_PULLUP);        // board pull-up exists; the internal one is belt and braces
    level[i] = false; raw_last[i] = false; stable[i] = 0;
  }
}

// Call from loop() as often as possible; samples at 1 kHz. Returns the number of edges
// written to out (up to max).
static int poll(KeyEvent *out, int max) {
  const uint32_t now = millis();
  if (now == last_sample) return 0;
  last_sample = now;
  int n = 0;
  for (int i = 0; i < KEY_COUNT && n < max; i++) {
    if (KEYS[i].set == KEY_SET_BOT && !bottom_enabled) continue;
    const bool raw = digitalRead(KEYS[i].pin) == LOW;      // active low
    if (raw == raw_last[i]) {
      if (stable[i] < 255) stable[i]++;
    } else {
      raw_last[i] = raw; stable[i] = 0;
    }
    if (raw != level[i] && stable[i] >= DEBOUNCE_MS) {
      level[i] = raw;
      if (raw) down_mask |= (1u << i); else down_mask &= ~(1u << i);
      out[n++] = {KEYS[i].id, raw, now};
    }
  }
  return n;
}

} // namespace keys
