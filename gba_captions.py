#!/usr/bin/env python3
"""GBA captions: Roman-Hinglish word list → word-pop caption chunks (+ SRT).

Step 1 (Claude):  for each clip's <Cxx>.words.json, write <Cxx>.roman.json:
                  [{"r": "WO", "s": 0.0, "e": 0.14}, ...]   (Roman Hinglish, fixed mis-hearings,
                  hallucinations dropped; "|" entries {"r": "|"} force a phrase break)
Step 2:           python3 gba_captions.py <roman.json> [--offset SEC] [--keep START END ...]
                  → prints chunks JSON for the Captions template (times on the edited timeline).

Chunk rules (GBA Style v2): 1–3 words, ≤16 characters, break on pauses >0.35 s or "|",
a number stays with its unit (110 PS), and chunks stay on screen until the next one (max +0.9 s).
--keep maps source time ranges to timeline time when the edit trims the clip:
  --keep 0 2.6 4.0 9.9  means source 0–2.6 → timeline 0–2.6, source 4.0–9.9 → timeline 2.6–8.5
"""
import json, re, sys

UNITS = {"PS", "BHP", "HP", "NM", "CC", "MM", "KMPL", "KM", "L", "LITRE", "LITERS", "LITRES", "LAKH", "°", "KG", "M", "METER", "SECONDS", "SEC", "RPM", "INCH"}


def remap(words, keeps):
    if not keeps:
        return words
    out, tl = [], 0.0
    for a, b in keeps:
        for w in words:
            if w["r"] == "|" or a <= w["s"] < b:
                if w["r"] == "|":
                    continue
                out.append({**w, "s": round(tl + w["s"] - a, 3), "e": round(tl + min(w["e"], b) - a, 3)})
        out.append({"r": "|"})
        tl += b - a
    return out


def chunk(words):
    phrases, cur, last_e = [], [], None
    for w in words:
        if w["r"] == "|":
            if cur: phrases.append(cur); cur = []
            continue
        if cur and last_e is not None and w["s"] - last_e > 0.35:
            phrases.append(cur); cur = []
        cur.append(w); last_e = w["e"]
    if cur: phrases.append(cur)
    flat = [w for p in phrases for w in p]
    nxt = {id(w): (flat[i + 1]["s"] if i + 1 < len(flat) else w["e"] + 0.6) for i, w in enumerate(flat)}
    chunks = []
    for p in phrases:
        i = 0
        while i < len(p):
            c = [p[i]]; i += 1
            while i < len(p) and len(c) < 3:
                nxt_w = p[i]
                is_unit = nxt_w["r"].upper().strip(".,!?") in UNITS and re.search(r"\d", c[-1]["r"])
                if not is_unit and len(" ".join(x["r"] for x in c + [nxt_w])) > 16:
                    break
                c.append(nxt_w); i += 1
            e = min(nxt[id(c[-1])], c[-1]["e"] + 0.9)
            ws = [{"w": x["r"].upper(), "s": x["s"], "e": (c[j + 1]["s"] if j + 1 < len(c) else e)} for j, x in enumerate(c)]
            hi = [j for j, x in enumerate(c) if re.search(r"\d", x["r"])]
            chunks.append({"s": c[0]["s"], "e": round(e, 3), "words": ws, "hi": hi})
    return chunks


def srt(chunks):
    def t(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    return "".join(f"{i + 1}\n{t(c['s'])} --> {t(c['e'])}\n{' '.join(w['w'] for w in c['words'])}\n\n" for i, c in enumerate(chunks))


def main():
    words = json.load(open(sys.argv[1]))
    off = float(sys.argv[sys.argv.index("--offset") + 1]) if "--offset" in sys.argv else 0.0
    keeps = []
    if "--keep" in sys.argv:
        k = [float(x) for x in sys.argv[sys.argv.index("--keep") + 1:] if re.match(r"^[\d.]+$", x)]
        keeps = list(zip(k[::2], k[1::2]))
    ch = chunk(remap(words, keeps))
    for c in ch:
        c["s"] = round(c["s"] + off, 3); c["e"] = round(c["e"] + off, 3)
        for w in c["words"]:
            w["s"] = round(w["s"] + off, 3); w["e"] = round(w["e"] + off, 3)
    print(json.dumps(ch, ensure_ascii=False))


if __name__ == "__main__":
    main()
