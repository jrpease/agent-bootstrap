# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["opentimelineio"]
# ///
"""Render a JSON edit list into one video, plus an OpenTimelineIO timeline of the same cut.

    uv run render.py edit.json

Edit list (paths relative to the JSON file, times in seconds; `in`/`out` optional):

    {"output": "out.mp4", "clips": [{"src": "a.mov", "in": 1.2, "out": 5.0}, {"src": "b.mp4"}]}

Every clip is matched to the first: its size (scale, then pad), its frame rate, audio at
48 kHz stereo. A clip with no audio (generated shots often have none) gets silence. The
timeline is written next to the output with an .otio suffix.

The code stays Python 3.9-compatible so the tests run on the system python3.
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

AUDIO_RATE = 48000
MAX_PLAUSIBLE_FPS = 120
# Input seeking jumps near each range so a long source isn't decoded from its start, then a
# trim makes the exact cut. The jump stops this far short of `in`.
SEEK_MARGIN = 10.0
# Only constant-rate footage is input-seeked. A variable-rate source (a screen or phone
# recording that stores nothing while the picture is still) may have a pause anywhere, and a
# jump landing inside one loses the frame to hold. Constant rate means the average frame rate
# matches the base rate within this tolerance; an unreadable average counts as variable.
CONSTANT_RATE_TOLERANCE = 0.005
# MPEG-TS family: ffmpeg's input seek lands on the next keyframe *after* the target, so these
# are always decoded from the start (slow but exact). Remuxing to MP4 first avoids that.
NO_INPUT_SEEK = {".ts", ".mts", ".m2ts", ".m2t", ".mpg", ".mpeg", ".vob"}
EPSILON = 1e-3  # ffprobe durations are rounded; don't reject an `out` equal to them


def find_ffmpeg():
    """ffmpeg-full is keg-only, so never the ffmpeg on PATH. FFMPEG overrides (as in check.sh)."""
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    prefix = subprocess.run(
        ["brew", "--prefix", "ffmpeg-full"], capture_output=True, text=True, check=True
    ).stdout.strip()
    return os.path.join(prefix, "bin", "ffmpeg")


def probe(ffprobe, path):
    out = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return parse_probe(json.loads(out), path)


def _rotation(v):
    """Display rotation in degrees: phone footage is often stored landscape and flagged 90°."""
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            return int(float(sd["rotation"]))
    return int(float((v.get("tags") or {}).get("rotate", 0)))


def parse_probe(data, path="clip"):
    """ffprobe JSON → the facts the renderer needs, as the decoder will present them."""
    video = [s for s in data["streams"] if s.get("codec_type") == "video"]
    if not video:
        raise ValueError(f"{path}: no video stream")
    v = video[0]
    duration = float(data["format"].get("duration") or v.get("duration"))
    width, height = int(v["width"]), int(v["height"])
    # ffmpeg auto-rotates on decode, so a ±90° clip arrives with width and height swapped.
    if abs(_rotation(v)) % 180 == 90:
        width, height = height, width
    # r_frame_rate is the stream's base rate and right for camera footage and gappy screen
    # recordings (whose avg_frame_rate reads low). Some variable-rate phone files report an
    # implausible r_frame_rate (e.g. 90000/1); only then fall back to avg_frame_rate.
    fps = v.get("r_frame_rate") or "0/0"
    avg = v.get("avg_frame_rate") or "0/0"
    plausible = lambda f: 0 < _rate_or_zero(f) <= MAX_PLAUSIBLE_FPS  # noqa: E731
    if not plausible(fps):
        # Neither field usable: 30 fps renders something sane rather than an absurd rate.
        fps = avg if plausible(avg) else "30/1"
    variable = not plausible(avg) or (
        abs(_rate_or_zero(avg) - _rate_or_zero(fps)) > CONSTANT_RATE_TOLERANCE * _rate_or_zero(fps))
    return {
        "width": width,
        "height": height,
        "fps": fps,  # a fraction string like "30000/1001"
        "duration": duration,
        "has_audio": any(s.get("codec_type") == "audio" for s in data["streams"]),
        "variable_rate": variable,
    }


def clip_range(clip, p):
    start = float(clip.get("in", 0))
    end = float(clip.get("out", p["duration"]))
    return start, end


def validate(edit, probes):
    if not edit.get("output"):
        raise ValueError("edit list has no output")
    if not edit.get("clips"):
        raise ValueError("edit list has no clips")
    if len(probes) != len(edit["clips"]):
        raise ValueError("one probe per clip is required")
    for i, (clip, p) in enumerate(zip(edit["clips"], probes)):
        start, end = clip_range(clip, p)
        if start < 0 or start >= end:
            raise ValueError(f"clip {i} ({clip['src']}): in ({start}) must be before out ({end})")
        if end > p["duration"] + EPSILON:
            raise ValueError(
                f"clip {i} ({clip['src']}): out ({end}) is past the source's end ({p['duration']:.3f})"
            )


def build_command(edit, probes, ffmpeg):
    """The full ffmpeg argv for the edit list. Pure: no files are touched."""
    validate(edit, probes)
    first = probes[0]
    # x264 with 4:2:0 needs even dimensions; an odd first clip (853×480) would fail in pad.
    w, h, fps = first["width"] // 2 * 2, first["height"] // 2 * 2, first["fps"]
    inputs, chains, pairs = [], [], []
    for i, (clip, p) in enumerate(zip(edit["clips"], probes)):
        start, end = clip_range(clip, p)
        dur = end - start
        src = str(clip["src"])
        seek = 0.0
        if Path(src).suffix.lower() not in NO_INPUT_SEEK and not p.get("variable_rate"):
            # On the source's own frame grid: a point between frames, on containers that round
            # timestamps to milliseconds (MKV, WebM), leaves frames straddling fps's rounding
            # point, and it drops one frame and doubles the next.
            rate = _rate(p["fps"])
            seek = max(0, math.floor((start - SEEK_MARGIN) * rate)) / rate
        a, b = round(start - seek, 6), round(end - seek, 6)  # the range, relative to the seek
        if seek > 0:
            inputs += ["-ss", f"{seek}"]
        # -t bounds how much is read; 1 s of slack, since the trim makes the exact cut.
        inputs += ["-t", f"{round(b + 1, 6)}", "-i", src]
        # fps before trim turns a variable-rate source (a screen recording with gaps) into
        # constant-rate frames on the real timeline, holding the last frame across a gap, so the
        # trim cuts the right picture and it stays in sync with the audio.
        chains.append(
            f"[{i}:v]fps={fps}:start_time=0,trim=start={a}:end={b},setpts=PTS-STARTPTS,"
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]"
        )
        if p["has_audio"]:
            # aresample first: first_pts=0 pads silence in front of audio that starts after the
            # video, so the trim cuts audio on the same timeline as the picture.
            chains.append(
                f"[{i}:a]aresample={AUDIO_RATE}:async=1:first_pts=0,atrim=start={a}:end={b},"
                f"asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo[a{i}]"
            )
        else:
            chains.append(
                f"anullsrc=r={AUDIO_RATE}:cl=stereo,atrim=duration={dur},"
                f"asetpts=PTS-STARTPTS[a{i}]"
            )
        pairs.append(f"[v{i}][a{i}]")
    n = len(edit["clips"])
    chains.append(f"{''.join(pairs)}concat=n={n}:v=1:a=1[v][a]")
    return [
        ffmpeg, "-hide_banner", "-v", "warning", "-stats", "-y", *inputs,
        "-filter_complex", ";".join(chains),
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", str(AUDIO_RATE),
        str(edit["output"]),
    ]


def otio_path(output):
    return str(Path(output).with_suffix(".otio"))


def _rate_or_zero(fps):
    try:
        return _rate(fps)
    except (ValueError, ZeroDivisionError):
        return 0.0


def _rate(fps):
    num, _, den = fps.partition("/")
    return float(num) / float(den or 1)


def write_otio(edit, probes, path):
    """One timeline, one video track, one clip per edit-list entry with its source range."""
    import opentimelineio as otio

    rate = _rate(probes[0]["fps"])
    track = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
    for clip, p in zip(edit["clips"], probes):
        start, end = clip_range(clip, p)
        src = os.path.abspath(str(clip["src"]))
        track.append(otio.schema.Clip(
            name=os.path.basename(src),
            media_reference=otio.schema.ExternalReference(
                target_url=src,
                available_range=otio.opentime.TimeRange(
                    otio.opentime.RationalTime(0, rate),
                    otio.opentime.RationalTime(p["duration"] * rate, rate),
                ),
            ),
            source_range=otio.opentime.TimeRange(
                otio.opentime.RationalTime(start * rate, rate),
                otio.opentime.RationalTime((end - start) * rate, rate),
            ),
        ))
    timeline = otio.schema.Timeline(name=Path(edit["output"]).stem)
    timeline.tracks.append(track)
    otio.adapters.write_to_file(timeline, path)


def main(argv):
    if len(argv) != 1:
        sys.exit("usage: uv run render.py edit.json")
    edit_file = Path(argv[0]).resolve()
    try:
        edit = json.loads(edit_file.read_text())
    except (OSError, ValueError) as e:
        sys.exit(f"{edit_file}: can't read the edit list: {e}")
    shape = "needs an object with \"output\" and a non-empty \"clips\" list, each clip an object with \"src\""
    if (not isinstance(edit, dict) or not edit.get("output") or not isinstance(edit.get("clips"), list)
            or not edit["clips"] or not all(isinstance(c, dict) and "src" in c for c in edit["clips"])):
        sys.exit(f"{edit_file}: {shape}")
    base = edit_file.parent
    edit["output"] = str(base / edit["output"])
    for clip in edit["clips"]:
        clip["src"] = str(base / clip["src"])
    ffmpeg = find_ffmpeg()
    ffprobe = os.path.join(os.path.dirname(ffmpeg), "ffprobe")
    try:
        probes = [probe(ffprobe, c["src"]) for c in edit["clips"]]
        cmd = build_command(edit, probes, ffmpeg)
    except (ValueError, TypeError) as e:  # TypeError: e.g. "in": null
        sys.exit(f"{edit_file}: {e}")
    except subprocess.CalledProcessError as e:
        sys.exit(f"{edit_file}: ffprobe couldn't read {e.cmd[-1]}: {(e.stderr or '').strip()}")
    if subprocess.run(cmd).returncode != 0:
        sys.exit(f"{edit_file}: ffmpeg failed rendering {edit['output']} (its error is above)")
    timeline = otio_path(edit["output"])
    write_otio(edit, probes, timeline)
    print(edit["output"])
    print(timeline)


if __name__ == "__main__":
    main(sys.argv[1:])
