# XP Tracker Logger

A leveling tracker for **World of Warcraft: Forever**. A slim bar at the top of the screen shows your XP per
hour over the last 15 minutes, 30 minutes and hour (like a Linux load average), a pace bar that tells you at
a glance how fast you're leveling, and how long you've played at your current level. Hover it for the details.

| Stats panel (hover the bar) | Level history (hover the level timer) |
|---|---|
| ![Stats panel: XP/hr averages, efficiency, session totals, time to level and the XP graph](docs/images/stats-panel.png) | ![Level history: played and real time, kills, quests and deaths for each level](docs/images/level-history.png) |

## Features
- **Top bar:** XP/hr over 15m / 30m / 1h, plus % of a level per hour on the 1h figure.
- **Pace bar:** a thin color strip under it. Score 50 = your target pace (default 1 level per 6 hours of
  play), 100 = twice that. Red → orange → yellow → green.
- **Level timer:** gray played-time at your current level on the right of the bar.
- **Stats panel** (hover the bar): 15m / 30m / 1h / 4h averages, efficiency, session totals (XP, levels
  gained, kills, quests), time to level, kills to level and goal ETA.
- **XP graph:** zoom from 15 minutes to 2 days, in realtime or gametime, with bars coloured by source
  (kills / quests / other) and a trend line. Dashed lines mark your target pace and a quarter above and
  below it, labelled in **hours per level** on the right, so XP/hr reads straight as leveling speed.
  Quest turn-ins are capped instead of squashing the graph, and the scale stays steady.
- **Level history** (hover the level timer): played time, real time, kills, quests and deaths for every
  level, 10 rows at a time; scroll with the mouse wheel.
- **Settings** (gear button or `/xptl config`): target pace, averaging window, zoom levels, trend smoothing,
  quest-spike clipping, bar size, goal level and more.
- **Your data stays with your character** even if the realm is renamed, and old data is compacted
  automatically, so it stays light.

## Install
**WowUp:** *Get Addons* → *Install from URL* → paste
`https://github.com/Cyberzoid1/WOW-Forever-MyXPTracker` (make sure your WoW Forever client is selected).

**Manually:** download `XPTrackerLogger-<version>-forever.zip` from
[Releases](https://github.com/Cyberzoid1/WOW-Forever-MyXPTracker/releases) and extract it into
`World of Warcraft\_forever_\Interface\AddOns\` so you end up with `AddOns\XPTrackerLogger\XPTrackerLogger.toc`.

## Upgrading from MyXPTracker
This addon used to be called **MyXPTracker**. To keep your history:

1. Update or install as usual. The release zip includes a tiny code-free `MyXPTracker` folder whose only job
   is to make WoW load your old saved data (WowUp removes the old addon's folder when it updates).
2. Log in once. XP Tracker Logger copies your data, switches MyXPTracker off and says so in chat.
3. Optionally delete `AddOns\MyXPTracker` afterwards; it does nothing once switched off.

Already removed MyXPTracker? With the game closed, run `py tools\import_sqlite.py --migrate`: it copies
`MyXPTracker.lua` to `XPTrackerLogger.lua` in your SavedVariables folder (it never overwrites).
`/mxp` still works as a shortcut for `/xptl`.

## Commands
| Command | |
|---|---|
| `/xptl config` | settings window |
| `/xptl goal <level>` | ETA to a target level (`/xptl goal` clears it) |
| `/xptl history` | print time per level in chat |
| `/xptl export` / `/xptl export log` | copyable CSV of level history / last 5000 XP gains |
| `/xptl scale <70-150>` | bar size in % (default 90) |
| `/xptl pace <hours>` | score 100 = 1 level per `<hours>` |
| `/xptl smooth <bars>` | graph trend-line smoothing |
| `/xptl clip` | toggle cutting off quest-sized spikes in the graph |
| `/xptl lock` / `unlock` / `resetpos` | position |

## Your data outside the game (optional)
`tools/import_sqlite.py` copies everything the addon records into a SQLite database and writes a level
report (`reports/level_report.md` + `.csv`). Log out (or `/reload`) first, since WoW only saves addon data then.

    py tools\import_sqlite.py                 # or double-click import.bat
    py tools\import_sqlite.py --wow "D:\Games\World of Warcraft"

It finds WoW on its own: the folder you used last time, then the location the Battle.net installer
recorded, then common install folders on every drive. If it can't tell, it asks you to pick or paste the
path (your World of Warcraft folder, its `_forever_` folder, or the `WTF` folder all work) and remembers it
in `data/importer_settings.json`. `--wow` or the `WOW_FOREVER_DIR` environment variable override it.

Needs Python 3.9+ and nothing else. Safe to re-run: only new data is added. Run it at least weekly if you
want every individual XP gain kept, because the addon merges gains older than 7 days into 10-minute summaries.

<details>
<summary>Saved data format</summary>

`WTF/Account/<ACCOUNT>/SavedVariables/XPTrackerLogger.lua`, per character (`XPTrackerLoggerDB.chars[<character GUID>]`, with `name`, `realm` and old keys in `aliases`):

- `logs[]` – every XP gain from the last 7 days, as text lines (400 per string):
  `t,o,xp,lvl,cur,max,src,zone,f,oa` – epoch, gametime s, xp, level, xp into level, level max,
  `k`/`q`/`o`/blank (kill/quest/other/untagged), index into `zones[]`, level fraction (only if not xp/max),
  `1` if gametime was estimated
- `rollups[]` – older gains merged into 10-minute lines:
  `t,len,o,xp,xpKill,xpQuest,xpOther,kills,quests,frac,n,lvl,zone`
- `zones[]` – zone names referenced by index
- `levels[]` – one per ding: `lvl`, `start`, `ding`, `played`, `real`, `playedExact`, `partial`,
  `sessions`, `deaths`, `kills`, `quests`, `xpKill`, `xpQuest`, `xpOther`, `zone`, `totalPlayed`
- `levelStart` – the level in progress; `sessionStart`, `online`, `lastSeen`, `goal`

Database tables: `characters`, `xp_events`, `xp_rollups`, `levels`, `imports`, and the view `v_xp_10min`.
</details>

## Development
- Addon source: `XPTrackerLogger/`. Copy (or symlink) it into your AddOns folder to test.
- Tests run the addon against a mocked WoW API, including two real (anonymised) SavedVariables files:

      pip install lupa
      python tests/run_sim.py
      python tests/run_sim.py --fixture tests/fixtures/savedvars_2026-11-19_lvl37_session.lua

- **Releasing:** bump `## Version` in `XPTrackerLogger/XPTrackerLogger.toc`, add a `## vX.Y.Z` section to
  `CHANGELOG.md`, then push a tag: `git tag v0.15.0 && git push origin v0.15.0`. GitHub Actions runs the tests,
  builds `XPTrackerLogger-v0.15.0-forever.zip`, publishes the release that WowUp installs from, and uploads the
  same zip to CurseForge with that version's changelog.
- **CurseForge:** the upload needs the repo secret `CF_API_KEY` (a CurseForge API token) and the repo variable
  `CF_PROJECT_ID` (Settings -> Secrets and variables -> Actions); without them it's skipped. The file is tagged
  with the WoW Forever game version; if CurseForge names it differently than expected, set the variable
  `CF_GAME_VERSION_ID`. To upload an existing release: Actions -> CurseForge upload -> Run workflow
  (tick "dry run" to check first).

## License
MIT
