---
name: catalog-clips
description: Analyse new video clips, rename them descriptively, and file each one in its own folder with a searchable metadata .md. Use when the user adds or AirDrops footage into library/clips/ or an episode's clips/ folder and wants it organised, renamed, catalogued, tagged or described, or asks to find a specific clip ("the one where I…", "do I have footage of…").
---

# Catalogue clips

Every clip in `library/clips/<category>/` gets **its own folder**, named with the clip name, which
holds the original and its metadata:

```
library/clips/training/2026-11-24_snatch_5kg-plates_vertical_01/
├── 2026-11-24_snatch_5kg-plates_vertical_01.mov    original (master, used by Resolve)
└── 2026-11-24_snatch_5kg-plates_vertical_01.md     metadata: what happens and when
```

The `.md` is tracked in git, but the `.mov` is not, so the `.md` files are the
permanent, searchable record of the footage. The same layout applies to `episodes/*/clips/` if the
user asks for those to be catalogued.

## Finding clips

Search the metadata, not the videos:
```sh
grep -ril "<term>" library/clips episodes/*/clips --include=*.md
```
Search tags, lift names, moments and "Good for" notes. When you answer, give the clip folder and the
exact timestamp, e.g. `training/2026-11-26_snatch_20kg-plates_03` at 6:35–6:44.

## Cataloguing new clips

A clip needs cataloguing if it sits loose in a category folder rather than in its own clip folder,
has a camera-style name (`IMG_1234.MOV`, `C0042.MP4`), or has no `.md` beside it.

1. **Analyse.** Run
   `python3 .claude/skills/draft-edit/scripts/analyze_media.py <files or folder> --frames 16 --out .cache/<category>-index.json`.
   This gives duration, resolution, orientation (`video.rotation` of ±90 means it was shot
   vertically), recording time (`creation_time` is UTC, so convert it to local time), HDR
   (`color_transfer`) and a contact sheet.
2. **Look.** Read every contact sheet. Then zoom into the moments that matter with 1-fps strips
   written to the scratchpad:
   `ffmpeg -ss <start> -t <secs> -i <clip> -vf "fps=1,scale=200:-2,tile=10x<rows>:padding=2" -frames:v 1 <out>.jpg`
   (frame *k* is at start + *k* seconds). Check each rep or key moment this way, so its time is
   accurate to about ±1 s. Gym audio is too noisy for finding bar drops, so don't rely on it.
3. **Identify** the lift or exercise, the number of reps and what happens in each (caught or missed,
   pauses, lockout), the load as far as the plates show it (read the plate labels and colours, and
   don't guess the total), the camera angle, the framing, and dead time (set-up, rest, walking to
   the camera).
   **Only describe what you can see.** If something is ambiguous, say so in the moments table
   ("unclear: check before using") rather than guessing.
4. **Name it:** `YYYY-MM-DD_<lift>_<load-or-detail>[_vertical]_NN` (lowercase, local recording date,
   NN = order within the session). Examples: `2026-11-24_snatch_5kg-plates_vertical_01`,
   `2026-12-02_squat_side-view_01`, `2026-12-02_talking-head_kitchen_01`.
5. **File it.** Create the folder `<category>/<name>/` and move the original into it as
   `<name>.<ext>`, with the extension in lowercase:
   `mkdir -p <category>/<name> && mv -n <original> <category>/<name>/<name>.mov`.
   Check that the move succeeded before carrying on.
6. **Write the metadata** `<category>/<name>/<name>.md` in this format:

```markdown
---
clip: <name>.<ext>
original_name: <camera file name>
recorded: YYYY-MM-DD HH:MM (local)
duration: m:ss
format: <WxH @ fps, landscape | shot vertically (portrait)>, <HDR (HLG) | SDR>
lift: <lift or "talking head" / "b-roll">
plates: <what the plates show>
tags: [<lift>, <style e.g. technique/heavy/pause>, <orientation>, <angle>, <notable content>]
---

# <Readable title>

<2–3 sentences: what the clip is, which parts are useful, how much dead time there is.>

- **Camera:** <placement, angle, framing>
- **Equipment:** <bar, plates, accessories>
- **Wearing:** <outfit, which helps match continuity between clips>
- **Location:** <where>

## Moments

| Time | What happens |
|---|---|

## Good for

<Which edits or episode sections the best moments suit.>

<!-- Catalogued by Claude on <date> from sampled frames. Rep times were checked frame by frame
(about ±1 s). Longer ranges are approximate. -->
```

7. **Transcribe clips with speech** (talking head, to-camera narration). Gym clips don't need this.
   whisper.cpp runs locally with the model at `~/.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin`:
   ```sh
   ffmpeg -loglevel error -y -i <clip> -vn -ac 1 -ar 16000 -c:a pcm_s16le <scratchpad>/<name>.wav
   whisper-cli -m ~/.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin -f <scratchpad>/<name>.wav -l en -osrt -of <scratchpad>/<name> -np
   ```
   - Fix obvious mishearings (e.g. "man's fear" → "manosphere", "cleaner jerk" → "clean and
     jerk", lowercase "i" → "I"). Then save the result as `<name>.srt` in the clip folder. It
     imports straight into Resolve and YouTube as subtitles.
   - In the `.md`, add `subtitles: <name>.srt` to the frontmatter and two extra sections. A
     **Script coverage** table maps the transcript to the sections of the episode's `script.md`
     (hook, intro, pillars, outro), noting restarts and false starts. A **Narration** table holds
     every line with its `m:ss` time.
   - Name and describe takes by what's said, e.g. `pilot-hook-takes`, `pilot-full-run`,
     `mic-test`.
   - If the model file is missing, ask the user before downloading it (~550 MB, from
     huggingface.co/ggerganov/whisper.cpp).
8. **Verify.** Each clip folder should contain `<name>.<ext>` and `<name>.md`, plus `<name>.srt`
   for transcribed clips.
9. **Report** a table of old name → clip folder with a one-line description, plus anything ambiguous
   the user should confirm (e.g. total weight, or an unclear section).

## Rules

- Never delete, overwrite or re-encode the original. Only move or rename it, with `mv -n`.
- If a `.md` already exists, update it instead of replacing it. The user may have edited it (e.g.
  added the bar weight).
- Moving a clip invalidates its analysis cache entry, which is harmless. It's re-analysed on the
  next run.
