#!/usr/bin/env python3
"""GBA QA: re-transcribes a finished reel and lines it up against the captions, so dropped, clipped or doubled
words at the cuts are easy to spot before publishing.

Usage:  python3 gba_qa.py <edl.json> [--video preview.mp4]
For every caption chunk it prints the caption text next to what Whisper hears in that window of the final audio.
Whisper writes Hindi in Devanagari, so a reviewer (or an LLM) compares meaning, not spelling. Watch for:
  - a window where Whisper hears nothing or only part of the line  -> a word was cut off
  - the same word heard twice across a cut                         -> double voice
"""
import json, os, subprocess, sys, tempfile

MODEL = "mlx-community/whisper-large-v3-turbo"
WIN, PAD = 8.0, 1.0          # seconds per transcription window, and overlap on each side


def main():
    edl_path = os.path.abspath(sys.argv[1])
    E = json.load(open(edl_path))
    video = sys.argv[sys.argv.index("--video") + 1] if "--video" in sys.argv else \
        os.path.join(os.path.dirname(edl_path), E["name"] + "_preview.mp4")
    import mlx_whisper
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                               capture_output=True, text=True).stdout)
    heard = []
    with tempfile.TemporaryDirectory() as tmp:
        # Whisper can silently skip a stretch of a long file, so transcribe short overlapping windows and keep
        # each word only from the window whose core contains it.
        t = 0.0
        while t < dur:
            a, wav = max(0.0, t - PAD), os.path.join(tmp, "w.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(WIN + 2 * PAD), "-i", video,
                            "-ac", "1", "-ar", "16000", wav], check=True)
            res = mlx_whisper.transcribe(wav, path_or_hf_repo=MODEL, language="hi", word_timestamps=True)
            for seg in res["segments"]:
                for w in seg.get("words", []):
                    s, e = w["start"] + a, w["end"] + a
                    if t <= (s + e) / 2 < t + WIN:
                        heard.append({"word": w["word"], "start": s, "end": e})
            t += WIN
    caps = E.get("captions", [])
    print(f"{'time':>11}  {'caption':<28} heard")
    for c in caps:
        ws = [w["word"].strip() for w in heard if c["s"] - 0.05 <= (w["start"] + w["end"]) / 2 < c["e"] + 0.05]
        flag = "  <-- nothing heard" if not ws else ""
        print(f"{c['s']:5.2f}-{c['e']:5.2f}  {c['text'][:28]:<28} {' '.join(ws)}{flag}")
    print(f"\n{len(caps)} caption chunks, {len(heard)} words heard in {video}")


if __name__ == "__main__":
    main()
