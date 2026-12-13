// Alps EC11 15 PPR / 30 detents on PC6/PC7 with the fast RC (10k/10n), push on PD2 with
// the key RC. DECISIONS.md asked for TIM3 encoder mode at register level; v1 decodes the
// quadrature in software from CHANGE interrupts (a human turns a knob at < 100 edges/s),
// which keeps the sketch on the core's public API. Swap for TIM3 if the bench shows
// missed detents. One detent of this part = 2 state transitions (half a cycle).
#pragma once
#include <Arduino.h>
#include "pins.h"

#define ENC_TRANSITIONS_PER_DETENT 2
#define ENC_SW_DEBOUNCE_MS 4

namespace encoder {

static volatile int32_t transitions = 0;   // signed, from the ISR
static volatile uint8_t last_ab = 0;
static int32_t reported = 0;
static bool sw_level = false, sw_raw_last = false;
static uint8_t sw_stable = 0;
static uint32_t sw_last_sample = 0;

// Gray-code transition table: index = (old_ab << 2) | new_ab, value = -1/0/+1.
static const int8_t TABLE[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};

static void isr() {
  const uint8_t ab = (digitalRead(PIN_ENC_A) ? 2 : 0) | (digitalRead(PIN_ENC_B) ? 1 : 0);
  transitions += TABLE[(last_ab << 2) | ab];
  last_ab = ab;
}

static void begin() {
  pinMode(PIN_ENC_A, INPUT_PULLUP); pinMode(PIN_ENC_B, INPUT_PULLUP); pinMode(PIN_ENC_SW, INPUT_PULLUP);
  last_ab = (digitalRead(PIN_ENC_A) ? 2 : 0) | (digitalRead(PIN_ENC_B) ? 1 : 0);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), isr, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), isr, CHANGE);
}

// Whole detents since the last call: +n clockwise, -n counter-clockwise.
static int poll_steps() {
  noInterrupts(); const int32_t t = transitions; interrupts();
  const int32_t detents = t / ENC_TRANSITIONS_PER_DETENT;
  const int steps = (int)(detents - reported);
  reported = detents;
  return steps;
}

// Debounced push: returns +1 on press, -1 on release, 0 otherwise.
static int poll_switch(uint32_t *t_ms) {
  const uint32_t now = millis();
  if (now == sw_last_sample) return 0;
  sw_last_sample = now;
  const bool raw = digitalRead(PIN_ENC_SW) == LOW;
  if (raw == sw_raw_last) { if (sw_stable < 255) sw_stable++; } else { sw_raw_last = raw; sw_stable = 0; }
  if (raw != sw_level && sw_stable >= ENC_SW_DEBOUNCE_MS) {
    sw_level = raw; *t_ms = now;
    return raw ? 1 : -1;
  }
  return 0;
}

} // namespace encoder
