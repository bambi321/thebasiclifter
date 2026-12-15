# The Basic Lifter

Source repo for **[The Basic Lifter](https://www.youtube.com/@thebasiclifter)** on YouTube: scripts,
research, narration, footage and edit drafts for every episode, plus the Claude Code skills that help
make them.

```
idea ──► write-script ──► fact-check ──► record ──► draft-edit ──► finish in Resolve ──► publish
          script.md       fact-check.md   clips/       timeline.fcpxml
          research.md                     narration/
```

---

## Repo layout

```
thebasiclifter/
├── channel/                    Who we are and how we sound. Read by every skill.
│   ├── about.md                Audience, niche, positioning  ← fill this in first
│   ├── style-guide.md          Voice, structure, editing conventions
│   ├── ideas.md                Backlog of future episode ideas
│   └── episode-log.md          Published episodes (for callbacks and avoiding repeats)
│
├── episodes/                   One folder per episode
│   ├── _template/              Copied by tools/new-episode.sh
│   └── ep-001-squat-depth/
│       ├── brief.md            Your few-line description of the episode
│       ├── research.md         Sourced research brief           (fact-check skill)
│       ├── outline.md          Proposed structure + open questions (write-script skill)
│       ├── script.md           Narration script to read         (write-script skill)
│       ├── fact-check.md       Claim-by-claim verification      (fact-check skill)
│       ├── clips/              Footage shot for this episode (you on camera, lifts, gym)
│       ├── narration/          Voiceover recordings read from script.md
│       └── edit/               Generated drafts                 (draft-edit skill)
│           ├── edit-plan.json      the cut, as data
│           ├── timeline.fcpxml     import into DaVinci Resolve
│           └── editor-notes.md     clip-by-clip reasoning + to-do markers
│
├── library/                    Reusable assets across episodes
│   ├── clips/
│   │   ├── talking-head/       Reusable on-camera bits (intros, sign-offs)
│   │   ├── training/           Lift footage, one folder per clip (.mov + .md + .webm)
│   │   └── b-roll/             Gym, equipment, cutaways
│   ├── music/
│   ├── sfx/
│   └── graphics/               Logos, lower thirds, thumbnails
│
├── shorts/                     Vertical short-form videos, one folder per batch
│   └── batch-01/
│       ├── plan.json           the cuts, text and music for each short
│       ├── shorts.md           titles, captions, hashtags, pre-posting checks
│       └── *.mp4               rendered shorts (local only)
│
├── tools/new-episode.sh        Create the next episode folder
├── tools/render_shorts.py      Render shorts from a plan.json (crop/fit to 9:16, timers, rep counters, music)
└── .claude/skills/             Claude Code skills (see below)
```

### Naming and cataloguing footage

Drop footage into a category folder (e.g. `library/clips/training/`) with its camera name
(`IMG_3147.MOV`), and ask Claude to catalogue it. The **`catalog-clips`** skill looks through each
clip, names it descriptively, and gives it **its own folder** with three files:

```
library/clips/training/2026-11-24_snatch_5kg-plates_vertical_01/
├── 2026-11-24_snatch_5kg-plates_vertical_01.mov    original: the master, used by Resolve
├── 2026-11-24_snatch_5kg-plates_vertical_01.md     metadata: lift, load, angle, every rep with timestamps, tags
└── 2026-11-24_snatch_5kg-plates_vertical_01.webm   viewing copy: open in a browser to watch (with audio)
```

The `.md` files are tracked in git even though the videos aren't, so footage stays searchable. Just
ask *"do I have a clip of a paused snatch catch?"*, or run
`grep -ril "pause" library/clips --include=*.md`.

The naming pattern is `YYYY-MM-DD_<lift>_<detail>[_vertical]_NN`. Other examples:

- Episode clips: `episodes/ep-003-…/clips/talking-head-take2.mp4`, `deadlift-side-140kg.mov`
- Library clips: `library/clips/training/2026-12-02_squat_side-view_01/`
- Narration: `episodes/ep-003-…/narration/vo-01-hook.wav`, `vo-02-point1.wav` (one file per section is easiest)

### Watching footage and preparing it for Resolve

iPhone footage is HEVC (H.265) 10-bit HDR. Keep the originals exactly as they are: they're the
masters, and the Resolve timelines point at them.

- **Reviewing footage:** `catalog-clips` makes a small viewing copy of each clip, `<clip>.webm`,
  in the clip's folder (720p with audio, converted to normal SDR colour). **Open it in a browser**:
  drag it into Chrome or Firefox, or run `open -a "Google Chrome" <clip>.webm`. VS Code's built-in
  player shows the video but **can't play the audio** (a VS Code limitation, tested Nov 2026).
  Viewing copies are git-ignored and can be regenerated:
  `python3 .claude/skills/draft-edit/scripts/make_previews.py library/clips`.
  Quick alternative: select the `.mov` in Finder and press Space.
- **Smooth editing in Resolve:** select the clips in the Media Pool, right-click › **Generate Proxy
  Media**. Resolve edits with the proxies and exports from the originals.
- **Colour in Resolve:** set **Project Settings › Color Management › Color science** to **DaVinci
  YRGB Color Managed**, with output colour space **SDR Rec.709**. The HDR footage then looks
  correct, and you'll export a standard SDR video for YouTube. Without this, the footage looks flat
  and washed out.

### Where media lives

**Only text goes to git.** These stay on this disk only and are never pushed (see `.gitignore`):

- **Video:** originals and `.webm` viewing copies, any format, matched case-insensitively.
- **Audio:** narration recordings, music, SFX.
- **Images:** thumbnails, graphics, phone photos.
- **`episodes/*/edit/`:** generated drafts. They contain local file paths and can be regenerated.

Git tracks scripts, research, outlines, clip metadata (`.md`), skills and tools. **Back up the media
separately** (external drive, iCloud/Dropbox, etc.), because git doesn't back it up.

Git doesn't track empty folders, so a fresh clone won't have the empty media folders. They come back
as soon as files are added, and `tools/new-episode.sh` creates each episode's `clips/`,
`narration/` and `edit/` folders itself.

---

## Skills

Open Claude Code in this folder and ask in plain English. The matching skill loads automatically, or
you can invoke it directly with `/write-script`, `/fact-check` or `/draft-edit`.

### 1. `write-script`: narration script from a short idea

> *"Write a script for an episode on why beginners don't need to max out every week, about 10 minutes."*

Creates the episode folder if needed, researches the topic first, proposes an outline for your OK,
then writes `script.md`. The script includes section markers, estimated timings, `[B-ROLL: …]` and
`[ON-SCREEN TEXT: …]` cues, and `[VERIFY]` flags on any claim it couldn't source.

### 2. `fact-check`: research and verification

> *"Research progressive overload for beginners."* → `research.md`
> *"Fact-check the script for ep-004."* → `fact-check.md`

**Research mode** produces a sourced evidence brief: bottom line, key findings with confidence
ratings, myths, quotable stats and a full source list. **Check mode** pulls out every claim in a
script and gives each a verdict (✅ accurate · 🟡 needs nuance · ❌ inaccurate · ❔ unverifiable).
It suggests corrected wording and flags safety issues. It prefers meta-analyses and position stands,
never invents citations, and treats "couldn't verify" as a problem rather than a pass. Standards are
in `.claude/skills/fact-check/references/source-standards.md`.

### 3. `draft-edit`: rough cut for DaVinci Resolve

> *"Build a draft edit for ep-004. It's a talking-head breakdown of squat depth, use some of the old squat footage from the library."*

1. Analyses every clip with ffmpeg: metadata, scene changes, speech and silence, contact sheets of
   frames that Claude looks at, and transcripts if Whisper is installed.
2. Plans the cut: trims dead air, picks the best takes, follows the script's structure, covers
   narration with relevant footage from the episode and the library, and adds markers for titles and
   missing shots.
3. Writes `edit-plan.json`, then builds `timeline.fcpxml` and `editor-notes.md`.
4. Imports it into Resolve as a new timeline. It never overwrites an existing one.

### 4. `catalog-clips`: rename, describe and search footage

> *"I've dropped new clips into library/clips/training, catalogue them."* · *"Find me a clip of a heavy snatch catch."*

Looks through new clips, renames them, and writes a searchable `<clip>.md` next to each one. See
*Naming and cataloguing footage* above.

**Timeline layout in Resolve:** V1/A1 main footage · V2+ B-roll overlays · A2 narration · A3 music
· A4 SFX · timeline markers for to-dos (red = missing footage).

---

## Setup

Needed on this machine: **ffmpeg** (installed), **Python 3** (installed), **DaVinci Resolve**
(installed, 21.2).

Recommended:

```sh
# Speech transcripts make take-picking and B-roll placement much more accurate (Apple Silicon)
pip3 install mlx-whisper
```

Getting drafts into Resolve. Use whichever of these works for you:

| Option | How | Notes |
|---|---|---|
| Resolve menu (recommended) | Run `.claude/skills/draft-edit/scripts/install_resolve_menu.sh` once, then in Resolve: **Workspace › Scripts › Edit › Import Basic Lifter Draft** | Works in free Resolve. Imports the latest draft into the open project. |
| Automatic from Claude | Resolve **Studio**: Preferences › System › General › External scripting using = **Local** | Claude imports the timeline itself. |
| Manual | **File › Import › Timeline…** → `episodes/<ep>/edit/timeline.fcpxml` | Always works. |

## Episode checklist

- [ ] `tools/new-episode.sh "Title"` and write `brief.md`
- [ ] Research → script (`write-script`)
- [ ] Fact-check (`fact-check`) and fix everything under *Must fix*
- [ ] Record: talking head → `clips/`, voiceover → `narration/`, B-roll → `clips/` or `library/`
- [ ] Draft edit (`draft-edit`) → finish in Resolve
- [ ] Publish and add a row to `channel/episode-log.md`
- [ ] Move any reusable footage into `library/clips/`
