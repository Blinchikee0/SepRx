# 07. Build guide: from an empty table to the first recovery time

Nobody has built this rig yet, so treat the guide as a plan and expect to correct it.

## Safety rules

1. This is a research prototype. Measure only yourself, sitting, with a second person beside you who knows the STOP
   button and can pull off the Velcro. Never while asleep. Never on other people without ethics approval and their
   written consent, and for minors also the consent of their parents.
2. Not at all with bleeding disorders, lymphoedema, neuropathy, vascular disease, or on an arm with a fistula or a line.
   Pain, numbness or a white hand: STOP.
3. Safety circuit first, air second, a person last. Every step has its own test in
   [`bench_wiring.md`](../hardware/electronics/bench_wiring.md).
4. Power from a power bank. A laptop connected to the rig runs on its battery.
5. At most 220 mmHg, 60 s of occlusion, 10 minutes between two cycles, and one to three cycles a day in the first weeks.
6. The valve must be the normally open kind. Blow through it before you install it: without current, air has to pass.
7. No blood and no reagents outside a laboratory.

## Step 0. Software

```powershell
git clone https://github.com/Blinchikee0/SepRx.git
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

## Step 1. Printing

- `optode_holder.stl` and `optode_cover.stl` in black PETG or TPU 95A, 0.2 mm layers, solid around the two openings for
  the detectors. Curved side up.
- `bench_box_base.stl` and `bench_box_lid.stl` in PETG, 3 walls, 25% infill. The base is 206 x 156 mm and needs a bed of
  220 x 220 mm.
- `temp_pod.stl` and `temp_pod_cap.stl` only if you want the temperature channel.

Order the parts before you print, and measure them. The column "size from" in
[`parts_list.csv`](../hardware/cad/fusion/parts_list.csv) says which sizes come from a published model or a data sheet
and which are marked "measure", meaning that I had to estimate them. If something differs, change the number in
[`printed.py`](../hardware/cad/fusion/SepRx_Assembly/printed.py) or `components.py` and run
`python hardware/cad/build.py`.

![Box base](../hardware/cad/renders/bench_box_base.png)

## Step 2. Electronics

Three drawings help here: [`wiring_diagram.pdf`](../hardware/electronics/wiring_diagram.pdf) for the cables,
[`schematic.pdf`](../hardware/electronics/schematic.pdf) for the circuit, and the
[board plans](../hardware/electronics/bench_wiring.md#building-the-boards), which show the hole of every part and every
wire on the solder side.

1. **Safety board.** Connect LEDs where the pump and the valve will be. Start the timer and take the time with a
   stopwatch: it should be 100 to 140 s, and it must be longer than the 92 s that the firmware allows.
2. **Sensor head.** Solder the LEDs and both detectors on the 56 x 20 mm board so that all of them face the skin. The
   board lies on the ledge of the holder, with clear 0.5 mm PET between detectors and openings and black silicone in the
   gaps. Use a shielded cable.
3. **Motion sensor.** Tie SDO of the LIS3DH to 3.3 V. Otherwise it answers at the same address as the pressure sensor
   and the rig refuses to start.
4. **Firmware.**
   ```powershell
   cd firmware/bench_esp32; pio run -e esp32s3 -t upload
   ```
   The logic can be tested on the PC first, see [firmware/bench_esp32](../firmware/bench_esp32/README.md). Try the bedside
   program as well before you need it: `python -m seprx live --sim`.
5. Open the serial monitor at 921600 baud and send `info`. The answer names every sensor that does not work after the
   word `missing=`. At rest one line with `P,` and one with `N,` arrive every second, during a test 100 and 9.

![Sensor head and temperature board](../hardware/electronics/schematic_5_optode_temperature.png)

## Step 3. Air, without a person

Wrap the cuff around an empty half-litre bottle and connect the gauge through a T piece. The light and motion sensors
have to be connected too, because the rig closes no cuff without a measurement. Send `start` to begin a cycle. Things
to see:

- control sensor and gauge agree within 3 mmHg;
- STOP empties the cuff at once;
- pumping by hand to 250 mmHg makes the comparator cut the power;
- the relief valve opens at about 300 mmHg.

A bottle has no pulse, so the firmware will stop with "SBP not found below cap". That is correct. For this test only,
set `allow_default_target = true` in `config.h`, and set it back afterwards.

## Step 4. Light on your own arm, no cuff

Strap the holder to the soft side of the forearm, 10 cm below the elbow, snug but not tight. The number
of the far detector should be 5 to 20 times smaller than that of the near one. At rest the oxygen value should lie between 55 and 85% and stay within 1 or
2 points.

## Step 5. The first real test, with a helper

Cuff above, sensor head 2 cm below the edge of the bladder, arm on the table at the height of the heart.

```powershell
python -m seprx live --port COM5 --plan manual --folder data/session1
```

The screen has a button for a test and a big red one for STOP; the red button on the rig works even if the PC hangs. If
the rig refuses, the screen names the sensor or the switch it is waiting for. After three cycles, with 10 minutes
between them:

```powershell
python -m seprx.io.bench analyze data/session1/raw.log
```

Without a screen, `python -m seprx.io.bench log --port COM5 --out session1.csv` does the recording alone: `s` and Enter
to start, `x` to stop, `i` for the state.

You should see the oxygen fall in a straight line while the cuff is closed (a "slowdown" of 0.9 or more), shoot above
the resting value after release, and settle. Expect a `tau_rec` of 10 to 30 s. If the ECG is connected, the heart rate
is printed as well.

With three or more good cycles the program first works out what is constant in your arm and then uses it for every
single cycle, which is about five times more exact ([06_results.md](06_results.md), section 18). If you did something
that changes the blood rush itself, such as cooling the arm, run it again with `--no-personal` and compare.

## Step 6. Is it repeatable, and does it react?

This is the experiment the rig exists for. Decide on the rules before you collect data and write them down.

- **Repeatability.** Five cycles at rest on one day and five on another.
- **Reaction.** One cycle after two minutes of squats, one after a minute with the hand in cold water, one after holding
  your breath. Compare each with rest on the same day.
- **Diary.** Time, posture, room temperature, coffee, sleep.

Call it a success if the values at rest scatter by less than 15% (coefficient of variation) and if a challenge moves
`tau_rec` by more than two standard deviations of that scatter.

Put every valid test into a CSV file as `date,session,condition,tau_rec_s`, one line each, and run

```powershell
python experiments/protocol_step2_analysis.py my_tests.csv
```

You get the scatter within a session, the intraclass correlation, the repeatability coefficient and a paired permutation
test for each challenge. Plan at least six sessions per challenge. With five, the smallest p value such a test can give
is 2/2^5 = 0.0625, so it could never fall below 0.05, however strong the effect. To see what the output looks like, try
`--demo` with invented data: scatter 3.9%, ICC 0.83, squats x 0.83 (p = 0.031), cold x 1.33 (p = 0.031).

## If something looks wrong

| What the program says | First thing to check |
|---|---|
| incomplete occlusion | cuff too narrow or too loose; the bladder should be about 40% as wide as your forearm is round |
| motion | rest the whole arm on a cushion |
| poor fit | daylight under the holder |
| pressure sensors disagree | a kinked or blocked hose, or air in the cuff at power-on |
| safety chain not armed | STOP is pressed, or its cable is loose |
