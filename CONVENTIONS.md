# Conventions

The rules this project is built by. Code comments and tests that cite `CONVENTIONS.md` point here.

## No network, ever, for anything that matters

If this device is used at scale, hundreds of units will run in one hall. So it must work with **no network at
all**: no Wi-Fi or Bluetooth for anything functional (hundreds of units would fight over the same airwaves), no
cloud service, no rebuilt kernel (anyone must be able to reproduce the image from stock), and no per-unit setup.
A **wired USB** link is the only connection that cannot be congested, and zero-config is a requirement, not polish.
Wi-Fi is fine for development.

## Accessibility is the requirement, not the polish

- **Never let a channel a user may not have carry the only copy of a distinction.** Nothing may differ only by
  colour, or only by sound. A braille user is the user.
- **Latency is accessibility.** Deciding "was that one press or the start of two?" taxes every ordinary action
  forever. A tap counts on release and never waits for a timer.
- **Do not tax the common action for a rare one.** Put rare sequences behind a distinct prefix, and **write the
  latency expectation as a test** so a well-meaning change cannot quietly double it.

## Engineering

- **Tests must run without hardware.** Anything that needs the board goes in `bin/`. That lets you iterate on a
  laptop and verify on the board. `pytest tests/ -q` must pass with nothing attached.
- **Report percentiles, not means.** A device that averages fine but stalls every few actions feels broken, and the
  mean hides it. For an assistive device, p95 decides whether someone can use it.
- **Anything shared with a microcontroller stays runtime-portable:** no dataclasses, typing, enums or f-string debug
  specifiers in code that may be copied to a CircuitPython board, and it lives in a clearly marked place.
- **Open devices by stable path**, never by index: `/dev/serial/by-id/...`, `/dev/v4l/by-id/...`,
  `amixer -c <NAME>`. Card numbers change between boots.
- **Prefer a small implementation you can read** over a large dependency, when it really is small. Standard tables
  (braille translation, for example) come from established sources, not hand-rolled copies.
- **Set the CPU governor to `performance` before any timing measurement.** It reverts on every boot, and timings
  taken on the wrong governor are void.

## Measurements

Write measurements into `RESULTS.md` **with the date and what was measured**, not just the conclusion. A conclusion
without its measurement becomes a constraint nobody re-examines. **Record negative results**: they save more time
than any feature.
