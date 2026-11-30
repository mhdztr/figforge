"""Unit tests for the dependency-free figforge-desktop wrapper."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from figforge_desktop import core  # noqa: E402


RELEASE = {
    "tag_name": "v126.12.8",
    "assets": [
        {
            "name": "figma-desktop-126.12.8-amd64.AppImage",
            "browser_download_url": "https://example.test/appimage",
        },
        {
            "name": "figma-desktop-126.12.7-amd64.AppImage",
            "browser_download_url": "https://example.test/old-appimage",
        },
        {
            "name": "SHA256SUMS",
            "browser_download_url": "https://example.test/sha256sums",
        },
    ],
}


class ParseSha256SumsTest(unittest.TestCase):
    def test_parses_coreutils_format(self):
        digest = "a" * 64
        text = (
            f"# comment\n\n{digest}  figma-desktop-126.12.8-amd64.AppImage\n"
            f"{'b' * 64} *other.bin\nnot-a-checksum  junk\n"
        )
        self.assertEqual(
            core.parse_sha256sums(text),
            {
                "figma-desktop-126.12.8-amd64.AppImage": digest,
                "other.bin": "b" * 64,
            },
        )

    def test_strips_path_components(self):
        digest = "c" * 64
        text = f"{digest}  ./dist/figma-desktop-1.2.3-amd64.AppImage\n"
        self.assertEqual(
            core.parse_sha256sums(text),
            {"figma-desktop-1.2.3-amd64.AppImage": digest},
        )


class AssetSelectionTest(unittest.TestCase):
    def test_chooses_highest_appimage_version(self):
        appimage, checksums = core._assets(RELEASE)
        self.assertEqual(
            appimage["name"], "figma-desktop-126.12.8-amd64.AppImage"
        )
        self.assertEqual(checksums["name"], "SHA256SUMS")

    def test_rejects_release_without_appimage(self):
        with self.assertRaises(core.FigforgeError):
            core._assets({"assets": [{"name": "SHA256SUMS"}]})

    def test_rejects_release_without_checksums(self):
        no_sums = dict(RELEASE, assets=RELEASE["assets"][:2])
        with self.assertRaises(core.FigforgeError):
            core._assets(no_sums)

    def test_version_from_asset(self):
        self.assertEqual(
            core.version_from_asset("figma-desktop-126.12.8-amd64.AppImage"),
            "126.12.8",
        )
        with self.assertRaises(core.FigforgeError):
            core.version_from_asset("FigmaSetup.exe")


class LatestReleaseTest(unittest.TestCase):
    def test_validates_tag(self):
        with self.assertRaises(core.FigforgeError):
            core.latest_release(tag="not a tag; drop table")

    def test_uses_tag_endpoint(self):
        payload = json.dumps(RELEASE).encode()
        with mock.patch.object(core, "_request", return_value=payload) as req:
            core.latest_release(tag="v126.12.8")
        req.assert_called_once_with(
            f"{core.API_BASE}/releases/tags/v126.12.8", "application/vnd.github+json"
        )


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / "data"
        self.cache = Path(self.tmp.name) / "cache"
        env = {
            "XDG_DATA_HOME": str(self.data),
            "XDG_CACHE_HOME": str(self.cache),
        }
        env_patch = mock.patch.dict(os.environ, env)
        env_patch.start()
        self.addCleanup(env_patch.stop)

        appimage_bytes = b"fake appimage payload"
        self.digest = hashlib.sha256(appimage_bytes).hexdigest()
        sums = (
            f"{self.digest}  figma-desktop-126.12.8-amd64.AppImage\n"
        ).encode()

        self.request_patch = mock.patch.object(core, "_request", return_value=b"{}")
        self.request_patch.start()
        self.addCleanup(self.request_patch.stop)

        def download(url, destination):
            destination.write_bytes(sums if "sha256sums" in url else appimage_bytes)

        self.download_patch = mock.patch.object(core, "_download", side_effect=download)
        self.download_patch.start()
        self.addCleanup(self.download_patch.stop)

        self.release_patch = mock.patch.object(
            core, "latest_release", return_value=RELEASE
        )
        self.release_patch.start()
        self.addCleanup(self.release_patch.stop)

    @mock.patch.object(core.sys, "platform", "linux")
    def test_install_verifies_and_writes_state(self):
        state = core.install()
        self.assertEqual(state["version"], "126.12.8")
        self.assertEqual(state["tag"], "v126.12.8")
        self.assertEqual(state["sha256"], self.digest)
        target = Path(state["path"])
        self.assertTrue(target.is_file())
        self.assertTrue(os.access(target, os.X_OK))
        self.assertTrue(core.state_path().is_file())
        self.assertEqual(core.installed(), state)

    @mock.patch.object(core.sys, "platform", "linux")
    def test_install_cached_on_second_call(self):
        core.install()
        self.download_patch.stop()
        state = core.install()
        self.assertEqual(state["version"], "126.12.8")
        self.download_patch.start()

    @mock.patch.object(core.sys, "platform", "linux")
    def test_checksum_mismatch_is_fatal(self):
        def bad_download(url, destination):
            if "sha256sums" in url:
                destination.write_bytes(
                    f"{'0' * 64}  figma-desktop-126.12.8-amd64.AppImage\n".encode()
                )
            else:
                destination.write_bytes(b"payload with the wrong digest")

        with mock.patch.object(core, "_download", side_effect=bad_download):
            with self.assertRaisesRegex(core.FigforgeError, "Checksum mismatch"):
                core.install()
        self.assertFalse(core.state_path().exists())

    @mock.patch.object(core.sys, "platform", "linux")
    def test_uninstall_clears_state(self):
        core.install()
        self.assertTrue(core.installed())
        removed = core.uninstall()
        self.assertEqual(len(removed), 1)
        self.assertIsNone(core.installed())

    def test_non_linux_is_rejected(self):
        with mock.patch.object(core.sys, "platform", "darwin"):
            with self.assertRaises(core.FigforgeError):
                core.install()


class LaunchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        env_patch = mock.patch.dict(
            os.environ, {"XDG_DATA_HOME": str(data), "XDG_CACHE_HOME": str(data)}
        )
        env_patch.start()
        self.addCleanup(env_patch.stop)
        self.binary = (
            core.data_dir()
            / "appimages"
            / "figma-desktop-126.12.8-amd64.AppImage"
        )
        self.binary.parent.mkdir(parents=True)
        self.binary.touch(mode=0o755)
        core._save_state(
            {
                "tag": "v126.12.8",
                "version": "126.12.8",
                "asset": self.binary.name,
                "path": str(self.binary),
                "sha256": "d" * 64,
            }
        )

    def test_launch_execs_appimage_with_args(self):
        with mock.patch.object(core.os, "execv") as execv:
            core.launch(args=["/tmp/example.fig"])
        binary = str(self.binary)
        execv.assert_called_once_with(binary, [binary, "/tmp/example.fig"])

    def test_missing_file_triggers_install(self):
        self.binary.unlink()
        replacement = self.tmp.name + "/replacement.AppImage"
        Path(replacement).touch(mode=0o755)
        with mock.patch.object(
            core,
            "install",
            return_value={"path": replacement, "version": "126.12.8"},
        ) as install:
            with mock.patch.object(core.os, "execv") as execv:
                core.launch()
        install.assert_called_once()
        execv.assert_called_once_with(replacement, [replacement])


if __name__ == "__main__":
    unittest.main()
