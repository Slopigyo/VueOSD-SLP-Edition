# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Slopigyo
"""Exercise the SLP update channel with synthetic GitHub responses only."""

import io
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import updater

_REPO = "Slopigyo/VueOSD-SLP-Edition"
_API = f"https://api.github.com/repos/{_REPO}"
_SOURCE = f"{_API}/zipball/v1.9.1"
_FONTS = f"https://github.com/{_REPO}/releases/download/v1.9.1/fonts.zip"


class _Response(io.BytesIO):
    def __init__(self, payload: bytes):
        super().__init__(payload)
        self.headers = {"Content-Length": str(len(payload))}


def _archive(*files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name in files:
            archive.writestr(f"source/{name}", b"new")
    return _Response(data.getvalue())


class SlpUpdateTest(unittest.TestCase):
    def setUp(self):
        network = patch("updater.urllib.request.urlopen")
        self.urlopen = network.start()
        self.addCleanup(network.stop)
        self.release = updater.ReleaseInfo("v1.9.1", "1.9.1", "SLP", "", _SOURCE, "")

    def respond(self, data):
        self.urlopen.return_value = _Response(json.dumps(data).encode())

    def test_checks_only_the_fork_and_compares_numeric_versions(self):
        data = {"tag_name": "v1.9.1", "zipball_url": _SOURCE}
        self.respond(data)
        release = updater.find_update("1.9.0")
        if release is None:
            self.fail("Expected a newer SLP release")
        self.assertEqual(self.urlopen.call_args.args[0].full_url, f"{_API}/releases/latest")
        self.assertEqual(release.zipball_url, _SOURCE)
        self.respond(data)
        self.assertIsNone(updater.find_update("1.9.1"))

    def test_no_upstream_fallback_when_no_release_exists(self):
        self.urlopen.side_effect = OSError("no published release")
        self.assertIsNone(updater.find_update("1.9.0"))
        self.urlopen.assert_called_once()
        self.assertEqual(self.urlopen.call_args.args[0].full_url, f"{_API}/releases/latest")

    def test_rejects_other_repositories_and_unpublished_versions(self):
        for change in ({"zipball_url": "https://api.github.com/repos/other/tool/zipball/v1.9.1"},
                       {"draft": True}, {"prerelease": True}, {"tag_name": "v1.9.2"}):
            with self.subTest(change=change):
                self.respond({"tag_name": "v1.9.1", "zipball_url": _SOURCE, **change})
                self.assertIsNone(updater.check_latest_release())

    def test_manual_fonts_only_use_a_fork_release(self):
        bad = {"name": "fonts.zip", "browser_download_url": "https://example.invalid/fonts.zip"}
        good = {"name": "fonts.zip", "browser_download_url": _FONTS}
        self.respond([{"tag_name": "v1.9.1", "assets": [bad, good]}])
        asset = updater.find_fonts_asset()
        if asset is None:
            self.fail("Expected an SLP font pack")
        self.assertEqual(asset.download_url, _FONTS)
        self.assertEqual(self.urlopen.call_args.args[0].full_url, f"{_API}/releases?per_page=10")
        self.respond([])
        self.assertIsNone(updater.find_fonts_asset())

    def test_rechecks_urls_before_downloading(self):
        self.release.zipball_url = "https://example.invalid/upstream.zip"
        asset = updater.FontsAsset("fonts.zip", "https://example.invalid/fonts.zip", 0, "v1.9.1", "")
        with TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                updater.download_and_apply(self.release, folder)
            with self.assertRaises(ValueError):
                updater.download_fonts(asset, folder)
        self.urlopen.assert_not_called()

    def test_upstream_archive_cannot_replace_slp(self):
        self.urlopen.return_value = _archive("main.py", "updater.py")
        with TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                updater.download_and_apply(self.release, folder)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_update_preserves_user_settings_and_flight_data(self):
        protected = ("settings.json", "theme_custom.json", "recordings-local/test.osd")
        self.urlopen.return_value = _archive("main.py", "updater.py", "_edition.py", *protected)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "recordings-local").mkdir()
            for name in protected:
                (root / name).write_bytes(b"original")
            updater.download_and_apply(self.release, folder)
            self.assertEqual((root / "main.py").read_bytes(), b"new")
            for name in protected:
                self.assertEqual((root / name).read_bytes(), b"original")
