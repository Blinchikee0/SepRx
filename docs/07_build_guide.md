# 07. Build guide: from nothing to the first tau_rec measurement

## Safety rules (read before buying parts)

1. This is a research prototype, not a medical device. Measure only yourself, seated, with a second person next to
   you who knows where the STOP button is and how to undo the Velcro. Never while asleep. Never on other people
   without ethics approval and informed consent. Never in people with bleeding disorders, lymphoedema, neuropathy or
   vascular disease, and never on an arm with a fistula or a line. Pain, numbness or pallor means STOP.
2. Safety circuit first, then pneumatics, then a person. Test each stage on the bench (see "Test order" in
   [`hardware/electronics/bench_wiring.md`](../hardware/electronics/bench_wiring.md)).
3. Power from a battery or power bank only. A laptop connected to the device on your arm runs on battery, not mains.
4. Pressure no higher than 220 mmHg, 60 s occlusion, at most once every 10 minutes. For the first sessions, 1-3
   cycles a day.
5. The valve must be normally open. Check it with a multimeter and by blowing through it before you install it
   (unpowered, air should pass).
6. Blood, LPS and reagents only in a lab (see [03_immunochip.md](03_immunochip.md)).

## Step 0: software (free, today)

```powershell
git clone https://github.com/<your-account>/SepRx.git
```
```powershell
cd SepRx; python -m pip install -e ".[dev,ml,cad]"
```
```powershell
python -m pytest
```
```powershell
python -m seprx demo --out demo.png
```

Re-run the experiments in `experiments/`. That is already material for a research project (see
[00_assessment.md](00_assessment.md), section 5).

## Step 1: printing (one evening)

- `optode_holder.stl`, `optode_cover.stl`: black PETG or TPU 95A, 0.2 mm layers, 100% infill around the apertures. Print the
  holder with the curved side up.
- `bench_box_base.stl`, `bench_box_lid.stl`: PETG, 3 perimeters, 25%. The base is 206 x 156 mm, so it needs a 220 x 220 bed.
- `temp_pod.stl`, `temp_pod_cap.stl`: PETG, only if you use the temperature sensors.
- Measure the bought parts first. Sizes marked "measure" in `hardware/cad/fusion/parts_list.csv` come from shop
  listings, not from drawings.
- Parameters live in `hardware/cad/fusion/SepRx_Assembly/printed.py` (for example the arm radius or the 15/30 mm spacings). Run
  `python hardware/cad/build.py` to rebuild the STLs and drawings.

## Step 2: electronics (3-4 evenings)

Work from `hardware/electronics/wiring_diagram.pdf` (cables) and `schematic.pdf` (parts and values).

1. Build the safety board, with LEDs in place of the pump and valve. Time the 555 window with a
   stopwatch (100-140 s, and it must be longer than 92 s).
2. Optics: solder the LEDs and the two OPT101s on the 56 x 20 mm board, all facing the skin side, and lay it on the ledge of the
   holder. Clear 0.5 mm PET between the detectors and the apertures, black silicone in the gaps, shielded cable. Tie SDO of
   the LIS3DH to 3.3 V, otherwise it shares the address of the pressure sensor and the boot test fails.
3. ESP32 firmware through PlatformIO:
   ```powershell
   cd firmware/bench_esp32; pio run -e esp32s3 -t upload
   ```
   Host tests of the logic (on the PC):
   ```powershell
   cd firmware/bench_esp32; pio test -e native
   ```
4. Serial monitor at 921600: you should see `P,...` lines (100 Hz) and `N,...` lines (~10 Hz).

## Step 3: pneumatics without a person

Follow the test order in `bench_wiring.md`. Then wrap the cuff around an empty 0.5 L plastic bottle and connect the reference gauge through a tee. Send `s` in the
monitor to run a full cycle. Check that the pressure error is within 3 mmHg, that STOP deflates immediately, that the
comparator trips when you pump to 250 with the bulb, and that the mechanical valve vents at about 300.

A bottle has no oscillations, so the firmware will correctly abort with "SBP not found". For the pneumatic test only,
set `allow_default_target = true` in `config.h`, and set it back to false afterwards.

## Step 4: optics on yourself, no cuff

Put the holder on the forearm (flexor muscles, 10 cm below the elbow) with the 20 mm straps snug but not tight. Check
that the 30 mm signal is 5-20 times weaker than the 15 mm one, and that StO2 (from
`python -m seprx.io.bench analyze`) is plausible (55-85%) and stable at rest (within 1-2 points).

## Step 5: first VOT on yourself (with a helper)

Cuff proximal, optics 2 cm distal to the edge of the bladder. Seated, arm on the table at heart level.

```powershell
python -m seprx.io.bench log --port COM5 --out session1.csv
```

While it is logging, type `s` and Enter to start a cycle, `x` to abort, `r` to reset after an abort, `i` for the state.

Send `s` from a separate monitor to start a cycle. After 3-5 cycles (with at least 10 min rest between them):

```powershell
python -m seprx.io.bench analyze session1.csv
```

What to expect: linear desaturation during the occlusion (QC "slowdown" 0.9 or higher), a rise with a hyperaemic
overshoot after release, tau_rec around 10-30 s. With three or more valid cycles in the session, the analysis first
fits them jointly to get your own S_a and tau_h and then fits each cycle with that personal prior, which is about five
times more accurate than fitting each cycle alone (docs/06, section 18). If a challenge in your protocol could change
the hyperaemia itself (cooling, for example), run the analysis once more with `--no-personal` and compare.

## Step 6: the experiment for a research project (step 2 of the report)

The goal is repeatability and sensitivity of tau_rec:

- repeatability: 5 cycles at rest on one day and 5 on another, then the coefficient of variation and Bland-Altman;
- controlled challenges: after 2 min of squats, after cooling the hand (cold water for 1 min), after a breath hold.
  Compare tau_rec with rest (paired test, hypothesis stated in advance);
- keep a log of everything: time, posture, room temperature, coffee, sleep.

Success criterion (state it in advance): CV of tau_rec at rest below 15%, and the challenges shift tau_rec by more
than 2 SD of the repeatability.

The analysis template is `experiments/protocol_step2_analysis.py`. Write each valid test as a line
`date,session,condition,tau_rec_s` in a CSV and run

```powershell
python experiments/protocol_step2_analysis.py my_tests.csv
```

It computes the within-session CV, ICC, the repeatability coefficient and paired permutation tests for each challenge.
You need at least 6 sessions per challenge: the smallest possible p value of an exact permutation test is 2/2^n, and
with n = 5 that is 0.0625, so p < 0.05 cannot be reached whatever the effect. Example on synthetic data (`--demo`):
CV 3.9%, ICC 0.83; after squats tau_rec x 0.83 (p = 0.031), cold x 1.33 (p = 0.031).
