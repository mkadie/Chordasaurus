> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# Expression: the other half of a chord

**Status, 17 Dec 2026: an idea with a plan. None of it is built.**

In her TED talk [The enchanting music of sign language](https://www.ted.com/talks/christine_sun_kim_the_enchanting_music_of_sign_language)
(2015), the Deaf sound artist Christine Sun Kim compares ASL to a piano chord: hand shape, face, body and speed all land
together, and changing one changes the meaning.

Chordasaurus already plays chords, but they only choose **what** is said. The voice then says every phrase the same
way. This page is about using the same press to choose **how** it is said.

## What this device can sense today

| signal | here today? | notes |
|---|---|---|
| **Speed and hold time** | **Yes** | the firmware sends every press and release with a time in milliseconds, and the talker logs them |
| **Force** | No | the keys are on/off switches |
| **Posture, face** | No | there is no motion sensor or camera in the unit |

## What we would try first

- **Hold to mean it.** The thumb press that speaks a phrase carries the strength: a tap is normal, a longer hold is
  stronger. The tap still counts on release and never waits for a timer, so ordinary speech is no slower.
- **The knob as a tone picker.** Turn to choose a tone, then speak. It's the plain alternative that "hold to mean it"
  has to beat.
- **A private cue first.** The vibration motor can tell the user which tone is coming before the room hears it.
- **Results a listener can't miss:** louder or softer, faster or slower, a laugh or a sigh, a face on the screen.

Three rules stay as they are. One phrase stays one menu item: five tones do not become five entries. Learned key paths
never move, so any suggestion gets its own place. And no tone is shown by sound alone or by screen alone.

**First test, no new hardware:** ask for "normal" and "strong" on the same phrase, in random order, and see how well
hold time alone tells them apart. Slow can also mean tired, or still reading the menu. If it can't be controlled on
purpose, this stops here.

## For people who can't press ten keys

A chord doesn't have to be fingers. One switch held while the head turns is two things at once; so is a hard puff with
raised brows. That work needs sensors this device doesn't have, so it gets its own project:

**Upcoming: `capture_emotion`.** Timing, force, posture and face, read on a small offline board such as the UNO Q and
**taught by the person using it**. They choose their own movements and what each one does. The device does not guess
anyone's feelings. It will plug into talkers like this one as a separate module. *The repository is not public yet; the
link will go here.*

## What this is not

It isn't ASL. ASL is a full language, and a signer's face carries grammar as well as feeling (see the limits in
[`ASL.md`](ASL.md)). We borrow one idea, that meaning can be simultaneous, and Deaf reviewers should tell us where we
have it wrong.
