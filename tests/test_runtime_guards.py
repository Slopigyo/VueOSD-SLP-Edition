# SPDX-License-Identifier: MIT
# Copyright (c) 2024-2025 VueOSD — https://github.com/wkumik/Digital-FPV-OSD-Tool
"""Offline regression checks: no FFmpeg, display, network or user files required."""

import io
import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import theme
from subprocess_utils import _hidden_popen


class PipeTest(unittest.TestCase):
    def test_binary_pipe_preserves_bytes_and_buffering(self):
        data = b"\x00\xff\r\n"
        with patch("subprocess_utils.subprocess.Popen") as popen:
            popen.return_value.communicate.return_value = (data, b"")
            proc = _hidden_popen(["ffmpeg"], stdout=subprocess.PIPE, bufsize=0)
            self.assertEqual(proc.communicate()[0], data)
            options = popen.call_args.kwargs
            self.assertIs(options["text"], False)
            self.assertEqual(options["stdout"], subprocess.PIPE)
            self.assertEqual(options["bufsize"], 0)
            if sys.platform == "win32":
                self.assertTrue(options["creationflags"] & subprocess.CREATE_NO_WINDOW)

    @unittest.skipUnless(find_spec("numpy"), "Video processing requires NumPy")
    def test_timeout_kills_and_drains_probe(self):
        import video_processor as vp
        with patch.object(vp, "_hidden_popen") as popen:
            proc = popen.return_value
            proc.communicate.side_effect = [subprocess.TimeoutExpired("ffmpeg", 1), (b"", b"")]
            with self.assertRaises(TimeoutError):
                vp._run_with_hard_timeout(["ffmpeg"], timeout_s=1)
            proc.kill.assert_called_once_with()
            self.assertEqual(proc.communicate.call_count, 2)
            proc.communicate.assert_called_with()

    @unittest.skipUnless(find_spec("PyQt6") and find_spec("numpy"), "Player requires Qt and NumPy")
    def test_extract_closes_stream_and_reaps_missing_pipe(self):
        from player import _read_frame_bytes
        stream = io.BytesIO(b"abc")
        proc = Mock(stdout=stream)
        self.assertEqual(_read_frame_bytes(proc, 3, 1), b"abc")
        self.assertTrue(stream.closed)
        proc.kill.assert_not_called()
        missing = Mock(stdout=None)
        with self.assertRaises(subprocess.SubprocessError):
            _read_frame_bytes(missing, 3, 1)
        missing.kill.assert_called_once_with()
        missing.wait.assert_called_once_with(timeout=1)


@unittest.skipUnless(find_spec("numpy"), "Rendering requires NumPy")
class RenderTest(unittest.TestCase):
    @unittest.skipUnless(find_spec("PIL"), "Subtitle drawing requires Pillow")
    def test_subtitle_cache_distinguishes_transparent_bars_and_scale(self):
        from osd_renderer import OsdRenderConfig, OsdRenderer
        cfg = OsdRenderConfig(srt_opacity=0.0)
        renderer = OsdRenderer(320, 180, None, cfg)
        self.assertIsNone(renderer._get_srt("Altitude"))
        self.assertFalse(renderer.composite(None, "Altitude").any())
        cfg.srt_opacity = 0.8
        patch1 = renderer._get_srt("Altitude")
        self.assertIsNotNone(patch1)
        self.assertTrue(renderer.composite(None, "Altitude").any())
        self.assertIs(renderer._get_srt("Altitude"), patch1)
        cfg.srt_scale = 1.5
        self.assertIsNot(renderer._get_srt("Altitude"), patch1)

    def test_missing_pillow_skips_optional_rendering(self):
        import _widget_primitives as primitives
        import font_loader
        import osd_renderer as renderer
        with patch.object(font_loader, "Image", None):
            self.assertIsNone(font_loader.load_font_from_file("missing.png"))
        with patch.object(primitives, "PILFont", None):
            self.assertIsNone(primitives._font(12))
        with patch.object(renderer, "Image", None):
            overlay = renderer.OsdRenderer(32, 32, None, renderer.OsdRenderConfig())
            self.assertFalse(overlay.composite(None, "Altitude").any())


class ThemeTest(unittest.TestCase):
    def test_malformed_palette_does_not_discard_other_palette(self):
        with TemporaryDirectory() as folder, patch.multiple(theme, _dark={}, _light={}):
            path = Path(folder, "theme.json")
            with patch.object(theme, "_FILE", str(path)):
                path.write_text('{"dark": [], "light": {"bg": "#123456"}}', encoding="utf-8")
                theme.load()
                self.assertEqual(theme.get_dark(), theme.DARK_DEFAULT)
                self.assertEqual(theme.get_light()["bg"], "#123456")
                theme.save(theme.get_dark(), theme.get_light())
                theme.reset()
                theme.reset()
                self.assertFalse(path.exists())
                self.assertEqual(theme.get_light(), theme.LIGHT_DEFAULT)


if __name__ == "__main__":
    unittest.main()
