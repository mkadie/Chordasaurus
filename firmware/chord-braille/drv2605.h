// DRV2605L haptic driver at 0x5A on I2C4 (Wire1), driving the KOTL ERM (2.7 V rated,
// 2.3-3.2 V range, DECISIONS.md "Haptics"). ERM open-loop with library 1, so no
// calibration is needed to click; auto-calibration is a Bridge command for the HIL.
//
// I2C4's default pins in the core are PD12/PD13; PF14/PF15 (JMISC 16/18) are the
// "JMISC mux" alternate the variant overlay lists as its pinctrl-1 state. A sketch
// cannot select a Zephyr pinctrl state, so after Wire1.begin() we move the bus with
// the GPIO registers: PF14/PF15 -> AF4 open-drain, PD12/PD13 -> analog (detached).
// VERIFY ON THE BENCH (scope SCL on JMISC 16 while haptic(1) runs).
//
// As built (rev3 schematic, read 2026-11-17): U4 is on +3V3, EN tied high through R31 0R,
// and the I2C pull-ups R15/R16 (4k7) are DNP ON PURPOSE: the JLC order notes say the UNO Q
// already pulls these lines up with 2.2k (R2666/R2667). The STM32's internal pull-ups are
// enabled too (harmless in parallel) and the bus runs at 100 kHz until the bench has measured
// ~2.2k from SCL1/SDA1 to 3V3 with the stack assembled (BRINGUP-BOARDS §2); then 400 kHz.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <stm32u5xx.h>
#include "pins.h"

#define DRV_ADDR 0x5A
#define DRV_REG_STATUS 0x00
#define DRV_REG_MODE 0x01
#define DRV_REG_LIBRARY 0x03
#define DRV_REG_WAVESEQ1 0x04
#define DRV_REG_WAVESEQ2 0x05
#define DRV_REG_GO 0x0C
#define DRV_REG_RATED_V 0x16
#define DRV_REG_OD_CLAMP 0x17
#define DRV_REG_ACAL_COMP 0x18
#define DRV_REG_ACAL_BEMF 0x19
#define DRV_REG_FEEDBACK 0x1A
#define DRV_REG_CONTROL3 0x1D

// Effect ids from the DRV2605L ROM library (TI datasheet table 11.2). The DR-007 vocabulary:
#define FX_KEY_ACCEPTED 1      // strong click 100%
#define FX_CHORD_REJECTED 10   // double click 100%
#define FX_MENU_STEP 7         // soft bump 100%
#define FX_SELECT 4            // sharp click 100%
#define FX_FLIP 12             // triple click 100%
#define FX_SPEECH_READY 14     // strong buzz 100%

namespace drv2605 {

static bool present = false;

static void wr(uint8_t reg, uint8_t val) {
  Wire1.beginTransmission(DRV_ADDR); Wire1.write(reg); Wire1.write(val); Wire1.endTransmission();
}
static int rd(uint8_t reg) {
  Wire1.beginTransmission(DRV_ADDR); Wire1.write(reg);
  if (Wire1.endTransmission(false) != 0) return -1;
  if (Wire1.requestFrom((uint8_t)DRV_ADDR, (size_t)1) != 1) return -1;
  return Wire1.read();
}

static void i2c4_to_jmisc() {
  RCC->AHB2ENR1 |= RCC_AHB2ENR1_GPIOFEN | RCC_AHB2ENR1_GPIODEN;
  // PF14 / PF15: AF4 (I2C4), open-drain, very high speed, internal pull-up (R15/R16 are DNP; UNO Q has 2.2k)
  GPIOF->AFR[1] = (GPIOF->AFR[1] & ~((0xFu << 24) | (0xFu << 28))) | (4u << 24) | (4u << 28);
  GPIOF->OTYPER |= (1u << 14) | (1u << 15);
  GPIOF->OSPEEDR |= (3u << 28) | (3u << 30);
  GPIOF->PUPDR = (GPIOF->PUPDR & ~((3u << 28) | (3u << 30))) | (1u << 28) | (1u << 30);
  GPIOF->MODER = (GPIOF->MODER & ~((3u << 28) | (3u << 30))) | (2u << 28) | (2u << 30);
  // PD12 / PD13: analog = detached from the bus
  GPIOD->MODER |= (3u << 24) | (3u << 26);
}

static bool begin() {
  static bool bus_up = false;
  if (!bus_up) { Wire1.begin(); bus_up = true; }
  Wire1.setClock(100000);                               // 400000 once the 2.2k UNO Q pull-ups are measured
  i2c4_to_jmisc();
  delay(2);
  const int st = rd(DRV_REG_STATUS);
  present = st >= 0 && ((st >> 5) & 7) == 7;          // device id 7 = DRV2605L
  if (!present) return false;
  wr(DRV_REG_MODE, 0x00);                               // out of standby, internal trigger
  wr(DRV_REG_RATED_V, 0x7F);                            // 2.7 V rated (ERM: V = reg * 5.44 / 255)
  wr(DRV_REG_OD_CLAMP, 0x92);                           // 3.2 V clamp (V = reg * 5.6 / 255)
  wr(DRV_REG_FEEDBACK, 0x36);                           // bit7 = 0: ERM; defaults otherwise
  wr(DRV_REG_CONTROL3, 0xA0 | 0x20);                    // ERM_OPEN_LOOP = 1
  wr(DRV_REG_LIBRARY, 1);                               // ERM library A
  return true;
}

static void play(uint8_t effect) {
  if (!present) return;
  wr(DRV_REG_WAVESEQ1, effect); wr(DRV_REG_WAVESEQ2, 0); wr(DRV_REG_GO, 1);
}

// Auto-calibration (closed-loop constants). Returns the diag result bit (0 = ok), -1 if absent.
static int autocal() {
  if (!present) return -1;
  wr(DRV_REG_CONTROL3, 0xA0);                           // closed loop for the calibration
  wr(DRV_REG_MODE, 0x07); wr(DRV_REG_GO, 1);
  for (int i = 0; i < 200 && (rd(DRV_REG_GO) & 1); i++) delay(10);
  const int st = rd(DRV_REG_STATUS);
  wr(DRV_REG_MODE, 0x00);
  return (st >> 3) & 1;
}

} // namespace drv2605
