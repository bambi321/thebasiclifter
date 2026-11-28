#!/usr/bin/env python3
"""Make lightweight WebM viewing copies of video clips for quick review in a browser.

For each video it writes <clip name>.webm next to the original. In the library that's
library/clips/<category>/<clip name>/<clip name>.webm:
  - VP9 + Opus WebM (plays with audio in Chrome/Firefox; VS Code's built-in player shows video only)
  - short side scaled to 720 px, orientation preserved
  - HDR (iPhone HLG / Dolby Vision, or PQ) tone-mapped to SDR Rec.709 so it doesn't look washed out

Originals are never modified. Previews are git-ignored and can be deleted and regenerated at any time.
Existing previews are skipped unless the original is newer or --force is given.

Usage:
  make_previews.py PATH [PATH ...] [--height 720] [--bitrate 1.5M] [--force]
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mxf", ".mts"}
HDR_TRANSFERS = {"arib-std-b67": 203, "smpte2084": 100}  # transfer -> nominal peak luminance for zscale


def color_transfer(path):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
         "-of", "json", str(path)], capture_output=True, text=True)
    streams = json.loads(res.stdout or "{}").get("streams", [])
    return streams[0].get("color_transfer") if streams else None


def video_filter(path, height):
    # Short side -> height, whichever way round the (auto-rotated) frame is.
    scale = f"scale='if(gt(iw,ih),-2,{height})':'if(gt(iw,ih),{height},-2)'"
    npl = HDR_TRANSFERS.get(color_transfer(path))
    if npl is None:
        return f"{scale},format=yuv420p", False
    tonemap = (f"zscale=t=linear:npl={npl},format=gbrpf32le,zscale=p=bt709,"
               "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    return f"{tonemap},{scale}", True


def find_videos(paths):
    for p in map(Path, paths):
        files = [p] if p.is_file() else sorted(p.rglob("*"))
        for f in files:
            if f.is_file() and f.suffix.lower() in VIDEO_EXT and not f.name.startswith("."):
                yield f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--height", type=int, default=720, help="short-side size in pixels")
    ap.add_argument("--bitrate", default="1.5M")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    videos = list(find_videos(args.paths))
    if not videos:
        sys.exit("No videos found.")
    for i, src in enumerate(videos, 1):
        out = src.with_suffix(".webm")
        if out.exists() and out.stat().st_mtime >= src.stat().st_mtime and not args.force:
            print(f"[{i}/{len(videos)}] skip (up to date) {out}")
            continue
        vf, hdr = video_filter(src, args.height)
        print(f"[{i}/{len(videos)}] {src.name} -> {out.name}{' (HDR->SDR)' if hdr else ''}", flush=True)
        tmp = out.with_suffix(".part.webm")
        res = subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vf", vf,
            "-c:v", "libvpx-vp9", "-b:v", args.bitrate, "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1",
            "-c:a", "libopus", "-b:a", "96k", str(tmp)])
        if res.returncode != 0:
            tmp.unlink(missing_ok=True)
            print(f"  failed: {src}", file=sys.stderr)
            continue
        tmp.rename(out)


if __name__ == "__main__":
    main()
