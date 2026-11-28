#!/usr/bin/env python3
"""Analyse video/audio files so Claude can plan an edit.

For every media file found under the given paths this records:
  - technical metadata (duration, fps, VFR flag, resolution, codecs, timecode)
  - scene-change timestamps (video)
  - a contact sheet JPEG of evenly spaced frames (video) for visual review
  - speech/silence segments and loudness (audio)
  - a timestamped transcript, if a Whisper package is installed

Results are cached in <repo>/.cache/analysis/ keyed on path + size + mtime, so
re-running only processes new or changed files.

Usage:
  analyze_media.py PATH [PATH ...] [--out FILE] [--frames 12] [--transcribe auto|off] [--force]
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mxf", ".webm", ".mts", ".braw"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".aif", ".aiff", ".ogg"}

REPO_ROOT = Path(__file__).resolve().parents[4]
CACHE_DIR = REPO_ROOT / ".cache" / "analysis"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(Path(path).resolve())


def parse_rate(rate):
    if not rate or rate in ("0/0", "0"):
        return None
    num, _, den = rate.partition("/")
    den = den or "1"
    return float(num) / float(den) if float(den) else None


def probe(path):
    res = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip())
    data = json.loads(res.stdout)
    fmt = data.get("format", {})
    info = {
        "duration": float(fmt.get("duration", 0) or 0),
        "size_bytes": int(fmt.get("size", 0) or 0),
        "creation_time": fmt.get("tags", {}).get("creation_time"),
        "timecode": fmt.get("tags", {}).get("timecode"),
        "video": None,
        "audio": None,
    }
    for s in data.get("streams", []):
        tags = s.get("tags", {})
        if s.get("codec_type") == "video" and info["video"] is None and s.get("disposition", {}).get("attached_pic") != 1:
            r_rate = parse_rate(s.get("r_frame_rate"))
            avg_rate = parse_rate(s.get("avg_frame_rate"))
            rotation = tags.get("rotate")
            for sd in s.get("side_data_list", []):
                if "rotation" in sd:
                    rotation = sd["rotation"]
            info["video"] = {
                "codec": s.get("codec_name"),
                "width": s.get("width"),
                "height": s.get("height"),
                "fps": round(avg_rate or r_rate or 0, 3),
                "r_frame_rate": s.get("r_frame_rate"),
                "avg_frame_rate": s.get("avg_frame_rate"),
                # Phones record variable frame rate; Resolve can drift on VFR media.
                "vfr": bool(r_rate and avg_rate and abs(r_rate - avg_rate) > 0.05),
                "pix_fmt": s.get("pix_fmt"),
                "rotation": rotation,
            }
            info["timecode"] = info["timecode"] or tags.get("timecode")
        elif s.get("codec_type") == "audio" and info["audio"] is None:
            info["audio"] = {
                "codec": s.get("codec_name"),
                "channels": s.get("channels"),
                "sample_rate": int(s.get("sample_rate", 0) or 0),
            }
        elif s.get("codec_type") == "data" and tags.get("timecode"):
            info["timecode"] = info["timecode"] or tags["timecode"]
    return info


def scene_changes(path, threshold=0.35):
    res = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an",
        "-vf", f"scale=320:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-",
    ])
    return [round(float(t), 2) for t in re.findall(r"pts_time:([0-9.]+)", res.stderr)]


def contact_sheet(path, duration, frames, out_path):
    cols = 4
    rows = max(1, -(-frames // cols))
    times = [round(duration * (i + 0.5) / frames, 2) for i in range(frames)]
    res = run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
        "-vf", f"fps={frames}/{max(duration, 0.1)},scale=384:-2,tile={cols}x{rows}:padding=4:color=black",
        "-frames:v", "1", "-q:v", "4", str(out_path),
    ])
    if res.returncode != 0 or not out_path.exists():
        return None, []
    return out_path, times


def speech_segments(path, duration, noise_db=-35, min_silence=0.6):
    res = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence},volumedetect", "-f", "null", "-",
    ])
    err = res.stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[0-9.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", err)]
    silences = list(zip(starts, ends + [duration] * (len(starts) - len(ends))))
    speech, cursor = [], 0.0
    for s, e in silences:
        if s - cursor > 0.3:
            speech.append([round(cursor, 2), round(s, 2)])
        cursor = max(cursor, e)
    if duration - cursor > 0.3:
        speech.append([round(cursor, 2), round(duration, 2)])
    mean = re.search(r"mean_volume: (-?[0-9.]+) dB", err)
    peak = re.search(r"max_volume: (-?[0-9.]+) dB", err)
    return {
        "mean_volume_db": float(mean.group(1)) if mean else None,
        "max_volume_db": float(peak.group(1)) if peak else None,
        "speech_segments": speech,
        "speech_seconds": round(sum(e - s for s, e in speech), 2),
    }


def transcribe(path):
    """Return (engine, segments) using whichever Whisper package is installed."""
    try:
        import mlx_whisper  # Apple Silicon, fastest on Mac
        out = mlx_whisper.transcribe(str(path), path_or_hf_repo="mlx-community/whisper-small-mlx")
        return "mlx_whisper", [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()} for s in out["segments"]]
    except ImportError:
        pass
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", compute_type="int8")
        segs, _ = model.transcribe(str(path), vad_filter=True)
        return "faster_whisper", [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
    except ImportError:
        pass
    try:
        import whisper
        out = whisper.load_model("small").transcribe(str(path))
        return "openai_whisper", [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()} for s in out["segments"]]
    except ImportError:
        return None, None


def cache_key(path):
    st = path.stat()
    return hashlib.sha1(f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:16]


def analyse(path, frames, do_transcribe, force):
    key = cache_key(path)
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists() and not force:
        cached = json.loads(cache_file.read_text())
        # Upgrade a cached entry with a transcript if transcription is now possible.
        if not (do_transcribe and cached.get("has_audio") and cached.get("transcript") is None):
            return cached

    info = probe(path)
    entry = {
        "file": rel(path),
        "kind": "video" if info["video"] else "audio",
        "has_audio": info["audio"] is not None,
        **info,
    }
    if info["video"]:
        sheet, times = contact_sheet(path, info["duration"], frames, CACHE_DIR / f"{key}.jpg")
        entry["contact_sheet"] = rel(sheet) if sheet else None
        entry["contact_sheet_times"] = times
        entry["scene_changes"] = scene_changes(path)
    if info["audio"]:
        entry["audio_analysis"] = speech_segments(path, info["duration"])
        entry["transcript"] = None
        if do_transcribe and entry["audio_analysis"]["speech_seconds"] > 1:
            engine, segs = transcribe(path)
            if engine:
                entry["transcript_engine"] = engine
                entry["transcript"] = segs
    cache_file.write_text(json.dumps(entry, indent=2))
    return entry


def find_media(paths):
    for p in paths:
        p = Path(p)
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in VIDEO_EXT | AUDIO_EXT and not f.name.startswith("."):
                    if not is_viewing_copy(f):
                        yield f


def is_viewing_copy(f):
    """A .webm made by make_previews.py sits next to its original (same name, other extension)."""
    return f.suffix.lower() == ".webm" and any(
        s.stem == f.stem and s.suffix.lower() in VIDEO_EXT - {".webm"} for s in f.parent.iterdir())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", help="write the combined index JSON here (default: stdout)")
    ap.add_argument("--frames", type=int, default=12, help="frames per contact sheet")
    ap.add_argument("--transcribe", choices=["auto", "off"], default="auto")
    ap.add_argument("--force", action="store_true", help="ignore the cache")
    args = ap.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    files = list(find_media(args.paths))
    if not files:
        sys.exit("No media files found.")

    index, warned = [], False
    for i, f in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {rel(f)}", file=sys.stderr)
        try:
            entry = analyse(f, args.frames, args.transcribe == "auto", args.force)
        except Exception as e:  # keep going; one bad file shouldn't stop the run
            entry = {"file": rel(f), "error": str(e)}
        if entry.get("has_audio") and entry.get("transcript") is None and args.transcribe == "auto" and not warned:
            print("note: no Whisper package installed; transcripts skipped (pip install mlx-whisper)", file=sys.stderr)
            warned = True
        index.append(entry)

    out = json.dumps({"repo_root": str(REPO_ROOT), "files": index}, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(out)
        print(f"wrote {args.out} ({len(index)} files)", file=sys.stderr)
    else:
        print(out)


if __name__ == "__main__":
    main()
