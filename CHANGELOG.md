# Changelog

Section numbers refer to [docs/06_results.md](docs/06_results.md) unless another document is named.

## Unreleased

Bedside program (new)
- `python -m seprx live` runs the whole solution: it asks the rig for tests, stores every line, calculates the recovery
  time and shows state, reason and advice in a browser. It works with the rig on a cable (`--port`), with the firmware on
  a simulated arm (`--sim`) and with a recording (`--replay`).
- After a pressed STOP or a serious fault nothing starts until a person has pressed "Rig checked, continue". An
  interrupted stay is continued from its folder.
- The page is served on this computer only, and buttons work only from the page itself.
- Section 32: firmware, cable and bedside program together on 24 simulated patients, calm and with rough handling.

Figures
- `sensor_placement.png` (new) shows cuff and sensor head on the forearm from above and in two sections. It is cut out of
  the CAD model. The sketch it replaces had the sensors across the arm and the bladder of the wearable version.
- `how_it_works.png`, the demo picture, the README figures and those of experiments 1, 2, 4 and 6 are redrawn in one look
  (`seprx/plotstyle.py`) from the stored results. No number has changed.
- Three figures that no document used any more are gone. The A1 poster is built again with the new ones.

CAD
- The bench rig, the wearable patch and the ImmunoChip reader now exist as full assemblies: a Fusion script in
  `hardware/cad/fusion/` builds them from native solids, and `SepRx_bench.step`, `SepRx_patch.step` and
  `SepRx_reader.step` open in any CAD program. The parts list has 162 lines, each with a part number, a designator and
  the source of its size.
- The bench rig follows the circuit pin by pin. Every resistor has its value and colour rings, every lead stands in a
  hole of the perfboard, and all cables, the ribbon and the 199 wires on the solder side are drawn from pin to pin. A
  first version had parts between the holes, connectors over the edge and cables that ended nowhere in particular.
- 49 parts are real manufacturer or library models (KiCad, Adafruit), stored with licence and checksum in
  `hardware/cad/vendor/`. Boards without a usable model were drawn from the board files or drawings of SparkFun,
  Adafruit, Espressif and Raspberry Pi.
- `hardware/cad/assembly.py` looks for collisions, now also of wires and hoses, makes the pictures and writes `parts_list.csv`.
  `hardware/cad/step_export.py` writes the STEP files.
- The bench cuff was a child size with a bladder of 50 x 150 mm, far too small for the forearm in the model (28 cm
  round). It is now a small adult cuff, 100 x 220 mm, in the model and in both shopping lists.

Electronics
- One description of the circuit (`hardware/electronics/circuit.py`) gives the five-sheet schematic, the wiring diagram,
  the table of wires and `seprx_bench.sch` for Fusion. The old block diagram and partial schematics are gone.
- Faults that turned up while drawing it, all fixed:
  - Accelerometer and pressure sensor shared one I2C address. The accelerometer moved to 0x19 (SDO to 3.3 V).
  - A processor that hangs with the start signal high could hold the hardware window open. The start signal now passes
    through a capacitor.
  - The comparator input left the range allowed for the LM393. A divider fixes that: trip at 252 mmHg, release at 247.
  - Parts list and text gave different timer values. Now 1 MOhm and 110 uF everywhere, 121 s.
  - The near light detector had the same 10 MOhm resistor as the far one and would have been blinded. It is 1 MOhm now.
  - The buzzer had no driver, the power input neither fuse nor switch, and the valve got 5 V instead of 3 V.
  - The detector pockets, the bench box (now 206 x 156 x 72 mm) and the patch housing (62 x 35 x 14 mm) did not fit the
    real parts.
- Plans for the three boards with hole numbers (`board_main.png`, `board_safety.png`, `board_optode.png`) and a list of
  the wires with lengths (`board_wires.csv`). `board_plan.py` finds the ways of the wires.
- Pins of the bought modules are numbered as on the real boards. Four cables were too short for the box: the ones to the
  ECG module, the pump, the STOP button and the sensor head.
- The bench rig costs about 200-300 USD, not 150-250.

Firmware
- The second pressure sensor is now used. If the two disagree by more than 25 mmHg for half a second, the cycle is
  aborted.
- The number of cycles survives a restart in flash memory, so switching the board off and on no longer clears the daily
  limit or the rest period.
- The LED settling time went from 300 to 800 us, eight time constants of the detector amplifier. A frame takes 16
  averages, about 9 frames a second.
- The ECG sample moved from the light frames to the 100 Hz pressure line. Two TMP117 thermometers are read once a second
  if they are connected.
- Everything that decides is now free of Arduino code (`app`, `vot_fsm`, `oscillometry`, `protocol`). The control loop,
  the light sensor and the serial port run as separate tasks, so a slow sensor or cable cannot delay the control loop.
- Lines carry a number and a checksum. Commands are words, and a refusal says what is missing.
- New reasons to stop or to refuse: light or motion sensor silent, cuff slipping, hardware window open too early, valve
  stuck after a stop.
- The zero of the cuff sensor follows the weather while the cuff is at rest.
- Own small drivers replace the Adafruit libraries. The firmware builds for the ESP32-S3 without warnings, and GitHub
  repeats that build on every push. It has not run on a real board yet.
- 22 scenarios on the simulated arm, which now has muscle oxygen and light in tissue as well.

Python
- Frames that the converter missed are treated as gaps in the fit and in the consistency check. A test with more than
  10% missing around the occlusion is rejected.
- `seprx.io.bench` reads the new lines and reports heart rate and temperatures. The start and the end of an occlusion are
  taken from the measured pressure, not from the commands, which removes an error of up to 2.7%.
- 143 tests. `tests/test_hardware.py` compares circuit, model, parts lists, vendor files, STEP files and firmware pins
  with each other, and follows every wire of the CAD model from pin to pin.

Documentation
- All documents were rewritten, with pictures, circuit sheets and excerpts from the code.
  [docs/04_mathematics.md](docs/04_mathematics.md) has a new section 17 on the statistics for real data.
- The Infomatrix documentation explains each step of the method with its reason and has four more tables: hidden slowing,
  other end points and patients, studies left out in turn, and what opens the cuff. Sources are numbered in the order of
  the text.
- [docs/infomatrix/own_words.md](docs/infomatrix/own_words.md) helps the participants to write analysis and conclusion
  themselves.

## 0.7.0: two tests on real data, two safety faults, competition documents

Data
- Experiment 25 replaces the first question of experiment 12, which had read controls with short stays at discharge and
  gave no intervals. Now 654 cases have 20 controls each, matched by hospital and hour, with an equivalence range fixed
  beforehand, Holm correction, positive and negative controls. Six hours before onset all eight indicators lie at AUROC
  0.478-0.524, inside 0.45-0.55 (section 30).
- Experiment 26 pools published occlusion tests. Recovery is slower in sepsis than in healthy volunteers, g -1.89 (-3.27
  to -0.52), and section 31 lists what is weak about that.
- `seprx/stats/matched.py`: matched AUROC with clustered errors, equivalence test, Holm, random-effects pooling.
- `mimic.run_study` draws the reference time of a control only from hours that the stay reaches.

Firmware
- An aborted occlusion starts the 10 min rest and counts towards the daily limit. Before, a reset allowed the next cycle
  at once.
- The limit of 24 cycles covers a sliding 24 h. Before, the counter was never cleared.
- Movement between two light frames is remembered, so short movements are no longer lost.
- 10 host scenarios (8 before).

Other
- `seprx.io.bench log` passes the commands s, x, r and i to the board, so a cycle can be started while logging.
- `docs/infomatrix/` with the documents for Infomatrix 2027. 92 tests.

## 0.6.1: fewer false alarms

Three weak points of 0.6.0. The rule for each was written into experiment 24 before it ran (section 29).
- The alarm is stricter, chosen on the training patients (at most 2 of 60 stays with a false alarm): threshold 0.5,
  CUSUM budget 0.05. False alarms fell from 3 to 0 of 30 test stays and from 6 to 1 of 60 in a new cohort. All septic
  patients were still found, about 1.5 h later.
- The interval for the time to shock is calibrated on 120 septic patients of its own and no longer on the training
  patients. Coverage of the 80% interval: 0.74 to 0.82 (test), 0.67 to 0.74 (new cohort), 0.37 to 0.75 (H_level).
- The priors come from a mixed cohort, two H_dyn septic patients for every H_level one, and the share of the straight
  decline is learned (29%). Under H_level the log-loss falls from 0.67 to 0.44 and the timing error from 3.3 to 2.8 h.
  H_dyn patients pay for it: 2.4-2.7 h become 3.0-4.0 h, and the interval is about twice as wide.
- On the seven altered simulators of experiment 22, 0.6.1 beats 0.5 in log-loss and timing every time; 0.6.0 had been
  worse under H_level. Virtual trial: 100% sensitivity, 13.5 h, no false alarm in 40 stays (0.6.0 had 3). Adaptive
  scheduling: 11.4 occlusions a day, 9.5 h, no false alarms.
- `docs/results/eb_prior.json` holds these priors, `eb_prior_v060.json` the old ones. 85 tests.

## 0.6.0: a forecast that knows where the square root ends

Forecast
- The shape has two new parameters ([docs/04](docs/04_mathematics.md), section 16.1): a duration D, before which the
  patient sits on a plateau, and a saturation S, beyond which the square-root law flattens. S = 0 with D = infinity is
  the old law. Both live on an 8 x 6 grid with weights learned from training patients, and the likelihood stays closed
  form. The previous forecast was 8-13 h late whenever shock was more than 6 h away.
- Two guards against a wrong model (section 16.1a there): a straight decline keeps 20% of the prior, and the noise level
  is drawn towards each patient's own. Without them the forecast was too sure of itself on altered simulators
  (experiment 22): log-loss 0.202 with doubled noise (v0.5: 0.155) and 0.627 under H_level (0.169). With them 0.140 and
  0.231. On the other five it beats v0.5 four times and loses once by 0.005. The timing error is lower on all seven.
- In real time on the same test patients as before (experiment 21): log-loss for shock within 12 h 0.157 to 0.088, Brier
  score 0.046 to 0.025, AUROC 0.981 to 0.988, median timing error 8.0 to 2.4 h, 80% interval 32.9 to 14.2 h wide at
  equal coverage. Without the guards 0.081 and 2.0 h.
- `TippingForecaster.p_tip_within_many` scores several values of `p_no_tip` in one pass, which keeps the
  cross-validation with 48 shapes fast.

Monitor
- Refitting with the personal prior can no longer move an alarm into the past. An alarm on the screen stays, and one
  that shows up only in the new analysis is raised now. Experiment 18 had scored refitted series, so its forecasts at
  hours 8-9 knew tests up to 10; the effect was below 0.001 in log-loss.
- The personal prior starts after 3 valid tests and is renewed at 6 and 10. The error of k_rec is 1.0-1.3% at tests 3-5
  and 0.7-0.9% from test 6, where it used to be 2-4% until test 10.
- `confirm_alarm=True` asks for a second test 15 min later before raising an alarm. With the v0.5 budget it cut false
  alarms on the training patients from 11 to 4 of 60; with the stricter budget it did not help there, so it is off by
  default. On the test patients it would have been 2 instead of 3 of 30.
- Alarm settings were chosen on the training patients alone, the longest lead time with at most 5% false-alarm stays:
  P(shock in 12 h) of 0.7 and a 5% CUSUM budget. Test patients: 100% sensitivity, 12.7 h, false alarms in 3 of 30 stable
  stays (v0.5 settings: 15.8 h, 4 of 30, and 18% of stable training stays).
- The screen shows how far the calibration is. `MonitorState` has `request_probe`, `note` and `calibration`.
- Bug: monitors made from one set of arguments, for example `monitor_kwargs(path)` used twice, shared a CUSUM object,
  and the tests of one patient changed the alarm of another. The monitor now makes its own copy.
- `docs/results/eb_prior.json` holds the v0.6 priors, schedule and alarm settings, `eb_prior_v05.json` the old ones.

Fit of a cuff test
- For one stable patient with skin type VI the fit stopped at a short blood rush and gave a k_rec 30-35% too low every
  time. It now starts a second time from a long one and keeps the better result (80 ms instead of 40). Over 120 patients
  the error of log k_rec fell from 5.3% to 2.7%, the 99th percentile from 22.6% to 10.4%, and patients with a bias above
  5% from 8 to 1.
- Skin type crossed with physiology (experiment 23, 20 people per type): error on type VI 7.8% to 2.7%, biased people 5
  to 2 of 120; with the personal prior 0.64% for every type. On the test patients of experiment 21 the calibrated error
  fell from 4.3% to 0.67% (type VI: 10.4% to 0.9%).

Neural SDE
- Four times more training data (640 sequences, all else equal): the eigenvalue readout goes from a mean of 0.47 and a
  worst seed of -0.31 to 0.86 and +0.63 over 8 seeds. The validation ELBO now follows the quality (0.74), and the best
  three by ELBO give 0.91. The simulated rate stays at 0.67-0.70 (experiment 15).

Code
- `VirtualPatient` can be pickled (`LinearMu` instead of a closure), so cohorts run in parallel:
  `simulate_training_series(workers=...)`.
- New: experiments 21, 22 and 23. Experiments 2 and 7 accept a file with priors, experiment 15 a size of the training
  set.
- Virtual trial and adaptive scheduling again (section 28): the default monitor gives the v0.5 result (100%, 11.5 h, no
  false alarms), the shipped priors 100%, 15.3 h and 3 of 40. Adaptive scheduling keeps 10.6 h of lead time instead of
  5.8 h, with 11.8 occlusions a day instead of 9.0.
- 84 tests (70 before).

## 0.5.0: the personal prior everywhere

Monitoring
- `SepRxMonitor` uses the personal prior by default (`personal_prior_after=10`). `fit_series` treats training and new
  patients alike, and a test checks that.
- Priors learned again on these fits (experiment 18, same patients as experiment 10): log-loss for shock within 12 h
  0.175 to 0.156, Brier score 0.051 to 0.046, AUROC 0.976 to 0.981, median timing error 8.5 to 8.0 h, median lead time
  13.1 to 14.1 h, one more false alarm in 30 stable stays (4, within the budget).
- Virtual trial (experiment 2): 100% sensitivity, 11.5 h, no false alarms in 40 stays, median log Bayes factor +22.4 and
  -5.0. Adaptive scheduling (experiment 7): 9.0 occlusions a day instead of 24, sensitivity 95% to 100%.
- Skin tone (experiment 8): the bias of k_rec stays within 2% for types I-VI. With the personal prior the error from
  test to test falls from 1.8-3.5% to 0.3-0.8%.
- The bench analyser takes the personal prior from the session itself (`--no-personal` switches it off). The screen
  shows "now" once the median time to tipping has passed.

ImmunoChip
- `ClassicalEndotyper` is an L1 logistic regression with C from cross-validation. Balanced accuracy on 1000 synthetic
  patients, repeated 5-fold: 0.884 to 0.897 with all features, 0.890 to 0.907 with ferritin and TNF. The design space
  (experiment 4) leads to the same conclusions; 34 of 36 points never give a set with both MALS and immunoparalysis.
- The deep model has an optional wide-and-deep head (`EndotypeNet(wide=True)`). Experiment 5 now has fixed seeds, since
  two runs of the same code had differed by 0.07. Over three seeds: 0.907 ± 0.006 against 0.840 ± 0.057 without the
  head. Ferritin plus TNF gives 0.926 ± 0.016 and remains the model for the device.

Neural SDE
- Structured drift with free bits, 16 seeds: single seeds still fail (2 of 16 with the wrong sign for the eigenvalue, 1
  of 16 near zero for the simulated rate). Averaging the ranks of the best three by validation ELBO is stable at 0.86
  and 0.77, together with the free model 0.75-0.78 (experiments 15 and 15b).

PhysioNet, things that did not help (section 22)
- 34 clinical features, deeper trees, class weights (experiment 17), training on the score itself (19) and a GRU with
  its ensemble (20) all stop at 0.45-0.46 out of fold. The v0.4 model stays.

Firmware
- Zeroing the pressure sensor uses plausible readings only and refuses to start with fewer than 15 of 20.
- Conversions of the ADS1256 that time out are left out of the average. A frame with too few good ones is sent as zeros,
  which the PC records as a gap.
- The watchdog works with ESP-IDF 5 and 4 (Arduino core 3.x and 2.x). CI compiles `main.cpp` and the light driver
  against stub headers with `-Wall -Wextra -Wformat=2 -Werror`.

Code
- ruff in CI, frozen dataclasses for settings, unused code removed. 70 tests (64 before).

## 0.4.0: weak spots

- The 95% interval of a cuff test covered the truth only 80-86% of the time, because S_a, q0 and h trade against each
  other and the population prior on S_a does not fit every person. `patient_prior` fits the first ten tests of a patient
  together. On new virtual patients the error of log k_rec falls from 3.6% to 0.7% and coverage rises to 0.95
  (experiment 13). `SepRxMonitor(personal_prior_after=10)` switches over and replays the first tests; the median log
  Bayes factor under H_dyn rises from 19.6 to 22.4 with the same number of false alarms (experiment 14).
- PhysioNet model: a random split of rows let hours of the same patient into validation, so training never stopped (600
  rounds). Validation now uses whole patients, with charting features and cross-fitting. All six test scenarios improve,
  most of all between hospitals: A to B 0.199 to 0.291 (clinical) and 0.297 to 0.375 (all features), B to A 0.272 to
  0.301 and 0.328 to 0.359, within one hospital system 0.394 to 0.404 and 0.453 to 0.459 (experiment 16). Matching the
  alert rate between hospitals made it worse and is not used.
- Neural SDE: the largest eigenvalue is not a reliable readout. Over 8 seeds its correlation with k_rec ran from -0.83
  to +0.80, so earlier results with one or two seeds were luck. `LatentSDE.simulated_rate` runs the learned model
  forward and times the recovery of the decoded signal: positive for all 8 seeds, Spearman 0.76 for the best three by
  validation ELBO (experiment 15).

## 0.3.0: calibration, documents in English

- PhysioNet model: the threshold is chosen on out-of-fold predictions. Before, the utility was 0.72 in training and 0.38
  in the test. Now both agree (0.390 and 0.394 for the clinical model within one hospital system). Early stopping added.
- Deep endotype model: too confident (ECE 0.068), so its sets were large (1.51) and 13% of patients got a contradictory
  one. `seprx/conformal/calibration.py` adds temperature scaling and `TemperatureConformal`. Same coverage, set size
  1.12, no contradictory sets, ECE 0.046. Accuracy and AUROC do not change.
- `fit_vot(rec, se="bootstrap", n_boot=30)`: coverage of the 95% interval 0.80 to 0.85, of the 68% interval 0.59 to 0.61
  (experiment 13, 120 records). Better, still too narrow, about 2 s per fit. The faster error stays the default.
- Neural SDE: `free_bits_w` against a constant that the training ignores. With the free drift both seeds now work
  (Spearman 0.56 and 0.79, before 0.07 and 0.69); the structured drift still ignores it.
- All documents translated to English. The bench documents describe a second pressure sensor. New
  `tests/test_calibration.py`.

## 0.2.0: real data, accuracy, speed

`python benchmarks/bench.py <tag>` compares before and after with fixed seeds and writes
`benchmarks/results_<tag>.json`.

Real data
- `seprx.data.physionet2019` downloads the open PhysioNet/CinC 2019 set (40,336 patients, CC BY 4.0), checks the MD5 of
  every file and builds parquet tables.
- `seprx.data.sepsis_features`: 207 hourly features that look only backwards, and a fast version of the official
  utility, equal to the reference loop to 1e-12.
- Experiments 12, 12b, 12c: trends of vital signs do not warn (AUROC 0.52). An AUPRC gain from 0.108 to 0.183 by
  "dynamic" features came from the times at which nurses write values down. Computed correctly, these features add 0.003
  to 0.009.
- Three places where features could see the future were found and removed (symmetric smoothing, interpolation, filling
  with the mean of the whole stay), and a test now guards against it.

Accuracy
- Fit of a cuff test with weak priors on S_a and tau_h and with the noise taken from the baseline: RMSE of log k_rec
  4.8% to 4.1%, bias -0.6% to 0.0%. Several starting points were worse (6.5%).
- Settings learned from training patients (`seprx/ews/empirical_bayes.py`, experiment 10): median timing error 14.9 to
  8.5 h, interval 52.7 to 32.6 h at the same coverage, lead time 10.1 to 13.1 h, log-loss 0.177 to 0.175. They are
  chosen by cross-validation; choosing them on the same data gave 0.27.
- Class-conditional LAC instead of APS: smaller sets, contradictory ones 3.7% to 0% on synthetic data.
- TNF kinetics solved exactly (error below 1e-11; the Euler scheme was off by 0.6-1.5% in the first 30 min).
- Tried without gain: matched filter for TNF, splines, gradient boosting instead of logistic regression.

Speed
- Forecast about 200 times faster, consistency check and sliding windows vectorised, Brook-Evans cached.
  `SepRxMonitor.ingest_fit` lets several monitors share fits.
- Tests check that the fast versions equal the slow ones (`tests/test_speed_accuracy.py`,
  `tests/test_realdata_pipeline.py`).
