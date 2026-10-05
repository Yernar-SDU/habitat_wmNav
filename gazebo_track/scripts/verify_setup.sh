#!/bin/bash
# Post-reboot checks for the Gazebo track host setup. Safe to run any time.
ok(){ printf '  \033[32mOK\033[0m   %s\n' "$1"; }
bad(){ printf '  \033[31mFAIL\033[0m %s\n' "$1"; }

echo "== driver =="
if nvidia-smi --query-gpu=name,driver_version --format=csv,noheader >/dev/null 2>&1; then
  ok "nvidia-smi works: $(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader)"
else bad "nvidia-smi fails (still a kernel/userspace mismatch? reboot again)"; fi
K=$(grep -oE '[0-9]+\.[0-9]+\.[0-9]+' /proc/driver/nvidia/version | head -1)
U=$(dpkg-query -W -f='${Version}' nvidia-driver-595-open 2>/dev/null | cut -d- -f1)
[ "$K" = "$U" ] && ok "kernel module $K == userspace $U" || bad "kernel module $K != userspace $U"

echo "== apt holds =="
H=$(apt-mark showhold | grep -c 595 || true)
[ "$H" -gt 0 ] && ok "$H nvidia 595 packages on hold" || bad "no nvidia packages on hold"

echo "== docker without sudo =="
if docker info >/dev/null 2>&1; then ok "docker daemon reachable as $USER"; else bad "docker not reachable as $USER (group not applied? log out/in)"; fi
RT=$(docker info --format '{{json .Runtimes}}' 2>/dev/null)
echo "$RT" | grep -q nvidia && ok "nvidia runtime registered" || bad "nvidia runtime missing in docker info"

echo "== GPU inside a container (pulls a small ubuntu image on first run) =="
if docker run --rm --gpus all ubuntu:22.04 nvidia-smi -L >/dev/null 2>&1; then
  ok "GPU visible in container: $(docker run --rm --gpus all ubuntu:22.04 nvidia-smi -L | head -1)"
else bad "docker run --gpus all failed"; fi

echo "== CPU cap =="
P=$(cat /sys/devices/system/cpu/intel_pstate/max_perf_pct 2>/dev/null)
[ "$P" = "80" ] && ok "max_perf_pct = 80 (persistent unit active)" || bad "max_perf_pct = $P (expected 80)"
