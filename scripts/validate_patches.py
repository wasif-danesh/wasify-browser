#!/usr/bin/env python3
"""Check that the overlay and every patch apply to a Chromium version, without a checkout.

Downloads only the files the patches touch, at the version's tag, from Chromium's Git web
server, copies overlay/ on top, and applies patches/series in order with no fuzz. Exits 1 and
names the first broken patch if one does not apply.

    validate_patches.py                  # the version in chromium_version.txt
    validate_patches.py --version 159.0.1.2
"""

from __future__ import annotations

import argparse
import base64
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OVERLAY, ROOT, VERSION_RE, apply_patch, chromium_version, die, series, touched_files  # noqa: E402

GITILES = "https://chromium.googlesource.com/chromium/src/+/refs/tags/{version}/{path}?format=TEXT"


def download(version: str, path: str) -> bytes | None:
    """The file at the tag, or None if it does not exist there."""
    url = GITILES.format(version=version, path=path)
    request = urllib.request.Request(url, headers={"User-Agent": "wasify-browser-validate"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return base64.b64decode(response.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == 3:
                raise
        except urllib.error.URLError:
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", help="Chromium version (default: chromium_version.txt)")
    parser.add_argument("--keep", action="store_true", help="keep the work folder and print its path")
    args = parser.parse_args()

    version = args.version or chromium_version()
    if not VERSION_RE.match(version):
        die(f"not a Chromium version: {version}")
    patches = series()

    overlay_files = {str(p.relative_to(OVERLAY)) for p in OVERLAY.rglob("*") if p.is_file()} if OVERLAY.exists() else set()
    needed: dict[str, bool] = {}  # path -> must exist upstream
    for patch in patches:
        for path, created in touched_files(patch):
            if path in overlay_files or path in needed:
                continue
            needed[path] = not created

    work = Path(tempfile.mkdtemp(prefix="wasify-validate-"))
    try:
        print(f"Chromium {version}: {len(patches)} patches, {len(needed)} upstream files")
        for path, must_exist in sorted(needed.items()):
            data = download(version, path)
            if data is None:
                if must_exist:
                    die(f"{path} does not exist in Chromium {version}")
                continue
            if not must_exist:
                die(f"a patch creates {path}, but Chromium {version} already has it")
            target = work / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

        if OVERLAY.exists():
            shutil.copytree(OVERLAY, work, dirs_exist_ok=True)

        for patch in patches:
            result = apply_patch(patch, work)
            name = patch.relative_to(ROOT)
            if result.returncode != 0:
                print(f"FAIL {name}\n{result.stdout}{result.stderr}", file=sys.stderr)
                return 1
            print(f"ok   {name}")
        rejects = list(work.rglob("*.rej"))
        if rejects:
            die("rejected hunks: " + ", ".join(str(r.relative_to(work)) for r in rejects))
        print(f"All patches apply to Chromium {version}.")
        return 0
    finally:
        if args.keep:
            print(f"work folder: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
