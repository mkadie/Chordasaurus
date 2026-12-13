# As built: rev3 boards (ordered at JLCPCB 2026-10-28)

The source of truth for the hardware that is on the bench. If anything in `hw/pinmap.csv`,
`hw/fusion/gen_eagle.py` or docs disagrees with these files, these win. The generator and
pin map date from 13 Oct (rev1); T-Rex reworked the boards in Fusion afterwards
(rev2 display bus + touch, rev3 silk/fiducials), so the generated files are NOT what was built.

| folder | what | from |
|---|---|---|
| `fusion/` | `braille-q-{primary,bottom}-rev3.{sch,brd}` (EAGLE XML) + silk renders | T-Rex's DRC/ERC-clean Fusion exports, 2026-10-25 11:54 |
| `jlc/` | Gerbers, BOM, CPL per board, `JLC_ORDER_NOTES.txt`, `scripts/make_jlc.py` | the JLC order pack, 2026-10-28; Gerbers byte-identical to the 25 Oct checked set |

Names still say `braille-q`: these are records of what was ordered (repo renamed 2026-10-31).

J1 is one part (`UNO_Q_CARRIER`, both JMISC and JMEDIA); JLC lists it as J1A/J1B, DNP,
Samtec FTSH-130-01-L-DV hand-soldered on the primary's bottom (UNO Q side has the female headers).

Primary JMISC nets, read from `fusion/braille-q-primary-rev3.sch` on 2026-11-15:

| JMISC signal | net | | JMISC signal | net |
|---|---|---|---|---|
| PA1 | KEY_TOP_DOT1 | | PC6 | ENC_A |
| PD9 | KEY_TOP_DOT2 | | PC7 | ENC_B |
| PI5 | KEY_TOP_DOT3 | | PD2 | ENC_SW |
| PE8 | KEY_TOP_DOT4 | | PC8 | TFT_BL |
| PI6 | KEY_TOP_DOT5 | | PC9 | TFT_RST |
| PI4 | KEY_TOP_DOT6 | | PE4 | TFT_DC |
| PE7 | KEY_TOP_DOT7_BKSP | | PE2 | TFT_CS |
| PI7 | KEY_TOP_DOT8_ENTER | | PE5 | TFT_SCK |
| PA0 | KEY_TOP_SPACE_L | | PE6 | TFT_MOSI |
| PA3 | KEY_TOP_SPACE_R | | PE3 | TFT_MISO |
| PA10 | AMP_EN | | PD8 | TOUCH_CS |
| PF14 / PF15 | I2C4_SCL / SDA (DRV2605L) | | PA8 | TOUCH_IRQ_R |
| LINEOUT_P/M | PAM8302A input | | | |

The bottom board's keys are on the UNO headers: extract them from `fusion/braille-q-bottom-rev3.sch`
the same way (EAGLE `<net>/<pinref>`).
