# Changelog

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
