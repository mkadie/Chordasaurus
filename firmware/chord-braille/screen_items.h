// 0.4.0: the positioned text items the app sends with the "screen" command (aac/app/screen.py). In a header so
// the Arduino preprocessor's generated prototypes, which go above the sketch's own code, can see the types.
#pragma once
#include <stdint.h>
#define SCR_BUF 1024
#define SCR_MAX 48
struct ScrItem { int16_t x, y; uint8_t s; char c; uint16_t off, len; };
struct Scr { char text[SCR_BUF]; ScrItem it[SCR_MAX]; int n; };
