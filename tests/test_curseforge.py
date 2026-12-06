import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import curseforge_upload as cf  # noqa: E402


class CurseForge(unittest.TestCase):
    def test_interface_to_version(self):
        self.assertEqual(cf.interface_to_version(16001), "1.60.1")
        self.assertEqual(cf.interface_to_version(120100), "12.1.0")
        self.assertEqual(cf.interface_to_version(11509), "1.15.9")

    def test_interface_from_toc(self):
        toc = os.path.join(os.path.dirname(__file__), "..", "XPTrackerLogger", "XPTrackerLogger.toc")
        self.assertEqual(cf.interface_of(toc), 16001)

    def test_changelog_section(self):
        text = "# Changelog\n\n## v0.15.0\n- a\n- b\n\n## v0.14.0\n- old\n"
        self.assertEqual(cf.changelog_section(text, "v0.15.0"), "- a\n- b")
        self.assertEqual(cf.changelog_section(text, "0.14.0"), "- old")
        self.assertEqual(cf.changelog_section(text, "v9.9.9"), "")

    def test_real_changelog_has_current_version(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "XPTrackerLogger", "XPTrackerLogger.toc"), encoding="utf-8") as f:
            ver = next(l.split(":", 1)[1].strip() for l in f if l.startswith("## Version:"))
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertTrue(cf.changelog_section(f.read(), "v" + ver), "CHANGELOG has no section for v" + ver)

    TYPES = [{"id": 517, "name": "WoW Retail", "slug": "wow_retail"},
             {"id": 900, "name": "WoW Forever", "slug": "wow-forever"}]

    def test_pick_exact(self):
        versions = [{"id": 1, "gameVersionTypeID": 517, "name": "12.1.0"},
                    {"id": 5, "gameVersionTypeID": 900, "name": "1.60.0"},
                    {"id": 6, "gameVersionTypeID": 900, "name": "1.60.1"}]
        v, _ = cf.pick_game_version(self.TYPES, versions, 16001)
        self.assertEqual(v["id"], 6)

    def test_pick_newest_when_no_exact(self):
        versions = [{"id": 5, "gameVersionTypeID": 900, "name": "1.60.0"},
                    {"id": 9, "gameVersionTypeID": 900, "name": "1.61.0"}]
        v, why = cf.pick_game_version(self.TYPES, versions, 16001)
        self.assertEqual(v["id"], 9)
        self.assertIn("newest", why)

    def test_camelot_name_counts(self):
        types = [{"id": 77, "name": "Camelot", "slug": "camelot"}]
        v, _ = cf.pick_game_version(types, [{"id": 3, "gameVersionTypeID": 77, "name": "1.60.1"}], 16001)
        self.assertEqual(v["id"], 3)

    def test_no_forever_type(self):
        v, why = cf.pick_game_version([self.TYPES[0]], [], 16001)
        self.assertIsNone(v)
        self.assertIn("no WoW Forever", why)

    def test_multipart(self):
        body, ctype = cf.multipart({"metadata": "{}"}, "file", "a.zip", b"PK\x03\x04")
        b = ctype.split("boundary=")[1]
        self.assertIn(f"--{b}".encode(), body)
        self.assertIn(b'name="metadata"', body)
        self.assertIn(b'filename="a.zip"', body)
        self.assertTrue(body.endswith(f"--{b}--\r\n".encode()))


if __name__ == "__main__":
    unittest.main()
