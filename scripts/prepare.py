#!/usr/bin/env python3
"""Make a Chromium checkout into Wasify Browser source.

Resets src/ (drops earlier patches and overlay files; keeps out/ and other
ignored files), copies overlay/ in, and applies patches/series with no fuzz. Stops at the first
patch that does not apply.

    prepare.py --src ~/chromium/src
    prepare.py --src ~/chromium/src --reset-only
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OVERLAY, ROOT, apply_patch, chromium_version, die, series  # noqa: E402


def git(src: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(src), *args], check=True, capture_output=True, text=True).stdout


def reset(src: Path) -> None:
    """Undo earlier patches and overlay files: in nested repos (v8, third_party/...) and in src."""
    subprocess.run(["git", "-C", str(src), "submodule", "foreach", "--quiet", "--recursive",
                    "git reset --quiet --hard && git clean -fdq"], check=True)
    git(src, "reset", "--quiet", "--hard", "HEAD")
    git(src, "clean", "-fdq")  # untracked only; ignored files such as out/ stay


def check_version(src: Path, version: str) -> None:
    try:
        tag_commit = git(src, "rev-parse", f"refs/tags/{version}^{{commit}}").strip()
    except subprocess.CalledProcessError:
        die(f"{src} has no tag {version}. Run `just fetch` first.")
    head = git(src, "rev-parse", "HEAD").strip()
    if head != tag_commit:
        die(f"{src} is at {head[:12]}, not Chromium {version}. Run `just fetch` first.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", required=True, type=Path, help="the Chromium src/ folder")
    parser.add_argument("--reset-only", action="store_true")
    args = parser.parse_args()

    src = args.src.expanduser().resolve()
    if not (src / "chrome" / "VERSION").is_file():
        die(f"{src} is not a Chromium src/ folder")
    version = chromium_version()
    patches = series()

    print(f"Resetting {src}")
    reset(src)
    if args.reset_only:
        return 0
    check_version(src, version)

    if OVERLAY.exists():
        count = sum(1 for p in OVERLAY.rglob("*") if p.is_file())
        print(f"Copying overlay/ ({count} files)")
        shutil.copytree(OVERLAY, src, dirs_exist_ok=True)

    for patch in patches:
        name = patch.relative_to(ROOT)
        # Dry run first, so a broken patch leaves no half-applied files behind.
        result = apply_patch(patch, src, dry_run=True)
        if result.returncode == 0:
            result = apply_patch(patch, src)
        if result.returncode != 0:
            print(f"FAIL {name}\n{result.stdout}{result.stderr}", file=sys.stderr)
            return 1
        print(f"ok   {name}")
    print(f"Wasify Browser source ready on Chromium {version}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
