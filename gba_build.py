#!/usr/bin/env python3
"""GBA build: edl.json → Premiere Pro timeline (FCP7 XML) + SRT captions.

Usage:  python3 gba_build.py <edl.json>
Writes next to the EDL:  <name>.xml  (File ▸ Import in Premiere)  and  <name>.srt

EDL schema (times in seconds):
{
  "name": "Nexon_v2", "fps": 30, "w": 1080, "h": 1920, "target_lufs": -14,
  "sources": {"C01": "/abs/clip.mp4"},
  "v1": [ {"src": "C01", "in": 0.0, "out": 1.2,            # source in/out
           "scale": 1.0,                                    # 1.0 = fill frame; 1.2 = punch-in
           "zoom": [1.0, 1.12],                             # optional animated scale start→end
           "pos": [0, 0],                                   # optional offset, fraction of frame (-0.5..0.5)
           "gain_db": 0, "mute": false, "note": "hook",
           "a_in": 0.0} ],                                          # optional: audio in-point (J/L-cut)
  "overlays": [ {"track": 2, "file": "/abs/gfx.mov", "t": 2.0, "dur": 1.5, "in": 0} ],   # alpha graphics
  "sfx":      [ {"file": "/abs/whoosh.wav", "t": 1.2, "gain_db": -8} ],
  "music":    {"file": "/abs/track.mp3", "t": 0, "in": 0, "gain_db": -22},
  "captions": [ {"s": 0.0, "e": 1.1, "text": "Wo SUV jisne..."} ],
  "markers":  [ {"t": 3.0, "name": "SPEC", "comment": "drop GBA_SpecCard: 110 PS"} ]
}
V1 clips are laid end to end. Audio of V1 goes to A1 with gain = target_lufs − clip LUFS (+ gain_db).
"""
import json, os, subprocess, sys, html
from urllib.parse import quote

_probe_cache = {}


def probe(p):
    if p in _probe_cache:
        return _probe_cache[p]
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                   "stream=codec_type,width,height:stream_side_data=rotation:format=duration", "-of", "json", p],
                                  capture_output=True, text=True).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    w_, h_ = (v["width"], v["height"]) if v else (None, None)
    rot = 0
    for sd in (v or {}).get("side_data_list", []):
        if "rotation" in sd: rot = int(sd["rotation"])
    if abs(rot) % 180 == 90:                 # phone clips stored landscape with a rotation flag → use DISPLAY size
        w_, h_ = h_, w_
    r = {"duration": float(j["format"]["duration"]), "rotation": rot,
         "w": w_, "h": h_,
         "audio": any(s["codec_type"] == "audio" for s in j["streams"]), "video": v is not None}
    _probe_cache[p] = r
    return r


def lufs(p):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=framelog=quiet",
                          "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    for line in err.splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return float(line.split()[1])
    return None


def db2lin(db):
    return round(10 ** (db / 20), 5)


def esc(s):
    return html.escape(str(s), quote=True)


class XML:
    def __init__(self, fps, w, h):
        self.fps, self.w, self.h = fps, w, h
        self.files, self.n = {}, 0

    def f(self, t):
        return int(round(t * self.fps))

    def rate(self):
        return f"<rate><timebase>{self.fps}</timebase><ntsc>FALSE</ntsc></rate>"

    def file_el(self, path):
        if path in self.files:
            return f'<file id="{self.files[path]}"/>'
        fid = f"file-{len(self.files) + 1}"
        self.files[path] = fid
        p = probe(path)
        media = ""
        if p["video"]:
            media += (f"<video><samplecharacteristics>{self.rate()}<width>{p['w']}</width><height>{p['h']}</height>"
                      f"</samplecharacteristics></video>")
        if p["audio"]:
            media += "<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>"
        return (f'<file id="{fid}"><name>{esc(os.path.basename(path))}</name>'
                f'<pathurl>file://localhost{quote(path)}</pathurl>{self.rate()}'
                f'<duration>{self.f(p["duration"])}</duration><media>{media}</media></file>')

    def clip(self, path, start, end, src_in, kind, filters="", label=""):
        self.n += 1
        p = probe(path)
        src_out = src_in + (end - start)
        track = "<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>" if kind == "audio" else ""
        return (f'<clipitem id="clipitem-{self.n}"><name>{esc(label or os.path.basename(path))}</name>'
                f'<enabled>TRUE</enabled><duration>{self.f(p["duration"])}</duration>{self.rate()}'
                f'<start>{self.f(start)}</start><end>{self.f(end)}</end>'
                f'<in>{self.f(src_in)}</in><out>{self.f(src_out)}</out>'
                f'{self.file_el(path)}{track}{filters}</clipitem>')

    def motion(self, path, scale=1.0, zoom=None, pos=(0, 0), dur=0):
        """Basic Motion: scale so the source FILLS the sequence frame, times the punch-in factor."""
        p = probe(path)
        fill = max(self.w / p["w"], self.h / p["h"]) * 100
        if zoom:
            a, b = fill * zoom[0], fill * zoom[1]
            sc = (f"<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax>"
                  f"<keyframe><when>0</when><value>{a:.3f}</value></keyframe>"
                  f"<keyframe><when>{self.f(dur)}</when><value>{b:.3f}</value></keyframe></parameter>")
        else:
            sc = (f"<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax>"
                  f"<value>{fill * scale:.3f}</value></parameter>")
        ce = (f"<parameter><parameterid>center</parameterid><name>Center</name>"
              f"<value><horiz>{pos[0]:.4f}</horiz><vert>{pos[1]:.4f}</vert></value></parameter>")
        return ("<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory>"
                f"<effecttype>motion</effecttype><mediatype>video</mediatype>{sc}{ce}</effect></filter>")

    @staticmethod
    def level(gain_db):
        return ("<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory>"
                "<effecttype>audiolevels</effecttype><mediatype>audio</mediatype><parameter><parameterid>level</parameterid>"
                f"<name>Level</name><valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{db2lin(gain_db)}</value></parameter></effect></filter>")


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    edl_path = os.path.abspath(sys.argv[1])
    E = json.load(open(edl_path))
    fps, w, h = E.get("fps", 30), E.get("w", 1080), E.get("h", 1920)
    target = E.get("target_lufs", -14)
    X = XML(fps, w, h)
    src = E["sources"]
    loud = {k: lufs(v) for k, v in src.items() if probe(v)["audio"]}

    v1, a1, t = [], [], 0.0
    for c in E["v1"]:
        path, d = src[c["src"]], c["out"] - c["in"]
        v1.append(X.clip(path, t, t + d, c["in"], "video",
                         X.motion(path, c.get("scale", 1.0), c.get("zoom"), c.get("pos", (0, 0)), d), c.get("note", "")))
        if probe(src[c.get("a_src", c["src"])])["audio"] and not c.get("mute"):
            asrc = c.get("a_src", c["src"]) if c.get("a_in") is not None else c["src"]
            g = (target - loud[asrc] if loud.get(asrc) is not None else 0) + c.get("gain_db", 0)
            a_in = c["a_in"] if c.get("a_in") is not None else c["in"]          # J/L-cut support
            a1.append(X.clip(src[c.get("a_src", c["src"])], t, t + d, a_in, "audio", X.level(min(g, 12)), c.get("note", "")))
        t += d
    total = t

    vtracks = {1: v1}
    for o in E.get("overlays", []):
        dur = o.get("dur") or probe(o["file"])["duration"]
        vtracks.setdefault(o.get("track", 2), []).append(
            (o["t"], X.clip(o["file"], o["t"], o["t"] + dur, o.get("in", 0), "video", "", o.get("label", ""))))
    atracks = {1: a1, 2: [], 3: []}
    for s in E.get("sfx", []):
        dur = probe(s["file"])["duration"]
        atracks[2].append(X.clip(s["file"], s["t"], s["t"] + dur, 0, "audio", X.level(s.get("gain_db", -6))))
    if E.get("music"):
        m = E["music"]
        end = min(total, m.get("t", 0) + probe(m["file"])["duration"] - m.get("in", 0))
        atracks[3].append(X.clip(m["file"], m.get("t", 0), end, m.get("in", 0), "audio", X.level(m.get("gain_db", -22))))

    def track(items):
        items = [i[1] if isinstance(i, tuple) else i for i in sorted(items, key=lambda i: i[0] if isinstance(i, tuple) else 0)]
        return "<track>" + "".join(items) + "</track>"

    video = "".join(track(vtracks[k]) for k in sorted(vtracks))
    audio = "".join(track(atracks[k]) for k in sorted(atracks))
    markers = "".join(f"<marker><name>{esc(m['name'])}</name><comment>{esc(m.get('comment', ''))}</comment>"
                      f"<in>{X.f(m['t'])}</in><out>-1</out></marker>" for m in E.get("markers", []))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">'
           f'<sequence id="sequence-1"><name>{esc(E["name"])}</name><duration>{X.f(total)}</duration>{X.rate()}'
           '<timecode><string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
           f'<media><video><format><samplecharacteristics>{X.rate()}<width>{w}</width><height>{h}</height>'
           '<pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></format>'
           f'{video}</video><audio>{audio}</audio></media>{markers}</sequence></xmeml>\n')
    base = os.path.join(os.path.dirname(edl_path), E["name"])
    open(base + ".xml", "w").write(xml)
    caps = E.get("captions", [])
    open(base + ".srt", "w").write("".join(f"{i + 1}\n{srt_time(c['s'])} --> {srt_time(c['e'])}\n{c['text']}\n\n"
                                           for i, c in enumerate(caps)))
    print(json.dumps({"xml": base + ".xml", "srt": base + ".srt", "duration_s": round(total, 2),
                      "v1_clips": len(E["v1"]), "overlays": len(E.get("overlays", [])),
                      "sfx": len(E.get("sfx", [])), "captions": len(caps),
                      "a1_gain_db": {k: round(target - v, 1) for k, v in loud.items() if v is not None}}))


if __name__ == "__main__":
    main()
