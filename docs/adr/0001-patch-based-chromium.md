# ADR-0001: Patch-based Chromium, adblock-rust built in

Status: Proposed (2026-12-07)

## Context

Wasify Browser is a Chromium browser for Wasify OS and, later, AI features. It must take
Chromium security fixes quickly, with as little hand work as possible, and it must block ads by
default with Brave's adblock-rust.

There are three common ways to make a Chromium browser:

| Way | Examples | Security updates |
|---|---|---|
| Fork the Chromium repo and merge upstream | early Edge, Opera | Each merge is large and conflicts; slow |
| Keep a list of patches, apply them to a clean checkout | ungoogled-chromium, Iridium, Helium | Patches are re-applied to each release; usually no change needed |
| Keep own code in its own tree, plus patches and `chromium_src` overrides | Brave (`brave-core`) | Same as patches; scales to a big team |

## Decision

1. **A list of patches on a pinned Chromium release**, in the ungoogled-chromium layout:
   `chromium_version.txt`, `patches/series` (quilt order), `patches/**/*.patch`, `flags.gn`.
2. **Own code lives in `overlay/`**, copied into the Chromium tree before the patches, like
   `brave-core` lives in `src/brave`. Patches only add hook points (a `deps` line, a call, a
   default), so they stay small and rarely break.
3. **Patches apply with `patch -p1 -F0` (no fuzz).** A patch that no longer applies fails the
   update loudly; it is never applied half or by guess.
4. **Each patch is checked without a full checkout.** `scripts/validate_patches.py` downloads only
   the files each patch touches, at the target version, from Chromium's Git web server, and applies the series
   to them. This runs on ordinary GitHub runners in a minute.
5. **Chromium source comes from depot_tools** (`gclient sync --no-history` at a release tag), the
   supported way, so hooks fetch the matching clang, Rust and sysroot.
6. **adblock-rust runs in the browser process**, as Brave does: an engine built from filter lists,
   asked about each subresource and navigation request before it goes to the network. The
   crate is built by Chromium's own Rust toolchain (vendored crates under `overlay/third_party/rust`,
   GN `rust_static_library`, a `cxx` bridge), not by a separate cargo build, so there is one Rust
   standard library in the binary. `engine/` is that crate; it is also built and tested with
   plain cargo so it can be developed off the build machine.
7. **Linux x64 first**, because Wasify OS is x86_64 Fedora. macOS and others come later.
8. **Release on merge.** CI opens the version bump as a pull request; the build machine builds and
   tests it; the owner merges; the merge releases.

## Consequences

- Most security updates are a one-line change to `chromium_version.txt`.
- A full Linux build needs a machine with about 250 GB disk, 8+ cores and 16+ GB RAM, and takes
  hours. Ordinary GitHub runners cannot do it, so the build runs on the owner's own machine
  as a self-hosted runner.
- A self-hosted runner must never run code from forks: build workflows run only for branches
  in this repo.
- Vendoring adblock-rust's crates into Chromium's Rust build is real work at each adblock-rust
  upgrade (stage B2).
