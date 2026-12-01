---
name: video-production
description: >
  Use when making, cutting or finishing a video file from footage, a brief, or
  both: talking heads, explainers and tutorials, social shorts for Instagram
  Reels or TikTok, product promos, montages. Covers planning the job, mixing
  generated shots (through studio-gen) into real footage, silence and
  transcript cuts, stabilization, dialogue cleanup, burned-in captions, and
  loudness. The cut against studio-design: a scroll-scrubbed film inside a web
  page stays there; a video file to deliver is this skill.
---

# Video production

Plan the job, gather the shots, assemble them from one edit list, then finish. Every job
starts with a written plan, and **nothing paid runs until the user approves it.**

Files next to this one:

- `playbook.md`: what good looks like per job type and per destination (structure, hook,
  pacing, safe areas, captions, loudness), dated and sourced. The plan comes from here.
- `reference/check.sh`: is the toolchain ready? Run it first.
- `reference/render.py`: renders a JSON edit list into one file plus a `.otio` timeline.

## 1. Check the toolchain

```bash
"$SKILL_DIR/reference/check.sh"
```

`$SKILL_DIR` is this file's folder. Every line should say `ok`, and the last line is the
ffmpeg to use. Call it `$FF` and take `ffprobe` from the same folder. A `missing` line comes
with its fix (usually `./setup.sh video` in the setup repo). Don't work around
a missing item with the `ffmpeg` on PATH: it lacks the stabilization, caption and text
filters.

## 2. The production plan (always, before anything paid)

Write `plan.md` in the job folder:

1. **Job type.** Talking head, explainer/tutorial, social short, product promo, or
   montage/sizzle. Use the playbook's "How to choose the job type".
2. **Destination spec.** From the playbook's Destinations entry for the platform: aspect,
   length, safe areas, caption placement, loudness target. If the playbook has no target for
   it, use the fallback: −14 LUFS integrated, −2 dBTP true peak, plain captions.
3. **Shape check.** If the footage's shape doesn't match the destination (16:9 footage for a
   9:16 Reel or TikTok), say so plainly: vertical reframing is "not yet" in this skill, so
   the cut is delivered at the footage's own shape.
4. **Approach.** The structure, hook and pacing the playbook gives for this job type, applied
   to this material in a few lines.
5. **Shot list.** One row per shot: source (which file, which range) or generated, kept or
   cut, and for each generated shot its route, its length in seconds, and why. Choose routes
   from the live routing data, never from memory:

   ```bash
   studio-gen models --json
   ```

   Each route lists its allowed `seconds` and `ratios`, whether it takes frames (`frames`),
   and `bestFor`, the capability axes it currently leads on (`top-fidelity`,
   `image-to-video`, `budget-draft`, `dialogue-human`, …) as of the table's `date`. Name the
   axis that decided each pick. Use `budget-draft` for drafts and tests.
6. **Finishing passes**, in pipeline order (section 4).
7. **The spend line:** how many generated shots, on which routes, how many seconds in total.
   studio-gen shows no prices, so this is the gate, not a dollar figure.

Then **stop and ask for approval.** Don't call `studio-gen video` or `studio-gen image` before
the user says go. Changing the shot list after approval means asking again.

## 3. Generated shots, seeded from footage

studio-gen takes frames, not video. So "enhancing" footage means generating from a frame of it:

```bash
# A frame to seed from: the last frame for an extension, any frame for an insert
"$FF" -v error -sseof -0.1 -i cut.mp4 -frames:v 1 -update 1 last.jpg
"$FF" -v error -ss 12.5 -i source.mp4 -frames:v 1 at12.jpg

# Extension or insert: animate from the frame
studio-gen video "slow push-in on the same scene, steady camera" --model kling --seconds 5 \
  --from last.jpg --out ext                    # writes ext/clip.mp4

# Transition between two shots: from the last frame of A to the first frame of B
studio-gen video "smooth camera move between the two scenes" --model seedance --seconds 4 \
  --from a_last.jpg --to b_first.jpg --out bridge
```

- A frame-seeded shot takes the frame's shape: `--ratio` is rejected with `--from`.
- An unseeded shot for a vertical job uses `--ratio 9:16` (check the route's `ratios`).
- `--seconds` must be one of the route's allowed lengths. Veo with `--to` always makes 8 s,
  whatever `models --json` lists, so plan an 8 s Veo transition or use another route.
- `studio-gen video "…" --dry-run` previews a call without spending anything.
- Some routes return audio (Kling v3 did, at 44.1 kHz), some don't. The renderer resamples it or
  adds silence either way. Decide in the plan whether to keep a generated shot's audio.

## 4. Pipeline order, and why

1. **Plan** (section 2).
2. **Gather:** stabilize the source clips that need it (per clip, so vid.stab analyses
   continuous footage), cut footage, generate shots.
3. **Assemble** everything with `render.py` from one edit list.
4. **Dialogue cleanup** on the assembly.
5. **Transcribe the assembled, cleaned cut.** Caption times then match the final file and never
   need remapping. (A transcript-driven cut also transcribes the source first, for choosing
   cuts only.)
6. **Captions** burned in.
7. **Loudness last.** Anything after it changes the level.

## 5. Recipes

`$FF` is the ffmpeg that `check.sh` printed.

**Stabilize (vid.stab, two passes)**
```bash
"$FF" -v error -i shaky.mp4 -vf vidstabdetect=shakiness=5:accuracy=15:result=shaky.trf -f null -
"$FF" -v error -i shaky.mp4 -vf vidstabtransform=input=shaky.trf:smoothing=30:zoom=0:optzoom=1,unsharp=5:5:0.8:3:3:0.4 \
  -c:v libx264 -crf 18 -c:a copy stable.mp4
```

**Silence cut (Auto-Editor)**
```bash
auto-editor stable.mp4 --edit audio:threshold=0.04 --margin 0.2s --no-open -o cut.mp4
```
`--preview` prints what would be cut without rendering. Raise `threshold` if breaths survive,
and widen `--margin` if word starts get clipped.

**Assemble (render.py)**
```json
{"output": "out.mp4", "clips": [{"src": "cut.mp4"}, {"src": "ext/clip.mp4", "in": 0, "out": 4.5}]}
```
```bash
uv run "$SKILL_DIR/reference/render.py" edit.json   # writes out.mp4 and out.otio
```
Paths are relative to the JSON and times are in seconds; leave out `in`/`out` for the whole
clip. Every clip is matched to the first clip's size (scale, then pad), frame rate and 48 kHz
audio. Put the shot whose shape you want first (a portrait phone clip counts as portrait: its
rotation flag is read). `out.otio` is an OpenTimelineIO timeline (one video track, one clip per
range) for finishing by hand in an editor that imports OTIO, such as DaVinci Resolve. Opening it
in Resolve hasn't been tested.

Each range is its own input that jumps to a frame about 10 s before `in`, then trims exactly,
so dozens of ranges from one long source render quickly (60 one-second ranges from a 4-minute
1080p file: about 13 s). Each holds a decoder open (about 2.5 GB for those 60): for hundreds of
ranges, render in batches and join the batches. Two kinds of source are decoded from the start
instead, which is exact but slow on a long file:

- **Transport streams** (`.ts`, `.mts`, `.m2ts`: camcorders, capture cards) can't jump
  accurately. Remux one to MP4 first (`"$FF" -i in.mts -c copy in.mp4`) to avoid that.
- **Variable-rate footage** (screen and many phone recordings, which store nothing while the
  picture is still; their average frame rate differs from the nominal one). Only steady-rate
  footage, like camera files, gets the jump. A still stretch holds its last frame and stays in
  sync with the audio, however long it is.

**Dialogue cleanup**
```bash
"$FF" -v error -i out.mp4 -af afftdn=nr=12:nf=-40 -c:v copy -c:a aac -ar 48000 clean.mp4
```

**Transcribe (parakeet-mlx)**
```bash
parakeet-mlx clean.mp4 --output-format srt --output-dir .   # writes clean.srt
```
`--output-format json` gives timed tokens for a transcript-driven cut (section 6). The first run
downloads the model, which takes a few minutes and is quiet.

**Captions (burned in)**
```bash
"$FF" -v error -i clean.mp4 \
  -vf "subtitles=clean.srt:force_style='FontName=Helvetica,FontSize=12,MarginV=101,MarginL=23,MarginR=23,Outline=2,Shadow=0'" \
  -c:v libx264 -crf 18 -c:a copy captioned.mp4
```
That's Reels (35% clear at the bottom, 6% at the sides). Take the margins for other destinations
from the playbook's Destinations entry; see the gotcha below on units. parakeet writes one cue
per sentence, so on 9:16 a long sentence can wrap past 3 lines: split long cues in the SRT
(at a phrase break, dividing the time between them) before burning in.

**Loudness (last)**
```bash
ffmpeg-normalize captioned.mp4 -nt ebu -t -14 -tp -2 -c:a aac -ar 48000 -o final.mp4 -f
```
Use the destination's target from the plan. `-t -14 -tp -2` is the fallback. Always measure
the result: `"$FF" -i final.mp4 -af ebur128 -f null - 2>&1 | grep 'I:' | tail -1`. If
ffmpeg-normalize warns that it "reverted to dynamic normalization", read its `Reason`: when the
true peak is too high, raising `-tp` slightly (e.g. `-1.9`) gets linear gain back; for the other
reasons (loudness range too wide, or zero on a very short clip) the measured level can miss the
target, so check the number and re-run if it's off.

## 6. Transcript-driven cuts

To cut to what's said (drop a fluffed take, keep the best answer), transcribe the source with
`--output-format json`, read the timestamps, and write the edit list yourself: one clip per
kept range, `in`/`out` snapped to word boundaries with about 0.1 s of air. Then render. The
JSON holds `sentences[].tokens[]`, and tokens are sub-word pieces, not words: a token starting
with a space begins a new word, so merge tokens up to the next such one to get word
boundaries. Captions still come from the assembled cut (section 4).

## 7. Gotchas

- **`ffmpeg-full` is keg-only.** Use the path `check.sh` prints, never `ffmpeg` on PATH.
- **`force_style` units aren't pixels.** For an SRT input, libass works on a 384 × 288 script
  frame stretched to the video. To keep X% of the height clear at the bottom, use
  `MarginV ≈ 288 × X/100`; to keep Y% of the width clear at a side, `MarginL`/`MarginR ≈
  384 × Y/100`. `FontSize` is in the same height units: 12 gives lines about 4% of frame
  height. (Measured on 1080×1920, 2026-11-30.)
- **Loudness runs last.** A pass after it changes the level.
- **Audio is 48 kHz everywhere** (`-ar 48000`). Mixed rates drift in concat.
- **Generated audio is unpredictable.** Some shots arrive silent, others with their own sound.
  To drop it, mute that range or lay music or room tone over it.
- **A silence cut is one clip in the `.otio`.** Auto-Editor renders its cut, so in Resolve
  only `render.py`'s cuts are separate clips.
- **Time a 30-second run before promising a turnaround.** Transcription and encodes scale
  with length.

## 8. Not yet

- **Video-to-video** (restyle, API upscale, native shot extension): studio-gen has no
  video-input route. Frame-seeded shots are what exists.
- **The polish tier:** matting, frame interpolation, local upscaling, stem separation, beat
  cuts, vertical reframing, color matching, animated titles. Say "not yet" rather than
  improvising one.
- **Licensing:** every tool here is commercial-safe, and generated shots follow the
  provider's terms through studio-gen. Anything added later must be commercial-safe by
  default.
