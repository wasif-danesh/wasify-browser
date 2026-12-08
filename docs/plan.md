# Wasify Browser plan

## Goal

A Chromium browser that takes security updates quickly, blocks ads by default with adblock-rust,
ships in Wasify OS, and gains AI features over time.

## Decisions

| Date | Decision |
|---|---|
| 2026-12-07 | Name `wasify-browser`; display name "Wasify Browser". Repo `git@github.com:wasif-danesh/wasify-browser.git`, public (created by the owner 2026-12-07). |
| 2026-12-07 | Patch-based on a pinned Chromium release, own code in `overlay/` (ADR-0001). |
| 2026-12-07 | First Chromium: 158.0.8127.107 (stable on Linux on 2026-12-07). |
| 2026-12-07 | Ads blocked by default with adblock-rust (crate `adblock` 0.13.6), EasyList + EasyPrivacy. |
| 2026-12-07 | Linux x64 first. Built on the owner's Intel Mac in a UTM VM, or on the Kali laptop if the VM is a problem (owner). |
| 2026-12-08 | VM: Multipass first, UTM when a desktop or another drive is wanted (owner). |
| 2026-12-08 | Build OS: Ubuntu 26.04 LTS server (owner). Chromium 158's install-build-deps supports it; support to 2031. |
| 2026-12-08 | Intel Mac: 8 cores, 32 GB RAM, enough disk (owner). VM: all hardware threads but 2, 24 GB RAM, 16 GB swap, 300 GB disk. |

Defaults taken until the owner says otherwise (2026-12-07):

- The build machine is also the self-hosted GitHub Actions runner.
- A newer Chromium arrives as an automatic pull request; the owner merges.

## Stages

| Stage | What | State |
|---|---|---|
| B0 | Repo, patch tools, patch check, update checker, CI, engine crate with tests | Built 2026-12-07 |
| B1 | Build machine (Multipass or UTM VM, or Kali), runner, first build with branding only, smoke test | Next |
| B2 | adblock-rust in the build: vendored crates, `cxx` bridge, adblock service, request hook, bundled lists, on by default | |
| B3 | Filter list updates while running (download, hash check, swap engine), cosmetic filtering, per-site off switch | |
| B4 | Release: `.tar.xz` and `.rpm` on GitHub Releases on merge; Wasify OS desktop image installs it | |
| B5 | Privacy defaults: no Google sign-in prompts, no usage reports, chosen search engine | |
| Later | AI features, one at a time; macOS build | |

### B1: first build

1. Make the build VM (see [build-machine.md](build-machine.md)), run `builder/setup.sh`.
2. `just fetch`, `just prepare`, `just build`.
3. Smoke test: `scripts/smoke_test.sh` starts the browser headless, checks the version and the
   product name.
4. Register the VM as a self-hosted runner with label `chromium-builder`.

### B2: adblock-rust in the build

1. Vendor `adblock` and its dependencies into `overlay/third_party/rust` with Chromium's `gnrt`
   tool (reuse crates Chromium already vendors).
2. `overlay/wasify/components/adblock/`: a `rust_static_library` with a `cxx` bridge over
   `engine/` (load serialized engine, check a request).
3. An `AdblockService` (browser process, keyed service) owning the engine on a background task
   runner, loading the bundled engine at start-up.
4. Hook: `ChromeContentBrowserClient::WillCreateURLLoaderFactory` puts a proxying factory in front
   of every page's subresource loads; blocked requests fail with `net::ERR_BLOCKED_BY_CLIENT`.
   One patch to `chrome_content_browser_client.cc` and one `deps` line.
5. At build time, `wasify-adblock compile` turns the lists in `filters/lists.json` into one
   serialized engine shipped next to the binary.
6. Test page: a local page with known ad URLs; a browser test checks they are blocked.

## Open questions

1. Kali laptop: cores, RAM, free disk, and is it free to run builds for hours? (Only needed if the VM is a problem.)

Answered: Intel Mac size (2026-12-08, see Decisions).
