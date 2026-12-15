---
name: write-script
description: Write the full narration script for a The Basic Lifter episode from a short description of what the user wants to talk about. Use when the user asks to write, draft, outline or rework a script, voiceover, or talking points for a video. Produces a ready-to-read script.md with section markers, B-roll cues and timing that the fact-check and draft-edit skills build on.
---

# Write the narration script

Turn a short idea ("why beginners shouldn't max out every week") into a script the user can read
straight from a screen or teleprompter, which then drives the edit.

## Inputs

- **Description**: what the episode is about. That's all the user needs to give.
- **Optional**: target length (default 8–12 minutes), format (talking head, voiceover with B-roll,
  or mixed; default mixed), and must-include points.
- **Context to read first**:
  - `channel/about.md`: audience, positioning, what the channel is and isn't.
  - `channel/style-guide.md`: voice, tone, banned phrases, recurring segments, intro/outro wording.
  - `channel/episode-log.md`: past episodes, so you can call back to them and avoid repeating them.
  - `channel/ideas.md`: the ideas backlog. If the episode comes from an idea there, use its angle
    and notes, and move it to the *In progress* table.
  - `episodes/<ep-id>/research.md` if it exists.

## Workflow

1. **Set up the episode.** If there's no episode folder yet, create one:
   `./tools/new-episode.sh "<short title>"`. That creates `episodes/ep-NNN-slug/` from the template.
   Write the user's description into `brief.md`.
2. **Research first.** If `research.md` doesn't exist, run the **fact-check** skill in research
   mode before writing. Don't write a factual script from memory. If the user explicitly wants a fast
   first draft, write it, mark every unsourced claim `[VERIFY]`, and say so.
3. **Pick an angle and outline.** Propose a one-line promise ("By the end you'll know exactly how
   deep to squat and why"), a hook, and 3–5 main points in a logical order. **Write the outline to
   `episodes/<ep-id>/outline.md`** in the format below. Then give a short summary in chat, point to
   the file, and wait for the user's OK. It's cheap to change at this stage. The user can answer the
   open questions inline in the file, so re-read it before writing the script. When the user
   approves, set `status: approved`. Skip this step if the user said to just write it.
4. **Write the script** in the format below.
5. **Self-check before handing over:**
   - Every factual sentence traces back to a source in `research.md` (add `[n]` citations in a
     comment) or is marked `[VERIFY]`.
   - Read it aloud in your head. Keep sentences under about 25 words, use contractions, and avoid
     tongue-twisters and sentences that run out of breath.
   - Wording is about 150 words per minute. Check the word count against the target length.
   - The hook delivers on its promise in the body. No clickbait the video doesn't pay off.
6. **Hand off.** Set `status: scripted` in `outline.md`. Report the estimated runtime, the outline,
   and the number of `[VERIFY]` items. Then recommend running **fact-check** in check mode before
   recording.

Every result goes into a Markdown file in the episode folder (`brief.md`, `research.md`,
`outline.md`, `script.md`). Chat messages only summarise the file and link to it. Nothing that
matters should exist only in the conversation.

## Outline format (`episodes/<ep-id>/outline.md`)

```markdown
---
episode: ep-NNN
title: <working title>
target_length: <n> min (about <words> words @ 150 wpm)
format: <talking head | voiceover | mixed>
status: awaiting approval    # awaiting approval → approved → scripted
---

# Outline: <title>

**Promise:** *"<one line>"*

## Structure
| Section | Time | Content | Visuals |
|---|---|---|---|

## Facts available for the script
- <fact> (<source short name>) [n]   ← all from research.md

## Open questions
1. **<question>**
   - Answer:
```

## Script format (`episodes/<ep-id>/script.md`)

```markdown
---
title: <working title>
episode: ep-NNN
target_length: 10 min
est_length: 9m40s (1450 words @ 150 wpm)
format: mixed
status: draft        # draft → fact-checked → recorded
---

## [HOOK] 0:00
<!-- Goal: earn the next 30 seconds. Open with the problem, a surprising fact, or a bold claim. -->
Line the user reads.
[B-ROLL: heavy squat that cuts depth, side view]

## [INTRO] 0:20
...

## [POINT 1] <name> ~1:00
...
[ON-SCREEN TEXT: "Hip crease below top of knee"]
[B-ROLL: ...]
<!-- src: [2][4] -->

## [RECAP] ...
## [CTA / OUTRO] ...
```

Cue conventions (draft-edit reads these, so keep them consistent):
- `## [SECTION] mm:ss`: a section header with its estimated start time.
- `[B-ROLL: description]`: the footage that should play over this narration. Be specific about the
  lift, angle and moment.
- `[ON-SCREEN TEXT: "..."]`: a title, stat or graphic.
- `[CAMERA]`: deliver this part to camera (talking head) rather than as voiceover.
- `[PAUSE]`: a deliberate beat.
- `[VERIFY]`: a claim that still needs a source.
- `<!-- ... -->`: notes for the user and editor. Not read aloud.

## Writing guidelines

- Write the way the user talks, not the way a textbook reads. Use second person ("you"), concrete
  examples and gym language the audience already knows. Explain jargon the first time it comes up.
- The hook comes first and the channel name comes later. Never open with "Hey guys, welcome back".
- One idea per paragraph. Give each main point a "so what": what the viewer should do differently.
- Be honest about uncertainty, and keep it short: "The research here is thin, but…" is fine.
- Safety-relevant advice (form, pain, supplements, diet) gets a brief, natural caveat, not a legal
  disclaimer.
- End with a clear next step: try X next session, or watch episode Y. The subscribe ask is one line,
  not a paragraph.
- Style-guide rules override these defaults.
