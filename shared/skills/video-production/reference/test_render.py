"""Tests for render.py. Stdlib only: OTIO is imported inside write_otio.

The RealCuts tests render frame-numbered clips with ffmpeg-full and read the frame numbers
back; they skip where ffmpeg-full isn't installed (as in CI)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402


def probe(width=1920, height=1080, fps="30/1", duration=10.0, has_audio=True):
    return {"width": width, "height": height, "fps": fps, "duration": duration, "has_audio": has_audio}


def graph(cmd):
    return cmd[cmd.index("-filter_complex") + 1]


class BuildCommand(unittest.TestCase):
    def test_one_clip(self):
        edit = {"output": "out.mp4", "clips": [{"src": "a.mov", "in": 1.2, "out": 5.0}]}
        cmd = render.build_command(edit, [probe()], "/ff/ffmpeg")
        self.assertEqual(cmd[0], "/ff/ffmpeg")
        self.assertEqual(cmd[-1], "out.mp4")
        self.assertEqual(cmd.count("-i"), 1)
        i = cmd.index("-i")
        self.assertEqual(cmd[i - 2:i], ["-t", "6.0"])  # no seek: within 10 s of the start
        self.assertNotIn("-ss", cmd)
        g = graph(cmd)
        self.assertIn("[0:v]fps=30/1:start_time=0,trim=start=1.2:end=5.0,setpts=PTS-STARTPTS,", g)
        self.assertIn("[0:a]aresample=48000:async=1:first_pts=0,atrim=start=1.2:end=5.0,asetpts=PTS-STARTPTS,", g)
        self.assertIn("concat=n=1:v=1:a=1[v][a]", g)
        for flag in ["-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-ar", "48000"]:
            self.assertIn(flag, cmd)

    def test_three_clips_whole_clip_default(self):
        edit = {"output": "out.mp4", "clips": [{"src": "a.mov"}, {"src": "b.mov", "in": 2}, {"src": "c.mov", "out": 3}]}
        cmd = render.build_command(edit, [probe(duration=8), probe(), probe()], "ffmpeg")
        g = graph(cmd)
        self.assertEqual(cmd.count("-i"), 3)
        self.assertNotIn("-ss", cmd)
        self.assertIn("[0:v]fps=30/1:start_time=0,trim=start=0.0:end=8.0", g)
        self.assertIn("[1:v]fps=30/1:start_time=0,trim=start=2.0:end=10.0", g)
        self.assertIn("[2:v]fps=30/1:start_time=0,trim=start=0.0:end=3.0", g)
        self.assertIn("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]", g)

    def test_silent_clip_gets_silence(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mov", "out": 4}, {"src": "gen.mp4", "in": 0.5, "out": 5.5}]}
        g = graph(render.build_command(edit, [probe(), probe(has_audio=False)], "ffmpeg"))
        self.assertNotIn("[1:a]", g)
        self.assertIn("anullsrc=r=48000:cl=stereo,atrim=duration=5.0,asetpts=PTS-STARTPTS[a1]", g)

    def test_different_size_matches_first_clip(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mov"}, {"src": "b.mp4"}]}
        g = graph(render.build_command(
            edit, [probe(1080, 1920, "30000/1001"), probe(1280, 720, "24/1")], "ffmpeg"))
        self.assertIn("setpts=PTS-STARTPTS,"
                      "scale=1080:1920:force_original_aspect_ratio=decrease,"
                      "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v1]", g)
        self.assertIn("[1:v]fps=30000/1001:start_time=0,", g)

    def test_late_range_seeks_on_the_frame_grid_short_of_it(self):
        edit = {"output": "o.mp4", "clips": [{"src": "long.mp4", "in": 125.4, "out": 127.0}]}
        cmd = render.build_command(edit, [probe(duration=600)], "ffmpeg")
        i = cmd.index("-i")
        self.assertEqual(cmd[i - 4:i], ["-ss", "115.4", "-t", "12.6"])  # frame 3462 at 30 fps
        self.assertIn("trim=start=10.0:end=11.6", graph(cmd))

    def test_ntsc_seek_lands_on_a_frame(self):
        edit = {"output": "o.mp4", "clips": [{"src": "obs.mkv", "in": 27.5, "out": 29.0}]}
        cmd = render.build_command(edit, [probe(fps="30000/1001", duration=60)], "ffmpeg")
        seek = float(cmd[cmd.index("-ss") + 1])
        frame = seek * 30000 / 1001
        self.assertAlmostEqual(frame, round(frame), places=6)
        self.assertLessEqual(seek, 17.5)

    def test_variable_rate_source_is_never_input_seeked(self):
        p = probe(duration=600)
        p["variable_rate"] = True
        edit = {"output": "o.mp4", "clips": [{"src": "screen.mp4", "in": 125.4, "out": 127.0}]}
        cmd = render.build_command(edit, [p], "ffmpeg")
        self.assertNotIn("-ss", cmd)
        self.assertIn("trim=start=125.4:end=127.0", graph(cmd))

    def test_transport_stream_is_never_input_seeked(self):
        edit = {"output": "o.mp4", "clips": [{"src": "cam.MTS", "in": 125.4, "out": 127.0}]}
        cmd = render.build_command(edit, [probe(duration=600)], "ffmpeg")
        self.assertNotIn("-ss", cmd)
        self.assertIn("trim=start=125.4:end=127.0", graph(cmd))

    def test_odd_first_clip_size_is_made_even(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mp4"}]}
        g = graph(render.build_command(edit, [probe(853, 481)], "ffmpeg"))
        self.assertIn("scale=852:480:", g)
        self.assertIn("pad=852:480:", g)

    def test_bad_range(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mov", "in": 5, "out": 2}]}
        with self.assertRaisesRegex(ValueError, "must be before out"):
            render.build_command(edit, [probe()], "ffmpeg")

    def test_out_past_source_end(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mov", "out": 12}]}
        with self.assertRaisesRegex(ValueError, "past the source's end"):
            render.build_command(edit, [probe(duration=10.0)], "ffmpeg")

    def test_out_equal_to_rounded_duration_is_fine(self):
        edit = {"output": "o.mp4", "clips": [{"src": "a.mov", "out": 10.0004}]}
        render.build_command(edit, [probe(duration=10.0)], "ffmpeg")

    def test_empty_edit_list(self):
        with self.assertRaisesRegex(ValueError, "no clips"):
            render.build_command({"output": "o.mp4", "clips": []}, [], "ffmpeg")


def ffprobe_json(width=1920, height=1080, rotation=None, avg="30/1", r="30/1", audio=True):
    v = {"codec_type": "video", "width": width, "height": height, "avg_frame_rate": avg, "r_frame_rate": r}
    if rotation is not None:
        v["side_data_list"] = [{"side_data_type": "Display Matrix", "rotation": rotation}]
    streams = [v] + ([{"codec_type": "audio"}] if audio else [])
    return {"streams": streams, "format": {"duration": "12.5"}}


class ParseProbe(unittest.TestCase):
    def test_plain(self):
        p = render.parse_probe(ffprobe_json())
        self.assertEqual((p["width"], p["height"], p["fps"], p["duration"], p["has_audio"]), (1920, 1080, "30/1", 12.5, True))

    def test_portrait_phone_clip_is_swapped(self):
        for rot in (90, -90, 270):
            p = render.parse_probe(ffprobe_json(rotation=rot))
            self.assertEqual((p["width"], p["height"]), (1080, 1920), rot)

    def test_upside_down_is_not_swapped(self):
        p = render.parse_probe(ffprobe_json(rotation=180))
        self.assertEqual((p["width"], p["height"]), (1920, 1080))

    def test_variable_rate(self):
        variable = lambda avg, r: render.parse_probe(ffprobe_json(avg=avg, r=r))["variable_rate"]  # noqa: E731
        self.assertFalse(variable("30/1", "30/1"))
        self.assertFalse(variable("30000/1001", "30000/1001"))
        self.assertTrue(variable("45/2", "30/1"))          # long pauses
        self.assertTrue(variable("4139/150", "30/1"))      # one 12 s pause in 150 s
        self.assertTrue(variable("0/0", "30/1"))           # unknown: take the exact path

    def test_unreadable_frame_rate_falls_back_to_30(self):
        self.assertEqual(render.parse_probe(ffprobe_json(avg="0/0", r="90000/1"))["fps"], "30/1")

    def test_frame_rate(self):
        # A gappy screen recording: r is the real rate, avg reads low. Keep r.
        self.assertEqual(render.parse_probe(ffprobe_json(avg="45/2", r="30/1"))["fps"], "30/1")
        # A phone file with an implausible r: fall back to avg.
        self.assertEqual(render.parse_probe(ffprobe_json(avg="2997/100", r="90000/1"))["fps"], "2997/100")
        self.assertEqual(render.parse_probe(ffprobe_json(avg="0/0", r="25/1"))["fps"], "25/1")

    def test_no_video(self):
        with self.assertRaisesRegex(ValueError, "no video stream"):
            render.parse_probe({"streams": [{"codec_type": "audio"}], "format": {"duration": "1"}})


def _ffmpeg_full():
    try:
        ff = render.find_ffmpeg()
    except (OSError, subprocess.CalledProcessError):
        return None
    return ff if os.access(ff, os.X_OK) else None


FF = _ffmpeg_full()


@unittest.skipUnless(FF, "ffmpeg-full not installed")
class RealCuts(unittest.TestCase):
    """Frame n carries its number in its brightness and blue level; decode it back after a cut."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.ffprobe = os.path.join(os.path.dirname(FF), "ffprobe")
        numbered = "geq=lum='16+4*mod(N,50)':cb='64+4*floor(N/50)':cr=128"
        cls._make("src.mp4", 20, numbered)
        cls._make("src.mts", 20, numbered, ["-g", "15"])
        # A screen recording with a gap: no frames stored between 4 s and 7 s.
        cls._make("gap.mp4", 12, numbered + ",select='not(between(t,4,7))'", ["-fps_mode", "vfr"])
        # A screen left still for 21 s, longer than the seek margin.
        cls._make("biggap.mp4", 40, numbered + ",select='not(between(t,4,25))'", ["-fps_mode", "vfr"])
        # A mostly-moving recording with one 12 s pause: stillness under 10% of its length.
        cls._make("onegap.mp4", 150, numbered + ",select='not(between(t,40,52))'", ["-fps_mode", "vfr"])
        # 29.97 fps in MKV, whose millisecond timestamps sit off any whole-second grid.
        cls._make("ntsc.mkv", 40, numbered, rate="30000/1001")
        # Audio that starts 0.677 s after the picture, as phone and generated clips can.
        cls._make("late.mov", 6, numbered, audio_offset=0.677)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    @classmethod
    def _make(cls, name, seconds, vf, extra=(), rate="30", audio_offset=0.0):
        subprocess.run([FF, "-v", "error", "-y",
                        "-f", "lavfi", "-i", f"color=s=64x64:r={rate}:d={seconds}",
                        "-itsoffset", str(audio_offset), "-f", "lavfi", "-i", f"sine=d={seconds}",
                        "-vf", vf, *extra, "-c:v", "libx264", "-qp", "0", "-c:a", "aac",
                        os.path.join(cls.dir, name)], check=True)

    def _cut(self, name, ranges):
        src = os.path.join(self.dir, name)
        out = os.path.join(self.dir, "out-" + name + ".mp4")
        meta = subprocess.run([self.ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", src],
                              capture_output=True, text=True, check=True).stdout
        import json
        p = render.parse_probe(json.loads(meta))
        edit = {"output": out, "clips": [{"src": src, "in": a, "out": b} for a, b in ranges]}
        subprocess.run(render.build_command(edit, [p] * len(ranges), FF), check=True, capture_output=True)
        self.last_out = out
        stats = subprocess.run([FF, "-v", "error", "-i", out, "-vf", "signalstats,metadata=print:file=-",
                                "-f", "null", "-"], capture_output=True, text=True).stdout
        ys = [float(x) for x in re.findall(r"YAVG=([\d.]+)", stats)]
        us = [float(x) for x in re.findall(r"UAVG=([\d.]+)", stats)]
        return [round((u - 64) / 4) * 50 + round((y - 16) / 4) for y, u in zip(ys, us)]

    def test_mp4_ranges_are_frame_accurate(self):
        frames = self._cut("src.mp4", [(3.2, 5.0), (12.5, 14.0)])
        self.assertEqual(frames, list(range(96, 150)) + list(range(375, 420)))

    def test_transport_stream_ranges_are_contiguous_and_within_a_frame(self):
        # A TS muxer starts the video a hair after the audio on the shared timeline, so the cut,
        # which follows that timeline, can land one frame earlier by the video's own count. It
        # must never skip ahead to a keyframe (input seeking did: 10 frames late).
        frames = self._cut("src.mts", [(12.5, 14.0)])
        self.assertEqual(len(frames), 45)
        self.assertEqual(frames, list(range(frames[0], frames[0] + 45)))
        self.assertIn(frames[0], (374, 375))

    def test_long_still_stretch_holds_the_frame_before_it(self):
        # 18–24 s sits inside a 21 s gap: the picture is the last frame before it, never one after.
        self.assertEqual(self._cut("biggap.mp4", [(18.0, 24.0)]), [119] * 180)

    def test_one_long_pause_in_a_moving_recording_holds_the_frame_before_it(self):
        # Frame 1199 is the last stored before the pause (40 s); 1561 is the first after (52.03 s).
        self.assertEqual(self._cut("onegap.mp4", [(51.0, 51.5)]), [1199] * 15)
        self.assertEqual(self._cut("onegap.mp4", [(50.5, 53.0)]), [1199] * 46 + list(range(1561, 1590)))

    def test_ntsc_mkv_has_no_dropped_or_doubled_frames(self):
        for a in (27.5, 31.5, 18.5):
            frames = self._cut("ntsc.mkv", [(a, a + 1.5)])
            self.assertIn(len(frames), (44, 45), a)
            self.assertEqual(frames, list(range(frames[0], frames[0] + len(frames))), a)

    def test_late_audio_stays_under_its_picture(self):
        self._cut("late.mov", [(0.0, 4.0)])
        out = subprocess.run([self.ffprobe, "-v", "error", "-select_streams", "a",
                              "-show_entries", "stream=start_time,duration", "-of", "csv=p=0", self.last_out],
                             capture_output=True, text=True, check=True).stdout.strip().split(",")
        start, duration = float(out[0]), float(out[1])
        self.assertAlmostEqual(start, 0.0, delta=0.03)
        self.assertAlmostEqual(duration, 4.0, delta=0.05)

    def test_gap_holds_the_last_frame_and_never_shows_past_out(self):
        # The source stores nothing from 4.0 s to 7.0 s (inclusive, so its next frame is 211).
        frames = self._cut("gap.mp4", [(5.0, 9.0)])
        self.assertEqual(frames, [119] * 61 + list(range(211, 270)))


class OtioPath(unittest.TestCase):
    def test_suffix_replaced(self):
        self.assertEqual(render.otio_path("/x/out.mp4"), "/x/out.otio")


if __name__ == "__main__":
    unittest.main()
