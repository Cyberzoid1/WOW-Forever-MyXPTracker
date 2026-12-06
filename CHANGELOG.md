# Changelog

## v0.15.0
- **Renamed to XP Tracker Logger** (folder/TOC `XPTrackerLogger`) because of a name clash. Slash command
  is now `/xptl` (`/mxp` still works). Install it while the old MyXPTracker is still installed and log in once:
  it copies your saved data, hides and disables MyXPTracker, and tells you in chat. If MyXPTracker was already
  removed, `py tools\import_sqlite.py --migrate` copies the old saved data file (game closed). The release zip
  also carries a code-free `MyXPTracker` stand-in (only loads the old saved data), so updating through WowUp,
  which removes the old folder, still migrates on the first login. The importer
  reads both the new and the old file names. Release zips are now `XPTrackerLogger-<version>-forever.zip`.
  The hover panel title is now "XP Logger".
- Importer finds WoW Forever wherever it's installed: last-used folder, the Battle.net install location in
  the Windows registry, then common folders on every drive (including one folder deep, e.g.
  `D:\Games\World of Warcraft`). If it can't decide it asks you to pick or paste the path, and remembers
  it. Accepts the WoW folder, `_forever_`, `WTF` or the SavedVariables file.
- README: screenshots, refreshed feature list, project banner and icon.

## v0.14.0
- **Fix: history appeared to vanish after a realm rename.** Characters were stored under "Name-Realm"; when
  the realm name changed (or the game returned it blank at login) the addon started a new, empty record.
  Characters are now stored by their permanent GUID, and on first login any split records for the same
  character (same name and class) are merged back together - XP log, level history, the level in progress
  and the gametime clock.
- Importer matches characters by GUID or any previous "Name-Realm" (or by name + class when an old file has a
  blank realm), so the database keeps one character.
- Top bar is 10% smaller by default and sits closer to the top of the screen (4px instead of 12px).
- New **Bar size** slider in settings and `/mxp scale <70-150>`.
- Graph: light dashed lines at your target pace (efficiency score 50) and at scores 25 and 75, labelled on a
  new right-hand "per lvl" axis in hours per level (e.g. 12h / 6h / 4h), so XP/hr reads directly as leveling
  speed. The target line is always in view. Bar tooltips show hours per level too.
- Graph scale is sticky: it grows immediately when data goes above it, and only shrinks once the data has
  stayed under half of it for 30 seconds (no more jumping every second).
- Level history shows 10 rows and scrolls with the mouse wheel (over the panel or the bar's level timer)
  through every recorded level, with a thin scrollbar. Footer totals cover all recorded levels and say which
  level tracking began at. Rows setting: 4-20 (default 10).

## v0.13.0 – first public release
- Top bar with 15m / 30m / 1h XP/hr, % of a level per hour on the 1h figure.
- Pace bar (score 50 = target pace, default 1 level / 6h; 100 = twice that), 1h average.
- Level timer on the bar; hover it for the level history panel (played, real, kills, quests, deaths).
- Stats panel: averages, session totals (persist across /reload), time and kills to level, goal ETA.
- Graph: 15m–2d zoom, realtime or gametime, bars by source (kills / quests / other), trend line,
  quest-sized spikes clipped.
- Level records use the server's /played, so time spent before installing still counts.
- Settings window (gear button or `/mxp config`).
- Compact save format; XP gains older than 7 days are merged into 10-minute summaries.
- `tools/import_sqlite.py`: import into SQLite and write a level report.
