"""Upload a release zip to CurseForge (WoW Forever).

Used by .github/workflows/curseforge.yml. Needs:
  CF_API_KEY      CurseForge API token (GitHub secret)
  CF_PROJECT_ID   CurseForge project ID (GitHub variable or --project)
Optional:
  CF_GAME_VERSION_ID  force a CurseForge game version id instead of looking it up

    python tools/curseforge_upload.py --zip XPTrackerLogger-v0.15.0-forever.zip --tag v0.15.0 [--dry-run]

No third-party packages: standard library only.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid

API = "https://wow.curseforge.com/api"
FOREVER_WORDS = ("forever", "camelot")      # Blizzard's internal name for the Forever client is Camelot


def interface_of(toc_path):
    with open(toc_path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"##\s*Interface:\s*([\d,\s]+)", line)
            if m:
                return int(m.group(1).split(",")[0])
    raise SystemExit(f"no ## Interface line in {toc_path}")


def interface_to_version(iface):
    """16001 -> '1.60.1', 120100 -> '12.1.0' (major*10000 + minor*100 + patch)."""
    return f"{iface // 10000}.{iface // 100 % 100}.{iface % 100}"


def changelog_section(text, tag):
    """Body of the '## <tag>' section of CHANGELOG.md, or '' if there isn't one."""
    want = tag if tag.startswith("v") else "v" + tag
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if on:
                break
            on = line[3:].strip() in (want, want[1:])
            continue
        if on:
            out.append(line)
    return "\n".join(out).strip()


def pick_game_version(types, versions, iface):
    """Choose the CurseForge game version for WoW Forever.

    types:    [{id, name, slug}] from /api/game/version-types
    versions: [{id, gameVersionTypeID, name, slug}] from /api/game/versions
    Returns (version, reason) or (None, reason)."""
    ftypes = {t["id"] for t in types
              if any(w in (str(t.get("name", "")) + " " + str(t.get("slug", ""))).lower() for w in FOREVER_WORDS)}
    if not ftypes:
        return None, "no WoW Forever game version type on CurseForge"
    pool = [v for v in versions if v.get("gameVersionTypeID") in ftypes]
    if not pool:
        return None, "the WoW Forever version type has no versions"
    want = interface_to_version(iface)
    for v in pool:
        if str(v.get("name", "")).strip() == want:
            return v, f"matches interface {iface} ({want})"
    newest = max(pool, key=lambda v: v["id"])
    return newest, f"no exact match for {want}; using the newest Forever version"


def multipart(fields, file_field, file_name, file_bytes):
    boundary = "----xptl" + uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{file_name}"\r\n'
                  "Content-Type: application/zip\r\n\r\n").encode() + file_bytes + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def get_json(path, token):
    req = urllib.request.Request(API + path, headers={"X-Api-Token": token, "User-Agent": "xptl-release"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--project", default=os.environ.get("CF_PROJECT_ID", ""))
    ap.add_argument("--toc", default="XPTrackerLogger/XPTrackerLogger.toc")
    ap.add_argument("--changelog", default="CHANGELOG.md")
    ap.add_argument("--release-type", default="release", choices=["release", "beta", "alpha"])
    ap.add_argument("--dry-run", action="store_true", help="look everything up, print the request, don't upload")
    a = ap.parse_args()

    token = os.environ.get("CF_API_KEY", "")
    if not token or not a.project:
        sys.exit("CF_API_KEY and a project id (CF_PROJECT_ID / --project) are required")

    iface = interface_of(a.toc)
    forced = os.environ.get("CF_GAME_VERSION_ID", "").strip()
    if forced:
        gv_id, why = int(forced), "forced by CF_GAME_VERSION_ID"
    else:
        v, why = pick_game_version(get_json("/game/version-types", token), get_json("/game/versions", token), iface)
        if not v:
            sys.exit(f"Can't tag the upload: {why}. Set CF_GAME_VERSION_ID to the right id from {API}/game/versions")
        gv_id = v["id"]
        why = f"'{v.get('name')}' (id {gv_id}): {why}"
    print(f"Game version: {why}")

    try:
        with open(a.changelog, encoding="utf-8") as f:
            notes = changelog_section(f.read(), a.tag)
    except FileNotFoundError:
        notes = ""
    notes = notes or f"See https://github.com/Cyberzoid1/WOW-Forever-MyXPTracker/releases/tag/{a.tag}"

    meta = {
        "changelog": notes,
        "changelogType": "markdown",
        "displayName": f"XPTrackerLogger {a.tag}",
        "gameVersions": [gv_id],
        "releaseType": a.release_type,
    }
    print("Metadata:", json.dumps(meta, indent=2))
    if a.dry_run:
        print("Dry run: not uploading.")
        return

    with open(a.zip, "rb") as f:
        body, ctype = multipart({"metadata": json.dumps(meta)}, "file", os.path.basename(a.zip), f.read())
    req = urllib.request.Request(f"{API}/projects/{a.project}/upload-file", data=body, method="POST",
                                 headers={"X-Api-Token": token, "Content-Type": ctype, "User-Agent": "xptl-release"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            print("Uploaded to CurseForge:", r.read().decode(errors="replace"))
    except urllib.error.HTTPError as e:
        sys.exit(f"CurseForge upload failed: HTTP {e.code} {e.read().decode(errors='replace')}")


if __name__ == "__main__":
    main()
