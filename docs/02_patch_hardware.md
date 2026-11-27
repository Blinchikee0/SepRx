# 02. The patch: parts, 3D models, operation

There are two versions.

- v0, the bench rig (step 2 of the original report). Built from off-the-shelf modules for roughly 150-250 USD. Its job is
  to show that tau_rec can be measured repeatably and that it responds to controlled challenges. Build this first.
- v1, the wearable mock-up (step 3). 55 x 35 x 12 mm, flex PCB, nRF52840. Only after v0 works.

## v0 parts

The full list with part numbers and rough prices is in [`hardware/bom/bench_v0.csv`](../hardware/bom/bench_v0.csv).

| Block | Part | Why |
|---|---|---|
| MCU | ESP32-S3-DevKitC-1 | 100 Hz control loop, BLE and USB |
| Pressure, control | Adafruit MPRLS breakout, or an XGZP6847A 40 kPa read through the ADS1256 | cuff pressure and oscillometry |
| Pressure, safety | XGZP6847A 40 kPa, analog | separate sensor that only feeds the hardware comparator |
| Safety board | LM393, TLC555, 4 MOSFETs, NC STOP button | ~120 s hardware window and a 250 mmHg trip |
| Pneumatics | 3-6 V blood pressure pump, normally open valve, ~300 mmHg mechanical relief valve, small adult or pediatric cuff | forearm occlusion |
| NIRS | 760 and 850 nm 5 mm LEDs, 2 x OPT101, ADS1256 | StO2 by spatially resolved spectroscopy at 15 and 30 mm |
| Other | LIS3DH (motion), AD8232 (ECG, optional), 2 x TMP117 (optional) | QC and extra channels |
| Reference | aneroid sphygmomanometer with a tee | pressure calibration |

Two identical XGZP6847A sensors (one for control, one for safety) are fine. What matters is that they are separate
devices on separate circuits. Check both against the reference gauge at 0, 100, 200 and 250 mmHg before use.

## v0 printed parts

| File | Material | Notes |
|---|---|---|
| `hardware/cad/stl/optode_holder.stl` | black PETG or TPU | R45 mm underside for the forearm, 5.2 mm LED hole, two DIP-8 pockets, 3 mm apertures, 19 mm strap |
| `hardware/cad/stl/bench_box_base.stl` | PETG | M3 insert posts, 27.6 mm pump cradle, valve clip, USB slot, 6 mm tube port, M12 gland |
| `hardware/cad/stl/bench_box_lid.stl` | PETG | 22.5 mm hole for the STOP button, 3 status LEDs |

Drawings with views, sections and dimensions are in `hardware/cad/drawings/` and in one PDF,
`hardware/cad/drawings/SepRx_drawings.pdf`. The models are parametric: change the numbers in
`hardware/cad/seprx_cad.py` and run `python hardware/cad/build.py`.

## Assembly

Step by step with the safety checks: [07_build_guide.md](07_build_guide.md). Wiring:
[`hardware/electronics/bench_wiring.md`](../hardware/electronics/bench_wiring.md).

## Cycle protocol (firmware in `firmware/bench_esp32`)

| Phase | Duration | What happens | Aborts if |
|---|---|---|---|
| PRECHECK | instant | cuff empty, sensor alive | pressure above 5 mmHg |
| BASELINE | 60 s | StO2 at rest, motion restarts the window | motion for more than 5 min |
| INFLATE | ~10-25 s | ARM opens the 555 window, valve closed, pump on, oscillometry looks for SBP | window not open after 0.3 s, longer than 30 s, no SBP below 220 |
| HOLD | 60 s | SBP + 30 (max 220), top-up on leak | valve closed longer than 92 s, 555 window closed |
| DEFLATE | ~2 s | valve open | pressure not down after 10 s |
| RECOVERY | 120 s | the main measurement: reoxygenation and hyperemia | |
| between cycles | at least 10 min | rest, at most 24 cycles a day | |

In any phase, STOP, the hardware comparator, pressure above 240 or a sensor fault cause an immediate abort: pump off,
valve open, buzzer on. Only the user can clear the abort.

## Changes compared with the original report

The reasoning is in [00_assessment.md](00_assessment.md), section 3.

1. Optical head about 2 cm distal to the bladder, not under it. A 100 mm band: 60 mm bladder (proximal) plus the optical zone.
2. Bladder width about 40% of limb circumference (AHA cuff rule). Narrow cuffs need more pressure. Template: `cuff_bladder`
   (60 x 200 mm, 5 mm seam).
3. SBP from oscillometry on the same cuff at every inflation. No SBP, no occlusion.
4. Occlusion completeness checked from the linearity of the desaturation (a slowdown ratio below 0.9 rejects the test).
5. Recovery window of at least 3 tau_rec, and adaptive scheduling (~9 occlusions a day instead of 24).
6. Battery of at least 500 mAh and on-device processing (below).
7. Two-channel safety: a small separate supervisor MCU with its own pressure sensor owns the valve.

## v1 wearable

BOM: [`hardware/bom/wearable_v1.csv`](../hardware/bom/wearable_v1.csv). Housing: `patch_base` and `patch_lid`
(SLA prototype; a product would use rigid TPU with a silicone overmould and a 1 mm silicone cord for IP67).

### Power budget (`python hardware/power_budget.py`)

| Scenario | Energy over 7 days | Battery needed |
|---|---|---|
| A. as in the report: 24 occlusions/day, raw ECG over BLE | 7943 J | about 700 mAh |
| B. only features over BLE (HRV and respiration computed on the MCU) | 5222 J | about 460 mAh |
| C. B plus adaptive scheduling (~9/day) | 3572 J | about 320 mAh |

In scenario A almost half of the energy goes to the radio and another 27% to the pump and to holding the valve. So:
compute on the device, and reduce the valve hold current with PWM.
