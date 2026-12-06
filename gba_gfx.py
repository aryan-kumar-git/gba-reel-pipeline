#!/usr/bin/env python3
"""GBA graphics: render branded overlays in After Effects as ProRes 4444 + alpha.

Usage:  python3 gba_gfx.py <gfx_job.json>
Job file:
{
  "out_dir": "/abs/GBA_Edit/gfx",
  "save_aep": true,                        # optional: keep an editable .aep of the overlays
  "items": [
    {"template": "SpecCard", "name": "spec_power", "duration_frames": 60,
     "fields": {"value": "110", "unit": "PS", "label": "POWER"}},
    {"template": "Captions", "name": "captions", "duration_frames": 1200,
     "fields": {"chunks": [{"s": 0.0, "e": 1.1, "words": [{"w": "WO", "s": 0.0, "e": 0.2}, ...], "hi": [2]}]}}
  ]
}
Prints a JSON list of the rendered .mov paths. Brand colours and fonts come from brand/brand.json (override with the GBA_BRAND environment variable).
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AE = os.path.join(HERE, "ae")
BRAND = os.environ.get("GBA_BRAND", os.path.join(HERE, "brand", "brand.json"))


def main():
    job_path = os.path.abspath(sys.argv[1])
    job = json.load(open(job_path))
    out_dir = job["out_dir"]; os.makedirs(out_dir, exist_ok=True)
    for it in job["items"]:
        it["out"] = os.path.join(out_dir, it["name"] + ".mov")
        if os.path.exists(it["out"]):
            os.remove(it["out"])                    # AE would otherwise add a suffix
    log = os.path.join(out_dir, "_ae_log.txt")
    js_job = {"items": job["items"], "log": log,
              "save_aep": os.path.join(out_dir, "GBA_overlays.aep") if job.get("save_aep") else ""}
    jsx = os.path.join(out_dir, "_job.jsx")
    with open(jsx, "w", encoding="utf-8") as f:
        f.write("var BRAND = " + json.dumps(json.load(open(BRAND)), ensure_ascii=False) + ";\n")
        f.write("var JOB = " + json.dumps(js_job, ensure_ascii=False) + ";\n")
        f.write(f'$.evalFile(new File({json.dumps(os.path.join(AE, "gba_lib.jsx"))}));\n')
        tpl = os.path.join(AE, "gba_templates.jsx")
        if os.path.exists(tpl):
            f.write(f"$.evalFile(new File({json.dumps(tpl)}));\n")
        f.write("GBA.run();\n")
    subprocess.run([os.path.join(AE, "run_ae.sh"), jsx], check=False, capture_output=True)
    res = open(log, encoding="utf-8").read() if os.path.exists(log) else "no log (did After Effects run?)"
    if "ERR" in res or "MISSING" in res:
        sys.exit("AE problem:\n" + res)
    print(json.dumps([it["out"] for it in job["items"]], indent=1))


if __name__ == "__main__":
    main()
