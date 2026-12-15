#!/usr/bin/env python3
"""Turn an edit plan (JSON) into an FCPXML timeline that DaVinci Resolve imports.

Track layout in Resolve after import:
  V1 / A1   "main"       - primary storyline (talking head / A-roll), back to back
  V2, V3..  "overlays"   - B-roll / cutaways laid over V1 ("track": 2, 3, ...)
  A2        "narration"  - voiceover
  A3        "music"
  A4        "sfx"

See ../references/edit-plan-schema.md for the plan format.

Usage:
  build_timeline.py PLAN.json [--out timeline.fcpxml] [--notes editor-notes.md]
"""

import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[4]

# fps -> frame duration as a Fraction of a second
STANDARD_RATES = {
    23.976: Fraction(1001, 24000), 24: Fraction(1, 24), 25: Fraction(1, 25),
    29.97: Fraction(1001, 30000), 30: Fraction(1, 30), 50: Fraction(1, 50),
    59.94: Fraction(1001, 60000), 60: Fraction(1, 60),
}
AUDIO_LANES = {"narration": -1, "music": -2, "sfx": -3}
DEFAULT_GAIN = {"music": -18.0, "sfx": -6.0}


def frame_duration(fps):
    nearest = min(STANDARD_RATES, key=lambda r: abs(r - fps))
    if abs(nearest - fps) > 0.05:
        sys.exit(f"Unsupported frame rate {fps}; use one of {sorted(STANDARD_RATES)}")
    return nearest, STANDARD_RATES[nearest]


def snap(seconds, fd):
    """Seconds -> whole frames on grid fd, returned as a Fraction of seconds."""
    return round(Fraction(seconds).limit_denominator(1_000_000) / fd) * fd


def t(value):
    """Fraction seconds -> FCPXML rational time string."""
    value = Fraction(value)
    if value.denominator == 1:
        return f"{value.numerator}s"
    return f"{value.numerator}/{value.denominator}s"


def resolve_path(p):
    path = Path(p)
    return (path if path.is_absolute() else REPO_ROOT / path).resolve()


def probe(path):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        sys.exit(f"ffprobe failed on {path}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    fmt = data["format"]
    info = {"duration": float(fmt.get("duration", 0)), "video": None, "audio": None,
            "timecode": fmt.get("tags", {}).get("timecode")}
    for s in data["streams"]:
        if s["codec_type"] == "video" and not info["video"] and s.get("disposition", {}).get("attached_pic") != 1:
            num, _, den = s.get("avg_frame_rate", "0/1").partition("/")
            fps = float(num) / float(den or 1) if float(den or 1) else 0
            if not fps:
                num, _, den = s.get("r_frame_rate", "30/1").partition("/")
                fps = float(num) / float(den or 1)
            info["video"] = {"width": s["width"], "height": s["height"], "fps": fps}
            info["timecode"] = info["timecode"] or s.get("tags", {}).get("timecode")
        elif s["codec_type"] == "audio" and not info["audio"]:
            info["audio"] = {"channels": s.get("channels", 2), "rate": int(s.get("sample_rate", 48000))}
        elif s["codec_type"] == "data" and s.get("tags", {}).get("timecode"):
            info["timecode"] = info["timecode"] or s["tags"]["timecode"]
    return info


def timecode_seconds(tc, fps):
    """'HH:MM:SS:FF' (or ';' for drop frame) -> seconds. Resolve honours source timecode."""
    if not tc:
        return Fraction(0)
    parts = tc.replace(";", ":").split(":")
    if len(parts) != 4:
        return Fraction(0)
    h, m, s, f = (int(x) for x in parts)
    nominal = round(fps)
    _, fd = frame_duration(fps)
    total_frames = (h * 3600 + m * 60 + s) * nominal + f
    if ";" in tc and nominal in (30, 60):  # drop-frame correction
        drop = 2 if nominal == 30 else 4
        total_minutes = h * 60 + m
        total_frames -= drop * (total_minutes - total_minutes // 10)
    return total_frames * fd


class Builder:
    def __init__(self, plan):
        self.plan = plan
        self.assets = {}   # resolved path -> asset record
        self.formats = {}  # (w, h, fd) -> format id
        self.next_id = 1
        self.resources = ET.Element("resources")

    def new_id(self):
        rid = f"r{self.next_id}"
        self.next_id += 1
        return rid

    def format_for(self, width, height, fd):
        key = (width, height, fd)
        if key not in self.formats:
            rid = self.new_id()
            ET.SubElement(self.resources, "format", id=rid, frameDuration=t(fd),
                          width=str(width), height=str(height), colorSpace="1-1-1 (Rec. 709)")
            self.formats[key] = rid
        return self.formats[key]

    def asset_for(self, file):
        path = resolve_path(file)
        if path in self.assets:
            return self.assets[path]
        if not path.exists():
            sys.exit(f"Missing media file: {file}")
        info = probe(path)
        rid = self.new_id()
        src_fd = frame_duration(info["video"]["fps"])[1] if info["video"] else Fraction(1, 48000)
        start = timecode_seconds(info["timecode"], info["video"]["fps"]) if info["video"] else Fraction(0)
        duration = snap(info["duration"], src_fd) if info["video"] else Fraction(info["duration"]).limit_denominator(48000)
        attrs = {"id": rid, "name": path.stem, "start": t(start), "duration": t(duration),
                 "hasVideo": "1" if info["video"] else "0", "hasAudio": "1" if info["audio"] else "0"}
        if info["video"]:
            attrs["format"] = self.format_for(info["video"]["width"], info["video"]["height"], src_fd)
        if info["audio"]:
            attrs.update(audioSources="1", audioChannels=str(info["audio"]["channels"]),
                         audioRate=str(info["audio"]["rate"]))
        asset = ET.SubElement(self.resources, "asset", **attrs)
        ET.SubElement(asset, "media-rep", kind="original-media", src="file://" + quote(str(path)))
        rec = {"id": rid, "path": path, "start": start, "duration": duration, "src_fd": src_fd,
               "has_video": bool(info["video"]), "has_audio": bool(info["audio"])}
        self.assets[path] = rec
        return rec

    def clip_times(self, item, asset, fd):
        """Return (source_start, duration) for an item, both as Fractions of a second."""
        src_in = snap(item.get("in", 0), asset["src_fd"])
        if item.get("duration") is not None:
            out = Fraction(item["in"] if "in" in item else 0) + Fraction(item["duration"])
        elif item.get("out") is not None:
            out = Fraction(item["out"])
        else:
            out = asset["duration"]
        out = min(Fraction(out).limit_denominator(1_000_000), asset["duration"])
        duration = snap(out - src_in, fd)
        if duration <= 0:
            sys.exit(f"Clip {item.get('file')} has zero/negative length (in={item.get('in')}, out={item.get('out')})")
        return asset["start"] + src_in, duration

    def build(self):
        plan = self.plan
        main = plan.get("main", [])

        fps = plan.get("fps")
        if not fps:
            first_video = next((self.asset_for(i["file"]) for i in main + plan.get("overlays", [])
                                if probe(resolve_path(i["file"]))["video"]), None)
            fps = 1 / first_video["src_fd"] if first_video else 30
        fps, fd = frame_duration(float(fps))
        width, height = plan.get("width", 1920), plan.get("height", 1080)
        seq_format = self.format_for(width, height, fd)

        # 1. Lay out the primary storyline (V1/A1), back to back unless "at" is given.
        spine_items, cursor = [], Fraction(0)
        for item in main:
            asset = self.asset_for(item["file"])
            src_start, dur = self.clip_times(item, asset, fd)
            at = snap(item["at"], fd) if item.get("at") is not None else cursor
            if abs(at - cursor) <= fd:  # absorb frame-rounding drift from snapping in/out points
                at = cursor
            if at < cursor:
                sys.exit(f"main clip {item['file']} at {float(at)}s overlaps the previous main clip (ends {float(cursor)}s)")
            if at > cursor:
                spine_items.append({"type": "gap", "offset": cursor, "duration": at - cursor, "start": Fraction(0)})
            spine_items.append({"type": "clip", "item": item, "asset": asset, "offset": at,
                                "duration": dur, "start": src_start})
            cursor = at + dur

        # 2. Everything else is a connected clip at an absolute timeline position.
        connected = []
        for item in plan.get("overlays", []):
            lane = int(item.get("track", 2)) - 1
            if lane < 1:
                sys.exit("overlay track must be 2 or higher (V1 is the main storyline)")
            connected.append((item, lane))
        for role, lane in AUDIO_LANES.items():
            role_cursor = Fraction(0)
            for item in plan.get(role, []):
                item = {**item, "_role": role}
                if item.get("at") is None:  # sequential, like the main storyline
                    item["at"] = float(role_cursor)
                connected.append((item, lane))
                asset = self.asset_for(item["file"])
                _, dur = self.clip_times(item, asset, fd)
                role_cursor = snap(item["at"], fd) + dur

        placed, end = [], cursor
        for item, lane in connected:
            if item.get("at") is None:
                sys.exit(f"overlay {item['file']} needs an 'at' time")
            asset = self.asset_for(item["file"])
            src_start, dur = self.clip_times(item, asset, fd)
            at = snap(item["at"], fd)
            placed.append({"item": item, "asset": asset, "lane": lane, "at": at, "duration": dur, "start": src_start})
            end = max(end, at + dur)
        for m in plan.get("markers", []):
            end = max(end, snap(m["at"], fd) + fd)
        if end > cursor:
            spine_items.append({"type": "gap", "offset": cursor, "duration": end - cursor, "start": Fraction(0)})
        if not spine_items:
            sys.exit("Plan is empty.")

        # 3. Emit XML.
        root = ET.Element("fcpxml", version="1.9")
        root.append(self.resources)
        library = ET.SubElement(root, "library")
        event = ET.SubElement(library, "event", name=plan.get("event", "The Basic Lifter"))
        project = ET.SubElement(event, "project", name=plan.get("title", "Draft"))
        sequence = ET.SubElement(project, "sequence", format=seq_format, duration=t(end), tcStart="0s",
                                 tcFormat="DF" if fd.denominator in (30000, 60000) else "NDF",
                                 audioLayout="stereo", audioRate="48k")
        spine = ET.SubElement(sequence, "spine")

        def parent_for(at):
            for el in spine_items:
                if el["offset"] <= at < el["offset"] + el["duration"]:
                    return el
            return spine_items[-1]

        for el in spine_items:
            el["children"], el["markers"] = [], []
        for p in placed:
            parent_for(p["at"])["children"].append(p)
        for m in plan.get("markers", []):
            parent_for(snap(m["at"], fd))["markers"].append(m)

        for el in spine_items:
            if el["type"] == "gap":
                node = ET.SubElement(spine, "gap", name="Gap", offset=t(el["offset"]),
                                     duration=t(el["duration"]), start=t(el["start"]))
            else:
                node = self.clip_node(spine, el["item"], el["asset"], el["offset"], el["start"], el["duration"])
            # Connected clips/markers are positioned in the parent's local (source) time.
            for p in sorted(el["children"], key=lambda c: (c["lane"], c["at"])):
                local = el["start"] + (p["at"] - el["offset"])
                child = self.clip_node(node, p["item"], p["asset"], local, p["start"], p["duration"])
                child.set("lane", str(p["lane"]))
            for m in el["markers"]:
                local = el["start"] + (snap(m["at"], fd) - el["offset"])
                ET.SubElement(node, "marker", start=t(local), duration=t(fd),
                              value=m.get("name", "Note"), note=m.get("note", ""))

        self.timeline = {"fps": fps, "fd": fd, "end": end, "spine": spine_items, "placed": placed}
        return root

    def clip_node(self, parent, item, asset, offset, start, duration):
        role = item.get("_role")
        node = ET.SubElement(parent, "asset-clip", ref=asset["id"], offset=t(offset), start=t(start),
                             duration=t(duration), name=item.get("name") or asset["path"].stem)
        if role:
            node.set("audioRole", "dialogue" if role == "narration" else "music" if role == "music" else "effects")
        mute = item.get("mute", role is None and parent.tag != "spine")  # overlays default to muted
        if asset["has_video"] and mute:
            node.set("srcEnable", "video")
        if item.get("note"):
            ET.SubElement(node, "note").text = item["note"]
        gain = item.get("gain_db", DEFAULT_GAIN.get(role))
        if asset["has_audio"] and (gain is not None or mute):
            ET.SubElement(node, "adjust-volume", amount=f"{-96 if mute else gain}dB")
        return node


def editor_notes(plan, timeline):
    def tc(sec):
        sec = float(sec)
        return f"{int(sec // 60):02d}:{sec % 60:05.2f}"

    lines = [f"# {plan.get('title', 'Draft')} - editor notes", "",
             f"Timeline: {timeline['fps']} fps, {plan.get('width', 1920)}x{plan.get('height', 1080)}, "
             f"length {tc(timeline['end'])}", ""]
    if plan.get("summary"):
        lines += [plan["summary"], ""]
    lines += ["| Timeline | Track | Clip | Source in | Length | Why |", "|---|---|---|---|---|---|"]
    rows = []
    for el in timeline["spine"]:
        if el["type"] == "clip":
            rows.append((el["offset"], "V1", el["item"], el["asset"], el["start"], el["duration"]))
    for p in timeline["placed"]:
        track = f"V{p['lane'] + 1}" if p["lane"] > 0 else {-1: "A2 narration", -2: "A3 music", -3: "A4 sfx"}[p["lane"]]
        rows.append((p["at"], track, p["item"], p["asset"], p["start"], p["duration"]))
    for at, track, item, asset, start, dur in sorted(rows, key=lambda r: (r[0], r[1])):
        src_in = start - asset["start"]
        lines.append(f"| {tc(at)} | {track} | `{asset['path'].relative_to(REPO_ROOT) if asset['path'].is_relative_to(REPO_ROOT) else asset['path']}` "
                     f"| {tc(src_in)} | {float(dur):.2f}s | {item.get('note', '')} |")
    if plan.get("markers"):
        lines += ["", "## Markers", ""]
        lines += [f"- **{tc(m['at'])}** {m.get('name', '')}: {m.get('note', '')}" for m in sorted(plan["markers"], key=lambda m: m["at"])]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", help="FCPXML output path (default: next to the plan, timeline.fcpxml)")
    ap.add_argument("--notes", help="Markdown editor notes path (default: next to the plan, editor-notes.md)")
    args = ap.parse_args()

    plan_path = Path(args.plan)
    plan = json.loads(plan_path.read_text())
    builder = Builder(plan)
    root = builder.build()
    ET.indent(root)

    out = Path(args.out) if args.out else plan_path.with_name("timeline.fcpxml")
    with open(out, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n')
        f.write(ET.tostring(root, encoding="unicode"))
        f.write("\n")
    notes = Path(args.notes) if args.notes else plan_path.with_name("editor-notes.md")
    notes.write_text(editor_notes(plan, builder.timeline))
    # Lets the Resolve menu script find the newest draft (see install_resolve_menu.sh).
    latest = REPO_ROOT / ".cache" / "latest-draft.json"
    latest.parent.mkdir(parents=True, exist_ok=True)
    latest.write_text(json.dumps({"fcpxml": str(out.resolve()), "plan": str(plan_path.resolve())}))
    tl = builder.timeline
    print(f"wrote {out} ({float(tl['end']):.1f}s @ {tl['fps']} fps, "
          f"{sum(e['type'] == 'clip' for e in tl['spine'])} main clips, {len(tl['placed'])} connected clips)")
    print(f"wrote {notes}")


if __name__ == "__main__":
    main()
