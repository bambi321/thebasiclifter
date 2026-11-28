#!/usr/bin/env python3
"""Import a generated FCPXML into DaVinci Resolve and add the plan's timeline markers.

Two ways to run it:
  1. From the terminal (needs Resolve open with Preferences > System > General >
     External scripting using = Local; this is a Resolve Studio feature):
       import_to_resolve.py TIMELINE.fcpxml [--plan edit-plan.json] [--project NAME] [--name TIMELINE_NAME]
  2. From inside Resolve (works on the free version): run install_resolve_menu.sh once,
     then Workspace > Scripts > Edit > Import Basic Lifter Draft. It imports the most
     recently built draft (recorded in .cache/latest-draft.json) into the open project.

If neither works: File > Import > Timeline... and pick the .fcpxml.
"""

import argparse
import json
import sys
from pathlib import Path

MODULES = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules/"
MARKER_COLORS = {"Blue", "Cyan", "Green", "Yellow", "Red", "Pink", "Purple", "Fuchsia",
                 "Rose", "Lavender", "Sky", "Mint", "Lemon", "Sand", "Cocoa", "Cream"}


def get_resolve():
    sys.path.append(MODULES)
    try:
        import DaVinciResolveScript as bmd
    except ImportError:
        return None
    return bmd.scriptapp("Resolve")


def import_timeline(resolve, fcpxml, plan, project_name=None, name=None):
    """Import fcpxml into project_name (or the open project if None). Returns a status line."""
    name = name or plan.get("title") or Path(fcpxml).stem
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    if project_name and (not project or project.GetName() != project_name):
        project = pm.LoadProject(project_name) or pm.CreateProject(project_name)
    if not project:
        raise RuntimeError(f"Could not open a Resolve project ({project_name or 'current'})")

    existing = {project.GetTimelineByIndex(i).GetName() for i in range(1, project.GetTimelineCount() + 1)}
    base, n = name, 2
    while name in existing:  # never overwrite an existing timeline (it may have manual edits)
        name = f"{base} ({n})"
        n += 1

    timeline = project.GetMediaPool().ImportTimelineFromFile(
        str(fcpxml), {"timelineName": name, "importSourceClips": True})
    if not timeline:
        raise RuntimeError("Resolve rejected the timeline. Try File > Import > Timeline to see Resolve's error.")
    project.SetCurrentTimeline(timeline)

    fps = float(timeline.GetSetting("timelineFrameRate") or 30)
    added = 0
    for m in plan.get("markers", []):
        color = m.get("color") if m.get("color") in MARKER_COLORS else "Blue"
        if timeline.AddMarker(int(round(m["at"] * fps)), color, m.get("name", "Note"), m.get("note", ""), 1):
            added += 1

    resolve.OpenPage("edit")
    return (f"Imported '{name}' into project '{project.GetName()}' ({timeline.GetTrackCount('video')} video / "
            f"{timeline.GetTrackCount('audio')} audio tracks, {added} markers)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fcpxml")
    ap.add_argument("--plan", help="edit plan JSON; its markers are added as timeline markers")
    ap.add_argument("--project", default="The Basic Lifter", help="Resolve project to load or create")
    ap.add_argument("--name", help="timeline name (default: plan title or file name)")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text()) if args.plan else {}
    resolve = get_resolve()
    if not resolve:
        sys.exit("Could not connect to DaVinci Resolve from the terminal. Either enable Preferences > System > "
                 "General > External scripting using = Local (Studio only), use Workspace > Scripts > Edit > "
                 "Import Basic Lifter Draft inside Resolve, or File > Import > Timeline.")
    try:
        print(import_timeline(resolve, Path(args.fcpxml).resolve(), plan, args.project, args.name))
    except RuntimeError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
