# Shorts batch 01: 22 Dec snatch + clean and jerk session

8 shorts, 2 per theme. Pick 5 to post. All are 1080×1920, 30 fps, **no music** (add trending audio
in the app; slow-mo sections are silent), cut from the catalogued clips in
`library/clips/training/2026-12-22_*` (originals untouched). Re-render any short after editing
`plan.json` with:

```sh
python3 tools/render_shorts.py shorts/batch-01/plan.json --only <id>
```

## Before posting anything (must check)

- [ ] **Bar weight and left-side plates.** The camera only shows the right side. Shorts 01, 02 and 06
      put loads or bests on screen based on that side.
- [ ] **Short 01** says "CURRENT BEST 60 KG (132 LB)" over the clip 06 snatch. That's only true if
      the bar is 20 kg and the left side matched (2 × green 10). If it wasn't 60, change the text to
      "TODAY'S TOP SNATCH: XX KG" or drop the best.
- [ ] **Short 02** shows "CLEAN & JERK BEST 90 KG (198 LB)" (from your workout snapshot) over cleans,
      not a clean and jerk. Fine as context, but you may prefer the day's clean load once confirmed.
- [ ] **Short 08** quotes front squat 120 kg and clean ~90 kg from `work/workout-snapshot-15-Dec-2026.md`.
      Confirm they're still current.
- [ ] **Short 04** avoids naming the jerk type (catalogue saw a bent-knee catch, no split). Say
      "push jerk" or "power jerk" in the caption only once you've confirmed it.
- [ ] Watch each one with sound: gym audio is at full level, and slow-mo and sped-up sections are silent.

---

## Theme: impressive lifts

### 01 · Snatch top set, slow-mo — `01-snatch-top-set-slowmo.mp4` (15.2 s)
Clip 06 snatch 1 at full speed → the same rep at 0.5× ("0.5x" tag) → snatch 3 at full speed.
- **Thumbnail:** `01-snatch-top-set-slowmo-thumbnail.png` (MY TOP / SNATCH / IN SLOW MO)
- **Title:** My top snatch, in slow motion
- **Caption:** Top snatch of the session. Slowed down so you can see the turnover. #snatch #weightlifting #olympiclifting #slowmo
- **Notes:** Strongest hook of the batch. Depends on the 60 kg check above.

### 02 · Heaviest cleans, slow-mo — `02-clean-heavy-slowmo.mp4` (16.2 s)
Clip 07 clean 3 at full speed → same rep at 0.5× → clean 5 at full speed.
- **Thumbnail:** `02-clean-heavy-slowmo-thumbnail.png` (HEAVIEST / CLEANS / OF THE DAY)
- **Title:** Heaviest cleans of the day
- **Caption:** Last sets of cleans. Front squat catch every rep. #clean #weightlifting #olympiclifting #slowmo
- **Notes:** Cleanest catch footage of the session.

## Theme: form control

### 03 · Same groove, every rep — `03-snatch-same-groove.mp4` (12.9 s)
Clip 06's three snatches with the resets cut, REP 1/2/3 labels.
- **Thumbnail:** `03-snatch-same-groove-thumbnail.png` (SAME / GROOVE. / EVERY REP.)
- **Title:** Three snatches, same groove
- **Caption:** Consistency over load. Three reps, same position every time. #snatch #weightlifting #technique
- **Notes:** Shortest and loops well. Reuses the same reps as 01, so don't post both on the same day.

### 04 · Overhead control — `04-overhead-control.mp4` (31.8 s)
Clip 08 jerk + 3 locked-out dips → clip 09 rear-view clean + jerk + overhead squat, labelled per step.
- **Thumbnail:** `04-overhead-control-thumbnail.png` (OWN THE / LOCKOUT)
- **Title:** Own the lockout
- **Caption:** Jerk, then make the overhead position boring. Dips under the bar, then a clean + jerk + overhead squat complex. #jerk #cleanandjerk #weightlifting #overhead
- **Notes:** Longest of the batch. If retention matters, the second half (complex) works on its own.

## Theme: warm-ups

### 05 · Empty-bar warm-up — `05-empty-bar-warm-up.mp4` (25.3 s)
Clip 01: bottom-position hold (2×) → empty-bar overhead reps (1.5×) → overhead squat + hold.
- **Thumbnail:** `05-empty-bar-warm-up-thumbnail.png` (MY OLYMPIC / LIFTING / WARM-UP)
- **Title:** My Olympic lifting warm-up
- **Caption:** Before any plates go on: sit in the bottom, empty bar overhead, overhead squat. #warmup #weightlifting #olympiclifting #mobility
- **Notes:** Step 2 is labelled "EMPTY BAR OVERHEAD" because the catalogue couldn't tell snatches from snatch-grip presses. Name the drill if you want.

### 06 · Snatch warm-up ramp — `06-snatch-warm-up-ramp.mp4` (21.4 s)
One rep from each stage: empty bar (clip 01) → 10 kg plates (02) → 10 + 5 (04) → two 10s a side (06).
- **Thumbnail:** `06-snatch-warm-up-ramp-thumbnail.png` (HOW I / RAMP UP / TO A HEAVY / SNATCH)
- **Title:** How I ramp up to a heavy snatch
- **Caption:** Empty bar to top set in four jumps. #snatch #warmup #weightlifting
- **Notes:** Plate labels assume both sides matched. Clip 04's 5 kg plate was only seen on the right.

## Theme: educational / asking for tips

### 07 · Rate my snatch (from behind) — `07-rate-my-snatch.mp4` (12.2 s)
Clip 03 rear-view snatch at full speed → same rep at 0.5× → snatch 2.
- **Thumbnail:** `07-rate-my-snatch-thumbnail.png` (WHAT WOULD / YOU FIX?)
- **Title:** Self-taught snatch. What would you fix?
- **Caption:** Two years self-taught. Rear view, slowed down. Give me one cue and I'll try the best one next session. #snatch #weightlifting #formcheck
- **Notes:** The on-screen promise ("I'll try the best one") commits you to a follow-up short, which could be useful content.

### 08 · What's holding my clean back? — `08-fix-my-clean.mp4` (13.5 s)
Clip 07 clean 4 (the one with the 2 s bottom hold) at full speed → same rep at 0.5×.
- **Thumbnail:** `08-fix-my-clean-thumbnail.png` (FRONT SQUAT / 120 KG. / CLEAN 90. / WHY?)
- **Title:** Front squat 120, clean 90. Why?
- **Caption:** My front squat is well ahead of my clean. Technique or strength? Tell me what you see. #clean #weightlifting #formcheck
- **Notes:** Ties straight into the Chinese-principles episode (more technique volume). Good to pin a
  comment linking it once that's out.

## Look

Rendered with the house grade in `tools/render_shorts.py`: HLG tonemapped at npl 140, light
denoise (hqdn3d), sharpening (unsharp 0.9), contrast +6 (eq 1.06), x264 CRF 15. Text copies your posted
shorts (CapCut "There is no rush"): Helvetica Neue Condensed Black, letter-spaced 5% and slightly
thickened, flat warm white (#FCF8F4), tight line spacing, lower-middle of the frame. Captions **type on
letter by letter** (about 14 a second, thin cursor while typing) and cut off without a fade. Slow-mo is
marked with a **"0.5x" tag** lower right (Avenir Next Demi Bold, each character fading in). Every short
**fades to black** over its last 1.5 s. Each has a **thumbnail** (`<id>-thumbnail.png`): its
thumbnail text in the caption font on black. Change the text in `plan.json` and run with `--thumbs`.

<!-- Built by Claude on 2026-12-23 from the clip catalogue. Rep timings for slowed reps were checked at
6 frames/s. Lift loads are not confirmed (see checks). -->
