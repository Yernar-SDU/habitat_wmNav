# Crash of 2026-09-08 23:08 — diagnosis, BIOS F8a update, and retest checklist

Written 2026-09-10 from the Claude Code session that analysed the crash. Companion to
`../../FREEZE_TEST_PLAN.md`. Evidence files in this folder:
`summary.txt`, `testA.log`, `testB.log`, `sensors.log`, `sensorsB.log`,
`freeze_2026-09-08_2308.log`, `freeze_userspace_2026-09-08_2308.log`.

## 1. What happened

| time (Sep 8) | event |
|---|---|
| 22:35:57 | Test A started (`stress-ng --cpu 32 --matrix 32 --vm 4 --vm-bytes 8G --timeout 30m --verify`) |
| 23:05:58 | Test A finished, exit 0, verify passed, zero kernel errors |
| 23:06:26 | Test B2 started (`stress-ng --cpu 24 --fork 8 --schedpolicy 8 --switch 8 --yield 8 --timeout 20m --verify`) |
| 23:06:36 | package temperature 100 C (Tjmax), stays there |
| 23:08:01 | last journal line (routine tailscale entry). Nothing after it. |
| Sep 10 13:54 | next boot (manual restart) |

- Kernel wrote nothing: no panic, oops, MCE, lockup, no shutdown target. Same signature as freeze 1 on Sep 6.
- Test A thermals: 179 samples, mean 93 C, 74% of samples >= 95 C, 43% >= 99 C. Clocks throttled to 4.4-4.8 GHz avg.
- Test B pinned the package at 100 C within 10 s and the machine died 95 s in.
- Boot of 2026-07-21 also ended without a shutdown record (earlier crash).

## 2. Diagnosis

Hardware-level event on the i9-14900K. Contributing factors, all confirmed from this machine:

1. **No power limit.** BIOS F2 applies PL1 = 280 W, PL2 = 4095 W (unlimited). Intel spec for 14900K is 253/253 W.
2. **Cooler cannot hold it.** Package at Tjmax under any all-core load.
3. **BIOS F2 (2024-05-08) predates all Intel Raptor Lake fixes** (no Intel Default Settings, no eTVB fix, no ICCMAX cap). OS microcode 0x133 is loaded early but cannot repair already-degraded silicon.
4. **Test B is the Vmin-shift regime**: fork/switch/yield bounce cores between idle and 1-2 core 6.0 GHz turbo at max voltage. Matches the Sep 6 freeze inside `sched_yield`. Test A (all-core, lower per-core voltage) passed.

If the PC powered fully off by itself -> CPU THERMTRIP (bypasses OS). If screen froze with fans running -> CPU hang from instability. Same fix either way.

## 3. Stage 1: flash BIOS F8a

File: `~/Downloads/Z790DAX.F8a` (extracted from `mb_bios_z790-d-ax_8arpt088_f8a.zip`, 32 MiB, dated 2026-07-29)
sha256: `de9e613665fba114b0cc85368efcc5155ee5c4e868945cbeb99f392f2afb7e1a`
"a" suffix = Gigabyte beta. Fine to use; prefer a plain F8/F9 if one appears later on
https://www.gigabyte.com/Motherboard/Z790-D-AX-rev-1x/support

1. Copy the file to a FAT32 drive. USB stick root, or the EFI partition:
   ```bash
   sudo cp ~/Downloads/Z790DAX.F8a /boot/efi/
   ```
2. Photograph current BIOS settings (Tweaker + Settings pages): boot order, XMP, fan curves, VT-d, above-4G decoding. All reset on flash.
3. Reboot, press **End** at the Gigabyte logo (or Delete, then F8 inside BIOS) -> Q-Flash.
4. **Update BIOS** -> browse to the drive -> `Z790DAX.F8a` -> confirm. 2-3 min, board restarts itself. Do NOT power off during flash.
5. First boot into new BIOS: enter BIOS, **Load Optimized Defaults** (F7), save, restart.
6. Verify from Linux:
   ```bash
   cat /sys/class/dmi/id/bios_version /sys/class/dmi/id/bios_date   # expect F8a, 2026
   grep -m1 microcode /proc/cpuinfo                                  # still 0x133, OS loads it early
   ```

## 4. Stage 2: power and current limits

BIOS -> Delete -> Advanced Mode (F2 toggles) -> **Tweaker** -> **Advanced CPU Settings**.
Look for **Turbo Power Limits** and/or **Intel Default Settings** (may be called Performance Profile / CPU Upgrade,
with choices PerfDrive / Intel Default / Spec Enhance).

| setting | value | why |
|---|---|---|
| Intel Default Settings / Performance Profile | **Enabled** / **Intel Performance** (not Extreme, not PerfDrive) | applies the Intel package below, enables eTVB + voltage fixes |
| Turbo Power Limits | Intel POR (or Enabled with values below) | turns the caps on |
| PL1 (long duration) | **253 W** | sustained all-core power |
| PL2 (short duration) | **253 W** | burst cap; Intel sets PL1 = PL2 on 14900K |
| TAU / Turbo Time | 56 s | irrelevant when PL1 = PL2 |
| CPU Vcore Current Limit / ICCMAX | **307 A** (Performance) or **249 A** (Baseline, safer) | excessive current is what accelerated degradation |
| Vcore Loadline Calibration | Auto / Normal | do not flatten voltage sag |
| Enhanced Multi-Core Performance / MCE / Auto Turbo | **Disabled** | Gigabyte all-core-max trick, big heat source |
| Thermal Velocity Boost / eTVB | Enabled | Intel fix depends on it |
| CPU Vcore / offset | Auto | no undervolt until baseline is stable |

If only **Intel Baseline** vs **Intel Performance** is offered: Baseline = 125/188 W, 249 A (cooler, ~10-15% slower).
Start with **Performance**; drop to Baseline if package still > 95 C in Test A.

Also:
- **Smart Fan 6** (F6): CPU fan curve to Full Speed or steep. Check CPU header RPM is not 0 (no fan sensors visible in Linux).
- **XMP**: leave OFF (JEDEC default) for the first stress runs.
- **Secure Boot**: leave disabled (it is disabled / Setup Mode now), otherwise NVIDIA driver may stop loading.

Verify limits from Linux (both must show 253, not 280 / 4095):
```bash
for c in 0 1; do echo "PL$((c+1)): $(( $(cat /sys/class/powercap/intel-rapl:0/constraint_${c}_power_limit_uw) / 1000000 )) W"; done
```

## 5. Stage 3: retest

```bash
cd ~/Desktop/habitat_wmNAV/habitat_wmNav
L=logs/hwtest_$(date +%F); mkdir -p $L
# temperature logger in a second terminal:
while true; do echo "$(date +%T) $(sensors | grep 'Package id 0') | avg $(grep MHz /proc/cpuinfo | awk '{s+=$4;n++} END{printf "%d", s/n}') MHz"; sleep 10; done | tee $L/sensors.log
# third terminal:
sudo journalctl -kf
```

1. **Test A** (30 min). Expect package levelling at 85-95 C and all-core ~5.0-5.3 GHz, not pinned at 100 C.
   ```bash
   stress-ng --cpu 32 --matrix 32 --vm 4 --vm-bytes 8G --timeout 30m --metrics-brief --verify | tee $L/testA.log
   ```
2. **Only if A passes**, **Test B** (this is what killed the machine):
   ```bash
   stress-ng --cpu 24 --fork 8 --schedpolicy 8 --switch 8 --yield 8 --timeout 20m --metrics-brief --verify | tee $L/testB.log
   ```
3. Afterwards:
   ```bash
   sudo ras-mc-ctl --errors
   journalctl -k | grep -iE "mce|machine check|hardware error|lockup|oops|segfault|BUG:"
   ```

| result | meaning | next |
|---|---|---|
| A and B pass, no MCE, temps < 95 C | old BIOS + unlimited power was the cause | move WMNav to 22.04 (plan section 6), keep rasdaemon on |
| A passes, B dies again | chip degraded before the fix | Intel RMA (5-year extended warranty). Keep this folder as evidence. Interim: Intel Baseline profile or disable Turbo Boost |
| A still at 100 C | cooler problem | check mount / pump / fan RPM in BIOS, then Baseline profile |
| Machine dies again silently | record if it powered off (THERMTRIP) or froze (hang), then run plan section 7 capture |
