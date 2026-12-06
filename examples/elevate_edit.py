#!/usr/bin/env python3
"""Worked example: the Honda Elevate reel (@gear.badal.aryan), "The no-nonsense SUV, measured".
Hook from inside the boot -> every claim proven on camera -> the pothole test -> U-turn -> Honda Sensing -> verdict -> CTA.

Usage:  python3 examples/elevate_edit.py <shoot_folder> [--no-render]
Needs:  <shoot_folder>/GBA_Edit/ingest/ from gba_ingest.py, the raw clips named below, and an SFX folder
        (GBA_SFX env var, default ./sfx) with the .wav names used further down.
"""
import json, os, subprocess, sys

PIPE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.getcwd()
HERE = os.path.join(SHOOT, "GBA_Edit")
sys.path.insert(0, PIPE)
from gba_captions import chunk                         # noqa: E402
from gba_tighten import Cut                            # noqa: E402

NAME = "Elevate_GBA_v6"
SFX = os.environ.get("GBA_SFX", os.path.join(PIPE, "sfx"))
F = lambda s: int(round(s * 30))
SRC = {c: os.path.join(SHOOT, f) for c, f in {
    "C01": "IMG_4980.MOV", "C02": "IMG_4981.MOV", "C03": "IMG_4982.MOV", "C04": "IMG_4985.MOV", "C05": "IMG_4986.MOV",
    "C06": "IMG_4988.MOV", "C07": "IMG_4991.MOV", "C08": "IMG_4992.MOV", "C09": "IMG_4995.MOV", "C10": "IMG_4997.MOV",
    "C11": "IMG_4998.MOV", "C12": "IMG_4999.MOV"}.items()}

# Roman-Hinglish transcript (Claude-transliterated from Whisper; mis-hearings fixed; "degree" folded into °)
R = {
 "C07": [("AAIYE", 2.18), "|", ("AAJ", 2.76), ("BAAT", 3.04), ("KARTE", 3.26), ("HAIN", 3.5), "|", ("NO-NONSENSE", 3.64), ("SUV", 4.18), ("KI", 4.52)],
 "C01": [("1.5-LITRE", 0.0), ("4-CYLINDER", 1.38), "|", ("NATURALLY", 2.16), ("ASPIRATED", 2.58), "|", ("i-VTEC", 3.16), ("ENGINE", 3.64), "|",
         ("JO", 3.98), ("PRODUCE", 4.1), ("KARTA", 4.42), "|", ("121", 4.68), ("PS", 5.3), ("KI", 5.54), ("POWER", 5.72), "|",
         ("AUR", 5.98), ("145", 6.2), ("NM", 6.94), ("KA", 7.4), ("TORQUE", 7.58)],
 "C03": [("17", 1.12), ("INCH", 1.58), ("KE", 1.76), ("TYRE", 1.9)],
 "C04": [("2650", 3.84), ("MM", 5.76), ("KA", 6.04), ("WHEELBASE", 6.26), "|", ("JO", 6.72), ("EK", 7.14), ("6'2\"", 7.24), ("KE", 7.74), ("BANDE", 7.92), "|",
         ("KE", 8.18), ("LIYE", 8.32), ("BHI", 8.44), ("KAAFI", 8.6), ("HAI", 9.18)],
 "C05": [("220", 0.64), ("MM", 1.16), ("KI", 1.64), "|", ("GROUND", 1.8), ("CLEARANCE", 1.96), "|", ("20°", 3.04), ("KA", 3.82), ("APPROACH", 4.0), ("ANGLE", 4.22), "|",
         ("AUR", 4.5), ("23°", 4.9), ("KA", 5.62), ("DEPARTURE", 5.78), ("ANGLE", 6.02), "|", ("AB", 6.46), ("DEKHTE", 7.04), ("HAIN", 7.3), "|",
         ("GADDHE", 7.36), ("MEIN", 7.64), ("SE", 7.74), "|", ("NIKALTI", 7.82), ("HAI", 8.18), ("YA", 8.28), ("NAHI", 8.36)],
 "C08": [("458", 2.98), ("LITRE", 3.58), ("KA", 3.88), ("BOOT", 4.0), ("SPACE", 4.16), "|", ("PAR", 4.52), ("YEH", 5.58), ("AAPKO", 5.84), "|",
         ("KHUD", 6.18), ("LAGWANA", 6.3), ("PADEGA", 6.62)],
 "C09": [("5.2", 1.22), ("METER", 2.3), ("KA", 2.5), "|", ("TURNING", 2.7), ("RADIUS", 2.84), "|", ("ITNI", 3.45), ("BADI", 3.88), ("GAADI", 4.08), "|",
         ("KE", 4.32), ("LIYE", 4.44), ("BAHUT", 4.62), ("HAI", 6.98)],
 "C10": [("HONDA", 1.1), ("MEIN", 1.32), ("AATE", 1.48), ("HAIN", 1.66), "|", ("HONDA", 1.72), ("SENSING", 1.98), ("ADAS", 2.36), "|",
         ("FEATURES", 2.7), ("JO", 2.98), ("KI", 3.52), ("PAANCH", 3.6), ("HAIN", 3.9), "|", ("AUR", 4.02), ("WO", 4.22), ("YEH", 4.32), ("RAHE", 4.46)],
}

beats = [
 {"v": "C07", "a": "C07", "a0": 2.1, "a1": 4.8, "lead": 0.45, "frame": {"zoom": [1.0, 1.05]}, "note": "HOOK: inside the boot, lid lifting"},   # 0
 {"v": "C01", "a": "C01", "a0": 0.0, "a1": 3.95, "frame": {"zoom": [1.0, 1.06]}, "note": "engine"},                                          # 1
 {"v": "C02", "a": "C01", "a0": 3.95, "a1": 5.95, "v0": 0.6, "frame": {"zoom": [1.05, 1.15]}, "note": "engine B-roll under '121 PS' (J-cut)"},  # 2
 {"v": "C01", "a": "C01", "a0": 5.95, "a1": 8.0, "frame": {"scale": 1.1}, "note": "145 Nm"},                                                  # 3
 {"v": "C03", "a": "C03", "a0": 1.0, "a1": 2.5, "frame": {"zoom": [1.0, 1.08]}, "note": "17-inch tyres"},                                     # 4
 {"v": "C04", "a": "C04", "a0": 3.8, "a1": 6.7, "frame": {"scale": 1.0}, "note": "wheelbase"},                                                 # 5
 {"v": "C04", "a": "C04", "a0": 6.7, "a1": 9.6, "v0": 8.25, "frame": {"scale": 1.0}, "note": "6'2\" friend in the back seat (J-cut)"},        # 6
 {"v": "C05", "a": "C05", "a0": 0.6, "a1": 6.4, "frame": {"scale": 1.0}, "punch": 1.08, "note": "ground clearance + angles"},                  # 7
 {"v": "C05", "a": "C05", "a0": 6.4, "a1": 8.7, "frame": {"scale": 1.0}, "punch": 1.08, "note": "'niklegi ya nahi'"},                          # 8
 {"v": "C05", "a": None, "v0": 11.55, "dur": 2.55, "frame": {"zoom": [1.06, 1.16]}, "note": "THE POTHOLE TEST"},                               # 9
 {"v": "C08", "a": "C08", "a0": 2.9, "a1": 7.0, "frame": {"zoom": [1.0, 1.06]}, "note": "boot 458 L"},                                       # 10
 {"v": "C09", "a": "C09", "a0": 1.1, "a1": 3.3, "frame": {"scale": 1.0}, "note": "turning radius 5.2 m"},                                      # 11
 {"v": "C09", "a": "C09", "a0": 3.3, "a1": 7.3, "v0": 5.0, "no_split": True, "frame": {"zoom": [1.0, 1.08]}, "note": "U-turn under 'itni badi gaadi...' (J-cut)"},  # 12
 {"v": "C10", "a": "C10", "a0": 0.0, "a1": 4.7, "frame": {"scale": 1.0}, "punch": 1.0, "note": "Honda Sensing (static: panel pinned on the bonnet)"},  # 13
 {"v": "C10", "a": None, "v0": 4.78, "dur": 1.8, "frame": {"scale": 1.0}, "note": "hold on his bonnet gesture while the 5 ADAS features cycle (VERIFY names)"},  # 14
 {"v": "C11", "a": None, "v0": 4.0, "dur": 3.2, "frame": {"zoom": [1.0, 1.1]}, "note": "verdict + CTA (add trending audio in Instagram)"},     # 15
]

cut = Cut(beats, R, os.path.join(HERE, "ingest"), SRC)
tl, span, total = cut.tl, cut.beat_span, cut.total
chunks = chunk(cut.caption_words)
b0 = lambda i: span(i)[0]
b1 = lambda i: span(i)[1]

items = [
 ("HookTitle", "g01_hook", 0.0, b1(0), {"lines": ["HONDA ELEVATE", "NO-NONSENSE", "SUV?"], "accent_line": 1, "y": 300}),
 ("SpecCard", "g02_engine", b0(1) + 0.1, b1(1) - b0(1) - 0.1, {"value": "1.5", "unit": "L i-VTEC", "label": "4-CYL · NATURALLY ASPIRATED", "y": 420}),
 ("SpecCard", "g03_power", tl("C01", 4.68), b1(2) - tl("C01", 4.68), {"value": "121", "unit": "PS", "label": "POWER", "y": 420}),
 ("SpecCard", "g04_torque", tl("C01", 6.2), b1(3) - tl("C01", 6.2), {"value": "145", "unit": "NM", "label": "TORQUE", "y": 420}),
 ("SpecCard", "g05_tyres", tl("C03", 1.12), b1(4) - tl("C03", 1.12), {"value": "17", "unit": "INCH", "label": "TYRES", "y": 520}),
 ("DimensionLine", "g06_wheelbase", b0(5), b1(5) - b0(5), {"p1": [195, 1310], "p2": [910, 1310], "value": "2650 MM", "label": "WHEELBASE",
                                                            "pill_offset": [-12, -420], "pill_frame": 0}),
 ("VerdictStamp", "g07_legroom", b0(6) + 0.35, b1(6) - b0(6) - 0.35, {"type": "positive", "text": "6'2\" FITS", "sub": "REAR SEAT", "y": 560}),
 ("SpecCard", "g08_gc", tl("C05", 0.64), tl("C05", 3.04) - tl("C05", 0.64), {"value": "220", "unit": "MM", "label": "GROUND CLEARANCE", "y": 480}),
 ("SpecCard", "g09_approach", tl("C05", 3.04), tl("C05", 4.9) - tl("C05", 3.04), {"value": "20°", "label": "APPROACH ANGLE", "y": 480, "color": "positive"}),
 ("SpecCard", "g10_departure", tl("C05", 4.9), b1(7) - tl("C05", 4.9), {"value": "23°", "label": "DEPARTURE ANGLE", "y": 480, "color": "positive"}),
 ("TeaseCard", "g11_tease", b0(8), b1(8) - b0(8), {"value": "GADDHA TEST", "unit": "", "tease": "NIKLEGI YA NAHI", "y": 480}),
 ("VerdictStamp", "g12_pass", b0(9) + 1.05, b1(9) - b0(9) - 1.05, {"type": "positive", "text": "NIKAL GAYI", "sub": "GADDHA TEST PASS", "y": 520}),
 ("SpecCard", "g13_boot", tl("C08", 2.98), tl("C08", 4.52) - tl("C08", 2.98), {"value": "458", "unit": "L", "label": "BOOT SPACE", "y": 420}),
 ("NumberTicker", "g14_turning", tl("C09", 1.22), b1(12) - tl("C09", 1.22), {"from": 0, "to": 5.2, "decimals": 1, "unit": "M", "label": "TURNING RADIUS", "y": 420}),
 ("HandList", "g15_hand_adas", tl("C10", 1.72), b1(14) - tl("C10", 1.72),
  {"header": "HONDA SENSING · 5 ADAS", "header_y": 600, "x": 120, "top": 682, "row_h": 62, "origin": [600, 730],
   "items": ["AUTO BRAKING", "ADAPTIVE CRUISE", "LANE KEEP ASSIST", "ROAD DEPARTURE", "AUTO HIGH BEAM"],
   "items_frame": F(tl("C10", 4.1) - tl("C10", 1.72)), "stagger": 6}),
 ("VerdictStamp", "g17_verdict", b0(15), 1.3, {"type": "positive", "text": "NO-NONSENSE", "sub": "SUV · MEASURED", "y": 640}),
 ("EndCardCTA", "g18_endcard", b0(15) + 1.3, b1(15) - b0(15) - 1.3, {"line1": "KAUNSI CAR NEXT?", "line2": "COMMENT KARO", "y": 760}),
 ("Captions", "g00_captions", 0.0, total, {"chunks": chunks, "y": 1395}),
]
job = {"out_dir": os.path.join(HERE, "gfx"), "save_aep": True,
       "items": [{"template": tp, "name": nm, "duration_frames": max(F(d), 18), "fields": fl} for tp, nm, t0, d, fl in items]}
json.dump(job, open(os.path.join(HERE, "gfx_job.json"), "w"), ensure_ascii=False, indent=1)

s = lambda f, t0, g: {"file": f"{SFX}/{f}.wav", "t": round(t0, 3), "gain_db": g}
sfx = [s("whoosh_deep", 0.0, -11)]
for bi in (1, 4, 5, 7, 9, 10, 11, 13, 15):            # one whoosh per section change, not per jump cut
    sfx.append(s("whoosh_swipe", b0(bi) - 0.05, -14))
for tp, nm, t0, d, fl in items:
    if tp == "SpecCard": sfx.append(s("pop_1", t0, -9))
    if tp == "DimensionLine": sfx.append(s("click_double", t0, -10))
    if tp == "NumberTicker": sfx.append(s("type_key", t0 + 0.07, -13)); sfx.append(s("click_double", t0 + 0.67, -10))
    if tp == "VerdictStamp": sfx.append(s("impact_hit", t0 + 0.1, -11))
    if tp == "TeaseCard": sfx.append(s("riser_2s", t0 + 0.1, -17))
    if tp == "EndCardCTA": sfx.append(s("ding", t0 + 0.2, -12))
    if tp == "HandList":                                # a tick as each feature leaves the hand
        sfx.append(s("pop_2", t0, -10))
        for k in range(5): sfx.append(s("pop_tiny", t0 + (fl["items_frame"] + k * fl["stagger"]) / 30, -8))
v1 = cut.v1()
edl = {"name": NAME, "fps": 30, "w": 1080, "h": 1920, "target_lufs": -14, "sources": SRC, "v1": v1,
       "overlays": [{"track": 3 if tp == "Captions" else 2, "file": os.path.join(HERE, "gfx", nm + ".mov"), "t": round(t0, 3),
                     "dur": max(F(d), 18) / 30, "label": tp} for tp, nm, t0, d, fl in items],
       "sfx": sfx,
       "captions": [{"s": c["s"], "e": c["e"], "text": " ".join(w["w"] for w in c["words"])} for c in chunks],
       "markers": [{"t": p["t"], "name": f"S{i + 1:02d}", "comment": p["note"]} for i, p in enumerate(cut.pieces)]}
json.dump(edl, open(os.path.join(HERE, "edl.json"), "w"), ensure_ascii=False, indent=1)
print(f"total {total}s · {len(v1)} shots · {len(chunks)} caption chunks · {len(items)} graphics · {len(sfx)} sfx")

if "--no-render" not in sys.argv:
    for step in (["gba_gfx.py", os.path.join(HERE, "gfx_job.json")], ["gba_build.py", os.path.join(HERE, "edl.json")],
                 ["gba_preview.py", os.path.join(HERE, "edl.json")]):
        r = subprocess.run(["python3", os.path.join(PIPE, step[0]), step[1]], capture_output=True, text=True)
        print(step[0], "→", (r.stdout.strip().splitlines() or [""])[-1][:150], r.stderr[-600:])
