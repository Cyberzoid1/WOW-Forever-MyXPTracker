"""Importer: finding WoW Forever wherever it's installed.  python -m unittest tests/test_import_paths.py"""
import builtins
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import import_sqlite as imp  # noqa: E402


def make_install(root, *parts, name="XPTrackerLogger.lua", var="XPTrackerLoggerDB"):
    """Create <root>/<parts>/World of Warcraft/_forever_/WTF/Account/ACC/SavedVariables/<name>."""
    forever = os.path.join(root, *parts, "World of Warcraft", "_forever_")
    sv = os.path.join(forever, "WTF", "Account", "123#1", "SavedVariables")
    os.makedirs(sv)
    with open(os.path.join(sv, name), "w") as f:
        f.write(f"\n{var} = {{\n[\"chars\"] = {{\n}},\n}}\n")
    return forever


class FindWow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        patches = [
            mock.patch.object(imp, "SETTINGS_FILE", os.path.join(self.root, "settings.json")),
            mock.patch.object(imp, "registry_candidates", lambda: []),
            mock.patch.object(imp, "scan_candidates", lambda: self.scan),
            mock.patch.dict(os.environ, {}, clear=False),
        ]
        os.environ.pop("WOW_FOREVER_DIR", None)
        self.scan = []
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def quiet(self, fn, *a, **kw):
        with redirect_stdout(io.StringIO()):
            return fn(*a, **kw)

    def test_any_folder_the_user_points_at(self):
        forever = make_install(self.root, "D", "Games")
        wow = os.path.dirname(forever)
        lua = imp.sv_files(forever)[0]
        for p in (wow, forever, os.path.join(forever, "WTF"), os.path.dirname(lua), lua, f'"{wow}"'):
            self.assertEqual(imp.forever_dir(p), forever, p)
        self.assertIsNone(imp.forever_dir(os.path.join(self.root, "nothing-here")))

    def test_explicit_and_env(self):
        forever = make_install(self.root, "X")
        self.assertEqual(imp.find_wow(os.path.dirname(forever), interactive=False), forever)
        with mock.patch.dict(os.environ, {"WOW_FOREVER_DIR": forever}):
            self.assertEqual(imp.find_wow(None, interactive=False), forever)

    def test_scan_finds_it_and_remembers(self):
        forever = make_install(self.root, "D", "DBattleNet")       # unusual folder name, one level deep
        self.scan = [os.path.join(self.root, "C", "Program Files (x86)", "World of Warcraft", "_forever_"), forever]
        self.assertEqual(self.quiet(imp.find_wow, None, interactive=False), forever)
        self.assertEqual(imp.load_settings()["wow_dir"], forever)
        self.scan = []                                             # next run: no scan needed
        self.assertEqual(imp.find_wow(None, interactive=False), forever)

    def test_several_installs_asks(self):
        a = make_install(self.root, "C", "Program Files (x86)")
        b = make_install(self.root, "E", "Games")
        self.scan = [a, b]
        with mock.patch.object(builtins, "input", side_effect=["9", "2"]):
            self.assertEqual(self.quiet(imp.find_wow, None, interactive=True), b)
        self.assertEqual(imp.load_settings()["wow_dir"], b)

    def test_not_found_prompts_for_path(self):
        forever = make_install(self.root, "Z", "Weird Place")
        answers = [os.path.join(self.root, "typo"), os.path.dirname(forever)]
        with mock.patch.object(builtins, "input", side_effect=answers):
            self.assertEqual(self.quiet(imp.find_wow, None, interactive=True), forever)

    def test_old_name_still_found_and_migrated(self):
        forever = make_install(self.root, "C", name="MyXPTracker.lua", var="MyXPTrackerDB")
        files = imp.sv_files(forever)
        self.assertEqual([os.path.basename(f) for f in files], ["MyXPTracker.lua"])
        n = self.quiet(imp.migrate_saved_variables, forever)
        self.assertEqual(n, 1)
        new = [f for f in imp.sv_files(forever) if f.endswith("XPTrackerLogger.lua")][0]
        text = open(new).read()
        self.assertIn("XPTrackerLoggerDB = {", text)
        self.assertEqual(imp.LuaParser(text).file()["XPTrackerLoggerDB"]["chars"], [])
        self.assertEqual(self.quiet(imp.migrate_saved_variables, forever), 0)   # never overwrites

    def test_not_found_non_interactive_explains(self):
        with self.assertRaises(SystemExit) as e:
            imp.find_wow(None, interactive=False)
        self.assertIn("--wow", str(e.exception))


if __name__ == "__main__":
    unittest.main()
