# The Basic Lifter: working notes for Claude

This repo is the production workspace for the YouTube channel The Basic Lifter
(https://www.youtube.com/@thebasiclifter). See README.md for the layout and workflow.

- Read `channel/about.md` and `channel/style-guide.md` before writing anything in the channel's voice.
- **Accuracy is non-negotiable.** No factual claim goes into a script without a source. Never invent
  citations, statistics or quotes. Use the `fact-check` skill's standards.
- Episode folders are `episodes/ep-NNN-slug/`. Create them with `tools/new-episode.sh`, never by hand.
- Media files are git-ignored and are the user's only copy. Never delete, move, rename or overwrite
  anything in `clips/`, `narration/` or `library/`. Write derived media (conformed copies, frames)
  to `.cache/` or a `conformed/` subfolder.
- Never overwrite an existing edit plan, timeline or script the user may have changed. Write a new
  version (`edit-plan-v2.json`) instead, or edit in place only when asked.
- Units and spelling follow `channel/about.md`.
