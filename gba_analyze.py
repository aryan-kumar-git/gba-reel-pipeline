#!/usr/bin/env python3
"""GBA reel analyser: measures the editing in a short vertical video.

Usage:  python3 -I gba_analyze.py <video.mp4> <out_dir> [--events N]

Outputs in <out_dir>:
  metrics.json  - duration, cuts, cut rate, avg shot, loudness, events, audio-onset sync
  sheet.jpg     - overview contact sheet (1 frame / 1.5 s)
  hook.jpg      - first 3 s at 5 fps
  ev_XX_<kind>_<t>.jpg - frame-by-frame strips around detected edit events
                         (kind = cut | transition | popup), every frame at <=30 fps
"""
import json, subprocess, sys, os, math
import numpy as np
from PIL import Image

AW, AH = 72, 128          # analysis resolution (keeps 9:16)
GX, GY = 6, 8             # grid of blocks for local-change detection


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True).stdout
    j = json.loads(out)
    dur = float(j["format"]["duration"])
    fps, has_audio = 30.0, False
    for s in j["streams"]:
        if s["codec_type"] == "video":
            n, d = s["r_frame_rate"].split("/"); fps = float(n) / float(d)
        if s["codec_type"] == "audio":
            has_audio = True
    return dur, fps, has_audio


def read_frames(path, fps):
    afps = min(30.0, fps)
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={afps},scale={AW}:{AH},format=gray",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, AH, AW).astype(np.float32)
    return arr, afps


def block_diffs(fr):
    d = np.abs(np.diff(fr, axis=0))                      # (n-1, H, W)
    bh, bw = AH // GY, AW // GX
    d = d[:, :GY * bh, :GX * bw].reshape(len(d), GY, bh, GX, bw).mean(axis=(2, 4))
    return d                                             # (n-1, GY, GX)


def detect_events(fr, afps):
    bd = block_diffs(fr)
    glob = bd.mean(axis=(1, 2))
    frac = (bd > 25).mean(axis=(1, 2))                   # share of blocks that changed strongly
    events = []
    n = len(glob)
    base = np.median(glob) + 1e-3
    i = 0
    while i < n:
        if frac[i] > 0.6 and glob[i] > max(25, 4 * base):
            # how many frames does the big change persist? hard cut = 1, animated transition = several
            j = i
            while j + 1 < n and frac[j + 1] > 0.35:
                j += 1
            kind = "transition" if (j - i) >= 2 else "cut"
            events.append({"t": round((i + 1) / afps, 3), "kind": kind, "frames": j - i + 1,
                           "score": float(glob[i:j + 1].max())})
            i = j + 1
            continue
        # local pop: a few blocks jump while the rest of the frame is calm
        local = bd[i]
        hot = local > 30
        persist = False
        if 0 < hot.mean() <= 0.35 and np.median(local) < 8 and i >= 1 and i + 7 < len(fr):
            # something must APPEAR and STAY in the hot blocks while the rest of the frame stays calm
            later = np.abs(fr[i + 7] - fr[i - 1])
            bh, bw = AH // GY, AW // GX
            lb = later[:GY * bh, :GX * bw].reshape(GY, bh, GX, bw).mean(axis=(1, 3))
            persist = lb[hot].mean() > 18 and lb[~hot].mean() < 10
        if persist:
            ys, xs = np.where(hot)
            events.append({"t": round((i + 1) / afps, 3), "kind": "popup", "frames": 1,
                           "score": float(local.max()),
                           "box": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]})
            i += max(1, int(afps * 0.25))                # debounce
            continue
        i += 1
    cuts = [e for e in events if e["kind"] in ("cut", "transition")]
    return events, cuts, glob


def audio_onsets(path, has_audio):
    if not has_audio:
        return []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop, win = 160, 512                                  # 10 ms hop
    if len(x) < win * 4:
        return []
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
    spec = np.abs(np.fft.rfft(frames, axis=1))
    hi = spec[:, 64:]                                     # >2 kHz: whooshes, clicks, pops stand out from voice
    flux = np.maximum(np.diff(np.log1p(hi * 10), axis=0), 0).sum(axis=1)
    thr = np.median(flux) + 4 * np.std(flux)
    on, last = [], -1
    for k, v in enumerate(flux):
        t = (k + 1) * hop / 16000
        if v > thr and t - last > 0.15:
            on.append(round(t, 3)); last = t
    return on


def loudness(path, has_audio):
    if not has_audio:
        return None
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=framelog=quiet",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    for line in r.splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return float(line.split()[1])
    return None


def ff(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, check=False)


def strip(path, t, fps, out, box=None, nframes=12):
    """Frame-by-frame strip of full frames: 3 frames before the event, the rest after (every frame, <=30 fps)."""
    step = 1.0 / min(30.0, fps)
    start = max(0.0, t - 3 * step)
    ff(["-ss", f"{start:.3f}", "-i", path, "-vf",
        f"fps={min(30.0, fps)},scale=216:384,tile={nframes // 2}x2:padding=4:color=red",
        "-frames:v", "1", "-q:v", "3", out])


def dense(path, start, out, secs=2.0, rate=15):
    """Dense window: `secs` seconds at `rate` fps, to read animation curves (pop, slide, highlight)."""
    n = int(secs * rate)
    ff(["-ss", f"{start:.3f}", "-t", f"{secs}", "-i", path, "-vf",
        f"fps={rate},scale=180:320,tile=10x{math.ceil(n / 10)}:padding=3:color=red",
        "-frames:v", "1", "-q:v", "3", out])


def main():
    path, out = sys.argv[1], sys.argv[2]
    nev = int(sys.argv[sys.argv.index("--events") + 1]) if "--events" in sys.argv else 10
    os.makedirs(out, exist_ok=True)
    dur, fps, has_audio = probe(path)
    fr, afps = read_frames(path, fps)
    events, cuts, glob = detect_events(fr, afps)
    onsets = audio_onsets(path, has_audio)
    synced = [e for e in events if any(abs(e["t"] - o) < 0.1 for o in onsets)]
    shots = [0.0] + [c["t"] for c in cuts] + [dur]
    shot_lens = np.diff(shots)
    pops = [e for e in events if e["kind"] == "popup"]
    m = {
        "file": os.path.basename(path), "duration": round(dur, 2), "fps": round(fps, 2),
        "cuts": len(cuts), "animated_transitions": sum(c["kind"] == "transition" for c in cuts),
        "cuts_per_10s": round(len(cuts) / dur * 10, 2),
        "avg_shot_s": round(float(shot_lens.mean()), 2), "median_shot_s": round(float(np.median(shot_lens)), 2),
        "first_cut_s": cuts[0]["t"] if cuts else None,
        "popups": len(pops), "popups_per_10s": round(len(pops) / dur * 10, 2),
        "visual_events_per_10s": round(len(events) / dur * 10, 2),
        "lufs": loudness(path, has_audio),
        "hf_audio_onsets_per_10s": round(len(onsets) / dur * 10, 2) if has_audio else None,
        "events_synced_to_sfx_pct": round(100 * len(synced) / max(1, len(events))) if has_audio else None,
        "events": events,
    }
    # visual outputs
    cols = 8
    ff(["-i", path, "-vf", f"fps=1/1.5,scale=200:356,tile={cols}x{math.ceil(dur / 1.5 / cols)}:padding=3:color=white",
        "-frames:v", "1", "-q:v", "4", f"{out}/sheet.jpg"])
    ff(["-t", "3", "-i", path, "-vf", "fps=5,scale=240:426,tile=5x3:padding=3:color=white",
        "-frames:v", "1", "-q:v", "3", f"{out}/hook.jpg"])
    # strongest events, a mix of kinds, spread over the video
    pick = sorted(pops, key=lambda e: -e["score"])[: nev // 2 + 1] + \
           sorted([c for c in cuts if c["kind"] == "transition"], key=lambda e: -e["score"])[: nev // 3 + 1] + \
           sorted([c for c in cuts if c["kind"] == "cut"], key=lambda e: -e["score"])[:2]
    pick = sorted({e["t"]: e for e in pick}.values(), key=lambda e: e["t"])[:nev]
    for k, e in enumerate(pick):
        strip(path, e["t"], fps, f"{out}/ev_{k:02d}_{e['kind']}_{e['t']:.2f}s.jpg", e.get("box"))
    # dense windows: the hook (0-2 s) + the two busiest 2-s windows by event count
    dense(path, 0.0, f"{out}/dense_00.00s.jpg")
    busy = sorted(range(1, max(2, int(dur // 2))), key=lambda w: -sum(2 * w <= e["t"] < 2 * w + 2 for e in events))[:2]
    for w in sorted(busy):
        dense(path, 2.0 * w, f"{out}/dense_{2.0 * w:05.2f}s.jpg")
    m["strips"] = [f"ev_{k:02d}_{e['kind']}_{e['t']:.2f}s.jpg" for k, e in enumerate(pick)]
    json.dump(m, open(f"{out}/metrics.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in m.items() if k not in ("events", "strips")}))


if __name__ == "__main__":
    main()
