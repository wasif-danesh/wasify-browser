#!/usr/bin/env python3
"""Is there a newer stable Chromium than chromium_version.txt?

Asks Chromium Dash for the newest stable release for a platform. Prints the newest version and
whether it is newer. With --write, puts it in chromium_version.txt. In GitHub Actions it also
sets the outputs `current`, `latest` and `newer` (true/false).

    check_update.py              # report only
    check_update.py --write      # bump chromium_version.txt if newer
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import VERSION_FILE, VERSION_RE, chromium_version, die, version_tuple  # noqa: E402

DASH = "https://chromiumdash.appspot.com/fetch_releases?channel={channel}&platform={platform}&num=1"


def latest(channel: str, platform: str) -> str:
    url = DASH.format(channel=channel, platform=platform)
    request = urllib.request.Request(url, headers={"User-Agent": "wasify-browser-update-check"})
    with urllib.request.urlopen(request, timeout=60) as response:
        releases = json.load(response)
    if not releases:
        die(f"Chromium Dash returned no {channel} release for {platform}")
    version = releases[0]["version"]
    if not VERSION_RE.match(version):
        die(f"Chromium Dash returned an odd version: {version!r}")
    return version


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--channel", default="Stable")
    parser.add_argument("--platform", default="Linux")
    parser.add_argument("--write", action="store_true", help="write the newer version to chromium_version.txt")
    args = parser.parse_args()

    current = chromium_version()
    newest = latest(args.channel, args.platform)
    newer = version_tuple(newest) > version_tuple(current)

    print(f"pinned: {current}")
    print(f"{args.channel.lower()} {args.platform}: {newest}")
    print("newer Chromium available" if newer else "up to date")

    if newer and args.write:
        VERSION_FILE.write_text(newest + "\n")
        print(f"wrote {newest} to {VERSION_FILE.name}")

    if out := os.environ.get("GITHUB_OUTPUT"):
        with open(out, "a") as f:
            f.write(f"current={current}\nlatest={newest}\nnewer={'true' if newer else 'false'}\n")
            f.write(f"milestone_changed={'true' if newest.split('.')[0] != current.split('.')[0] else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
