#!/usr/bin/env python3
"""Builds apps.json (an AltStore/SideStore source) from YTKACE's GitHub releases."""
import json, os, re, sys, urllib.request

UPSTREAM = "itzzace/ytkace"
MAX_VERSIONS = 10
# YTKACE_1.1.9_YouTube_21.47.6.ipa  -> iOS 17+ build (the iOS 16 one has "_iOS16_" in its name)
ASSET_RE = re.compile(r"^YTKACE_(?P<tweak>[\d.]+)_YouTube_(?P<yt>[\d.]+)\.ipa$")


def fetch_releases():
    if len(sys.argv) > 1:  # local testing: python3 update_source.py releases.json
        with open(sys.argv[1]) as f:
            return json.load(f)
    req = urllib.request.Request(
        f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=30",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "ytkace-source"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main():
    versions = []
    for rel in fetch_releases():
        if rel.get("draft") or rel.get("prerelease"):
            continue
        for asset in rel.get("assets", []):
            m = ASSET_RE.match(asset["name"])
            if not m:
                continue
            versions.append({
                # Must equal the IPA's CFBundleShortVersionString, which is YouTube's version.
                "version": m["yt"],
                "date": rel["published_at"],
                "localizedDescription": f"YTKACE {m['tweak']} (YouTube {m['yt']})\n\n{(rel.get('body') or '').strip()}",
                "downloadURL": asset["browser_download_url"],
                "size": asset["size"],
                "minOSVersion": "17.0",
            })
            break
        if len(versions) >= MAX_VERSIONS:
            break

    if not versions:
        sys.exit("No matching IPA found; leaving apps.json unchanged.")

    source = {
        "name": "YTKACE",
        "identifier": "io.github.ytkace.unofficial-source",
        "subtitle": "Auto-updating source for YTKACE (unofficial)",
        "sourceURL": os.environ.get("SOURCE_URL", ""),
        "iconURL": "https://github.com/itzzace.png",
        "website": f"https://github.com/{UPSTREAM}",
        "apps": [{
            "name": "YTKACE",
            "bundleIdentifier": "com.google.ios.youtube",
            "developerName": "itzzace",
            "subtitle": "Open-source YouTube enhancement",
            "localizedDescription": "Downloads, SponsorBlock, background playback and interface controls. "
                                    "Pulled automatically from the latest GitHub release. iOS 17+ build.",
            "iconURL": "https://github.com/itzzace.png",
            "tintColor": "#E53935",
            "category": "entertainment",
            "versions": versions,
            # Legacy single-version fields for older AltStore/SideStore builds
            "version": versions[0]["version"],
            "versionDate": versions[0]["date"],
            "versionDescription": versions[0]["localizedDescription"],
            "downloadURL": versions[0]["downloadURL"],
            "size": versions[0]["size"],
        }],
        "news": [],
    }
    with open("apps.json", "w") as f:
        json.dump(source, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"apps.json: {len(versions)} versions, latest {versions[0]['version']}")


if __name__ == "__main__":
    main()
