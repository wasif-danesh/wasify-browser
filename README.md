# Wasify Browser

A Chromium-based browser for [Wasify OS](https://github.com/wasif-danesh/wasify-os) and
[Wasify AI](https://github.com/wasif-danesh/wasify-ai). It blocks ads by default with Brave's
[adblock-rust](https://github.com/brave/adblock-rust), and AI features will be added in stages.

> **Status: stage B0.** The repo, patch tools, patch check, update checker, CI and the
> adblock engine crate are written. Chromium has not been built yet: that is stage B1, on the
> build machine. The plan is in [docs/plan.md](docs/plan.md).

## How it works

Wasify Browser does not fork Chromium. Like ungoogled-chromium, Iridium and Brave, it keeps a
pinned Chromium version and a small set of changes, which are applied to a clean Chromium
checkout at build time:

```
chromium_version.txt   the Chromium release we build (one line, e.g. 158.0.8127.107)
overlay/               new files, copied into the Chromium tree as they are (our own code)
patches/series         the patches, in the order they are applied
patches/wasify/...     small diffs to Chromium's own files (hook points, branding, defaults)
flags.gn               the GN build arguments
engine/                the adblock engine: a Rust crate around adblock-rust
filters/lists.json     the filter lists blocked by default
```

New code goes in `overlay/`, so patches only add hook points to Chromium's files and stay small.
Small patches are what make security updates cheap: when Chromium releases a fix, the patches
usually still apply unchanged.

Why the design is this way: [docs/adr/0001-patch-based-chromium.md](docs/adr/0001-patch-based-chromium.md).

## Security updates

1. Every 6 hours, CI asks [Chromium Dash](https://chromiumdash.appspot.com) for the newest
   stable Linux release.
2. If it is newer than `chromium_version.txt`, CI bumps the file, checks that every patch still
   applies to the new version's files, and opens a pull request (or an issue saying which patch
   broke).
3. The build machine (a self-hosted runner) builds the pull request and runs the smoke tests.
4. The owner merges. The merge makes a release.

## Commands

Needs Python 3.10+ and `just`. Building Chromium needs the build machine
([docs/build-machine.md](docs/build-machine.md)).

```bash
just                 # list commands
just check           # patch series lint + patches apply to the pinned version + engine tests
just validate        # do the patches apply to the pinned Chromium? (downloads only the files they touch)
just update-check    # is there a newer stable Chromium?
just fetch           # (build machine) get Chromium source at the pinned version
just prepare         # (build machine) reset the tree, copy overlay, apply patches
just build           # (build machine) gn gen + autoninja chrome
```

## Licence

BSD 3-Clause, like Chromium. See [LICENSE](LICENSE).
