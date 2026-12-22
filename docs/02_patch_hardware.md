# 02. The patch: bench rig and wearable version

There are two designs. The bench rig is a box on the table with a cuff and a sensor head on cables; its only job is to
show that a recovery time can be measured, and measured again with the same result. The wearable patch is what it might
shrink to later. The rig comes first.

## Bench rig

![Bench rig with the cuff on an arm](../hardware/cad/renders/assembly_bench_full.png)

| Block | Part | Job |
|---|---|---|
| Processor | ESP32-S3-DevKitC-1 | control loop 100 times a second, USB |
| Cuff pressure | Adafruit MPRLS, or a second XGZP6847A read through the ADS1256 | control and blood pressure |
| Safety pressure | XGZP6847A, 40 kPa, analog | its own sensor on its own circuit |
| Safety board | LM393, TLC555, four MOSFETs, STOP button | time window of about 120 s, cut at 252 mmHg |
| Air | 3-6 V pump, normally open valve, relief valve at about 300 mmHg, small adult cuff (20-28 cm) | closing the forearm |
| Light | LEDs of 760 and 850 nm, two OPT101 detectors, ADS1256 converter | oxygen in the muscle |
| Extras | LIS3DH for motion, AD8232 for ECG, two TMP117 for temperature | quality check, heart rate |
| Reference | aneroid gauge on a T piece | checking the pressure sensors |

The full list with prices is [`bench_v0.csv`](../hardware/bom/bench_v0.csv); it adds up to roughly 200 to 300 USD. If
you prefer two identical pressure sensors, use two XGZP6847A. They only have to be separate devices on separate
circuits. Compare both with the gauge at 0, 100, 200 and 250 mmHg before anything else.

### Where it sits on the arm

![Cuff and sensor head on the forearm: view from above and two sections](figures/sensor_placement.png)

The cuff sits on the elbow side and stops the blood on its way down, the sensor head sits on the wrist side and looks at
the muscle that is cut off. LEDs and detectors stand in a line along the arm. Between the bladder and the head are 20 mm,
so that the cuff does not press on the muscle under the light. `experiments/fig_sensor_placement.py` cuts the drawing
out of the CAD model, including the numbers. Bones and vessels are only sketched.

### The sensor head

![Sensor head taken apart](../hardware/cad/renders/assembly_optode_exploded.png)

Two LEDs shine into the arm, and two detectors catch what comes back 15 and 30 mm away. The far detector looks deeper,
so the difference between them belongs mostly to muscle and less to skin. The holder is curved for a forearm of 45 mm
radius. Print it in black, otherwise light travels through the plastic straight to the detector.

Printed parts are described in Python, so a changed number changes the STL file, the drawing, the STEP model and the
Fusion model together. The two apertures and pockets of the detectors, for example, are these lines in
[`printed.py`](../hardware/cad/fusion/SepRx_Assembly/printed.py):

```python
    for x in (p["pd1_x"], p["pd2_x"]):
        cut.append(box(*p["opt101"], 10, x, 0, p["pocket_z"]))
        cut.append(cyl(p["aperture"] / 2, 20, x, 0, -5))
```

| Printed part | Material | Size and remarks |
|---|---|---|
| `optode_holder`, `optode_cover` | black PETG or TPU | 76 x 30 mm, ledge for a 56 x 20 mm board, slots for two 20 mm straps |
| `temp_pod`, `temp_pod_cap` | PETG | two temperature boards with foam between them, optional |
| `bench_box_base` | PETG | 206 x 156 x 69 mm, posts for two 90 x 70 mm boards, clips for pump and valve |
| `bench_box_lid` | PETG | 22.5 mm hole for STOP, three lamps, buzzer |

Drawings: [`SepRx_drawings.pdf`](../hardware/cad/drawings/SepRx_drawings.pdf). How to assemble and test:
[07_build_guide.md](07_build_guide.md). Cables: [`bench_wiring.md`](../hardware/electronics/bench_wiring.md).

### One cycle

| Phase | Length | What happens | Ends early if |
|---|---|---|---|
| PRECHECK | instant | is the cuff empty, do the sensors answer? | more than 5 mmHg in the cuff |
| BASELINE | 60 s | oxygen at rest; moving the arm starts the minute again | five minutes of movement |
| INFLATE | 10-25 s | valve closes, pump runs, pulsations give the systolic pressure | the hardware window does not open within 0.3 s, more than 30 s, no systolic pressure found below 220 |
| HOLD | 60 s | systolic plus 30 mmHg, at most 220; the pump tops up a slow leak | valve closed for more than 92 s, hardware window ends |
| DEFLATE | about 2 s | valve open | still under pressure after 10 s |
| RECOVERY | 120 s | the measurement | |
| pause | 10 min or more | at most 24 cycles in 24 hours | |

STOP, the comparator, more than 240 mmHg, a dead sensor or two sensors that disagree end any phase at once: pump off,
valve open, buzzer on. The rig stays in that state until a person clears it.

## What changed against the first report

The reasons are in [00_assessment.md](00_assessment.md), section 3.

1. The sensor head sits 2 cm below the bladder, not under it.
2. Cuff width. A cuff should be about 40% as wide as the limb is round, which makes 10 to 11 cm on a grown forearm. The
   bench rig therefore uses a small adult cuff with a bladder of about 100 x 220 mm; an earlier parts list had a child's
   cuff, which would have been too small. The 60 mm bladder of the wearable version breaks this rule for lack of space.
   It will need more pressure and has to be compared with a normal cuff before anyone relies on it.
3. Every inflation measures blood pressure first. Without a systolic value there is no occlusion.
4. A test counts only if the oxygen falls in a straight line, which shows that the cuff was closed (a slowdown ratio
   below 0.9 rejects it).
5. The recovery is recorded for at least three time constants, and the schedule adapts (about 9 to 11 tests a day in
   place of 24).
6. The battery grew to 500 mAh and the signals are processed on the arm.
7. In a wearable version a second small processor with its own pressure sensor would own the valve.

## Wearable patch

![Wearable patch taken apart](../hardware/cad/renders/assembly_patch_exploded.png)

My first sketch was 55 x 35 x 12 mm. Then I put the real parts in. A battery of 4.8 mm sits above the board, pump and
valve sit beside it, and the housing became 62 x 35 x 14 mm. For a prototype it can be printed in resin; a product would
need a sealed soft housing. Parts: [`wearable_v1.csv`](../hardware/bom/wearable_v1.csv).

| Seven days with | Energy | Battery |
|---|---|---|
| 24 tests a day, raw ECG by radio (as in the report) | 7943 J | about 700 mAh |
| only computed features by radio | 5222 J | about 460 mAh |
| features only, adaptive schedule of about 9 tests | 3572 J | about 320 mAh |

In the first case the radio takes almost half of the energy, and pump and valve another 27%.
`python hardware/power_budget.py` prints the whole budget with its assumptions. Two savings follow from it: compute on
the arm, and lower the holding current of the valve with PWM.
