"""GBA auto-tightener: turns "beats" into a retention-tight cut.

Each beat with speech is trimmed to the words actually spoken (PRE before the first word, POST after the last) and split
wherever a pause is longer than GAP. Every second piece gets a punch-in so the jump cuts read as intentional.
Cards and captions are re-timed through tl(clip, source_time).

Beat: {"v": "C01", "a": "C01" | None, "a0": 0.0, "a1": 3.9,      # audio clip + source range to use
       "v0": 0.5,                    # optional: video in-point for a J-cut (video from another clip / moment)
       "dur": 2.6,                   # silent beats only: video duration (needs v0)
       "lead": 0.0,                  # optional extra pre-roll before the first word (e.g. the hook's boot-lid lift)
       "frame": {"zoom": [1, 1.08]}, "punch": 1.12, "note": "..."}
"""
import json, os, subprocess

GAP, PRE, POST = 0.28, 0.12, 0.18
SIL_DB, SIL_MIN = -30, 0.22
MIN_PIECE = 0.45          # what counts as a pause in the actual audio


def _envelope(path, hop_s=0.02):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = int(16000 * hop_s)
    n = len(x) // hop
    if n < 10: return None, hop_s
    r = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9
    return 20 * np.log10(r), hop_s


def silences(path):
    """Real pauses: [(start, end)]. Speech-relative threshold (clip speech level − 22 dB), smoothed over 150 ms so a dip
    inside a word is not a pause, and wind/handling noise below the voice is. Min pause SIL_MIN."""
    import numpy as np
    db, hop = _envelope(path)
    if db is None: return []
    speech = np.percentile(db, 85)
    thr = max(np.percentile(db, 10) + 12, speech - 22)
    k = max(1, int(0.15 / hop))
    sm = np.convolve(db, np.ones(k) / k, mode="same")          # smoothed loudness
    quiet = sm < thr
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j + 1 < len(quiet) and quiet[j + 1]: j += 1
            st, en = i * hop, (j + 1) * hop
            if en - st >= SIL_MIN: out.append((round(st, 3), round(en, 3)))
            i = j + 1
        else:
            i += 1
    return out


def whisper_words(ingest, clip):
    p = os.path.join(ingest, f"{clip}.words.json")
    return json.load(open(p))["words"] if os.path.exists(p) else []


def roman_with_ends(roman, ww, sil=()):
    """roman: [("WORD", start) | "|"] → [{"r","s","e"} | {"r":"|"}]. End = Whisper's end, cut short where real silence begins."""
    flat = [x for x in roman if x != "|"]; out = []
    for x in roman:
        if x == "|": out.append({"r": "|"}); continue
        i = flat.index(x); s = x[1]; nxt = flat[i + 1][1] if i + 1 < len(flat) else s + 0.8
        ends = [w["e"] for w in ww if s - 0.02 <= w["s"] < nxt]
        e = max(ends) if ends else min(nxt, s + 0.5)
        e = min(e, nxt)
        for a, b in sil:                              # Whisper often starts a word early, inside silence → move to where sound starts
            if a - 0.02 <= s and b - s > 0.30 and b < max(e, nxt):     # only for LONG real silence (soft onsets stay)
                s = b - 0.08; e = max(e, s + 0.15); break
        for a, b in sil:                              # first real pause that starts inside this word's span ends the word
            if s + 0.08 < a < e:
                e = a; break
        out.append({"r": x[0], "s": round(s, 3), "e": round(e, 3)})
    return out


class Cut:
    def __init__(self, beats, roman, ingest, sources=None):
        self.pieces, self.caption_words = [], []
        sil = {c: silences(sources[c]) for c in roman} if sources else {}
        self.words = {c: roman_with_ends(r, whisper_words(ingest, c), sil.get(c, ())) for c, r in roman.items()}
        t = 0.0
        for bi, b in enumerate(beats):
            if not b.get("a"):
                d = b["dur"]
                self.pieces.append({"beat": bi, "v": b["v"], "v_in": b["v0"], "dur": d, "a": None, "a_in": None,
                                    "frame": {**b.get("frame", {}), "mute": True}, "t": t, "note": b.get("note", "")})
                t += d; continue
            ws = [w for w in self.words[b["a"]] if w["r"] != "|" and b["a0"] - 0.01 <= w["s"] < b["a1"]]
            groups, cur = [], [ws[0]]
            for w in ws[1:]:
                if w["s"] - cur[-1]["e"] > GAP: groups.append(cur); cur = [w]
                else: cur.append(w)
            groups.append(cur)
            if b.get("no_split"):                            # e.g. a stretched word over action on screen: keep the line whole
                groups = [ws]
            jcut = b.get("v0") is not None
            if not jcut:                                     # no flash cuts on talking shots: merge tiny pieces when the gap is short
                merged = [groups[0]]
                for g in groups[1:]:
                    prev = merged[-1]
                    tiny = (prev[-1]["e"] - prev[0]["s"] < MIN_PIECE) or (g[-1]["e"] - g[0]["s"] < MIN_PIECE)
                    if tiny and g[0]["s"] - prev[-1]["e"] < 0.8: merged[-1] = prev + g
                    else: merged.append(g)
                groups = merged
            vcur = b.get("v0")
            allw = [w for w in self.words[b["a"]] if w["r"] != "|"]
            for gi, g in enumerate(groups):
                prev_w = [w for w in allw if w["s"] < g[0]["s"] - 1e-3]
                next_w = [w for w in allw if w["s"] > g[-1]["s"] + 1e-3]
                lo = prev_w[-1]["e"] + 0.02 if prev_w else 0.0            # never re-play the previous word...
                hi = next_w[0]["s"] - 0.03 if next_w else 1e9             # ...or the start of the next one (no double voice)
                a_in = max(b["a0"] - b.get("lead", 0), g[0]["s"] - PRE - (b.get("lead", 0) if gi == 0 else 0), lo)
                a_out = min(g[-1]["e"] + POST, hi, b.get("a_max", 1e9))
                if a_out - a_in < MIN_PIECE:                 # never shorter than MIN_PIECE (but still never into the next word)
                    a_out = min(a_in + MIN_PIECE, hi)
                d = round(a_out - a_in, 3)
                v_in = a_in if (vcur is None and b["v"] == b["a"]) else vcur
                frame = dict(b.get("frame", {}))
                if gi % 2 == 1 and not jcut:                  # punch-in on alternate pieces hides the jump cut (J-cuts are seamless)
                    frame = {"scale": b.get("punch", 1.12), "pos": frame.get("pos", [0, 0])}
                self.pieces.append({"beat": bi, "v": b["v"], "v_in": round(v_in, 3), "dur": d, "a": b["a"], "a_in": round(a_in, 3),
                                    "frame": frame, "t": round(t, 3), "note": b.get("note", "") + (f" (piece {gi + 1})" if len(groups) > 1 else "")})
                for w in g:
                    self.caption_words.append({**w, "s": round(t + w["s"] - a_in, 3), "e": round(t + min(w["e"], a_out) - a_in, 3)})
                self.caption_words.append({"r": "|"})
                t += d
                if vcur is not None: vcur += d
        self.total = round(t, 3)

    def tl(self, clip, src):
        """Timeline time of a source time in an audio clip (a time inside a removed gap maps to the next piece's start)."""
        best = None
        for p in self.pieces:
            if p["a"] != clip: continue
            if p["a_in"] - 0.001 <= src <= p["a_in"] + p["dur"]:
                return round(p["t"] + src - p["a_in"], 3)
            if p["a_in"] > src and (best is None or p["a_in"] < best["a_in"]):
                best = p
        if best: return best["t"]
        raise KeyError(f"{clip}@{src} not in the cut")

    def beat_span(self, bi):
        ps = [p for p in self.pieces if p["beat"] == bi]
        return ps[0]["t"], round(ps[-1]["t"] + ps[-1]["dur"], 3)

    def v1(self):
        out = []
        for p in self.pieces:
            c = {"src": p["v"], "in": p["v_in"], "out": round(p["v_in"] + p["dur"], 3), "note": p["note"], **p["frame"]}
            if p["a"]:
                c["a_in"] = p["a_in"]
                if p["a"] != p["v"]: c["a_src"] = p["a"]
            out.append(c)
        return out
