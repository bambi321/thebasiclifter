#!/usr/bin/env python3
"""Render vertical (1080x1920) shorts from a plan of clip segments.

    python3 tools/render_shorts.py shorts/batch-01/plan.json [--only 03-squat-ramp]

Each short is a list of segments cut from catalogued clips. A segment is rendered with one of three
layouts (crop / fit / native), tonemapped from HLG to SDR, sped up if asked, and labelled with text,
a running timer or a rep counter. The segments are joined, music is mixed under the gym audio, and
the result is written as <id>.mp4 next to the plan. Originals are only read, never written.

Decoding uses VideoToolbox and ffmpeg runs under `nice` with capped threads, so the laptop stays
usable while it works.
"""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ROOT / "library/clips"
W, H, FPS = 1080, 1920, 30
FONT = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
NICE = ["nice", "-n", "10"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"ffmpeg failed:\n{' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r


def clip_path(name):
    hits = list(CLIPS.glob(f"*/{name}/{name}.mov"))
    if not hits:
        raise SystemExit(f"clip not found: {name}")
    return hits[0]


def text_filters(seg, tmp, idx, seg_dur):
    """drawtext filters for labels, the timer and the rep counter. Text goes through textfiles, so
    nothing needs filtergraph escaping."""
    out = []

    def draw(text, size, y, start=0, end=None, box=False):
        tf = tmp / f"t{idx}_{len(out)}.txt"
        tf.write_text(text)
        end = seg_dur if end is None else end
        opts = (f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize={size}:fontcolor=white"
                f":borderw={max(4, size // 18)}:bordercolor=black@0.85:text_align=C:x=(w-text_w)/2:y={y}"
                f":enable='between(t,{start:.3f},{end:.3f})'")
        if box:
            opts += ":box=1:boxcolor=black@0.35:boxborderw=24"
        out.append(opts)

    for t in seg.get("text", []):
        draw(t["text"], t.get("size", 96), t.get("y", 300), t.get("start", 0), t.get("end"))
    if "timer" in seg:  # running seconds, frozen at stop
        s, e = seg["timer"]["start"], seg["timer"]["stop"]
        draw(f"%{{eif:min(max(t-{s},0),{e - s}):d}}s", 200, "h*0.62", s, seg["timer"].get("hold", seg_dur))
    if "reps" in seg:  # the count steps up at each listed time
        times = seg["reps"]
        for i, t0 in enumerate(times):
            t1 = times[i + 1] if i + 1 < len(times) else seg_dur
            draw(f"REP {i + 1}", 150, "h*0.64", t0, t1)
    return out


def render_segment(seg, out, tmp, idx):
    src = clip_path(seg["clip"])
    speed = seg.get("speed", 1)
    dur_src = seg["out"] - seg["in"]
    seg_dur = dur_src / speed
    layout = seg.get("layout", "crop")
    cx = seg.get("cx", 0.5)

    # Geometry first (at low resolution where possible), then tonemap
    if layout == "native":  # shot vertically; ffmpeg's autorotate gives 1080x1920
        geo = f"scale={W}:{H}:flags=lanczos,{TONEMAP}"
        v = f"[0:v]{geo}"
    elif layout == "crop":  # cut a full-height 9:16 window centred on cx
        geo = (f"crop=ih*9/16:ih:min(max(iw*{cx}-ih*9/32\\,0)\\,iw-ih*9/16):0,"
               f"scale={W}:{H}:flags=lanczos,{TONEMAP}")
        v = f"[0:v]{geo}"
    else:  # fit: whole landscape frame over a blurred, zoomed copy of itself
        zoom = seg.get("zoom", 1.0)  # >1 crops the foreground a little to fill more width
        v = (f"[0:v]scale=1920:1080,{TONEMAP},split[a][b];"
             f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.08[bg];"
             f"[b]crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})*{cx}:(ih-ih/{zoom})/2,scale={W}:-2[fg];"
             f"[bg][fg]overlay=0:(H-h)/2")
    v += f",setpts=(PTS-STARTPTS)/{speed},fps={FPS},setsar=1"
    for f in text_filters(seg, tmp, idx, seg_dur):
        v += "," + f
    v += "[v]"

    gym = seg.get("gym_audio", 1.0) if speed == 1 else 0
    if gym:
        a = f"[0:a]atrim=0:{dur_src},asetpts=PTS-STARTPTS,volume={gym},aresample=48000,aformat=channel_layouts=stereo[a]"
    else:
        a = f"anullsrc=r=48000:cl=stereo,atrim=0:{seg_dur}[a]"
    graph = tmp / f"g{idx}.txt"
    graph.write_text(v + ";" + a)

    run(NICE + ["ffmpeg", "-loglevel", "error", "-y", "-threads", "4", "-hwaccel", "videotoolbox",
                "-ss", str(seg["in"]), "-t", str(dur_src), "-i", str(src),
                "-/filter_complex", str(graph), "-map", "[v]", "-map", "[a]",
                "-c:v", "h264_videotoolbox", "-b:v", "16M", "-profile:v", "high",
                "-c:a", "pcm_s16le", "-t", f"{seg_dur:.3f}", str(out)])
    return seg_dur


def music_start(track):
    """First moment the track reaches close to its loudest short-term level, so the short opens on
    the beat rather than on an ambient intro."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(track), "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True)
    pts = [(float(t), float(s)) for t, s in re.findall(r"t:\s*([\d.]+)\s+TARGET.*?S:\s*(-?[\d.]+)", r.stderr)]
    if not pts:
        return 0.0
    loud = max(s for _, s in pts)
    return next(t for t, s in pts if s >= loud - 2) - 3  # the short-term window lags by 3 s


def render_short(short, out_dir):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        parts, total = [], 0.0
        for i, seg in enumerate(short["segments"]):
            p = tmp / f"s{i:02d}.mov"
            total += render_segment(seg, p, tmp, i)
            parts.append(p)
        (tmp / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        joined = tmp / "joined.mov"
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i",
             str(tmp / "list.txt"), "-c", "copy", str(joined)])

        out = out_dir / f"{short['id']}.mp4"
        music = short.get("music")
        if music:
            track = (ROOT / music["file"]).resolve()
            start = music.get("start", music_start(track))
            fade = max(total - 1.5, 0)
            a = (f"[1:a]atrim={start}:{start + total},asetpts=PTS-STARTPTS,volume={music.get('gain', 0.8)},"
                 f"afade=t=in:d=0.3,afade=t=out:st={fade}:d=1.5[m];"
                 f"[0:a][m]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
            inputs = ["-i", str(joined), "-i", str(track)]
        else:
            a = "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
            inputs = ["-i", str(joined)]
        run(NICE + ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", a,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-movflags", "+faststart", str(out)])
        print(f"{out.relative_to(ROOT)}  {total:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--only", nargs="*", help="short ids to render")
    args = ap.parse_args()
    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text())
    for short in plan["shorts"]:
        if not args.only or short["id"] in args.only:
            render_short(short, plan_path.parent)


if __name__ == "__main__":
    main()
