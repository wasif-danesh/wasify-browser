# wasify-browser: instructions for Claude Code

wasify-browser builds **Wasify Browser**, a Chromium browser for Wasify OS (x86_64 Fedora,
`~/Projects/wasify-os`) and Wasify AI. Ads are blocked by default with Brave's adblock-rust. AI
features come later, one stage at a time.

Repo: https://github.com/wasif-danesh/wasify-browser (public). Push
over SSH.

**Status (2026-12-07):** stage B0 built: patch tools, patch check, update checker, CI, engine
crate. Chromium not built yet; B1 (build machine: Multipass VM on the Intel Mac, UTM, or the Kali laptop)
is next. Plan and stages: `docs/plan.md`. Update this file when commands, layout or conventions
change.

## Layout

| Path | What |
|---|---|
| `chromium_version.txt` | The Chromium release we build. CI bumps it. |
| `patches/series`, `patches/**` | Diffs to Chromium's own files, applied in order with `patch -p1 -F0` |
| `overlay/` | New files copied into Chromium `src/` as they are. Own code lives in `overlay/wasify/` |
| `flags.gn`, `flags.release.gn` | GN args (all builds; release builds) |
| `engine/` | Rust crate over adblock-rust; also the `wasify-adblock` compile/check tool |
| `filters/lists.json` | Default filter lists |
| `scripts/` | fetch, prepare, build, smoke test, package, validate, update check |
| `builder/setup.sh`, `docs/build-machine.md` | The build machine and the self-hosted runner |
| `docs/adr/` | Decisions. ADR-0001: patch-based Chromium |

## Rules

1. **Patches stay small.** New code goes in `overlay/wasify/`; a patch only adds a hook point
   (a call, a `deps` line, a default). A big patch to a Chromium file needs a reason in its
   `Description:` header.
2. **Every patch starts with a `Description:` line** and is listed in `patches/series`
   (`scripts/common.py` fails if a patch is not listed).
3. **No fuzz.** Never loosen `-F0` or apply patches by hand to make an update pass; refresh the
   patch against the new version instead.
4. **`just check` passes before any change is done**: patch check, engine tests.
5. **Self-hosted runner safety:** build workflows never run for pull requests from forks.
6. **No Google API keys, ever** in the repo or flags.
7. Building Chromium happens only on the build machine. This Mac (arm64) cannot build the
   Linux x64 browser.
