# System freezes while running WMNav: analysis and test plan for Ubuntu 22.04

Written 2026-09-06 after two full system freezes on the same day while running WMNav
(Habitat + Qwen2.5-VL via vLLM). Companion to `SETUP_NOTES.md` and `wmnav_plan.md`.

Short version: **the freezes are not a GPU-memory or RAM problem, and WMNav is the trigger,
not the cause.** The kernel logs show a scheduler crash followed by hard CPU lockups, on a
machine that has been logging hardware machine-check errors, random segfaults and lockups
since April, long before WMNav existed. Leading hypothesis: unstable i9-14900K
(Raptor Lake degradation) on an old BIOS, with the end-of-life 5.15 kernel making it worse.
The plan below uses the existing Ubuntu 22.04 partition (kernel 6.8) to separate the
"kernel bug" part from the "hardware" part before anything is reinstalled.

---

## 1. Machine

| item | value |
|---|---|
| CPU | Intel Core i9-14900K, 24 cores / 32 threads |
| Board / BIOS | Gigabyte Z790 D AX, BIOS **F2, 2024-05-08** (pre-dates Intel's 13th/14th-gen voltage fix) |
| Microcode (loaded by OS) | 0x12f, 2025-03-17 (contains the fix, but cannot repair a chip that already degraded) |
| RAM | 128 GB DDR5, no ECC |
| GPU | RTX 4090 24 GB, driver 535.230.02 |
| Disk | `nvme0n1p3` = Ubuntu 20.04.6, kernel 5.15.0-139 (current). `nvme0n1p2` = **Ubuntu 22.04.5, kernel 6.8.0-101** (the other boot entry). `nvme0n1p1` = shared EFI |
| USB stick | `sda1`, 29 GB vfat, mounted at `/media/yernar/A0DB-9C3C` |
| Swap | 2 GB file, unused |
| Reboots since 2026-02-27 | 27 (four of them on 2026-08-29 alone) |

Ubuntu 20.04 is end of life. Kernel 5.15 is not receiving the scheduler fixes described below.

---

## 2. Evidence from the two freezes (2026-09-06)

### Freeze 1, 18:01, boot `-2`

- WMNav live episode was at **step 13** (`logs/live_run.log`, last line 18:01:45). vLLM server and
  one Habitat instance running, `live_view.py` viewer open.
- **The kernel wrote nothing.** No OOM kill, no GPU Xid, no panic, no lockup message. Last journal
  entry is an unrelated `tracker-extract` line at 18:01:32.
- A hang with zero kernel output is characteristic of a hardware fault, not a software crash.
- Memory was not the issue: 125 GB RAM total, whole WMNav stack uses under 20 GB. GPU usage was
  about 12 GB of 24 GB (vLLM 11 GB + one Habitat instance 0.3 GB).

### Freeze 2, 18:16:56, boot `-1`

Happened **in the exact second vLLM finished initialising** (`logs/vllm_server.log`:
`init engine ... took 26.75 seconds` at 18:16:56). Kernel sequence:

1. `BUG: kernel NULL pointer dereference, address: 0x4a8` in `iterate_groups` called from
   `psi_task_switch` (scheduler pressure-stall accounting), inside a `sched_yield` syscall from
   process `python3.10` PID 7946 (a vLLM worker).
2. That CPU dies holding a scheduler lock. `NMI watchdog: hard LOCKUP` on CPUs 0, 1, 2, 3, 4, 5,
   6, 7, 9, 11, 12, 13, 14, 15, 16, 25, 28. All are `python3.10` PIDs 7875, 7940-7969
   (30 consecutive PIDs = the torch-inductor compile worker pool, default 32 workers = one per thread).
3. `soft lockup` on the remaining CPUs (kworker, browser threads) waiting on a TLB-flush IPI.
4. 18:17:45: `NVRM: Xid 109 ... CTX SWITCH TIMEOUT` from Xorg. Screen freezes. **The GPU error is a
   consequence of the CPU lockup, not the cause.**

The identical fault (`NULL pointer dereference, address: 0x4a8`) also ended boot `-3` on
2026-08-30 19:05, before WMNav was installed.

### Older history in the journal (all before WMNav existed)

| boot ended | what the kernel logged |
|---|---|
| 2026-04-24 | `mce: [Hardware Error]: Machine check events logged` (x4) |
| 2026-06-02 | soft lockup, CPU 30, in VS Code (`code`) |
| 2026-08-28 | `mce: [Hardware Error]: Machine check events logged` (x3) |
| 2026-08-29 | soft lockup, CPU 15, Chrome `ThreadPoolForeg`, 443 s; segfault in Firefox `libxul.so` |
| 2026-08-29/30 | `mce: [Hardware Error]`; segfaults in `libc`, `tokenizers.abi3.so` (x2), Rust `async-executor` (x2); NULL deref at 0x4a8 |
| 2026-09-06 | the two freezes above |

Segfaults in unrelated programs + machine-check events + faults in core kernel code = classic
signature of an unstable CPU or bad RAM.

---

## 3. Diagnosis

| cause | evidence for | evidence against | verdict |
|---|---|---|---|
| Out of GPU memory | none | 12 GB used of 24 GB; vLLM would raise a CUDA OOM error, not hang the kernel | ruled out |
| Out of system RAM | none | 125 GB, no OOM-killer lines in any boot | ruled out |
| NVIDIA driver | Xid 109 in freeze 2 | Xid appears 49 s **after** the CPU lockups; no Xid in freeze 1 | consequence, not cause |
| Kernel 5.15 bug in PSI/scheduler | exact same NULL deref twice; 5.15 is EOL and this code has received fixes upstream | does not explain MCEs, user-space segfaults, or the silent freeze 1 | contributing factor |
| **Degraded i9-14900K / marginal RAM** | MCEs on 3 different days; random segfaults across unrelated programs; lockups under all-core load (vLLM startup, Chrome, VS Code); BIOS F2 predates the Intel fix; freeze 1 left no log | none | **leading hypothesis** |

Why WMNav triggers it: vLLM startup spawns 32 torch-inductor compile processes and captures CUDA
graphs, an all-core burst. Each episode step then runs 3-4 VLM inferences with Habitat rendering in
parallel. That is the heaviest sustained CPU load this machine sees.

---

## 4. Test plan on Ubuntu 22.04 (do this first, before reinstalling anything)

Boot the `Ubuntu 22.04.5 LTS (on /dev/nvme0n1p2)` GRUB entry. Kernel 6.8 removes the 5.15
scheduler bug from the equation, so any crash under load on 22.04 points at hardware.

### 4.1 Preparation (5 min)

```bash
sudo apt update
sudo apt install -y stress-ng lm-sensors rasdaemon
sudo systemctl enable --now rasdaemon        # decodes machine-check errors into readable text
sudo sensors-detect --auto >/dev/null 2>&1 || true
uname -r                                     # expect 6.8.0-101-generic
grep -m1 microcode /proc/cpuinfo             # expect 0x12b or newer
```

Open a second terminal and leave this running so you can see the moment things go wrong:

```bash
sudo journalctl -kf
```

And a third with temperatures and clocks, since a thermal or power problem shows up here first:

```bash
watch -n 2 'sensors | grep -E "Package|Core 0"; grep MHz /proc/cpuinfo | head -3'
```

### 4.2 Test A: all-core CPU stress, 30 min

```bash
stress-ng --cpu 32 --matrix 32 --vm 4 --vm-bytes 8G --timeout 30m --metrics-brief --verify
```

`--verify` makes stress-ng check its own arithmetic. Any of the following = **hardware fault**:

- `stress-ng` prints `... failed`, `verification failed`, or a worker segfaults
- the journal shows `mce:`, `Machine check`, `Hardware Error`, `soft lockup`, `hard LOCKUP`
- the machine freezes or reboots

A degraded Raptor Lake chip typically fails within the first 10 minutes of a `--matrix` run.

### 4.3 Test B: mixed load that mimics WMNav, 20 min

```bash
stress-ng --cpu 24 --fork 8 --schedpolicy 8 --switch 8 --yield 8 --timeout 20m --verify
```

`--fork/--schedpolicy/--switch/--yield` hammer the scheduler paths where freeze 2 died. Same failure
criteria as Test A.

### 4.4 Test C: memory, overnight

memtest86+ is on the 22.04 GRUB menu under "Memory test" (if not: `sudo apt install memtest86+`
and reboot). Run at least 2 full passes. Any red error = bad DIMM or degraded CPU memory controller.

Faster in-OS alternative if you cannot leave it overnight:

```bash
stress-ng --vm 8 --vm-bytes 100G --vm-method all --timeout 20m --verify
```

### 4.5 Read the results

```bash
sudo ras-mc-ctl --errors            # decoded machine-check history (from rasdaemon)
sudo journalctl -k | grep -iE "mce|machine check|hardware error|lockup|oops|segfault" | tail -30
```

### 4.6 Decision

| result | meaning | next step |
|---|---|---|
| A, B, C all pass, no MCE | the 5.15 kernel was the main factor | move WMNav to 22.04 (section 6). Keep `rasdaemon` on and re-check `ras-mc-ctl --errors` after the first long run |
| any test fails, or MCEs appear | hardware. Almost certainly the CPU given the history | section 5 |
| tests pass but WMNav still freezes on 22.04 | marginal chip that only fails on real workloads | treat as hardware, section 5; run WMNav with the mitigations in section 6.4 meanwhile |

---

## 5. If it is hardware

1. **Update the BIOS** from Gigabyte's Z790 D AX support page to the newest F-version (any release
   after 2024-09 carries microcode 0x12B+ and the "Intel Default Settings" profile). Load
   **Intel Default Settings / Intel Baseline**, not "Gigabyte PerfDrive" or any multi-core
   enhancement. Confirm PL1/PL2 are 253 W and ICCMAX is 307 A or lower.
2. Re-run Test A. If it still fails, the chip degraded before the fix and cannot recover.
3. **RMA the CPU.** Intel extended the warranty on 13th/14th-gen desktop parts to 5 years for this
   exact issue. Keep the `ras-mc-ctl --errors` output and the journal lines as evidence.
4. If memtest fails but the CPU passes, test DIMMs one at a time to find the bad stick.
5. Temporary workaround until replaced, from BIOS: disable Turbo Boost or set an all-core limit
   of 5.0-5.3 GHz and a lower ICCMAX. Slower, but usually stable.

---

## 6. Moving WMNav to 22.04

### 6.1 Access the old files

Nothing large needs to be copied. Mount the 20.04 partition and reuse the data in place:

```bash
sudo mkdir -p /mnt/u20
sudo mount /dev/nvme0n1p3 /mnt/u20
ls /mnt/u20/home/yernar/Desktop/habitat_wmNav/
```

To make it permanent, add to `/etc/fstab`:

```
UUID=591634c3-ecac-490b-a028-3636cba7fe07  /mnt/u20  ext4  defaults,nofail  0  2
```

Then either work directly in `/mnt/u20/home/yernar/Desktop/habitat_wmNav` or symlink it:

```bash
ln -s /mnt/u20/home/yernar/Desktop/habitat_wmNav ~/Desktop/habitat_wmNav
```

### 6.2 System packages

```bash
sudo apt install -y build-essential git tmux htop
# NVIDIA driver: use the 22.04 packaged one, any 535+ works for CUDA 12.1/12.4 wheels
sudo ubuntu-drivers install     # or: sudo apt install nvidia-driver-550
sudo reboot
nvidia-smi
```

### 6.3 Conda environments (same recipe as SETUP_NOTES.md)

Miniconda: install fresh to `~/miniconda3` on 22.04, or reuse the old one via
`/mnt/u20/home/yernar/miniconda3` (works, since it is self-contained, but slower on first run).

```bash
# simulator + agent
conda create -n wmnav python=3.9 cmake=3.14.0 -y
conda activate wmnav
conda install habitat-sim=0.3.1 withbullet headless -c conda-forge -c aihabitat -y
cd ~/Desktop/habitat_wmNav/WMNavigation
pip install -e . && pip install -r requirements.txt && pip install openai python-dotenv
conda install -c conda-forge tmux -y      # only if apt tmux is unavailable

# vLLM server
conda create -n vllm-server python=3.10 -y
conda activate vllm-server
pip install vllm==0.8.5 accelerate qwen-vl-utils
pip install transformers==4.51.3            # vllm 0.8.5 pulls a transformers that breaks Qwen2.5-VL
```

### 6.4 Run, with the CPU-burst mitigations

`serve_vlm.sh` already sets `HF_HOME` to the local `hf_cache`. Add these two lines before the
`vllm serve` line and pin the server to a subset of cores. They shrink the 32-process compile burst
that coincided with freeze 2. They lower the risk, they do not fix a degraded chip.

```bash
export TORCHINDUCTOR_COMPILE_THREADS=1      # no 32-worker compile pool at startup
export OMP_NUM_THREADS=4
exec taskset -c 0-7 vllm serve "$MODEL" ...   # prepend taskset to the existing exec line
```

Then the usual sequence:

```bash
# terminal A
bash WMNavigation/serve_vlm.sh
# terminal B
conda activate wmnav && cd ~/Desktop/habitat_wmNav/WMNavigation
DATASET_ROOT=~/Desktop/habitat_wmNav/data_smoke/ python scripts/main.py --dataset hm3d_v0.2 -ne 1 --name smoke
```

For the parallel sweep, start with fewer instances than planned (4-6 instead of 10) and watch
`sensors` and `journalctl -kf` for the first 15 minutes.

### 6.5 Local changes to the upstream repo

`WMNavigation/` is a clone of `github.com/B0B8K1ng/WMNavigation`. Everything changed locally is in
`WMNavigation_local_changes.patch` in this folder (`serve_vlm.sh`, `parallel_1gpu.sh`,
`scripts/live_view.py`, the `QwenVLM` switch in `config/WMNav.yaml`). `.env` is **not** in the patch
because it holds the API key. Recreate it from the template in `SETUP_NOTES.md` and set:

```
GEMINI_BASE_URL=http://localhost:8000/v1
GEMINI_API_KEY=EMPTY
DATASET_ROOT=/home/yernar/Desktop/habitat_wmNav/data/
LOG_DIR=/home/yernar/Desktop/habitat_wmNav/logs/
```

Apply the patch on a fresh clone with:

```bash
git clone https://github.com/B0B8K1ng/WMNavigation && cd WMNavigation
git apply ../WMNavigation_local_changes.patch
```

---

## 7. If it freezes again: what to capture

Right after the reboot, before doing anything else:

```bash
journalctl -b -1 -k --no-pager | grep -nE "BUG:|Oops|LOCKUP|lockup|mce|Machine check|Xid|Out of memory" | head
journalctl -b -1 -k --no-pager | grep -A40 -m1 "Oops\|BUG:" > ~/freeze_$(date +%F_%H%M).log
journalctl -b -1 --no-pager --since "-10min" > ~/freeze_userspace_$(date +%F_%H%M).log   # adjust window
sudo ras-mc-ctl --errors >> ~/freeze_$(date +%F_%H%M).log
```

Note the time, what was running (vLLM starting? mid-episode? which step?), and whether the
screen froze instantly or stuttered first. Empty kernel log = hardware. Oops / lockup trace =
read the `Comm:` and `RIP:` lines to see which process and kernel function.

Useful one-liner to see how every recent boot ended:

```bash
for b in $(seq -10 -1); do echo "$b $(journalctl -b $b -o short-iso | tail -1 | cut -c1-19) :: $(journalctl -b $b -k | grep -cE 'lockup|LOCKUP|Oops|mce')"; done
```
