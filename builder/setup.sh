#!/usr/bin/env bash
# Set up a build machine for Wasify Browser: Ubuntu 26.04 x64 (a Multipass or UTM VM on the Intel Mac, or a
# container on the Kali laptop). Run as the build user, with sudo. See docs/build-machine.md.
#   builder/setup.sh                                 # packages, Rust, /srv/chromium
#   RUNNER_TOKEN=... builder/setup.sh --runner       # also install the GitHub Actions runner
set -euo pipefail

RUNNER_VERSION="2.338.2"
REPO_URL="https://github.com/wasif-danesh/wasify-browser"
CHROMIUM_DIR="${CHROMIUM_DIR:-/srv/chromium}"

# shellcheck source=/dev/null
. /etc/os-release
if [ "${ID:-}" != ubuntu ] || [ "${VERSION_ID:-}" != "26.04" ]; then
  echo "warning: tested on Ubuntu 26.04; this is $PRETTY_NAME" >&2
fi
if [ "$(uname -m)" != x86_64 ]; then
  echo "error: Chromium for Linux x64 must be built on an x86_64 machine" >&2
  exit 1
fi

sudo apt-get update
sudo apt-get install -y git curl python3 python3-venv lsb-release file xz-utils sudo just shellcheck

if ! command -v cargo >/dev/null; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
fi

sudo mkdir -p "$CHROMIUM_DIR"
sudo chown "$(id -u):$(id -g)" "$CHROMIUM_DIR"

# Chromium wants many open files and a lot of memory: warn early if the machine is small.
cores="$(nproc)"; mem_gb="$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1024 / 1024 ))"
disk_gb="$(df -BG --output=avail "$CHROMIUM_DIR" | tail -1 | tr -dc 0-9)"
echo "cores: $cores, memory: ${mem_gb} GB, free disk at $CHROMIUM_DIR: ${disk_gb} GB"
[ "$cores" -ge 8 ] || echo "warning: fewer than 8 cores; a full build will take very long" >&2
[ "$mem_gb" -ge 16 ] || echo "warning: under 16 GB memory; add swap or lower the job count" >&2
[ "$disk_gb" -ge 250 ] || echo "warning: under 250 GB free; source + one build needs about 150 GB, two builds about 250 GB" >&2

if [ "${1:-}" = "--runner" ]; then
  : "${RUNNER_TOKEN:?set RUNNER_TOKEN to a registration token (see docs/build-machine.md)}"
  # The runner is a .NET app and needs ICU; libicu-dev pulls the release's own libicu version.
  sudo apt-get install -y libicu-dev
  mkdir -p "$HOME/actions-runner" && cd "$HOME/actions-runner"
  if [ ! -f config.sh ]; then
    curl -fsSLo runner.tar.gz \
      "https://github.com/actions/runner/releases/download/v$RUNNER_VERSION/actions-runner-linux-x64-$RUNNER_VERSION.tar.gz"
    tar xzf runner.tar.gz && rm runner.tar.gz
  fi
  ./config.sh --unattended --url "$REPO_URL" --token "$RUNNER_TOKEN" \
    --name "$(hostname)" --labels chromium-builder --replace
  sudo ./svc.sh install "$(id -un)"
  sudo ./svc.sh start
  echo "Runner installed. Set the repo variable CHROMIUM_DIR=$CHROMIUM_DIR if it is not /srv/chromium."
fi

echo "Next: cd to the wasify-browser checkout, then: just fetch --install-deps && just prepare && just build"
