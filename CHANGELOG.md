# Changelog

## Unreleased: full CAD model and wiring diagram

Model and drawings
- `hardware/cad/fusion/`: a Fusion script that builds the bench rig, the wearable patch and the ImmunoChip reader from native
  solids, 273 placed parts, each with a part number, a designator and a note on where its size comes from.
- `hardware/cad/assembly.py`: collision check, pictures and `parts_list.csv`.
- `hardware/electronics/`: one description of the circuit (`circuit.py`) gives a five-sheet schematic, a wiring diagram, a table of
  all wires and `seprx_bench.sch` for Fusion. The old block diagram and partial schematics are gone.
- `tests/test_hardware.py` compares circuit, model, parts lists and firmware pins. 104 tests.

Design faults found on the way and fixed
- The accelerometer and the pressure sensor had the same I2C address. The accelerometer is now at 0x19 (SDO to 3.3 V).
- A processor stuck with the start signal high could hold the hardware window open. The start signal now goes through a capacitor.
- The comparator input was outside the range allowed for the LM393. A divider was added: trip at 252 mmHg, release at 247.
- The timer values in the parts list and in the text did not agree. Now 1 MOhm and 110 uF everywhere, 121 s.
- The buzzer had no driver, the power input had no fuse or switch, the valve got 5 V instead of 3 V.
- The detector pockets, the bench box (now 206 x 156 x 72 mm) and the patch housing (now 62 x 35 x 14 mm) were too small for
  the real parts.
- The parts for the bench rig cost about 200-300 USD, not 150-250.

## 0.7.0: two real-data tests with fixed rules, two firmware safety faults, competition documents

Data
- Experiment 25 replaces the first question of exp. 12. The old version read controls with short stays at discharge and had
  no intervals. Now 654 cases are matched with 20 controls each by hospital and hour, with an equivalence range fixed in
  advance, Holm correction, positive and negative controls. Eight indicators give AUROC 0.478-0.524 six hours before
  onset, all inside 0.45-0.55 (docs/06, section 30).
- Experiment 26 pools published occlusion tests: slower recovery in sepsis than in healthy volunteers, g -1.89 (-3.27 to
  -0.52), with the weak points written next to it (docs/06, section 31).
- `seprx/stats/matched.py`: matched AUROC with clustered errors, equivalence test, Holm, random-effects pooling.
- `mimic.run_study` draws the reference time of a control only from hours the stay reaches.

Firmware
- An aborted occlusion now starts the 10 min rest and counts towards the daily limit. Before, a new cycle could start
  right after a reset.
- The limit of 24 cycles works over a sliding 24 h. Before, the counter was never cleared.
- Movement between two NIRS frames is latched, so short movements are no longer lost.
- 10 host simulator scenarios (8 before).

Other
- `seprx.io.bench log` forwards the commands s, x, r and i to the board, so a cycle can be started while logging.
- `docs/infomatrix/`: documents for Infomatrix 2027.
- 92 tests.

## 0.6.1: fewer false alarms, an honest interval, a hedge between the two hypotheses

Three weak points of 0.6.0, each with a rule written into exp. 24 before it ran (docs/06, section 29).
- Stricter alarm rule chosen on the training patients (at most 2 of 60 false-alarm stays): threshold 0.5, CUSUM
  budget 0.05. False-alarm stays 3 to 0 of 30 on the test cohort and 6 to 1 of 60 on a fresh cohort no version had
  seen, sensitivity still 100%, about 1.5 h less lead time.
- The time-to-shock interval takes its conformal margin from a separate calibration cohort (120 septic patients)
  instead of the training patients: 80% interval coverage 0.74 to 0.82 (test), 0.67 to 0.74 (fresh), 0.37 to 0.75
  (H_level).
- The priors are fitted on a mixed cohort (two H_dyn septic patients for every H_level one), and the share of the
  straight-decline shape is learned (29%). Under H_level the log-loss falls from 0.67 to 0.44 and the timing error
  from 3.3 h to 2.8 h. The price is a less sharp forecast for H_dyn patients: timing error 2.4-2.7 h to 3.0-4.0 h,
  interval about twice as wide.
- `docs/results/eb_prior.json` holds 0.6.1; 0.6.0 is kept as `eb_prior_v060.json`.
- On the seven altered simulators of exp. 22, 0.6.1 beats 0.5 in log-loss and timing on all seven (0.6.0 was worse
  than 0.5 under H_level). Virtual trial with the shipped priors: 100% sensitivity, 13.5 h, 0 of 40 false-alarm
  stays (0.6.0: 3 of 40); adaptive scheduling 11.4 occlusions a day, 9.5 h, no false alarms.
- 85 tests: a mixed training cohort learns the share of the straight-decline shape.

## 0.6.0: a forecast that knows where the square-root law holds, calibration from the third test, a fit fix for dark skin

Forecast
- The tipping model has two new shape parameters (docs/04, section 16.1): an onset-to-fold duration D, so the patient
  can sit on a plateau before the drift starts, and a saturation scale S, so the square-root law holds near the fold
  and flattens far from it. The pure law is the special case S = 0, D = infinity. (D, S) live on an 8 x 6 grid with
  prior weights learned by empirical Bayes; the marginal likelihood stays closed form and the posterior is one
  vectorised call. The v0.5 forecast was 8-13 h late whenever shock was more than 6 h away.
- Two guards against a wrong model (docs/04, section 16.1a): a straight decline (the H_level shape) keeps a fixed 20%
  of the prior, and the between-test noise is shrunk towards each patient's own spread (second differences, median,
  population value worth 10 tests). Without them the new model was overconfident on altered simulators (exp. 22):
  with twice the noise its log-loss was 0.202 (v0.5: 0.155), under H_level 0.627 (v0.5: 0.169); with them 0.140 and
  0.231. Of the five other simulators v0.6 beats v0.5 on four and is 0.005 behind on one; its timing error is lower in
  all seven.
- Scored in real time on the exp. 10/18 test patients with priors from the training patients (exp. 21): log-loss of
  P(shock within 12 h) 0.157 to 0.088, Brier 0.046 to 0.025, AUROC 0.981 to 0.988, median time-to-shock error 8.0 h
  to 2.4 h, 80% conformal interval 32.9 h to 14.2 h at the same coverage (without the guards 0.081 and 2.0 h).
- `TippingForecaster.p_tip_within_many` scores several values of p_no_tip from one likelihood pass, which keeps the
  cross-validated empirical Bayes fast with 48 shapes.

Monitor
- Real time: a refit with the personal prior never moves an alarm into the past. An alarm already shown stays; one
  found only on re-analysis is raised at the time of the refit (exp. 18 had scored refitted series, so forecasts at
  hours 8-9 had seen a prior from tests 1-10; the effect on its numbers was below 0.001 in log-loss).
- `personal_prior_after=(3, 6, 10)` is the new default: the personal prior is built after 3 valid tests and rebuilt at
  6 and 10. In real time the error of k_rec is 1.0-1.3% at tests 3-5 and 0.7-0.9% from test 6 on, where it used to be
  2-4% until test 10.
- Optional repeat test before an alarm (`confirm_alarm=True`): the monitor asks for a test 15 min later; the CUSUM sees
  the mean of the two, the forecaster both. On the training patients it cut false-alarm stays from 11 to 4 of 60 with
  the v0.5 CUSUM budget; with the stricter v0.6 budget it did not help there, so it is off by default (on the test
  patients it would have taken false alarms from 3 to 2 of 30).
- Alarm settings chosen on the training patients only (longest lead time with at most 5% false-alarm stays):
  P(shock in 12 h) >= 0.7 and a 5% CUSUM budget. Test patients: 100% sensitivity, median lead time 12.7 h, false
  alarms in 3 of 30 stable stays (v0.5 settings: 15.8 h and 4 of 30; 18% of stable training stays).
- The clinician screen shows the calibration status ("calibration: 4/10 tests ..."); `MonitorState` carries
  `request_probe`, `note` and `calibration`.
- Bug fixed: monitors built from one set of keyword arguments (for example `monitor_kwargs(path)` used twice) shared
  one CUSUM object, so one patient's tests changed another's alarm. The monitor now copies the CUSUM it is given.
- `docs/results/eb_prior.json` holds the v0.6 priors, the 3/6/10 schedule and the alarm settings (`monitor` block);
  the v0.5 file is kept as `eb_prior_v05.json`.

VOT fit
- A second basin of the fit surface: for one stable patient with skin type VI the fit stopped at a short hyperaemia
  and gave a k_rec 30-35% low on every test, with and without the personal prior. `fit_vot` now also starts from a
  long hyperaemia and keeps the lower MAP cost (about 80 ms instead of 40). Single-test RMSE of log k_rec over 120
  patients 5.3% to 2.7%, 99th percentile 22.6% to 10.4%, patients with a mean bias over 5% 8 to 1.
- Skin type crossed with physiology (exp. 23, 20 people per type): single-test error on type VI 7.8% to 2.7%, people
  biased by more than 5% 5 to 2 of 120; with the personal prior 0.64% for every type. On the exp. 21 test patients the
  calibrated error fell from 4.3% to 0.67% (type VI 10.4% to 0.9%).

Latent SDE
- Four times the training data (640 sequences, same model, same validation and test sets): the eigenvalue readout
  goes from 0.47 mean / -0.31 worst over 8 seeds to 0.86 / +0.63, no seed flips its sign, validation ELBO now tracks
  readout quality (0.74), and the top 3 by ELBO give 0.91. The simulated-rate readout stays at 0.67-0.70 (exp. 15).

Code
- `VirtualPatient` is picklable (`LinearMu` instead of a closure), so cohorts run in parallel processes;
  `simulate_training_series(workers=...)`.
- New experiments: exp. 21 (real-time pipeline, alarm settings on training patients), exp. 22 (forecaster on altered
  simulators), exp. 23 (skin type crossed with physiology); exp. 2 and 7 take a priors file; exp. 15 takes a training
  set size.
- Virtual trial and adaptive scheduling rerun (docs/06, section 28): the default monitor reproduces the v0.5 trial
  (100%, 11.5 h, no false alarms); with the shipped priors 100%, 15.3 h, 3 of 40 false-alarm stays. Adaptive
  scheduling with the v0.6 forecaster keeps 10.6 h of lead time instead of 5.8 h, at 11.8 occlusions a day instead of 9.0.
- 84 tests (was 70): tipping shapes, empirical Bayes recovering a plateau, the straight-decline share, the
  per-patient noise level, the repeat test, the alarm timeout, real-time alarm dating, the refresh schedule, the
  shipped priors file.

## 0.5.0: the personal prior everywhere, a better endotyper, firmware hardening

Monitoring pipeline
- `SepRxMonitor` uses the personal VOT prior by default (`personal_prior_after=10`). `fit_series` fits a patient's
  tests the same way for training and analysis, and a test checks that both paths agree.
- Empirical-Bayes priors re-learned on personal-prior fits (exp. 18, same patients as exp. 10): log-loss of
  P(shock within 12 h) 0.175 to 0.156, Brier 0.051 to 0.046, AUROC 0.976 to 0.981, median time-to-shock error 8.5 h to
  8.0 h, median alarm lead time 13.1 h to 14.1 h; one extra false alarm in 30 stable stays (4, inside the budget).
  `docs/results/eb_prior.json` holds the v0.5 priors and switches the personal prior on when loaded.
- Virtual trial rerun with the new defaults (exp. 2): 100% sensitivity, median lead time 11.5 h, no false alarms in
  40 stable stays, median log BF +22.4 / -5.0. Adaptive scheduling rerun (exp. 7): 9.0 occlusions a day instead of 24, sensitivity 95% to 100%.
- Skin tone (exp. 8): k_rec bias stays within 2% for skin types I-VI; with the personal prior the test-to-test
  error per person falls from 1.8-3.5% to 0.3-0.8%.
- Bench analyzer: a session's own cycles give the personal prior (`--no-personal` to switch off).
- Clinician screen: time-to-tipping median shown as "now" once it is past, interval clipped consistently.

ImmunoChip
- `ClassicalEndotyper` now uses L1 logistic regression with C chosen by cross-validated log-loss. Repeated 5-fold CV
  on 1000 synthetic patients: balanced accuracy 0.884 to 0.897 (all features), 0.890 to 0.907 (ferritin and TNF).
  Design space rerun (exp. 4): conclusions unchanged, MALS-plus-immunoparalysis sets at 0% in 34 of 36 points.
- Deep endotype model: optional wide-and-deep head (`EndotypeNet(wide=True)`, `init_wide` from a logistic
  regression); exp. 5 is now seeded (two runs of the same code used to differ by 0.07) and run for three seeds: wide and deep
  0.907 ± 0.006 balanced accuracy against 0.840 ± 0.057 for the plain deep model; the ferritin + TNF classifier
  (0.926 ± 0.016) stays the device model.

Latent SDE
- Structured drift with free bits, 16 seeds: single seeds can still fail with either readout (eigenvalue: 2 of 16
  with the wrong sign; simulated rate: 1 of 16 near zero), but the rank average of the 3 best by validation ELBO is
  stable at 0.86 (eigenvalue) and 0.77 (simulated rate); pooled with the free model, 0.75-0.78 (exp. 15, 15b).

PhysioNet: what did not help (docs/06, section 22)
- 34 engineered clinical features, deeper trees, class weights (exp. 17), training on the utility itself (exp. 19)
  and a GRU sequence model with its ensemble (exp. 20) all end at 0.45-0.46 out-of-fold. The v0.4 model stays.

Firmware
- Boot zero of the pressure sensor averages only plausible readings and refuses to start with fewer than 15 of 20.
- ADS1256 conversions that time out are left out of the frame average; a frame with too few good conversions is sent
  as zeros, which the PC side records as a gap (tested).
- Watchdog set-up for both ESP-IDF 5 (Arduino-ESP32 core 3.x) and ESP-IDF 4 (core 2.x); printf arguments cast to
  their formats.
- CI compiles `main.cpp` and the NIRS driver against stub headers with `-Wall -Wextra -Wformat=2 -Werror`.

Code
- ruff in CI; frozen config dataclasses (priors, assay and model configs) so a shared default cannot be changed by
  accident; unused imports and variables removed; SimCLR loss detached before logging.
- 70 tests (was 64), including the demo command and loading priors from a file.

## 0.4.0: fixing the weak spots

- VOT fit: the 95% interval covered the true rate only 80-86% of the time. The cause was bias along the
  (S_a, q0, h) likelihood ridge, because the population prior on S_a does not match each patient and device. New
  `patient_prior` fits the patient's first ten tests jointly (shared S_a and tau_h) and returns a personal prior.
  On held-out virtual patients the error of log k_rec drops from 3.6% to 0.7% and the 95% interval covers 0.95
  (exp. 13). `SepRxMonitor(personal_prior_after=10)` switches to it and replays the first tests; in the virtual trial
  the median log Bayes factor under H_dyn rises from 19.6 to 22.4 with no change in false alarms (exp. 14).
- PhysioNet model: early stopping used a random split of rows, so hours of the same patient leaked into validation and
  training never stopped (600 rounds). Validation is now a set of whole patients, plus charting-frequency features and
  cross-fitting. Test utility improves in all six scenarios, most across hospitals: A to B 0.199 to 0.291 (clinical)
  and 0.297 to 0.375 (all features), B to A 0.272 to 0.301 and 0.328 to 0.359, within 0.394 to 0.404 and 0.453 to
  0.459 (exp. 16). Matching the alert rate across hospitals was tried and is worse; it is reported, not used.
- Latent SDE: the largest-eigenvalue readout is not identifiable; over 8 seeds its correlation with k_rec ranged
  from -0.83 to +0.80, so earlier one- and two-seed results were lucky. New `LatentSDE.simulated_rate` measures the
  recovery of the decoded signal when the learned prior is run forward: positive on all 8 seeds, Spearman 0.76 for the
  top three seeds by validation ELBO (exp. 15). Trained models are cached in `benchmarks/.cache`.
- Tests for the personal prior and the monitor switch.

## 0.3.0: calibration fixes, English docs

### ML fixes

- PhysioNet early warning model: the utility threshold is now picked on out-of-fold predictions (GroupKFold by patient)
  instead of in-sample predictions. Before, train utility was 0.72 against 0.38 on test, i.e. the threshold was tuned
  on an over-fitted score. Now train and test agree (0.390 vs 0.394 for the within-hospital clinical model) and the
  test utility went up slightly. The model also uses early stopping now.
- Deep endotype model: its softmax was overconfident (ECE 0.068), so the APS sets were large (1.51) and 13% of
  patients got a discordant MALS-or-immunoparalysis set. New `seprx/conformal/calibration.py` with temperature
  scaling, ECE and a `TemperatureConformal` wrapper (temperature, then class-conditional LAC). Same coverage, set
  size 1.12, discordant 0%, ECE 0.046. Accuracy and AUROC do not change because the argmax does not change.
- VOT fit: optional parametric bootstrap SE, `fit_vot(rec, se="bootstrap", n_boot=30)`. In experiment 13 (120 records) 95% interval
  coverage goes from 0.80 to 0.85 and 68% coverage from 0.59 to 0.61. Better, not yet nominal. About 2 s per fit;
  Laplace stays the default.
- Latent SDE: `free_bits_w` against posterior collapse of the cycle latent. With the free drift the readout works on
  both seeds (Spearman 0.56 and 0.79, was 0.07 and 0.69); the structured drift still collapses. Only 2 seeds so far.

### Docs and code style

- All docs translated to English: README, docs 00-09, hardware and firmware READMEs, wiring notes, poster.
- Plainer wording, no decorative separators in the code, no long dashes or arrows in comments, fewer comments where
  the code already says it.
- The bench docs mention the option of two XGZP6847A sensors (control through the ADS1256, safety on its own
  comparator).

### Tests

- `tests/test_calibration.py`: temperature recovery, ECE edge cases, coverage of `TemperatureConformal`, bootstrap SE
  not below Laplace.

## 0.2.0: accuracy and efficiency

Before/after comparison on fixed seeds: `python benchmarks/bench.py <tag>` writes `benchmarks/results_<tag>.json`.

### Real data (new)

- `seprx.data.physionet2019`: downloads the open PhysioNet/CinC 2019 data set (40,336 patients, CC BY 4.0) from the
  official S3 bucket with an MD5 check of every file and persistent HTTPS sessions (the 1.5-5 s TLS handshake was the
  bottleneck), then builds parquet files.
- `seprx.data.sepsis_features`: 207 strictly causal hourly features (including critical slowing down) and a
  vectorised version of the official Challenge 2019 utility (matches the reference loop to 1e-12).
- Experiments 12, 12b, 12c: passive trends do not work (AUROC 0.52). The significant AUPRC gain from 0.108 to 0.183
  from "dynamics" features turned out to be a charting artefact (HR-MAP correlation on forward-filled series).
  Correctly computed indicators add +0.003 to +0.009. An honest negative result that supports active probing.
- Found and removed three look-ahead leaks (symmetric smoothing, interpolation, filling with the whole-stay mean) and
  added a causality test.

### Accuracy

- VOT fit: MAP instead of least squares. Weak population priors on the poorly identified `S_a` and `tau_h`, noise
  estimated from the baseline first (one pass). log k_rec error: RMSE 4.8% to 4.1%, bias -0.6% to 0.0%. Multi-start
  was tried and rejected (RMSE 6.5%).
- Empirical Bayes for the tipping forecast and the CUSUM (`seprx/ews/empirical_bayes.py`, experiment 10): fold to
  shock delay (2.5 h), prior on (a, b), sigma_phys, the no-tipping model, baseline s_w. Hyperparameters by
  cross-validation (tuning on the same data over-fitted, log-loss 0.27). A separate narrow model for the time to shock.
  Result: time-to-shock error 14.9 to 8.5 h, conformal interval 52.7 to 32.6 h at the same coverage, alarm lead time
  10.1 to 13.1 h, log-loss 0.177 to 0.175. CLI: `--priors docs/results/eb_prior.json`.
- Endotype conformal sets: class-conditional LAC instead of APS. Smaller sets with the same guarantee, discordant
  rate 3.7% to 0% on synthetic data.
- TNF kinetics: exact solution (error below 1e-11; the Euler scheme was off by 0.6-1.5% in the first 30 min).
- Tried and not adopted (no gain): matched-filter TNF amplitude, splines and gradient boosting instead of logistic
  regression. The classifier is at the information ceiling of the synthetic data.

### Speed

- Brook-Evans vectorised and cached; the posterior over the t_c grid uses batched 2x2 algebra (about 200x faster);
  the VOT model no longer interpolates from a fine grid; the consistency bootstrap uses `lfilter` and batched
  SVD/eig; sliding windows via `sliding_window_view` (passive indicators, MIMIC).
- `SepRxMonitor.ingest_fit`: several monitors can share one set of fits.

### Other

- Structured latent SDE (A(w) plus a correction): more stable across seeds, but not identifiable because q(w)
  collapses. A negative result, with the `free_bits_w` option for the next step.
- Equivalence tests for the new implementations: `tests/test_speed_accuracy.py`, `tests/test_realdata_pipeline.py`.
- Package version 0.2.0.
