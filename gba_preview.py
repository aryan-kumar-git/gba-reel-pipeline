#!/usr/bin/env python3
"""GBA preview: renders an edl.json straight to MP4 with ffmpeg (no Premiere needed).

Usage:  python3 gba_preview.py <edl.json> [--out preview.mp4] [--draft]
- V1 clips: trimmed (optional a_in = audio source in-point for J/L-cuts), scaled to FILL 1080x1920 x scale/zoom (zoom animates linearly), offset by pos
  (fraction of frame; +x shows more of the right side, +y more of the bottom)
- overlays (ProRes 4444 alpha) composited at their times; captions are just another overlay
- A1 voice gained to target LUFS per source, SFX on A2, music on A3, final loudnorm to −14 LUFS / −1 dBTP
--draft renders at 540x960 / veryfast for quick checks.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_build import probe, lufs   # noqa: E402


def main():
    edl_path = os.path.abspath(sys.argv[1])
    E = json.load(open(edl_path))
    draft = "--draft" in sys.argv
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(os.path.dirname(edl_path), E["name"] + "_preview.mp4")
    fps, W, H = E.get("fps", 30), E.get("w", 1080), E.get("h", 1920)
    target = E.get("target_lufs", -14)
    src = E["sources"]
    loud = {k: lufs(v) for k, v in src.items() if probe(v)["audio"]}

    fc, vlabels, alabels, inputs_list = [], [], [], []

    def inp(path, extra=None):
        inputs_list.append((extra or [], path)); return len(inputs_list) - 1

    t = 0.0
    for k, c in enumerate(E["v1"]):
        path = src[c["src"]]; p = probe(path); d = c["out"] - c["in"]
        i = inp(path, ["-ss", f"{c['in']:.3f}", "-t", f"{d:.3f}"])
        fill = max(W / p["w"], H / p["h"])
        z0, z1 = (c["zoom"] if c.get("zoom") else [c.get("scale", 1.0)] * 2)
        px, py = c.get("pos", [0, 0])
        z = f"({z0}+({z1}-{z0})*min(t/{d:.3f},1))"
        fc.append(f"[{i}:v]fps={fps},setpts=PTS-STARTPTS,"
                  f"scale=w='trunc({p['w']}*{fill:.5f}*{z}/2)*2':h='trunc({p['h']}*{fill:.5f}*{z}/2)*2':eval=frame,"
                  f"crop={W}:{H}:x='(iw-{W})/2+{px}*{W}':y='(ih-{H})/2+{py}*{H}',setsar=1,format=yuv420p[v{k}]")
        vlabels.append(f"[v{k}]")
        if probe(src[c.get("a_src", c["src"])])["audio"] and not c.get("mute"):
            asrc = c.get("a_src", c["src"]) if c.get("a_in") is not None else c["src"]
            g = (target - loud[asrc] if loud.get(asrc) is not None else 0) + c.get("gain_db", 0)
            if c.get("a_in") is not None and (c.get("a_src", c["src"]) != c["src"] or abs(c["a_in"] - c["in"]) > 0.001):   # J/L-cut
                i = inp(src[c.get("a_src", c["src"])], ["-ss", f"{c['a_in']:.3f}", "-t", f"{d:.3f}"])
            fc.append(f"[{i}:a]asetpts=PTS-STARTPTS,aresample=48000,volume={min(g, 12):.2f}dB,"
                      f"afade=t=in:d=0.01,afade=t=out:st={max(d - 0.012, 0):.3f}:d=0.012[a{k}]")
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f}[a{k}]")
        alabels.append(f"[a{k}]")
        t += d
    total = t
    n = len(vlabels)
    fc.append("".join(f"{vlabels[k]}{alabels[k]}" for k in range(n)) + f"concat=n={n}:v=1:a=1[vbase][voice]")

    last = "vbase"
    for j, o in enumerate(sorted(E.get("overlays", []), key=lambda o: o.get("track", 2))):
        dur = o.get("dur") or probe(o["file"])["duration"]
        i = inp(o["file"], ["-ss", f"{o.get('in', 0):.3f}"])
        fc.append(f"[{i}:v]format=yuva420p,setpts=PTS-STARTPTS+{o['t']:.3f}/TB[o{j}]")
        fc.append(f"[{last}][o{j}]overlay=0:0:eof_action=pass:enable='between(t,{o['t']:.3f},{o['t'] + dur:.3f})'[m{j}]")
        last = f"m{j}"

    mix = ["[voice]"]
    for j, s in enumerate(E.get("sfx", [])):
        i = inp(s["file"])
        ms = int(s["t"] * 1000)
        fc.append(f"[{i}:a]aresample=48000,volume={s.get('gain_db', -6)}dB,adelay={ms}|{ms}[s{j}]"); mix.append(f"[s{j}]")
    if E.get("music"):
        m = E["music"]; i = inp(m["file"], ["-ss", f"{m.get('in', 0):.3f}"])
        ms = int(m.get("t", 0) * 1000)
        fc.append(f"[{i}:a]aresample=48000,volume={m.get('gain_db', -22)}dB,adelay={ms}|{ms},"
                  f"afade=t=out:st={max(total - 1.5, 0):.2f}:d=1.5[mus]"); mix.append("[mus]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,"
              f"loudnorm=I={target}:TP=-1:LRA=9,aresample=48000[aout]")
    if draft:
        fc.append(f"[{last}]scale=540:960[vout]"); last = "vout"

    args = ["ffmpeg", "-v", "error", "-y"]
    for extra, path in inputs_list:
        args += extra + ["-i", path]
    args += ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[aout]", "-t", f"{total:.3f}",
             "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast" if draft else "medium", "-crf", "23" if draft else "18",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-3000:])
    print(json.dumps({"preview": out, "duration_s": round(total, 2)}))


if __name__ == "__main__":
    main()
