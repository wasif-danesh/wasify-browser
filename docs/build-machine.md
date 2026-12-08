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

## Option A: a UTM VM on the Intel Mac (first choice)

On an Intel Mac, UTM runs an x86_64 VM with hardware virtualisation (choose **Virtualize**, not
Emulate). Emulating x86 on Apple silicon would be far too slow, so this must be the Intel Mac.

1. Download the Ubuntu 26.04 LTS **server** ISO (amd64).
2. UTM → Create → Virtualize → Linux → the ISO.
   - CPU cores: all hardware threads but 2. An 8-core Intel Mac with Hyper-Threading has 16
     threads, so give the VM 14; check with `sysctl -n hw.logicalcpu` on the Mac.
   - Memory: all but 6–8 GB of the Mac's memory (24 GB on the owner's 32 GB Mac).
   - Disk: 300 GB (the file grows as it fills; the Mac needs that much free disk).
   - Network: Shared.
3. Install Ubuntu with OpenSSH server. Add 16 GB swap if memory is under 32 GB:
   `sudo fallocate -l 16G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`
   (and add it to `/etc/fstab`).
4. In the VM:
   ```bash
   git clone https://github.com/wasif-danesh/wasify-browser.git && cd wasify-browser
   builder/setup.sh
   CHROMIUM_DIR=/srv/chromium just fetch --install-deps
   CHROMIUM_DIR=/srv/chromium just prepare
   CHROMIUM_DIR=/srv/chromium just build
   CHROMIUM_DIR=/srv/chromium just smoke
   ```
5. Keep the Mac awake and on power while it builds (`caffeinate -dis` in a Mac terminal).

## Option B: the Kali laptop

Kali is Debian-based, but Chromium's `install-build-deps.sh` supports only Ubuntu and Debian
stable. Build inside an Ubuntu 26.04 container so Kali itself stays untouched:

```bash
sudo apt install podman
mkdir -p ~/chromium-build
podman run -it --name wasify-builder -v ~/chromium-build:/srv/chromium:Z ubuntu:26.04 bash
# inside: apt update && apt install -y sudo git, add a user, then follow Option A step 4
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
