# Changelog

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
