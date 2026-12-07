# Wasify Browser commands. `fetch`, `prepare`, `build` run on the build machine.

# list the commands
default:
    @just --list

# everything that runs without Chromium: series lint, patch check, engine tests
check: validate test

# do the patches apply to the pinned Chromium? (downloads only the touched files)
validate version="":
    python3 scripts/validate_patches.py {{ if version != "" { "--version " + version } else { "" } }}

# engine crate tests
test:
    cargo test --manifest-path engine/Cargo.toml

# is there a newer stable Chromium? (`just update-check --write` bumps chromium_version.txt)
update-check *args:
    python3 scripts/check_update.py {{args}}

# download the filter lists and compile them into build/adblock/engine.dat
lists:
    python3 scripts/fetch_lists.py

# get Chromium source at the pinned version (add --install-deps the first time)
fetch *args:
    scripts/fetch.sh {{args}}

# reset the Chromium tree, copy overlay/, apply patches
prepare:
    python3 scripts/prepare.py --src "${CHROMIUM_DIR:-$HOME/chromium}/src"

# build: just build (dev) or just build release
build kind="dev":
    scripts/build.sh {{kind}}

# start the built browser headless and check it
smoke kind="dev":
    scripts/smoke_test.sh {{kind}}

# pack a release build into build/*.tar.xz
package kind="release":
    scripts/package.sh {{kind}}
