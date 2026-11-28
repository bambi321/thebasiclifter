# Edit plan schema

`build_timeline.py` reads one JSON object. All times are **seconds** (decimals are fine) and are
snapped to the timeline's frame grid. File paths are repo-relative (absolute paths also work).

```json
{
  "title": "EP003 Squat Depth - Draft v1",
  "summary": "One or two sentences on the cut, copied into editor-notes.md.",
  "fps": 30,
  "width": 1920,
  "height": 1080,

  "main": [
    {"file": "episodes/ep-003-squat-depth/clips/A001.mp4", "in": 4.2, "out": 17.8,
     "name": "Hook", "note": "Strongest delivery of the hook line"},
    {"file": "episodes/ep-003-squat-depth/clips/A002.mp4", "in": 1.0, "out": 42.5,
     "note": "Point 1 - what 'parallel' means", "at": 20.0}
  ],

  "overlays": [
    {"file": "library/clips/b-roll/squat-side-2025-10.mp4", "in": 12.0, "out": 16.0, "at": 22.5,
     "track": 2, "note": "Shows hip crease below knee while talking about parallel"}
  ],

  "narration": [
    {"file": "episodes/ep-003-squat-depth/narration/vo-01.wav", "at": 64.0, "note": "Section 2 VO"}
  ],

  "music": [
    {"file": "library/music/lofi-01.mp3", "in": 0, "out": 120, "at": 0, "gain_db": -20}
  ],

  "sfx": [],

  "markers": [
    {"at": 3.0, "name": "Title card", "note": "Big text: 'Are you squatting deep enough?'", "color": "Yellow"},
    {"at": 88.0, "name": "NEED", "note": "Front-on squat, knees tracking over toes, ~4s", "color": "Red"}
  ]
}
```

## Fields

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Timeline name in Resolve. Include a version, e.g. "Draft v2". |
| `summary` | no | Copied into the editor notes. |
| `fps` | no | 23.976, 24, 25, 29.97, 30, 50, 59.94 or 60. Default: the first video clip's rate. |
| `width`/`height` | no | Default 1920×1080. |
| `main` | no | Primary storyline, **V1 + A1**. Clips are placed back to back. Give `at` to leave a gap before a clip (a gap shows as black, so put a red marker on it). |
| `overlays` | no | Cutaways on **V2+** (`track`: 2 = V2, 3 = V3). `at` is required. Audio is muted by default; set `"mute": false` to keep it. |
| `narration` | no | Voiceover on **A2**. Sequential if `at` is omitted. |
| `music` | no | **A3**. Defaults to -18 dB. |
| `sfx` | no | **A4**. Defaults to -6 dB. |
| `markers` | no | Timeline markers. `color`: Blue, Cyan, Green, Yellow, Red, Pink, Purple, Fuchsia, Rose, Lavender, Sky, Mint, Lemon, Sand, Cocoa, Cream. |

Per-clip fields:

| Field | Meaning |
|---|---|
| `file` | Media path. |
| `in` | Source in-point (seconds from the start of the file). Default 0. |
| `out` / `duration` | Source out-point, or a length instead. Default: end of file. |
| `at` | Timeline position. |
| `name` | Clip name shown in Resolve. Default: file name. |
| `note` | Why this clip is here. Goes into the editor notes. |
| `gain_db` | Clip volume adjustment. |
| `mute` | `true` drops the clip's own audio (e.g. a main clip covered by narration). |

## Rules the builder enforces

- `main` clips may not overlap each other.
- `in`/`out` are clamped to the file's length. A clip whose length comes out to zero or less is an error.
- Every overlay needs an `at`.
