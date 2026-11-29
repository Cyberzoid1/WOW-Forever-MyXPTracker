"""Drive XPTrackerLogger in a mocked WoW API.

    pip install lupa
    python tests/run_sim.py                 # synthetic session from scratch
    python tests/run_sim.py --fixture tests/fixtures/savedvars_2026-11-18_stv_quests.lua
"""
import argparse, pathlib, sys, lupa

ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--fixture", help="a SavedVariables file (old MyXPTracker.lua format) to start from")
args = ap.parse_args()

if args.fixture and "split" in args.fixture:
    lua = lupa.LuaRuntime()
    lua.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lua.execute('M = require("wowmock")')
    lua.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8") + "\nXPTrackerLoggerDB, MyXPTrackerDB = MyXPTrackerDB, nil")
    lua.execute((ROOT / "tests" / "sim.lua").read_text())
    lua.execute(f'RUN_SPLIT("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')
    print("FAILED CHECKS:", lua.globals().FAILS)
    sys.exit(1 if lua.globals().FAILS else 0)

lua = lupa.LuaRuntime()
lua.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
lua.execute(f'M = require("wowmock")')
if args.fixture:
    lua.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8") + "\nXPTrackerLoggerDB, MyXPTrackerDB = MyXPTrackerDB, nil")
lua.execute((ROOT / "tests" / "sim.lua").read_text())
lua.execute(f'RUN("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}", {"true" if args.fixture else "false"})')

if args.fixture:
    print("---- largest gain in fixture ----")
    lua2 = lupa.LuaRuntime()
    lua2.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lua2.execute('M = require("wowmock")')
    lua2.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8") + "\nXPTrackerLoggerDB, MyXPTrackerDB = MyXPTrackerDB, nil")
    lua2.execute((ROOT / "tests" / "sim.lua").read_text())
    lua2.execute(f'RUN_LARGEST_GAIN("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')

if args.fixture:
    print("---- session across /reload ----")
    lua3 = lupa.LuaRuntime()
    lua3.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lua3.execute('M = require("wowmock")')
    lua3.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8") + "\nXPTrackerLoggerDB, MyXPTrackerDB = MyXPTrackerDB, nil")
    lua3.execute((ROOT / "tests" / "sim.lua").read_text())
    lua3.execute(f'RUN_SESSION("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')

if args.fixture:
    print("---- save format + rollups ----")
    lua4 = lupa.LuaRuntime()
    lua4.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lua4.execute('M = require("wowmock")')
    lua4.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8") + "\nXPTrackerLoggerDB, MyXPTrackerDB = MyXPTrackerDB, nil")
    lua4.execute((ROOT / "tests" / "sim.lua").read_text())
    lua4.execute(f'RUN_STORAGE("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}", {pathlib.Path(args.fixture).stat().st_size})')

total = lua.globals().FAILS
if args.fixture:
    print("---- rename migration (MyXPTracker -> XPTrackerLogger) ----")
    lm = lupa.LuaRuntime()
    lm.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lm.execute('M = require("wowmock")')
    lm.execute(pathlib.Path(args.fixture).read_text(encoding="utf-8"))      # left as the old addon's MyXPTrackerDB
    lm.execute((ROOT / "tests" / "sim.lua").read_text())
    lm.execute(f'RUN_MIGRATE("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')
    total += lm.globals().FAILS
if not args.fixture:
    print("---- level history scrolling ----")
    lh = lupa.LuaRuntime()
    lh.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    lh.execute('M = require("wowmock")')
    lh.execute((ROOT / "tests" / "sim.lua").read_text())
    lh.execute(f'RUN_HISTORY_SCROLL("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')
    total += lh.globals().FAILS
    print("---- graph scale ----")
    ls_ = lupa.LuaRuntime()
    ls_.execute(f'package.path = "{(ROOT / "tests").as_posix()}/?.lua;" .. package.path')
    ls_.execute('M = require("wowmock")')
    ls_.execute((ROOT / "tests" / "sim.lua").read_text())
    ls_.execute(f'RUN_SCALE("{(ROOT / "XPTrackerLogger" / "XPTrackerLogger.lua").as_posix()}")')
    total += ls_.globals().FAILS
if args.fixture:
    total += lua2.globals().FAILS + lua3.globals().FAILS + lua4.globals().FAILS
print("FAILED CHECKS:", total)
sys.exit(1 if total else 0)
