#!/bin/bash
# Create the next episode folder from episodes/_template.
# Usage: tools/new-episode.sh "Squat depth explained"   ->  episodes/ep-001-squat-depth-explained/
set -e

[ -z "$1" ] && { echo "usage: $0 \"<episode title>\"" >&2; exit 1; }

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
slug=$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-40 | sed -E 's/-+$//')
last=$(ls -d "$ROOT"/episodes/ep-[0-9][0-9][0-9]-* 2>/dev/null | sed -E 's/.*ep-([0-9]{3}).*/\1/' | sort -n | tail -1)
num=$(printf '%03d' $(( 10#${last:-0} + 1 )))
dest="$ROOT/episodes/ep-$num-$slug"

cp -R "$ROOT/episodes/_template" "$dest"
mkdir -p "$dest/clips" "$dest/narration" "$dest/edit"  # empty dirs aren't tracked by git
sed -i '' "s/<working title>/$1/" "$dest/brief.md"
sed -i '' "s/^title:$/title: $1/; s/^episode:$/episode: ep-$num/" "$dest/script.md"
echo "episodes/ep-$num-$slug"
