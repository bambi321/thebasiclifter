---
name: draft-edit
description: Build a rough-cut draft of a The Basic Lifter episode as a DaVinci Resolve timeline (FCPXML). Use when the user asks to edit, assemble, rough-cut, or draft the video for an episode, or to pull clips/footage together for Resolve. Accepts a short description of what the video is about, analyses the episode's clips and narration (plus relevant library footage from past recordings), and writes an edit plan, an importable timeline and editor notes.
---

# Draft edit → DaVinci Resolve

Produce a **draft** the user will finish by hand in Resolve. The goal is a sensible structure with the
right clips in the right order and nothing important missing, so the user's manual editing starts from
something good. It does not need to be a finished cut.

## Inputs

- **Episode folder**: `episodes/<ep-id>/`. If the user doesn't name one, use the most recently
  modified episode and confirm the choice in one line.
- **Description**: what the video is about, in the user's words. If none is given, fall back to
  `brief.md`, then `script.md`.
- Media:
  - `episodes/<ep-id>/clips/`: footage recorded for this episode (talking head, lifts, gym)
  - `episodes/<ep-id>/narration/`: voiceover audio recorded from `script.md`
  - `library/clips/`: reusable footage from past recordings (B-roll, intros, demos)
  - `library/music/`, `library/sfx/`: music and sound effects

## Workflow

### 1. Analyse the media

```sh
python3 .claude/skills/draft-edit/scripts/analyze_media.py \
  episodes/<ep-id>/clips episodes/<ep-id>/narration \
  --out episodes/<ep-id>/edit/media-index.json
python3 .claude/skills/draft-edit/scripts/analyze_media.py library \
  --out .cache/library-index.json
```

Results are cached, so re-runs only process new files. For each file the index gives duration, fps,
resolution, a VFR flag, scene changes, speech segments (`audio_analysis.speech_segments`), loudness,
a transcript if Whisper is installed, and a `contact_sheet` JPEG of 12 evenly spaced frames, with their
times listed in `contact_sheet_times` (row-major, 4 per row).

**Read the clip metadata first.** Catalogued library clips live in their own folders
(`library/clips/<category>/<name>/`), each holding the original, a `<name>.md` (written by the
`catalog-clips` skill) and a `.webm` viewing copy. The `.md` has a timestamped "Moments" table and
"Good for" notes. Search those for footage that fits each section
(`grep -ril "<term>" library/clips --include=*.md`) and use their timestamps as starting in/out
points. If a clip has no `.md`, catalogue it first with `catalog-clips`.

**Look at the footage.** Read the contact sheets for every episode clip and for any library clip
you're considering. Note what's in shot: the lift, the angle, whether the user is talking to camera,
lighting quality, and setup or dead footage at the start and end. To check a specific moment, extract
a frame:
`ffmpeg -loglevel error -ss <sec> -i <file> -frames:v 1 -vf scale=640:-2 .cache/frame.jpg`

If transcripts are missing (no Whisper installed), use the speech segments plus `script.md` to infer
which take is which. Tell the user that `pip install mlx-whisper` would make this much more accurate.

### 2. Decide the structure

Read `channel/style-guide.md` for pacing and format conventions, and `script.md` if it exists. The
script's section markers (`[HOOK]`, `[B-ROLL: ...]`, etc.) are the best guide to structure and to
where B-roll belongs. Use the usual shape: hook (first ~15s) → intro/promise → main points → recap →
call to action/end screen.

Editing rules:
- **Trim dead air.** Cut each talking clip to its speech segments, with about 0.15s of breathing room
  either side. Cut long internal pauses (>0.8s) into separate clips.
- **Pick the best take.** When the transcript shows the same line repeated, keep the last complete
  take unless an earlier one is clearly better (the last take is usually the keeper).
- **Cover narration with visuals.** Voiceover over a blank screen is never right. Under narration,
  put footage of the thing being described: episode clips first, then library footage.
- **Library footage** should be relevant to the topic. Don't reuse a library clip that appeared in
  the last episode's plan unless it's a recurring element (intro or outro).
- **Every cut and overlay gets a `note`** saying why it's there (e.g. "covers 'brace before you
  descend'"). The notes go into the editor notes.
- **Markers** go anywhere the user must act: missing footage, text/graphic/title cards, a fact
  flagged in `fact-check.md`, a music change, or the end screen. Use a red marker for gaps that
  would block publishing.
- Don't invent media. If a section has no suitable footage, leave a gap on V1 with a red marker saying
  what's needed (e.g. "NEED: side-on deadlift lockout, ~4s").

### 3. Write the edit plan

Write `episodes/<ep-id>/edit/edit-plan.json` following `references/edit-plan-schema.md` (read it
first). Use repo-relative paths. If a draft already exists, write `edit-plan-v2.json` (v3, ...)
instead of overwriting, and bump the title.

### 4. Build the timeline

```sh
python3 .claude/skills/draft-edit/scripts/build_timeline.py episodes/<ep-id>/edit/edit-plan.json
```

This writes `timeline.fcpxml` and `editor-notes.md` next to the plan. Fix any errors it reports
(overlaps, missing files, out-of-range in/out points) and re-run.

### 5. Get it into Resolve

Try the terminal import first:
```sh
python3 .claude/skills/draft-edit/scripts/import_to_resolve.py episodes/<ep-id>/edit/timeline.fcpxml \
  --plan episodes/<ep-id>/edit/edit-plan.json
```
If it can't connect (terminal scripting needs Resolve Studio with External scripting = Local), tell
the user to use **Workspace › Scripts › Edit › Import Basic Lifter Draft** inside Resolve. If that
menu item isn't there, run `scripts/install_resolve_menu.sh` once to add it. The manual fallback is
**File › Import › Timeline…** and pick the `.fcpxml`.

### 6. Report back

Give a short summary: runtime, the section-by-section structure with timestamps, which library clips
were used, every red "NEED" marker, and any VFR warnings. Point to `editor-notes.md` for the
clip-by-clip detail.

## Technical notes

- **Timeline format**: the default is 1920×1080 at the frame rate of the main footage. Use 3840×2160
  if most footage is 4K and the user wants a 4K master. Mixed frame rates are fine because Resolve
  conforms them.
- **Variable frame rate** (`video.vfr: true`, common with phone footage) can cause audio drift in
  Resolve. If any main clip is VFR, offer to conform it first:
  `ffmpeg -i in.mp4 -vf fps=30 -c:v prores_ks -profile:v 1 -c:a pcm_s16le episodes/<ep-id>/clips/conformed/<name>.mov`
  Then point the plan at the conformed copies.
- **HDR footage** (iPhone: `color_transfer` arib-std-b67 / HLG) needs the Resolve project set to
  DaVinci YRGB Color Managed with SDR Rec.709 output, or it looks washed out. Remind the user of this
  when you hand over a draft that contains HDR clips. Always point the plan at the original files,
  never at the `.webm` files in clip folders, which are low-quality viewing copies.
- **Source timecode** is read from the file and handled automatically. Always give `in`/`out` as
  seconds from the start of the file, as shown in the media index.
