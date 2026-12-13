# Exploded-view animation of the case in Fusion

**What it shows:** the PCBWay plastics set for the cabled-LCD contest build, starting assembled and coming apart into
an exploded view. **Where it goes:** the Hackster entry (§7 of `docs/HACKSTER.md`) and the Chordasaurus YouTube
playlist. **Who makes it:** T-Rex, in Fusion. Fusion does not run on the Linux bench machine, so these steps are
written for you to follow. Expect about 15–20 minutes.

## 1. Open the candidate design

1. Open `chord_braille_candidate` (made from `mech/case/fusion/chord_braille_candidate.step`, see
   `docs/FUSION-CANDIDATE.md`). It holds only the contest set, with the new key labels, so there is nothing to hide.
2. **Your choice:** `9_boards_reference`. On, the boards, UNO Q and LCD show as blocks, so people see what the
   plastics hold. Off, it is plastics only.

## 2. Make the explode (Animation workspace)

1. Workspace switcher (top left) > **ANIMATION**. A storyboard opens, with the assembled design at time 0.
2. For a quick result, select everything visible and use **Transform > Auto Explode: All Levels**, then adjust the
   slider. For a clearer story, do a **manual explode** instead: move the playhead, then use **Transform >
   Transform Components** (it records each move on the timeline), one step at a time:

   | Time | Move | Distance |
   |---|---|---|
   | 0–1 s | hold assembled, slow orbit | — |
   | 1–3 s | top panel, with its keys and bezel, straight up | +60 mm Z |
   | 3–4.5 s | the 10 top keys up, out of the panel | +25 mm |
   | 4.5–5.5 s | bezel insert up, out of the panel | +15 mm |
   | 5.5–7.5 s | tub straight down | −60 mm Z |
   | 7.5–9 s | the 8 back keys down, out of the tub | −25 mm |
   | 9–10 s | support frame (and the board blocks, if shown) sideways | ±30 mm X |
   | 10–12 s | hold exploded, slow orbit | — |

3. **Camera:** with the playhead at 0 s, set an isometric view like the thumbnail (`docs/photos/fusion-design.png`).
   Turn on **View > Record View**, move the playhead and orbit a little at 1 s and again at 10–12 s. Too much camera
   movement makes the parts hard to follow.
4. Press play and check that nothing passes through anything else on the way out.

## 3. Publish

1. **Publish > Publish Video**: Current storyboard, custom size **1920 × 1080**, then save it as an MP4.
2. Upload it to the Chordasaurus playlist and paste the link into §7 of `docs/HACKSTER.md`, where the TODO is. A
   short GIF of the same thing also works well as the second image on Hackster.
3. Save the design. The storyboard is kept in the `.f3d`, so the animation ships with the Fusion file the
   judges download.

**Why do it in Fusion rather than render it elsewhere:** the contest scores Fusion use (10 points), and an
animation in the Animation workspace shows the assembly the judges will open themselves.
