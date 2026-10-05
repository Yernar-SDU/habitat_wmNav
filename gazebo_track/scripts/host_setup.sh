#!/bin/bash
# One-time host preparation for the Gazebo track (steps 1-3 of GAZEBO_TRACK_PLAN.md §11).
# Run as the normal user; it calls sudo where needed and asks for your password once.
#   bash gazebo_track/scripts/host_setup.sh
# Afterwards REBOOT, then run: bash gazebo_track/scripts/verify_setup.sh
set -euo pipefail

echo "== [1/5] Hold the NVIDIA 595 driver packages so unattended-upgrades cannot replace them again =="
PKGS=$(dpkg-query -W -f='${db:Status-Status} ${Package}\n' 'nvidia-*595*' 'libnvidia-*595*' 2>/dev/null | awk '$1=="installed"{print $2}' | sort -u)
echo "$PKGS" | sed 's/^/   hold: /'
sudo apt-mark hold $PKGS
# Belt and braces: also blacklist the driver families in unattended-upgrades (drop-in file, lists merge across files).
sudo tee /etc/apt/apt.conf.d/51nvidia-blacklist >/dev/null <<'CONF'
// Added 2026-09 (Gazebo track): never auto-upgrade the GPU driver; it broke the running kernel module on 2026-09-11.
Unattended-Upgrade::Package-Blacklist {
    "nvidia-";
    "libnvidia-";
};
CONF
echo "   blacklist written to /etc/apt/apt.conf.d/51nvidia-blacklist"

TARGET_USER="${SUDO_USER:-$USER}"
echo "== [2/5] Add $TARGET_USER to the docker group (takes effect after re-login / reboot) =="
sudo usermod -aG docker "$TARGET_USER"

echo "== [3/5] Install NVIDIA Container Toolkit and register it with Docker =="
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
  | sudo gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
  | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
  | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

echo "== [4/5] Make the CPU frequency cap persistent (freeze mitigation from FREEZE_TEST_PLAN / SETUP_NOTES) =="
sudo tee /etc/systemd/system/cpu-perf-cap.service >/dev/null <<'UNIT'
[Unit]
Description=Cap intel_pstate max_perf_pct (i9-14900K stability, see FREEZE_TEST_PLAN.md)
After=multi-user.target

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'echo 80 > /sys/devices/system/cpu/intel_pstate/max_perf_pct'

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now cpu-perf-cap.service
echo "   max_perf_pct now: $(cat /sys/devices/system/cpu/intel_pstate/max_perf_pct)"

echo "== [5/5] Done. Now REBOOT (clears the 595.84 kernel module vs 595.91 userspace mismatch). =="
echo "   After the reboot run:  bash gazebo_track/scripts/verify_setup.sh"
