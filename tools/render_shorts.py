#!/usr/bin/env python3
"""Render vertical (1080x1920) shorts from a plan of clip segments.

    python3 tools/render_shorts.py shorts/batch-01/plan.json [--only 03-squat-ramp] [--thumbs]

--thumbs makes only the thumbnails, without re-rendering the videos.

Each short is a list of segments cut from catalogued clips. A segment is rendered with one of three
layouts (crop / fit / native), tonemapped from HLG to SDR, sped up if asked, and labelled with text,
a running timer or a rep counter. Every segment gets the same grade: a light denoise, then sharpening
and a small contrast lift. The segments are joined, music (if the plan has any) is mixed under the gym
audio, and the result is written as <id>.mp4 next to the plan. Originals are only read, never written.

Text copies the captions on the channel's posted shorts (CapCut's "There is no rush" template):
- Captions: Helvetica Neue Condensed Black, letter-spaced 5% and thickened with a same-colour edge,
  flat warm white, tight line spacing. They type on letter by letter with a thin cursor, line by line,
  and cut off without a fade. Set "type": 0 on a text for a static caption.
- Tags ("style": "tag", e.g. "0.5x" over slow motion): Avenir Next Demi Bold, lower right, each
  character fading in.
- Every short fades to black over its last 1.5 s ("fade_out" on the short to change it).
- A short with a "thumbnail": {"text": ...} also gets <id>-thumbnail.png: the text in the caption font
  on black, sized to fill the width and centred so it survives square and 3:4 grid crops.
The fonts live in .cache/fonts/ (extracted from the macOS .ttc collections with fontTools, since drawtext
only loads the first face of a collection; the caption font's advance widths are widened by 50 units).
The caption font falls back to DIN Condensed if the file is missing.

Decoding uses VideoToolbox, encoding uses x264 for quality, and ffmpeg runs under `nice` with capped threads, so the laptop stays
usable while it works.
"""
import argparse
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ROOT / "library/clips"
W, H, FPS = 1080, 1920, 30
FONT = ROOT / ".cache/fonts/HelveticaNeueCondensedBlack-tracked.ttf"
if not FONT.exists():
    FONT = Path("/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf")
TAG_FONT = ROOT / ".cache/fonts/AvenirNextDemiBold.ttf"
CREAM = "0xFCF8F4"  # measured from the posted shorts' captions
LINE = 0.92         # caption line pitch as a share of font size
CPS = 14            # typewriter letters per second (the posted shorts use about 12-30)
TYPE_MAX = 2.0      # long captions type faster so none takes more than this many seconds
# npl=140 keeps HLG footage brighter than 203, which left the gym dark and muddy
TONEMAP = ("zscale=t=linear:npl=140,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
# Denoise before sharpening so the sensor grain isn't sharpened with the detail. Contrast 1.06 is
# about +6 on a phone editor's slider.
GRADE = "hqdn3d=2:1.5:4:3,unsharp=5:5:0.9:5:5:0,eq=contrast=1.06"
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


class Metrics:
    """Advance widths from a TrueType font, read with the standard library, so typed text can be laid
    out at its final position before all of it is on screen. Kerning is ignored (a pixel or two)."""

    def __init__(self, path):
        d = Path(path).read_bytes()
        tables = {d[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">I", d[20 + 16 * i:24 + 16 * i])[0]
                  for i in range(struct.unpack(">H", d[4:6])[0])}
        self.upm = struct.unpack(">H", d[tables["head"] + 18:tables["head"] + 20])[0]
        hh = tables["hhea"]
        self.ascent = struct.unpack(">h", d[hh + 4:hh + 6])[0]
        n = struct.unpack(">H", d[hh + 34:hh + 36])[0]
        self.adv = [struct.unpack(">H", d[tables["hmtx"] + 4 * i:tables["hmtx"] + 4 * i + 2])[0] for i in range(n)]
        self.cmap = {}
        c = tables["cmap"]
        for i in range(struct.unpack(">H", d[c + 2:c + 4])[0]):
            plat, enc, off = struct.unpack(">HHI", d[c + 4 + 8 * i:c + 12 + 8 * i])
            t = c + off
            if struct.unpack(">H", d[t:t + 2])[0] == 4 and (plat, enc) in ((0, 1), (0, 3), (3, 1)):
                self._format4(d, t)
                break

    def _format4(self, d, t):
        segs = struct.unpack(">H", d[t + 6:t + 8])[0] // 2
        arr = lambda o: struct.unpack(f">{segs}H", d[o:o + 2 * segs])
        end, start = arr(t + 14), arr(t + 16 + 2 * segs)
        delta, ro_pos = arr(t + 16 + 4 * segs), t + 16 + 6 * segs
        ro = arr(ro_pos)
        for i in range(segs):
            for ch in range(start[i], min(end[i], 0x2FFF) + 1):
                if ro[i]:
                    a = ro_pos + 2 * i + ro[i] + 2 * (ch - start[i])
                    g = struct.unpack(">H", d[a:a + 2])[0]
                    g = (g + delta[i]) & 0xFFFF if g else 0
                else:
                    g = (ch + delta[i]) & 0xFFFF
                self.cmap[ch] = g

    def width(self, text, size):
        return sum(self.adv[min(self.cmap.get(ord(ch), 0), len(self.adv) - 1)] for ch in text) * size / self.upm


_metrics = {}


def metrics(path):
    if path not in _metrics:
        _metrics[path] = Metrics(path)
    return _metrics[path]


def px(v, full):
    """A plan position as pixels: a number, or an expression in h/w like "h*0.58"."""
    return float(eval(str(v), {"__builtins__": {}}, {"h": H, "w": W})) if isinstance(v, str) else float(v)


def text_filters(seg, tmp, idx, seg_dur):
    """drawtext/drawbox filters for captions, tags, the timer and the rep counter. Text goes through
    textfiles, so nothing needs filtergraph escaping."""
    out = []

    def draw(text, size, x, y, start, end, font=FONT, color=CREAM, edge=True, alpha=None):
        tf = tmp / f"t{idx}_{len(out)}.txt"
        tf.write_text(text)
        # y_align=font puts every string on the font's own line, so a lone "." or a half-typed word sits
        # on the same baseline as the finished text
        opts = (f"drawtext=fontfile='{font}':textfile='{tf}':fontsize={size}:fontcolor={color}"
                f":x={x}:y={y:.0f}:y_align=font")
        if edge:  # a same-colour edge thickens the strokes to CapCut's weight; it isn't an outline
            opts += f":borderw={max(2, size // 40)}:bordercolor={color}"
        if alpha:
            opts += f":alpha='{alpha}'"
        out.append(opts + f":enable='between(t,{start:.3f},{end:.3f})'")

    def caption(text, size, y, start=0, end=None, type=None):
        end = seg_dur if end is None else end
        m = metrics(FONT)
        y0 = px(y, H)
        lines = text.split("\n")
        if type == 0:  # static: every line centred by drawtext itself
            for i, line in enumerate(lines):
                draw(line, size, "(w-text_w)/2", y0 + i * size * LINE, start, end)
            return
        # Typewriter: each line is anchored where its finished version sits, then revealed a letter at a
        # time, with a thin cursor after the last letter until the caption is fully typed.
        step = 1 / (type or max(CPS, len(text) / TYPE_MAX))
        cap_top = (m.ascent - 0.714 * m.upm) * size / m.upm  # cap height of the caption font is 714/1000
        cur_w, cur_h = max(3, round(size * 0.045)), round(size * 0.9)
        k = 0
        for i, line in enumerate(lines):
            x0 = (W - m.width(line, size)) / 2
            yl = y0 + i * size * LINE
            if i == 0:  # cursor alone before the first letter
                out.append(f"drawbox=x={x0:.0f}:y={yl + cap_top - size * 0.09:.0f}:w={cur_w}:h={cur_h}:color={CREAM}:t=fill"
                           f":enable='between(t,{start:.3f},{start + step:.3f})'")
            for j in range(1, len(line) + 1):
                k += 1
                t0 = start + k * step
                last = j == len(line)
                t1 = end if last else t0 + step
                if t0 >= end:
                    break
                draw(line[:j], size, f"{x0:.0f}", yl, t0, min(t1, end))
                if not (last and i == len(lines) - 1):
                    cx = x0 + m.width(line[:j], size) + size * 0.06
                    out.append(f"drawbox=x={cx:.0f}:y={yl + cap_top - size * 0.09:.0f}:w={cur_w}:h={cur_h}:color={CREAM}:t=fill"
                               f":enable='between(t,{t0:.3f},{t0 + step:.3f})'")

    def tag(text, size=84, x=0.6, y="h*0.85", start=0, end=None, type=3):
        """Small label, each character fading in over 0.3 s, like the posted shorts' "0.5x"."""
        end = seg_dur if end is None else end
        m = metrics(TAG_FONT)
        x0 = px(x, W) * W if px(x, W) <= 1 else px(x, W)  # a share of the width, or pixels
        y0 = px(y, H)
        for j, ch in enumerate(text):
            t0 = start + j / type
            if ch.strip() and t0 < end:
                xc = x0 + m.width(text[:j], size)
                draw(ch, size, f"{xc:.0f}", y0, t0, end, font=TAG_FONT, color="white", edge=False,
                     alpha=f"min(1,max(0,(t-{t0:.3f})/0.3))")

    for t in seg.get("text", []):
        t = dict(t)
        if t.pop("style", "caption") == "tag":
            tag(t.pop("text"), **t)
        else:
            caption(t.pop("text"), t.pop("size", 96), t.pop("y", 300), **t)
    if "timer" in seg:  # running seconds, frozen at stop
        s, e = seg["timer"]["start"], seg["timer"]["stop"]
        draw(f"%{{eif:min(max(t-{s},0),{e - s}):d}}s", 200, "(w-text_w)/2", H * 0.62, s, seg["timer"].get("hold", seg_dur))
    if "reps" in seg:  # the count steps up at each listed time
        times = seg["reps"]
        for i, t0 in enumerate(times):
            t1 = times[i + 1] if i + 1 < len(times) else seg_dur
            draw(f"REP {i + 1}", 150, "(w-text_w)/2", H * 0.64, t0, t1)
    return out


def render_segment(seg, out, tmp, idx, fade_out=0):
    src = clip_path(seg["clip"])
    speed = seg.get("speed", 1)
    dur_src = seg["out"] - seg["in"]
    seg_dur = dur_src / speed
    layout = seg.get("layout", "crop")
    cx = seg.get("cx", 0.5)

    # Geometry first (at low resolution where possible), then tonemap
    if layout == "native":  # shot vertically; ffmpeg's autorotate gives 1080x1920
        geo = f"scale={W}:{H}:flags=bicubic,{TONEMAP}"
        v = f"[0:v]{geo}"
    elif layout == "crop":  # cut a full-height 9:16 window centred on cx
        geo = (f"crop=ih*9/16:ih:min(max(iw*{cx}-ih*9/32\\,0)\\,iw-ih*9/16):0,"
               f"scale={W}:{H}:flags=bicubic,{TONEMAP}")
        v = f"[0:v]{geo}"
    else:  # fit: whole landscape frame over a blurred, zoomed copy of itself
        zoom = seg.get("zoom", 1.0)  # >1 crops the foreground a little to fill more width
        v = (f"[0:v]scale=1920:1080,{TONEMAP},split[a][b];"
             f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.08[bg];"
             f"[b]crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})*{cx}:(ih-ih/{zoom})/2,scale={W}:-2[fg];"
             f"[bg][fg]overlay=0:(H-h)/2")
    v += f",{GRADE},setpts=(PTS-STARTPTS)/{speed},fps={FPS},setsar=1"
    for f in text_filters(seg, tmp, idx, seg_dur):
        v += "," + f
    if fade_out:
        v += f",fade=t=out:st={max(seg_dur - fade_out, 0):.3f}:d={fade_out}"
    v += "[v]"

    gym = seg.get("gym_audio", 1.0) if speed == 1 else 0
    if gym:
        a = f"[0:a]atrim=0:{dur_src},asetpts=PTS-STARTPTS,volume={gym},aresample=48000,aformat=channel_layouts=stereo"
        if fade_out:
            a += f",afade=t=out:st={max(seg_dur - fade_out, 0):.3f}:d={fade_out}"
        a += "[a]"
    else:
        a = f"anullsrc=r=48000:cl=stereo,atrim=0:{seg_dur}[a]"
    graph = tmp / f"g{idx}.txt"
    graph.write_text(v + ";" + a)

    run(NICE + ["ffmpeg", "-loglevel", "error", "-y", "-threads", "4", "-hwaccel", "videotoolbox",
                "-ss", str(seg["in"]), "-t", str(dur_src), "-i", str(src),
                "-/filter_complex", str(graph), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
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
        segs = short["segments"]
        for i, seg in enumerate(segs):
            p = tmp / f"s{i:02d}.mov"
            total += render_segment(seg, p, tmp, i, short.get("fade_out", 1.5) if i == len(segs) - 1 else 0)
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


def render_thumbnail(short, out_dir):
    th = short.get("thumbnail")
    if not th:
        return
    m = metrics(FONT)
    lines = th["text"].split("\n")
    # Widest line fills 84% of the frame, capped so short words don't get absurdly big
    size = th.get("size") or int(min(230, 0.84 * W * 100 / max(m.width(l, 100) for l in lines)))
    cap = 0.714 * size  # cap height of the caption font is 714/1000
    block = (len(lines) - 1) * size * LINE + cap
    y0 = (H - block) / 2 - (m.ascent / m.upm * size - cap)  # centre the caps, not the font's line box
    with tempfile.TemporaryDirectory() as td:
        filters = []
        for i, line in enumerate(lines):
            tf = Path(td) / f"l{i}.txt"
            tf.write_text(line)
            filters.append(f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize={size}:fontcolor={CREAM}"
                           f":borderw={max(2, size // 40)}:bordercolor={CREAM}"
                           f":x=(w-text_w)/2:y={y0 + i * size * LINE:.0f}:y_align=font")
        out = out_dir / f"{short['id']}-thumbnail.png"
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}",
             "-vf", ",".join(filters), "-frames:v", "1", str(out)])
    print(f"{out.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--only", nargs="*", help="short ids to render")
    ap.add_argument("--thumbs", action="store_true", help="only make the thumbnails")
    args = ap.parse_args()
    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text())
    for short in plan["shorts"]:
        if not args.only or short["id"] in args.only:
            if not args.thumbs:
                render_short(short, plan_path.parent)
            render_thumbnail(short, plan_path.parent)


if __name__ == "__main__":
    main()
