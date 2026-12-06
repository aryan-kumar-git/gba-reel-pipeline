#!/usr/bin/env python3
"""GBA ingest: prepares a raw shoot folder for editing. The original clips are never modified.

Usage:  python3 gba_ingest.py <shoot_folder>

Creates <shoot_folder>/GBA_Edit/ingest/ with:
  clips.json            - every clip: path, duration, fps, size, loudness (LUFS)
  <clip>.words.json     - Whisper (Hindi) transcript with word timestamps
  <clip>.sheet.jpg      - contact sheet, 1 frame/s (for choosing shots)
  shoot_transcript.txt  - all clips, timestamped lines (Devanagari; Claude transliterates to Roman Hinglish)
  silences.json         - silent gaps >0.4 s per clip (cut candidates)
"""
import json, os, subprocess, sys, glob, math

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".MP4", ".MOV")
MODEL = "mlx-community/whisper-large-v3-turbo"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(p):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", p]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["r_frame_rate"].split("/")
    return {"duration": float(j["format"]["duration"]), "fps": round(float(n) / float(d), 3),
            "width": v["width"], "height": v["height"],
            "has_audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def lufs(p):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=framelog=quiet", "-vn", "-f", "null", "-"]).stderr
    for line in err.splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return float(line.split()[1])


def silences(p):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "silencedetect=n=-35dB:d=0.4", "-vn", "-f", "null", "-"]).stderr
    out, start = [], None
    for line in err.splitlines():
        if "silence_start" in line:
            start = float(line.split("silence_start:")[1])
        elif "silence_end" in line and start is not None:
            out.append([round(start, 2), round(float(line.split("silence_end:")[1].split("|")[0]), 2)])
    return out


def main():
    shoot = os.path.abspath(sys.argv[1])
    out = os.path.join(shoot, "GBA_Edit", "ingest")
    os.makedirs(out, exist_ok=True)
    clips = sorted(p for p in glob.glob(os.path.join(shoot, "*")) if p.endswith(VIDEO_EXT))
    if not clips:
        sys.exit(f"no video clips in {shoot}")
    import mlx_whisper
    meta, sil, lines = [], {}, []
    for k, p in enumerate(clips):
        cid = f"C{k + 1:02d}"
        name = os.path.splitext(os.path.basename(p))[0]
        info = probe(p) | {"id": cid, "path": p, "name": name}
        print(f"[{cid}] {name}  {info['duration']:.1f}s", flush=True)
        run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf",
             f"fps=1,scale=160:-2,tile=10x{max(1, math.ceil(info['duration'] / 10))}:padding=2:color=white",
             "-frames:v", "1", "-q:v", "5", os.path.join(out, f"{cid}.sheet.jpg")])
        if info["has_audio"]:
            info["lufs"] = lufs(p)
            sil[cid] = silences(p)
            wav = os.path.join(out, f"{cid}.wav")
            run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "16000", wav])
            r = mlx_whisper.transcribe(wav, path_or_hf_repo=MODEL, language="hi", word_timestamps=True,
                                       condition_on_previous_text=False)
            os.remove(wav)
            words = [{"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)}
                     for seg in r["segments"] for w in seg.get("words", [])]
            json.dump({"segments": [{"s": round(s["start"], 2), "e": round(s["end"], 2), "text": s["text"].strip()}
                                    for s in r["segments"]], "words": words},
                      open(os.path.join(out, f"{cid}.words.json"), "w"), ensure_ascii=False, indent=1)
            lines.append(f"\n## {cid} {name} ({info['duration']:.1f}s, {info.get('lufs')} LUFS)")
            lines += [f"{s['start']:6.2f}-{s['end']:6.2f}  {s['text'].strip()}" for s in r["segments"]]
        meta.append(info)
    json.dump(meta, open(os.path.join(out, "clips.json"), "w"), indent=1)
    json.dump(sil, open(os.path.join(out, "silences.json"), "w"), indent=1)
    open(os.path.join(out, "shoot_transcript.txt"), "w").write("\n".join(lines).strip() + "\n")
    print(f"done → {out}")


if __name__ == "__main__":
    main()
