"""Shared helpers for the Wasify Browser scripts. Standard library only."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATCHES = ROOT / "patches"
OVERLAY = ROOT / "overlay"
VERSION_FILE = ROOT / "chromium_version.txt"

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def chromium_version() -> str:
    version = VERSION_FILE.read_text().strip()
    if not VERSION_RE.match(version):
        die(f"{VERSION_FILE.name} does not hold a Chromium version: {version!r}")
    return version


def version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def series() -> list[Path]:
    """The patches in apply order. Fails if the series and the patch files disagree."""
    listed: list[Path] = []
    for n, line in enumerate((PATCHES / "series").read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        path = PATCHES / line
        if not path.is_file():
            die(f"patches/series line {n}: {line} does not exist")
        if path in listed:
            die(f"patches/series line {n}: {line} is listed twice")
        listed.append(path)
    on_disk = set(PATCHES.rglob("*.patch"))
    missing = sorted(on_disk - set(listed))
    if missing:
        die("patches not in patches/series: " + ", ".join(str(p.relative_to(PATCHES)) for p in missing))
    return listed


def touched_files(patch: Path) -> list[tuple[str, bool]]:
    """(path, created) for each file a unified diff touches."""
    files: list[tuple[str, bool]] = []
    old = None
    for line in patch.read_text(errors="replace").splitlines():
        if line.startswith("--- "):
            old = line[4:].split("\t")[0].strip()
        elif line.startswith("+++ ") and old is not None:
            new = line[4:].split("\t")[0].strip()
            if new == "/dev/null":  # a deleted file: the old path must exist
                files.append((strip_prefix(old), False))
            else:
                files.append((strip_prefix(new), old == "/dev/null"))
            old = None
    if not files:
        die(f"{patch.relative_to(ROOT)} touches no files")
    return files


def strip_prefix(path: str) -> str:
    return path.split("/", 1)[1] if "/" in path else path


def apply_patch(patch: Path, directory: Path, dry_run: bool = False) -> subprocess.CompletedProcess:
    """Apply one patch with no fuzz. Works with GNU patch and BSD patch."""
    cmd = ["patch", "-p1", "-F0", "-N", "-t", "-s", "-d", str(directory), "-i", str(patch)]
    if dry_run:
        cmd.insert(1, "--dry-run")
    return subprocess.run(cmd, capture_output=True, text=True)
