# GBA Reel Pipeline

**An AI-assisted editing pipeline that turns raw iPhone clips into a retention-tight, captioned, branded Instagram Reel.**
I built it for my Hinglish car-review page [@gear.badal.aryan](https://www.instagram.com/gear.badal.aryan/). It handles the slow, repetitive part of editing (transcribing, finding the dead air, timing captions and graphics, levelling audio), so the creative work goes on the story.

![Frames from the finished Honda Elevate reel: hook title, spec cards, a dimension line, word-pop captions, turning-radius ticker, ADAS list and verdict stamp](docs/contact_sheet.jpg)

## Results on a real reel (Honda Elevate)

| | |
|---|---|
| Raw footage | 12 clips, 112 s |
| Finished reel | **46 s**, 18 shots (one cut every 2.6 s) |
| Captions | 48 word-pop chunks in Roman Hinglish, timed to the word |
| Graphics | 18 animated overlays (spec cards, ticker, dimension line, hand-gesture list, verdict stamp, end card) |
| Sound design | 32 SFX hits placed automatically against the graphics |
| Loudness | normalised to about −14 LUFS, Instagram's target |
| Output | Premiere Pro timeline (XML) for a final polish, plus an MP4 preview |

The full edit is one script, [`examples/elevate_edit.py`](examples/elevate_edit.py): the story beats, the transcript and the graphics list. Everything else is computed from it.

## How it works

```mermaid
flowchart LR
    A[Raw clips] --> B[gba_ingest<br/>Whisper transcript,<br/>loudness, contact sheets]
    B --> C[Story beats +<br/>Roman-Hinglish script]
    C --> D[gba_tighten<br/>cut to speech,<br/>remove dead air]
    D --> E[gba_captions<br/>word-pop chunks]
    D --> F[gba_gfx<br/>After Effects renders<br/>branded overlays]
    E --> F
    D --> G[gba_build<br/>Premiere XML + SRT]
    F --> G
    G --> H[gba_preview<br/>MP4 render]
    H --> I[gba_qa<br/>re-transcribe and<br/>check every caption]
```

| Step | Script | What it does |
|---|---|---|
| Ingest | `gba_ingest.py` | Probes each clip, measures loudness, transcribes Hindi speech with word timestamps (Whisper large-v3-turbo on Apple Silicon via `mlx-whisper`), and makes contact sheets for picking shots. |
| Tighten | `gba_tighten.py` | Turns story "beats" into a cut list: trims every line to the words actually spoken, splits on real pauses, and lays out J-cuts and punch-ins. |
| Captions | `gba_captions.py` | Groups words into 1–3-word chunks of at most 16 characters. Numbers stay with their units, and the key word is highlighted. |
| Graphics | `gba_gfx.py`, `ae/` | Writes an After Effects job and runs it through AppleScript. 14 templates render as ProRes 4444 with transparency and re-skin from one `brand/brand.json`. |
| Timeline | `gba_build.py` | Builds an FCP7 XML timeline that Premiere Pro imports: footage, overlays, voice gained to target loudness, SFX, music, markers, and SRT captions. |
| Preview | `gba_preview.py` | Renders the same edit straight to MP4 with ffmpeg, so no editor is needed to review it. |
| QA | `gba_qa.py` | Re-transcribes the finished reel and prints each caption next to what is actually heard, so a dropped or doubled word at a cut shows up before publishing. |
| Analyse | `gba_analyze.py` | Measures any reel: cut rate, pop-up events, SFX sync, loudness, frame strips. I used it to benchmark top Indian and international auto creators and set the pacing rules. |

## The problems worth solving

- **Dead air without clipped words.** A fixed silence threshold either leaves pauses in or eats soft word starts. The tightener measures silence *relative to each clip's own speech level* (speech level −22 dB, smoothed over 150 ms). Wind noise counts as a pause, but a dip inside a word doesn't.
- **No "double voice" at cuts.** Each piece is clamped between the end of the previous word and the start of the next, so padding can never replay a syllable across a jump cut.
- **Whisper's timestamps drift.** Whisper often starts a word early, inside silence. Word starts are corrected against the measured silence, but only for long gaps, so soft onsets are kept.
- **Jump cuts that look intentional.** Every second piece of a talking shot gets a punch-in. B-roll is laid as a J-cut under the voice. Tiny pieces are merged so there are no flash cuts.
- **Graphics that sit on the car, not in the sky.** The templates include a corner-pinned panel that sits on the bonnet and a list that flies out from the presenter's hand, timed to his gesture.
- **QA you can trust.** Whisper can silently skip a stretch of a long file, so the QA pass transcribes short overlapping windows instead.

## Quick start

Requirements: macOS on Apple Silicon, Python 3.10+, `ffmpeg`, and Adobe After Effects for the graphics step (Premiere Pro is optional).

```bash
pip install -r requirements.txt
python3 gba_ingest.py ~/Shoots/2026-12-03_Elevate          # transcripts, loudness, contact sheets
# write the beats + Roman-Hinglish script (see examples/elevate_edit.py)
GBA_SFX=~/sfx python3 examples/elevate_edit.py ~/Shoots/2026-12-03_Elevate
python3 gba_qa.py ~/Shoots/2026-12-03_Elevate/GBA_Edit/edl.json
```

Settings: `brand/brand.json` (colours, fonts, safe zones, loudness), `GBA_BRAND` to point at another brand file, `GBA_SFX` for the sound-effects folder, and `AE_APP` for your After Effects version. The fonts are free Google Fonts (Anton, Barlow Condensed, Montserrat) and need to be installed locally.

## Repo layout

```
gba_*.py               pipeline steps (see the table above)
ae/gba_lib.jsx         After Effects helpers: brand colours/fonts, easing, pop-ins, text fitting,
                       word-pop captions, render queue
ae/gba_templates.jsx   13 templates: HookTitle, SpecCard, NumberTicker, DimensionLine, TeaseCard,
                       VerdictStamp, HandList, HoodCycle (corner-pinned), MagnifierCallout,
                       ProsConsCounter, FollowerCommentCard, SeriesTitle, EndCardCTA
                       (+ Captions, defined in gba_lib.jsx)
brand/brand.json       the one place to change the look
examples/              the complete Honda Elevate edit
docs/                  README images
```

## Limits

- The Roman-Hinglish transcript is the one manual step. Whisper writes Hindi in Devanagari, so the words are transliterated and checked (I use an LLM for this) before captions are built.
- The graphics step needs After Effects and its scripting permission ("Allow Scripts to Write Files and Access Network").
- It's built for vertical 1080×1920 Reels at 30 fps.

## Credits

Designed and directed by Aryan Kumar, built with [Claude Code](https://claude.com/claude-code) as a coding partner. The editing style was benchmarked on public reels from leading auto creators; every template is an original rebuild, and no third-party footage or assets are included.

MIT licensed.
