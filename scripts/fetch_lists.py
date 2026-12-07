#!/usr/bin/env python3
"""Download the filter lists in filters/lists.json and compile them into one engine.

    fetch_lists.py --out build/adblock          # writes <name>.txt files and engine.dat

The engine is made with the engine crate's `wasify-adblock compile`. A list smaller than its
`min_bytes` is refused (a broken download or an error page must not ship as a list).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, die  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "adblock")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = json.loads((ROOT / "filters" / "lists.json").read_text())

    paths = []
    for entry in config["lists"]:
        request = urllib.request.Request(entry["url"], headers={"User-Agent": "wasify-browser-lists"})
        with urllib.request.urlopen(request, timeout=120) as response:
            data = response.read()
        if len(data) < entry["min_bytes"]:
            die(f"{entry['name']} is only {len(data)} bytes (expected at least {entry['min_bytes']})")
        text = data.decode("utf-8")
        if not text.lstrip().startswith("[Adblock"):
            die(f"{entry['name']} does not start with an [Adblock ...] header")
        path = out / f"{entry['name'].lower()}.txt"
        path.write_bytes(data)
        print(f"{entry['name']}: {len(data):,} bytes")
        paths.append(str(path))

    engine = out / "engine.dat"
    subprocess.run(
        ["cargo", "run", "--quiet", "--release", "--manifest-path", str(ROOT / "engine" / "Cargo.toml"),
         "--", "compile", "--out", str(engine), *paths],
        check=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
