# The build machine

Chromium for Linux x64 must be built on an x86_64 Linux machine. Wasify Browser's build machine
is also the self-hosted GitHub Actions runner that builds every update.

## What it needs

| | Minimum | Better |
|---|---|---|
| CPU | 8 cores | 16+ cores |
| Memory | 16 GB (+ 16 GB swap) | 32 GB+ |
| Disk | 250 GB free, SSD | 400 GB |
| OS | Ubuntu 26.04 LTS x64 | |

Rough times for a first full build: 8 cores about 8–12 hours, 16 cores about 3–5 hours.
The owner's Intel Mac (8 cores, 16 threads, 24 GB for the VM): expect about 6–10 hours for the
first dev build inside the VM.
Later builds after a small security update reuse most of the output and are much quicker.
A release build (`is_official_build`) links with ThinLTO and needs the most memory.

## Option A: a Multipass VM on the Intel Mac (first choice)

Multipass starts Ubuntu's server cloud image with one command and no installer. On an Intel Mac
it uses macOS's own hardware virtualisation, as UTM does, so builds are as fast. Emulating x86 on
Apple silicon would be far too slow, so this must be the Intel Mac.

1. On the Mac:
   ```bash
   brew install --cask multipass
   sysctl -n hw.logicalcpu   # give the VM this number minus 2: 14 if it prints 16
   multipass launch 26.04 --name wasify-builder --cpus 14 --memory 24G --disk 300G
   multipass shell wasify-builder
   ```
   `multipass find` lists the image names if `26.04` is not found. Memory: all but 6–8 GB of the
   Mac's (24 GB on the owner's 32 GB Mac).
2. In the VM, add 16 GB swap (cloud images have none):
   ```bash
   sudo fallocate -l 16G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```
3. In the VM:
   ```bash
   git clone https://github.com/wasif-danesh/wasify-browser.git && cd wasify-browser
   builder/setup.sh
   CHROMIUM_DIR=/srv/chromium just fetch --install-deps
   CHROMIUM_DIR=/srv/chromium just prepare
   CHROMIUM_DIR=/srv/chromium just build
   CHROMIUM_DIR=/srv/chromium just smoke
   ```
   Run long steps inside `tmux` so they survive a closed terminal.
4. Keep the Mac awake and on power while it builds (`caffeinate -dis` in a Mac terminal); the VM
   pauses when the Mac sleeps.

Notes:
- Keep the Chromium source inside the VM (`/srv/chromium`), never on a `multipass mount`: files
  shared with the Mac are far too slow for a build.
- On macOS, Multipass keeps its disks under `/var/root` on the system disk. The 300 GB disk grows
  as it fills (about 150–250 GB once built), so the Mac's internal disk needs that much free. If
  it does not have it, use UTM (Option B), which can keep the VM on another drive.
- `multipass stop wasify-builder` / `multipass start wasify-builder` stop and start it; the
  runner service starts with the VM.

## Option B: a UTM VM on the Intel Mac

Use UTM instead of Multipass when you want a desktop in the VM or the VM on another drive.
Choose **Virtualize**, not Emulate.

1. Download the Ubuntu 26.04 LTS **server** ISO (amd64).
2. UTM → Create → Virtualize → Linux → the ISO.
   - CPU cores: all hardware threads but 2 (14 on a 16-thread Mac).
   - Memory: 24 GB on the owner's 32 GB Mac.
   - Disk: 300 GB (the file grows as it fills).
   - Network: Shared.
3. Install Ubuntu with OpenSSH server, then follow Option A steps 2 to 4 in the VM.

## Option C: the Kali laptop

Kali is Debian-based, but Chromium's `install-build-deps.sh` supports only Ubuntu and Debian
stable. Build inside an Ubuntu 26.04 container so Kali itself stays untouched:

```bash
sudo apt install podman
mkdir -p ~/chromium-build
podman run -it --name wasify-builder -v ~/chromium-build:/srv/chromium:Z ubuntu:26.04 bash
# inside: apt update && apt install -y sudo git, add a user, then follow Option A step 3
```

Bare metal is faster than a VM, so if the Kali laptop has more cores and memory than the Intel
Mac, prefer it.

## Make it the CI runner

1. In the repo's Settings → Actions → General, allow
   "GitHub Actions to create and approve pull requests" (the update job opens pull requests).
2. Get a registration token on the Mac:
   ```bash
   gh api -X POST repos/wasif-danesh/wasify-browser/actions/runners/registration-token --jq .token
   ```
3. On the build machine: `RUNNER_TOKEN=<token> builder/setup.sh --runner`.
4. If Chromium is not in `/srv/chromium`, set the repo variable `CHROMIUM_DIR`.

`build-linux.yml` runs only for branches in this repo, never for pull requests from forks: a
self-hosted runner must never run strangers' code.
