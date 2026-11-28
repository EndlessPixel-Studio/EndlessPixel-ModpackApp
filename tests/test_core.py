"""不依赖网络的核心逻辑单元测试。"""

import os
import tempfile
import unittest
from unittest.mock import patch

import main


class StubConfig:
    def __init__(self, mirrors):
        self.mirrors = mirrors

    def get_mirrors(self):
        return self.mirrors


class TestFormatSize(unittest.TestCase):
    def test_units(self):
        self.assertEqual(main.format_size(512), "512.00 B")
        self.assertEqual(main.format_size(2048), "2.00 KB")
        self.assertEqual(main.format_size(2 * 1024 * 1024), "2.00 MB")

    def test_invalid_input(self):
        self.assertEqual(main.format_size(None), "未知大小")


class TestVersionType(unittest.TestCase):
    def test_tags(self):
        cases = [
            ("26.3-a1", False, "alpha"),
            ("26.3-b1", True, "beta"),
            ("26.4-rc1", True, "prerelease"),
            ("26.3-1.1", False, "release"),
        ]
        for tag, prerelease, expected in cases:
            key, _ = main.version_type({"tag_name": tag, "is_prerelease": prerelease})
            self.assertEqual(key, expected, tag)


class TestParseVersion(unittest.TestCase):
    def test_stage_ranking(self):
        tags = ["26.1.2-a1", "26.1.2-a3", "26.1.2-b1", "26.1.2-1.0", "26.1.2-2.0"]
        ordered = sorted(tags, key=main.VersionManager.parse_version, reverse=True)
        self.assertEqual(
            ordered,
            ["26.1.2-2.0", "26.1.2-1.0", "26.1.2-b1", "26.1.2-a3", "26.1.2-a1"],
        )

    def test_generation_marker_ignored(self):
        self.assertEqual(
            main.VersionManager.parse_version("1.21.11-v10-3.3")[0],
            main.VersionManager.parse_version("1.21.11-3.3")[0],
        )


class TestMirrorManager(unittest.TestCase):
    def test_direct_and_proxy(self):
        config = StubConfig({"GitHub": "", "Cloudflare": "https://gh-proxy.org/"})
        manager = main.MirrorManager(config)
        original = "https://api.github.com/repos/foo/bar"
        self.assertEqual(manager.get_mirror_url(original, "GitHub"), original)
        self.assertEqual(
            manager.get_mirror_url(original, "Cloudflare"),
            "https://gh-proxy.org/https://api.github.com/repos/foo/bar",
        )


class TestI18n(unittest.TestCase):
    def test_translate(self):
        self.assertEqual(main.translate("refresh", "zh"), "刷新")
        self.assertEqual(main.translate("refresh", "en"), "Refresh")
        self.assertEqual(
            main.translate("versions_loaded", "en", n=3), "Loaded 3 Minecraft versions"
        )


class TestGithubHeaders(unittest.TestCase):
    def test_env_and_local_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            token_file = os.path.join(tmp, "oauth.json")
            with patch.object(main, "OAUTH_TOKEN_FILE", token_file):
                with patch.dict(os.environ, {}, clear=True):
                    self.assertNotIn("Authorization", main.github_headers())
                    with patch.dict(os.environ, {"GITHUB_TOKEN": "env-token"}):
                        self.assertEqual(
                            main.github_headers()["Authorization"], "Bearer env-token"
                        )
                main.save_oauth_state({"access_token": "file-token"})
                self.assertEqual(
                    main.github_headers()["Authorization"], "Bearer file-token"
                )
                self.assertEqual(os.stat(token_file).st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
