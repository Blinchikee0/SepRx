# 06. Results of the computational experiments

Every experiment can be reproduced with the scripts in `experiments/` (fixed seeds). Raw numbers are in
`docs/results/*.json`. Sections 15, 19, 22 and 30 (PhysioNet) and 31 (published measurements) use real data; all other
results come from the simulator. They test
the logic and the methods, not clinical performance. The sections are in the order the work was done; the table below
gives the current numbers.

## Current numbers at a glance (v0.7.0)

| What | Number | Section |
|---|---|---|
| Recovery-rate error / 95% interval coverage, personal prior (population prior: 2.6%, 3.6% before the v0.6 fit fix) | 0.7% / 0.95 | 18, 25 |
| Virtual trial: sensitivity, median lead time, false alarms in 40 stable stays; default / shipped v0.6.1 priors | 100%, 11.5 h, 0 / 100%, 13.5 h, 0 | 2, 28, 29 |
| Bayes factor, median log BF under H_dyn / H_level | +22.4 / -5.0 | 2 |
| P(shock within 12 h), scored in real time: log-loss, AUROC | 0.094, 0.989 (v0.6.0: 0.088, 0.988; v0.5: 0.157, 0.981) | 23, 29 |
| Median time-to-shock error; 80% interval width and coverage on three cohorts | 3.0-4.0 h; 23-24 h, 0.74-0.82 (v0.6.0: 2.4-2.7 h, 12-13 h, 0.37-0.74; v0.5: 8-10 h, 33 h) | 23, 29 |
| Alarm, settings chosen on training patients: sensitivity, median lead time, false-alarm stays (test / fresh cohort) | 100%, 10.9 / 9.5 h, 0 of 30 / 1 of 60 (v0.6.0: 3 of 30 / 6 of 60) | 24, 29 |
| Recovery-rate error shown in real time, tests 3-5 / from test 6 | 1.0-1.3% / 0.7-0.9% (v0.5: 2-4% until test 10) | 24 |
| Occlusions per day with adaptive scheduling, sensitivity, median lead time; default / shipped v0.6.1 priors | 9.0, 100%, 5.8 h / 11.4, 100%, 9.5 h (instead of 24 a day) | 7, 28, 29 |
| k_rec across skin types I-VI: bias for one person per type; single-test error on type VI over 20 physiologies | within 2%; 2.7% (v0.5 fit: 7.8%) | 8, 25 |
| Endotype, ferritin + TNF classifier: balanced accuracy, AUROC, discordant sets | 0.926, 0.983, 0.2% | 5 |
| TNF sensor needed for a 30 min assay | K_d of 10 pM or better | 4 |
| Neural SDE readout of k_rec without labels (Spearman, top 3 seeds by validation ELBO): 160 / 640 training sequences | 0.77-0.86 / 0.91 (eigenvalue; no seed below +0.63) | 20, 27 |
| PhysioNet, passive slowing-down trends 6 h before onset: matched AUROC of 8 indicators | 0.478-0.524, all 90% intervals inside 0.45-0.55 | 30 |
| Published occlusion tests, recovery slope in sepsis against healthy volunteers (4 studies) | Hedges g -1.89 (95% CI -3.27 to -0.52) | 31 |
| PhysioNet early warning utility, within / A to B / B to A | 0.46 / 0.38 / 0.36 | 19, 22 |
| Firmware scenarios in the host simulator | 10 of 10 | 10 |

## 1. Active vs passive (`exp01_passive_vs_active.py`)

![exp01](figures/exp01_passive_vs_active.png)

- Precision (CRLB): one 2 min probe (A = 15 points) is worth about an hour of passive recording, and 6 h of passive
  recording is better still, if the system is stationary, which it is not near tipping. At a fixed noise intensity
  the advantage of one probe shrinks from 1.5x to 1.05x as tipping approaches.
- Robustness (120 repeats, lambda = -0.02 1/s), bias of each estimator:

| Scenario | AR(1) OLS | gamma(2)/gamma(1) | Active probe |
|---|---|---|---|
| ideal | +207% | +5% | -1% |
| non-stationary D | +110% | +12% | 0% |
| coloured noise | +120% | -96% | +1% |
| lambda drifting in the window | +467% | +97% | +14% |

Active probing wins by being unbiased, not by being more precise. Coloured noise makes the passive estimate look
falsely "critically slowed", which is a direct route to false alarms in passive systems.

## 2. Virtual Phase 3 (`exp02_lead_time_and_hypothesis.py`, 40 patients per arm)

![exp02](figures/exp02_lead_time_hypothesis.png)

Rerun with the v0.4 monitor (personal prior by default, default priors). The v0.1 numbers are in brackets.

| Metric | Value |
|---|---|
| Sensitivity (alarm before shock) | 100% (100%) |
| Lead time, median (IQR) | 11.5 h, 8.1-18.2 (11.3 h, 8.9-16.9) |
| False alarms in stable patients | 0 of 40 stays (5% of stays, 0.017 per patient-day) |
| Valid tests after QC | 93% (95%) |
| log BF (square root vs linear), H_dyn / H_level | +22.4 / -5.0 (+19.5 / -5.1), medians |
| Threshold log BF > 5: power / false positives | 100% / 10% (100% / 10%) |

The alarm also fires under H_level (as a plain biomarker, 18 h lead time). What separates the hypotheses is the shape
of the trajectory, i.e. the Bayes factor.

## 3. Alarm budget (`seprx.ews.cusum`)

| P(false alarm within 7 days) | h | ARL0 (tests) | ARL at 1 sigma shift | 2 sigma |
|---|---|---|---|---|
| 5% | 6.20 | 3124 | 12.8 | 4.8 |
| 10% | 5.50 | 1536 | 11.4 | 4.3 |
| 20% (default) | 4.77 | 734 | 9.9 | 3.9 |
| 50% | 3.68 | 241 | 7.8 | 3.1 |

## 4. ImmunoChip design space (`exp04_endotype_design_space.py`)

![exp04](figures/exp04_endotype_design_space.png)

Requirement: K_d of 10 pM or less at 30 min incubation, or 100 pM or less at 60 min (AUROC 0.97 or more from ferritin
and TNF). A typical aptamer (1 nM) at 30 min gives AUROC 0.80. Details in [03_immunochip.md](03_immunochip.md).

## 5. Deep endotyping (`exp05_deep_endotype.py`)

Test split of 154 synthetic patients, alpha = 0.1. v0.5: the run is seeded (the SimCLR image pool used to be drawn
from an unseeded generator, so two runs of the same code gave 0.83 and 0.90 for the deep model) and repeated for three
seeds, each with its own cohort. Mean and spread over the seeds (`docs/results/exp05_three_seeds.json`):

| Model | Bal. acc. | AUROC | Coverage | Set size | Discordant | ECE |
|---|---|---|---|---|---|---|
| Classical, all features (L1, C by CV) | 0.894 ± 0.017 | 0.977 | 0.92 | 1.10 | 0.6% | 0.037 |
| Classical, ferritin + TNF (L1, C by CV) | 0.926 ± 0.016 | 0.983 | 0.93 | 1.07 | 0.2% | - |
| Deep, raw softmax, APS | 0.840 ± 0.057 | 0.971 | 0.97 | 1.50 | 17.5% | 0.073 |
| Deep, temperature scaled, LAC | 0.840 ± 0.057 | 0.971 | 0.93 | 1.23 | 2.2% | 0.071 |
| Mean of calibrated deep and classical, LAC | 0.904 ± 0.013 | 0.979 | 0.93 | 1.11 | 0.4% | 0.066 |
| Wide and deep, temperature scaled, LAC (v0.5) | 0.907 ± 0.006 | 0.981 | 0.93 | 1.09 | 0.9% | 0.042 |

The plain deep model is both weaker and unstable: its balanced accuracy moves by ±0.06 between seeds. Temperature
scaling fixes most of its calibration, but not its accuracy. The wide-and-deep version starts from the logistic
regression on ferritin and TNF and lets the image branch learn only a correction. It is seven points more accurate
and ten times more stable, and it is the best deep variant. It still does not beat the plain ferritin + TNF
classifier, so the classical model stays the one to use on the device. See [05_ml.md](05_ml.md).

## 6. Latent neural SDE (`exp06_latent_sde.py`)

![exp06](figures/exp06_latent_sde.png)

Without labels, lambda_1 along the posterior trajectory after release has Spearman 0.76 with the true k_rec. At the
resting point it is -0.32. Particle filter: StO2 reconstruction RMSE 0.14 points. This was a single seed; section 20
shows the eigenvalue readout is not stable across seeds and replaces it.

## 7. Adaptive probing (`exp07_adaptive_probing.py`, 20 + 20 patients)

| Mode | Occlusions/day (stable) | Sensitivity | Median lead time | False alarms |
|---|---|---|---|---|
| Every hour | 24.3 (24.3) | 100% | 10.0 h | 0% |
| Adaptive (EIG) | 9.0 (7.3) | 100% | 6.3 h | 0% |

Rerun in v0.5 with the personal prior on by default. Before (v0.1): hourly 10.7 h lead time; adaptive 9.2 occlusions a
day with 95% sensitivity. With the more precise fits the adaptive schedule no longer misses a patient. v0.6 rerun:
adaptive 9.0 a day with 5.8 h lead time (default priors), or 11.8 a day with 10.6 h with the v0.6 forecaster
(section 28).

## 8. Skin tone (`exp08_skin_tone.py`)

One virtual person per skin type, 40 tests each (rerun in v0.4 with the current fit; the personal prior comes from
10 earlier tests of the same person):

| Skin type | StO2 bias (points) | k_rec bias (sd), population prior | k_rec bias (sd), personal prior |
|---|---|---|---|
| I | 0.0 | +1.2% (2.3%) | +1.4% (0.4%) |
| II | -0.4 | +1.1% (2.0%) | +1.0% (0.5%) |
| III | -0.8 | +1.6% (1.8%) | +1.0% (0.5%) |
| IV | -1.5 | +0.6% (3.1%) | -1.8% (0.8%) |
| V | -2.6 | -1.5% (3.4%) | +1.9% (0.3%) |
| VI | -4.0 | -1.7% (3.5%) | +1.6% (0.4%) |

The absolute StO2 drifts down with darker skin, by up to 4 points. The recovery rate stays within 2% for every skin
type with no trend, and with the personal prior the test-to-test error of a person falls five to eight times. The
remaining 1-2% is a fixed offset per person, not per skin type. (Model with homogeneous melanin absorption.)

## 9. Loop demo (`python -m seprx demo --out demo.png`)

![demo](figures/demo_screen.png)

A patient drifting towards the fold, v0.6 monitor with the shipped priors (section 24,
`--priors docs/results/eb_prior.json`): alarm at hour 18, shock at hour 28 (10 h lead time). The screen also shows the
calibration status. The endotype is MALS (0.92) and the 90% conformal set contains only MALS. When the set contains both MALS and
immunoparalysis the screen says "DISCORDANT, do not use for drug choice" instead (tested in
`test_report_flags_mals_plus_immunoparalysis_as_discordant`).

## 10. Firmware (`firmware/bench_esp32/host_sim`)

10 of 10 scenarios pass: normal cycle (SBP 120, estimate 119.1, occlusion exactly 60.0 s), STOP during the hold, leak,
faulty hardware window, rest interval, rest and count after an aborted cycle, 24 cycles a day, SBP above the limit, 555
window too short, and a sweep of SBP 95-185 and HR 55-120 (SBP error -4.1 to -0.5 mmHg).

Two safety faults were found and fixed in v0.7.0. Before the fix, a cycle stopped in the middle of an occlusion did not
start the 10 min rest and was not counted, so the arm could be occluded again 30 s later. And the daily counter was
never cleared, so the device refused to work after 24 cycles until it was restarted. Cycles are now counted over a
sliding 24 h, aborted ones included.

## 11. Are the time-to-tipping intervals honest? (`exp09_calibrated_time_to_tip.py`)

Calibration and test cohorts of 40 patients each (about 250 evaluation times each, 3-24 h before shock):

| Interval | Nominal | Actual coverage | Median width |
|---|---|---|---|
| Bayesian 10-90% | 80% | 68.5% (under-covers: the model describes the fold, the event is observed shock) | 47.5 h |
| plus CQR correction (+2.8 h) | 80% | 86.6% | 53.1 h |

Median error of the point forecast is 18.6 h. So the clinician screen should show the probability of tipping within
6/12/24 h and the conformal interval, not "tipping in N hours". The correction is built into
`SepRxMonitor(ttt_cqr_margin_h=2.8)` and has to be re-estimated on local calibration data.

## 12. Measurement physics (`fig_how_it_works.py`)

![how](figures/how_it_works.png)

Diffusion theory (semi-infinite medium, mu_a = 0.2 1/cm, mu_s' = 8 1/cm): DPF about 4.8 (15 mm) and 5.1 (30 mm). Share
of the sensitivity in the top 5 mm (skin and fat): 73% for the 15 mm detector, 52% for 30 mm, 34% for the SRS
difference. That is the quantitative reason for the two distances in the report.

# v0.2: accuracy and efficiency

## 13. VOT fit: MAP vs least squares (200 identical records, skin types I-VI)

| Variant | RMSE of log k_rec | Bias | 95% CI coverage | 68% CI coverage | Time |
|---|---|---|---|---|---|
| v0.1: least squares, one start | 4.79% | -0.57% | 0.875 | - | 79 ms* |
| multi-start (rejected) | 6.52% | +1.21% | 0.850 | - | 578 ms* |
| v0.2: MAP with weak priors, one pass, Laplace SE | 4.08% | +0.04% | 0.890 | - | 77 ms* (18 ms on an idle machine) |

\* timed while other experiments were running.

The 95% interval under-covers because the likelihood has a curved ridge. Experiment 13
(`exp13_vot_uncertainty.py`, 120 clean records, different seeds from the table above) compares the two SE options:

| SE | 68% interval coverage | 95% interval coverage | Median abs(z) (0.67 if calibrated) | Time per fit |
|---|---|---|---|---|
| Laplace (default) | 0.59 | 0.80 | 0.80 | ~20-80 ms |
| parametric bootstrap, 30 replicates (v0.3) | 0.61 | 0.85 | 0.80 | ~2 s |

The bootstrap helps, mostly in the tails, but does not reach nominal coverage. The remaining error is bias rather than
spread, so a wider SE alone will not fix it. Section 18 finds the source of the bias and fixes it.

## 14. Empirical Bayes for the forecast and the CUSUM (`exp10_empirical_bayes.py`)

Training: 60 + 60 virtual patients (seed 1001). Test: an independent 30 + 30 (seed 21), with the same fits for every
variant. Time-to-shock intervals are conformalised with cross-validated CQR over patients (nominal 80%).

| Variant | Log-loss P(12 h) | AUROC | Median time error | Conformal width | Coverage | Lead time | False alarms/day |
|---|---|---|---|---|---|---|---|
| v0.1 hand-set priors | 0.177 | 0.978 | 14.9 h | 52.7 h | 0.81 | 10.1 h | 0 |
| EB, p_no_tip tuned on the same data | 0.272 | 0.959 | 8.5 h | 32.6 h | 0.81 | 13.1 h | 0.033 |
| EB, cross-validated (kappa = 5, p = 0.2) | 0.175 | 0.976 | 17.1 h | 55.5 h | 0.81 | 13.1 h | 0.033 |
| v0.2: EB combined | 0.175 | 0.976 | 8.5 h | 32.6 h | 0.81 | 13.1 h | 0.033 |

What was learned: the delay from the fold to observed shock is 2.5 h, and the within-patient spread of the baseline is
s_w = 0.074 (the hand-set value was 0.12, so the CUSUM was too cautious). Tuning hyperparameters on the same data that
gives the estimates over-fits (log-loss 0.27), so cross-validation is required. Narrow priors are better for the time
to shock and tempered priors for the probability, so v0.2 uses both models, each output calibrated separately. The
false alarm budget holds: 3 of 30 stable stays (10%, under the 20% budget).

## 15. Real data: PhysioNet/CinC Challenge 2019 (`exp12_physionet2019.py`)

40,336 ICU stays from two hospitals (A: 20,336, B: 20,000), 1,552,210 hours, 2,932 sepsis cases (Sepsis-3).
Open data, CC BY 4.0, downloaded from the official PhysioNet S3 bucket with an MD5 check of all 40,336 files (0
errors). Citation: Reyna MA et al., Crit Care Med 48(2):210-217 (2020); doi:10.13026/v64v-d857.

### Q1. Passive slowing down trends: replaced by section 30

The first version of this analysis (v0.2 to v0.6.1) reported a best AUROC of 0.52. It had an error: a control patient whose
stay was shorter than the drawn reference time was read at the end of the stay, just before discharge. It also had no
confidence intervals, no correction for the number of indicators and no positive control. Section 30 repeats the question
with controls matched by hour and hospital. The answer is the same, and now it can be checked.

### Q2-Q3. Early warning models: the apparent gain from "dynamics" is a charting artefact

Gradient boosting with 207 causal features. Since v0.3 the utility threshold is picked on out-of-fold predictions
(GroupKFold by patient on the training set), so the training estimate of utility is honest:

| Scenario | Features | AUROC | AUPRC | Utility (test) | Utility (OOF, train) |
|---|---|---|---|---|---|
| within (70/30 by patient) | clinical | 0.836 | 0.108 | 0.394 | 0.390 |
| | clinical + CSD (forward-filled) | 0.857 | 0.201 | 0.453 | 0.431 |
| hospital A to B | clinical | 0.724 | 0.057 | 0.199 | 0.404 |
| | clinical + CSD (forward-filled) | 0.772 | 0.091 | 0.297 | 0.443 |
| hospital B to A | clinical | 0.758 | 0.081 | 0.272 | 0.361 |
| | clinical + CSD (forward-filled) | 0.781 | 0.115 | 0.328 | 0.405 |

Within one hospital the fix does what it should. With the v0.2 in-sample threshold the clinical model had a training
utility of 0.72 and 0.380 on test. The out-of-fold threshold gives 0.390 on train and 0.394 on test, so the gap is
gone and the test score is slightly higher.

Across hospitals it got worse, and that is worth saying plainly. v0.2 scored 0.254 (A to B) and 0.303 (B to A) for
the clinical model; now it is 0.199 and 0.272, and the AUROC also dropped a little (0.749 to 0.724 for A to B). Two
things changed at once: the model now runs 600 boosting rounds instead of 300 (early stopping never triggered), which
fits the source hospital more closely, and the threshold is now tuned honestly on the source hospital, whose
probability scale does not carry over to the other one. The out-of-fold utility on the source hospital (0.36-0.44)
against 0.20-0.33 on the target shows the size of that shift. The ranking of the feature sets, and the charting
artefact below, are the same in all six scenarios. Section 19 traces the drop to an early-stopping bug and fixes it.

The gain is statistically significant (patient bootstrap, `exp12b`: delta AUPRC +0.093 [0.078, 0.107], delta utility
+0.065 [0.052, 0.079]), but the ablation and a control experiment show it is not physiology (`exp12b`, `exp12c`, one
split):

| Added to the clinical features | AUPRC | Utility |
|---|---|---|
| nothing (clinical only) | 0.115 | 0.379 |
| variance / AR(1) / gamma2/gamma1 / 12 h changes (each on its own) | 0.118-0.124 | 0.373-0.377 |
| HR-MAP correlation on forward-filled series | 0.204 | 0.437 |
| charting frequency (number of measurements in 6/12/24 h) | 0.119 | 0.381 |
| charting frequency + correlation (forward-filled) | 0.202 | 0.441 |
| HR-MAP correlation on measured hours only | 0.120 | 0.380 |
| charting frequency + correlation on measured hours | 0.117 | 0.377 |

Almost all of the gain comes from one pair of features: the HR-MAP correlation computed on forward-filled series.
Where blood pressure was not measured the series is constant, so the feature encodes the joint timing of charting
(when HR and MAP are entered, and whether together), not cardiovascular coupling. The same correlation on the hours
that were actually measured adds nothing, and a plain count of measurements does not capture this pattern.
Physiologically meaningful slowing down indicators add only +0.003 to +0.009 AUPRC.

Bottom line on real data: hourly ICU charting carries no robust critical slowing down signal, neither as trends (Q1)
nor inside a strong model. That supports the main claim of SEPSIS-λ: measuring resilience needs an active,
standardised probe, not passive hourly data. Methods lesson: "dynamics" features on forward-filled series must be
checked against the charting pattern.

For scale: a utility of about 0.39 is in the range of the best Challenge 2019 teams (about 0.36 on their hidden test
set; the data sets are not identical). The features are strictly causal (test `test_features_are_causal`). Three
look-ahead leaks in the first version of the pipeline were found and removed.

## 16. Structured latent neural SDE (`exp11_structured_sde.py`), a negative result

Same data, epochs and seeds. Spearman of the readout rate with the true k_rec on held-out cycles (k_rec labels are
never used):

| Variant | Readout along the path after release (seeds 0 / 1) | Eigenvalues of A(w) |
|---|---|---|
| free MLP drift | 0.07 / 0.69, unstable | - |
| A(w) with a skew-symmetric part + NN correction | 0.49 / 0.73 (mean 0.61) | 0.35 / 0.35 |
| A(w) diagonal + NN correction | 0.34 / 0.35 | 0.35 / 0.35 |
| A(w) purely linear (no correction) | 0.35 / 0.35 | 0.35 / -0.05; clearly worse fit (-ELBO -103 to -115 vs -170 to -190) |
| free MLP drift + free bits on w (v0.3) | 0.56 / 0.79 (mean 0.67) | - |
| A(w) diagonal + NN correction + free bits (v0.3) | -0.31 / 0.66 | 0.35 / 0.36 |

The same value of 0.353 across different architectures points to posterior collapse of the cycle latent w: the KL
penalty pushes q(w) onto the prior and A(w) barely depends on the data. Structure reduces the spread across seeds but
does not on its own make the rate identifiable.

With free bits the free model gave 0.56 and 0.79 on two seeds, which looked like a fix. Section 20 shows, with 8
seeds, that this was luck: the eigenvalue readout itself is not identifiable, and the sign of its correlation with
k_rec changes from seed to seed. Section 20 also gives the readout that does work.

## 17. Benchmark v0.1 to v0.2 (`benchmarks/bench.py`, same seeds)

| Speed | v0.1 | v0.2 | Speed-up |
|---|---|---|---|
| monitor, one test (with consistency check) | 0.365 s | 0.046 s | 7.9x |
| forecast posterior (40 tests) | 59 ms | 0.31 ms | 190x |
| EIG for adaptive scheduling | 126 ms | 1.6 ms | 77x |
| CUSUM calibration | 1.97 s | 0.08 s | 24x |
| VOT fit | 93 ms | 33 ms | 2.8x |
| cohort of 200 immune samples | 1.21 s | 0.25 s | 4.8x |
| MIMIC pipeline, 40 stays | 3.25 s | 1.57 s | 2.1x |

| Accuracy | v0.1 | v0.2 |
|---|---|---|
| VOT: RMSE of log k_rec / bias | 4.72% / -0.61% | 4.06% / -0.02% |
| VOT: 95% CI coverage | 0.880 | 0.893 |
| Forecast: Brier / log-loss of P(shock within 12 h) | 0.054 / 0.182 | 0.051 / 0.175 (empirical Bayes) |
| Forecast: AUROC | 0.979 | 0.976 |
| Alarm lead time (median) / false alarms per day | 10.1 h / 0 | 13.1 h / 0.033 (within budget) |
| Endotype: AUROC | 0.978 | 0.978 (ceiling of the synthetic data) |
| Endotype: conformal set size / discordant rate | 1.36 / 6.9% | 1.16 / 2.7% |

In the v0.2 column the benchmark uses only the tempered forecast model. The combined scheme with a separate timing
model (exp. 10) also brings the median time-to-shock error from 14.9 to 8.5 h and the conformal width from 52.7 to
32.6 h.

# v0.4: fixing the weak spots

## 18. Personal prior for the recovery-rate fit (`exp13_vot_uncertainty.py`, `exp14_personal_prior_monitor.py`)

Why the intervals in section 13 under-covered. Over 300 records the standardised error of log k_rec had mean +0.84
and sd 1.26, and it correlated with the fitted tau_h (+0.95) and S_a (-0.94). So the fit was biased along the
(S_a, q0, h) ridge, not just noisy. The population prior centres S_a at 0.95, but the arterial saturation as the NIRS
chain reports it is a property of the device and the patient's skin (melanin shifts it), so a fixed prior pulls every
patient a bit in their own direction. Widening the interval cannot fix that.

The fix uses something the device has anyway: the same patient is measured many times. `patient_prior` fits the
patient's first ten tests jointly, with S_a and tau_h shared and m, q0, h free per test, and returns a personal prior
(joint SE x 1.5, floored at 0.003 for S_a and 0.07 for log tau_h). Later tests are fitted with it. The settings were
chosen on one set of virtual patients (seed 7) and checked on a different one (seed 2026): 60 patients with random
physiology and skin type, some of them septic and drifting, 10 later tests each.

| Fit of a later test | RMSE of log k_rec | Bias | 68% interval coverage | 95% interval coverage |
|---|---|---|---|---|
| population prior (as before) | 3.6% | -0.1% | 0.60 | 0.86 |
| personal prior from the first 10 tests | 0.7% | +0.3% | 0.70 | 0.95 |
| v0.6 rerun (second start in the fit, section 25): population prior | 2.6% | +0.4% | 0.61 | 0.88 |
| v0.6 rerun: personal prior | 0.7% | +0.3% | 0.70 | 0.95 |

The error drops five-fold and the intervals reach their nominal coverage. With the v0.6 fit the population-prior
error is lower (2.6%), and the personal prior gives the same 0.7%.

Does it help the whole monitor? Experiment 14 runs the same virtual trial as section 2 (40 + 40 + 40 patients, the
same records for both monitors). `SepRxMonitor(personal_prior_after=10)` refits the first ten valid tests with the
personal prior and replays them, so the CUSUM baseline and the forecast see one consistent series.

| Monitor | RMSE of log k_rec | Sensitivity | Median lead time | False alarms | Median log BF (H_dyn / H_level) | Power / false positives at log BF > 5 |
|---|---|---|---|---|---|---|
| population prior | 4.2% | 100% | 11.3 h | 0 | +19.6 / -5.1 | 100% / 10% |
| personal prior | 1.2% | 100% | 11.5 h | 0 | +22.4 / -5.0 | 100% / 10% |

The alarm itself barely changes, because the forecast error is dominated by real physiological variation
(sigma_phys), not by the fit. The hypothesis test gets clearly stronger evidence under H_dyn. In a real study the
personal prior matters most for the Bayes factor and for anything that compares tau_rec values directly (Phase 1
agreement, Bland-Altman).

## 19. PhysioNet model: patient-level early stopping (`exp16_physionet_transfer.py`)

The cross-hospital drop in section 15 came from a bug in how early stopping was set up, not from the threshold.
`HistGradientBoostingClassifier(early_stopping=True)` holds out a random 10% of rows. Hours from the same patient land
on both sides, the validation loss keeps falling, and the model ran to its 600-round cap, fitting the training
hospital far too closely. v0.4 passes a validation set of whole patients (`X_val`, `y_val`). Training now stops after
90-250 rounds. Other changes: charting-frequency features added to the full set (causal and predictive, not
physiological, see exp12c), and cross-fitting, where the three out-of-fold models are averaged for the test
prediction.

Test utility (normalised Challenge score), with the threshold picked on out-of-fold predictions of the training
hospital:

| Scenario | Features | v0.3 | v0.4 | AUROC v0.4 | Best possible threshold (uses test labels) |
|---|---|---|---|---|---|
| within, 70/30 by patient | clinical | 0.394 | 0.404 | 0.842 | 0.414 |
| | clinical + CSD (+ charting in v0.4) | 0.453 | 0.459 | 0.861 | 0.466 |
| hospital A to B | clinical | 0.199 | 0.291 | 0.780 | 0.294 |
| | clinical + CSD (+ charting in v0.4) | 0.297 | 0.375 | 0.817 | 0.377 |
| hospital B to A | clinical | 0.272 | 0.301 | 0.767 | 0.316 |
| | clinical + CSD (+ charting in v0.4) | 0.328 | 0.359 | 0.791 | 0.370 |

![PhysioNet models](figures/physionet_models.png)

All six scenarios improve, and the transfer between hospitals improves the most (A to B: +0.09 for the clinical model).
The threshold carried over from the training hospital is now within 0.002-0.015 of the best threshold that could be
found with the test labels, so re-tuning it at a new site would gain little. What is left of the gap between hospitals
is the ranking itself (AUROC 0.78-0.82 against 0.84-0.86 within).

A second idea did not work and is reported anyway: matching the alert rate instead of the probability (flagging the
same share of hours at the new hospital) lowered the cross-site utility to 0.23-0.34. The hospitals differ in how
often patients become septic, so a fixed alert rate is the wrong thing to keep.

## 20. A readout of the latent SDE that survives a change of seed (`exp15_sde_seed_selection.py`)

Eight seeds of the free-drift model with free bits, trained on 160 cycles, validated on 32, tested on 64 (k_rec labels
are used only for the test score). Three label-free readouts per model:

| Readout | Mean Spearman over 8 seeds | Worst seed | Best seed by validation ELBO | Rank average of top 3 by ELBO |
|---|---|---|---|---|
| largest eigenvalue along the path (v0.1-v0.3) | -0.01 | -0.83 | -0.62 | -0.11 |
| eigenvalue of the mode the decoder sees most | -0.47 | -0.62 | -0.59 | -0.57 |
| recovery rate of the simulated, decoded signal (v0.4) | +0.55 | +0.01 | +0.71 | +0.76 |

The old readout is a coin toss in sign. That is why results from one or two seeds (0.76 in exp. 6, 0.56 and 0.79 in
section 16) looked good: they were lucky draws. The simulated rate is positive for every seed, and its quality tracks
the validation ELBO (Spearman 0.69 between the two over seeds), so the usual recipe works: train several seeds, keep the
best three by validation ELBO and average their ranks. That gives 0.76 without ever looking at k_rec.

The same experiment with the structured drift (A(w) with a skew-symmetric part, plus free bits), 16 seeds:

| Readout, structured model | Mean over 16 seeds | Worst seed | Best seed by validation ELBO | Top 3 by ELBO |
|---|---|---|---|---|
| largest eigenvalue | +0.64 | -0.31 (2 of 16 negative) | +0.88 | +0.86 |
| simulated recovery rate | +0.66 | +0.08 (1 of 16 below 0.49) | +0.79 | +0.77 |

The structured model is the better base for both readouts. With 8 seeds the simulated rate looked failure-free (worst
0.49); the next 8 seeds produced one that failed (0.08), and the eigenvalue readout still has the wrong sign in 2 of
16. So no single trained model can be trusted on its own, whichever readout is used. What works is the ensemble:
keep the best three by validation ELBO and average their ranks, which gives 0.86 (eigenvalue) and 0.77 (simulated
rate), with no labels involved.

Pooling all 24 trained models of both variants (`exp15b_sde_pool.py`, no retraining), simulated rate:

| Models kept by validation ELBO | 1 | 3 | 5 | 8 | all 24 |
|---|---|---|---|---|---|
| Spearman of the rank-averaged simulated rate with k_rec | 0.79 | 0.78 | 0.74 | 0.75 | 0.71 |

The recipe: structured drift with free bits, at least 8 seeds, rank average of the 3-8 best by validation ELBO, about
0.75-0.85 depending on the readout. For comparison, the mechanistic MAP fit with the personal prior has an error under
1% in k_rec, so it stays the measurement the device uses; the neural SDE is a research tool whose results are now
reproducible rather than lucky.

## 21. The whole pipeline with personal-prior fits (`exp18_pipeline_v04.py`)

Section 18 showed the personal prior makes single fits five times more accurate. The forecaster and the CUSUM,
though, had their empirical-Bayes priors learned on the old, noisier fits (section 14). Experiment 18 re-learns them on
personal-prior fits and compares the two complete pipelines on the same virtual patients and records as experiment 10
(training 60 + 60, seed 1001; test 30 + 30, seed 21).

| Pipeline | Brier P(shock in 12 h) | Log-loss | AUROC | Median time-to-shock error | CQR interval width / coverage | Median lead time | False alarms per day |
|---|---|---|---|---|---|---|---|
| v0.3: population prior for every fit | 0.0507 | 0.175 | 0.976 | 8.5 h | 32.6 h / 0.81 | 13.1 h | 0.033 |
| v0.4: personal prior after 10 tests, priors re-learned | 0.0462 | 0.156 | 0.981 | 8.0 h | 32.9 h / 0.81 | 14.1 h | 0.044 |

Probabilities are better calibrated and better ranked, the timing error is half an hour smaller and the alarm comes an
hour earlier. The price is one more false alarm in 30 stable stays (4 instead of 3, 13% of stays, still inside the 20%
budget), because the learned within-patient spread of the baseline got tighter (s_w 0.072 to 0.066) and the CUSUM is
correspondingly more sensitive. The v0.3 row reproduces section 14 exactly, which confirms the comparison is like for
like. `SepRxMonitor` now uses the personal prior by default. (v0.6: the priors file now holds the v0.6 priors and
alarm settings of section 24; the v0.5 file is kept as `docs/results/eb_prior_v05.json`.)

## 22. PhysioNet: four attempts to go past 0.46, and why they did not

After the early-stopping fix (section 19) the within-hospital model scores 0.459. Four further ideas were each
selected or rejected on out-of-fold utility of the training patients only, so the test set was not used to choose.

| Attempt | Experiment | Out-of-fold utility (train) | Test utility |
|---|---|---|---|
| v0.4 model (section 19) | exp16 | 0.451 | 0.459 |
| + 34 clinical features: shock index, pulse pressure, BUN/creatinine, worst value so far, deviation from the stay's own mean, change of labs since the first value, SIRS / qSOFA-like / partial SOFA counts | exp17 | 0.443 | not run (rejected) |
| same + deeper trees (63 leaves, learning rate 0.03) | exp17 | 0.450 | not run |
| same + positive class weight 3 | exp17 | 0.448 | not run |
| cost-sensitive training: each hour weighted by how much the utility gains from a correct decision, hours after onset + 3 h dropped | exp19 | 0.451 (0.452 with square-root weights) | 0.460 (3 seeds); across hospitals A to B 0.358, B to A 0.382 (v0.4: 0.375, 0.359) |
| GRU sequence model over the whole stay | exp20 | 0.332 | 0.335 (AUROC 0.79) |
| GRU + boosting ensemble, weight chosen out-of-fold (0.25) | exp20 | 0.456 | 0.460 |

The engineered features are causal (checked by truncating stays) and clinically sensible, but the boosting model
already builds them from the raw and windowed inputs. Training directly on the utility shifts the weights in the
right direction and still does not change the ranking. A small GRU trained on the CPU is much weaker than boosting and
adds nothing in an ensemble. This agrees with the Challenge itself, where boosted trees on engineered features were
among the best entries.

So 0.46 within a hospital is where this data and this family of models stop. Getting more would need different
information, not a different model: for example the continuous waveforms in MIMIC-IV, or, as this project argues, an
active measurement.

# v0.6: forecast shape, real-time scoring, calibration from the third test, the second basin of the fit

## 23. Where the time-to-shock forecast went wrong, and the new tipping model (`exp21_realtime_pipeline.py`)

With the v0.5 priors the median forecast time to shock was late by a roughly constant amount:

| True time to shock | Median signed error of the v0.5 forecast |
|---|---|
| 0-6 h | +0.4 h |
| 6-12 h | +11.0 h |
| 12-18 h | +12.7 h |
| 18-24 h | +8.9 h |

The cause was the shape of the model, not the noise (docs/04, section 16.1): the square-root law holds only close to the
fold, and the patient is on a plateau before the drift starts. The new model adds an onset-to-fold duration D and a
saturation scale S, learned by empirical Bayes from the same training cohort. The fitted shape weights put D at 12-40
h and S at 10-40 h; the pure law keeps 8% and the straight decline a fixed 20% (section 26).

![Forecaster v0.6](figures/forecaster_v06.png)

Everything below is scored in real time (section 24) on the test cohort of exp. 10/18 (30 septic + 30 stable), with
priors and alarm settings fitted or chosen on the training cohort only:

| Monitor | Log-loss P(shock in 12 h) | Brier | AUROC | Median time-to-shock error (signed) | 80% CQR width / coverage | Sensitivity | Median lead time | False-alarm stays | Tests per day |
|---|---|---|---|---|---|---|---|---|---|
| v0.5 priors and settings | 0.157 | 0.046 | 0.981 | 8.0 h (+8.0 h) | 32.9 h / 0.81 | 100% | 15.8 h | 4 of 30 | 23.8 |
| v0.6 priors, v0.5 alarm settings | 0.088 | 0.026 | 0.988 | 2.4 h (+1.3 h) | 14.2 h / 0.81 | 100% | 15.8 h | 4 of 30 | 23.8 |
| **v0.6** (priors, schedule 3/6/10, alarm settings from training) | **0.088** | **0.025** | **0.988** | **2.4 h (+1.3 h)** | **14.2 h / 0.81** | 100% | 12.7 h | 3 of 30 | 23.8 |
| v0.6 with the repeat test before an alarm | 0.087 | 0.025 | 0.988 | 2.3 h (+1.3 h) | 14.0 h / 0.81 | 100% | 12.1 h | 2 of 30 | 24.2 |
| v0.6 without its two guards (section 26) | 0.081 | 0.024 | 0.989 | 2.0 h (+0.9 h) | 12.9 h / 0.80 | 100% | 12.7 h | 3 of 30 | 23.8 |

- The forecast is now right to about 2.4 h over the last day before shock, instead of 8 h late, and the conformal
  interval is 2.3 times narrower at the same coverage. With the CQR margin taken from the training cohort instead of
  cross-conformal on the test cohort, the 80% interval covers only 0.74: a margin estimated on 30 patients is noisy,
  and it should be re-estimated on local data, as the monitor's documentation already says.
- The guards of section 26 (a straight-decline shape and a per-patient noise level) cost a little on data from the
  training simulator (log-loss 0.081 to 0.088, timing error 2.0 h to 2.4 h) and protect against a wrong model.
- The between-test variability the model attributes to physiology falls from 0.078 to 0.053; the rest was misfit.
- The v0.6 alarm settings trade lead time for false alarms (next section). The v0.5 settings with the new forecaster
  keep the 15.8 h lead time and the 4 false-alarm stays.

## 24. The monitor in real time: alarms, calibration schedule, repeat test (`exp21_realtime_pipeline.py`)

Earlier pipeline experiments scored series that had already been refitted with the personal prior, so the forecasts at
hours 8 and 9 had used a prior built from tests 1-10. The monitor and the scoring now work strictly in real time
(docs/04, section 16.2): every number is what the monitor showed when that test came in. On the v0.5 setup the
real-time scoring changes the log-loss by less than 0.001, so the old numbers were not flattered by it.

Alarm settings were chosen on the training cohort (60 + 60 patients, 18 combinations): the longest median lead time
with at most 5% false-alarm stays and at least 95% sensitivity. Part of the grid:

| P(shock in 12 h) threshold | CUSUM budget (7 days) | Repeat test | Sensitivity | Median lead time | False-alarm stays (of 60) |
|---|---|---|---|---|---|
| 0.5 | 0.2 | no (v0.5) | 100% | 14.3 h | 11 |
| 0.5 | 0.2 | yes | 100% | 13.7 h | 4 |
| 0.7 | 0.05 | **no (picked)** | 100% | 13.4 h | 3 |
| 0.7 | 0.05 | yes | 100% | 13.0 h | 3 |

- The v0.5 settings raised a false alarm in 18% of stable training stays: the CUSUM budget allows 20% per 7-day stay.
- The repeat test cuts false alarms where they come from single high tests: with the lenient budget, 11 to 4 of 60
  stays for 0.6 h of lead time and half an extra occlusion a day. With the strict budget the CUSUM already ignores
  most single tests, so on the training cohort the repeat test only cost lead time and the rule did not pick it. On the
  test cohort it would have helped (3 to 2 of 30). It stays an option (`confirm_alarm=True`), off by default, because
  choosing it on the test cohort would be tuning on the test set.
- Calibration schedule: the k_rec shown in real time, by test number (test cohort, all tests that passed QC):

| Personal prior | RMSE, tests 1-2 | Tests 3-5 | Tests 6-9 | Tests 10-12 | Median error, tests 3-9 |
|---|---|---|---|---|---|
| none | 2.8%, 1.8% | 2.4-3.8% | 1.9-3.2% | 3.1-3.4% | 0.9-1.3% |
| after 10 tests (v0.5) | 2.8%, 1.8% | 2.4-3.8% | 1.9-3.2% | 2.4%, 0.8%, 0.9% | 0.9-1.3% |
| at 3, 6 and 10 tests (v0.6) | 2.8%, 1.8% | 1.0-1.3% | 0.7-0.9% | 0.7% | 0.5-0.7% |
| from 3 tests only, frozen | 2.8%, 1.8% | 1.0-1.3% | 1.0-1.2% | 1.0-1.1% | 0.6-0.8% |

  The personal profile now works from the third hour instead of the tenth. Refreshing it at 6 and 10 tests matters:
  a prior frozen after 3 tests stays at about 1%. The rise after test 22 in the figure is the same for every prior:
  those are septic patients within 3 h of shock, where the hyperaemia is gone and a few fits miss (RMSE 5.4% within
  3 h of shock against 1.0% earlier, median 0.5% in both). The effect on the forecast is small (log-loss 0.088 with
  either schedule, 0.096 with no personal prior) because the 5% test-to-test physiological variability, not the 1-3%
  measurement error, dominates the forecaster's noise.

## 25. A second basin in the VOT fit, and skin type crossed with physiology (`exp23_skin_physiology.py`)

The real-time error by test number had a heavy tail: RMSE 4% against a median of 0.5%. It came from one stable patient
of skin type VI whose k_rec was 30-35% low on every test, with and without the personal prior. The fit had stopped in a
second basin of the cost surface (short hyperaemia, high S_a). Started from a long hyperaemia, the same data gave a
lower cost and the true rate (0.0808 against a true 0.0807, instead of 0.0597). On darker skin the observed StO2 scale
is compressed (slope 0.90 here), which is what moves the arterial ceiling and opens that basin.

`fit_vot` now tries that second start as well and keeps the lower MAP cost (twice the time, about 80 ms). This is not
the multi-start that section 13 rejected: that one moved S_a under plain least squares; this one moves tau_h and h under
the MAP objective, where the lower cost is the better answer.

Experiment 8 used one person per skin type. Experiment 23 crosses the six types with 20 people each (random
physiology, stable, no motion, 10 tests for the personal prior, 6 later tests scored):

| Fit | RMSE, all types | RMSE, type VI | People with mean bias over 5% | Worst person, type VI | 99th percentile of the error |
|---|---|---|---|---|---|
| one start, population prior (v0.5) | 4.1% | 7.8% | 5 of 120 (4 of them type VI) | -24% | 17.3% |
| two starts, population prior (v0.6) | 3.0% | 2.7% | 2 of 120 | -5.4% | 11.5% |
| one start, personal prior (v0.5) | 0.64% | 0.66% | 0 | +1.3% | 1.6% |
| two starts, personal prior (v0.6) | 0.64% | 0.66% | 0 | +1.3% | 1.6% |

In this cohort the personal prior already removed the bias, but not in every case: the type VI patient of the exp. 21
test cohort stayed at -32% with the v0.5 personal prior and is at 0.9% with v0.6. On the 60 test patients of exp. 21
the RMSE of k_rec after calibration fell from 4.3% to 0.67% (type VI: 10.4% to 0.9%), and in real time it is
0.7-0.9% from the sixth test on.

## 26. Is the v0.6 forecaster only good on its own simulator? (`exp22_forecaster_robustness.py`)

The shape model was learned from patients of one simulator, the same one that scores it. Experiment 22 gives both
prior sets fresh patients (seed 22, 30 + 30 per variant) from simulators that differ in ways the new shapes could have
latched onto, with the v0.5 alarm rule for every arm so that only the forecaster differs:

| Simulator | Log-loss v0.5 | v0.6 without guards | **v0.6** | AUROC v0.5 / v0.6 | Time-to-shock error v0.5 / v0.6 | 80% interval v0.5 / v0.6 |
|---|---|---|---|---|---|---|
| training configuration | 0.142 | 0.089 | **0.090** | 0.986 / 0.985 | 7.3 / 2.7 h | 26.1 / 11.8 h |
| vascular follower 2x slower | 0.173 | 0.096 | **0.097** | 0.982 / 0.984 | 10.2 / 3.1 h | 33.6 / 16.0 h |
| vascular follower 2x faster | 0.095 | 0.103 | 0.100 | 0.992 / 0.988 | 2.5 / 1.9 h | 12.7 / 10.0 h |
| coupling c = 1.0 | 0.094 | 0.086 | **0.083** | 0.993 / 0.992 | 3.0 / 2.0 h | 15.2 / 10.0 h |
| drift 2x faster | 0.256 | 0.220 | **0.215** | 0.917 / 0.903 | 12.2 / 5.4 h | 38.1 / 28.8 h |
| test-to-test noise doubled | 0.155 | 0.202 | **0.140** | 0.955 / 0.960 | 5.3 / 3.3 h | 25.4 / 17.6 h |
| H_level (no square root at all) | **0.169** | 0.627 | 0.231 | 0.986 / 0.990 | 7.0 / 5.2 h | 13.5 / 13.3 h |

- The timing error is lower with v0.6 in all seven, often by a factor of 2-3, and the intervals are narrower.
- Without the guards the new model was overconfident in the two cases where the data break its assumptions: twice
  the noise and a different mechanism. The per-patient noise level fixes the first (0.202 to 0.140, now better than
  v0.5). The straight-decline shape brings H_level from 0.627 to 0.231; that is still worse than v0.5 in log-loss,
  though better in ranking and timing.
- How much prior to keep on the straight decline is a judgment call between the two hypotheses:

| Share of the prior on the straight decline | 0.045 (training picks only) | 0.1 | **0.2 (shipped)** | 0.3 |
|---|---|---|---|---|
| Log-loss, training configuration | 0.088 | 0.089 | 0.090 | 0.092 |
| Log-loss, H_level | 0.297 | 0.263 | 0.231 | 0.210 |

  The first column comes from the development run with the same priors; the others are rows of exp. 22. 0.2 costs
  0.001 on the training configuration. The right value is whatever the Phase 3 Bayes factor says about patients.

## 27. Latent SDE with four times the training data (`exp15_sde_seed_selection.py 8 structured_skew_freebits 640`)

The structured latent SDE of section 20 was trained on 160 sequences. Here 480 more come from a separate generator
(the validation and test sets are the same 32 + 64 as before), with the same model size and 150 epochs:

| Readout | Training sequences | Mean over 8 seeds | Worst seed | Seeds with the wrong sign | Best by validation ELBO | Top 3 by ELBO, rank average | Corr(ELBO, readout quality) |
|---|---|---|---|---|---|---|---|
| eigenvalue of the slowest mode | 160 | 0.47 | -0.31 | 2 of 8 | 0.88 | 0.86 | 0.38 |
| eigenvalue of the slowest mode | 640 | **0.86** | **+0.63** | **0 of 8** | **0.92** | **0.91** | **0.74** |
| simulated rate | 160 | 0.65 | 0.49 | 0 | 0.79 | 0.77 | 0.10 |
| simulated rate | 640 | 0.70 | 0.54 | 0 | 0.68 | 0.67 | -0.31 |

(The 160 rows are the first 8 of the 16 seeds of section 20.) More data, not a bigger model, is what made the
eigenvalue readout reliable: no seed flips its sign, the worst seed is at +0.63, and a better validation ELBO now
means a better readout, so choosing seeds without labels works. The simulated-rate readout gains on average but not
at the top. With enough data the readout the concept was written around, the eigenvalue along the posterior path,
is the one to use; a rank average of the 3 seeds with the best validation ELBO gives 0.91.

## 28. Virtual trial and adaptive scheduling with the v0.6 monitor (`exp02`, `exp07`)

Both experiments now take a priors file (`python experiments/exp02_lead_time_and_hypothesis.py 40
docs/results/eb_prior.json`); the default monitor uses the hand-set priors, the shipped one the v0.6 priors and alarm
settings of section 24. Same patients and seeds as before.

| Experiment | Monitor | Occlusions per day (stable) | Sensitivity | Median lead time | False-alarm stays |
|---|---|---|---|---|---|
| virtual trial, 40 + 40 | default priors (v0.6 code) | 24 | 100% | 11.5 h (IQR 8.1-18.2) | 0 of 40 |
| virtual trial, 40 + 40 | shipped v0.6 priors | 24 | 100% | 15.3 h (IQR 10.7-22.3) | 3 of 40 |
| adaptive scheduling, 20 + 20 | default priors, hourly | 24.3 | 100% | 10.0 h | 0 of 20 |
| adaptive scheduling, 20 + 20 | default priors, adaptive | 9.0 (7.3) | 100% | 5.8 h | 0 of 20 |
| adaptive scheduling, 20 + 20 | shipped v0.6 priors, hourly | 24.3 | 100% | 12.0 h | 2 of 20 |
| adaptive scheduling, 20 + 20 | shipped v0.6 priors, adaptive | 11.8 (9.1) | 100% | 10.6 h | 1 of 20 |

- The default monitor gives the same virtual trial as in v0.5 (the median log Bayes factor is still +22.4 under H_dyn
  and -5.0 under H_level), so the new fit and the 3/6/10 schedule did not change it.
- The learned priors buy lead time with false alarms: the learned within-patient spread of the CUSUM baseline is
  tighter than the hand-set one, so the CUSUM fires earlier and more often.
- Adaptive scheduling gains most from the new forecaster: with it the schedule keeps 10.6 h of lead time instead of
  5.8 h, at 11.8 occlusions a day instead of 9.0. A sharper forecast tells the scheduler more precisely when the
  next test is worth taking.

# v0.6.1: fixing three weak points of v0.6

## 29. Mixed training cohort, a separate calibration cohort, a stricter alarm rule (`exp24_v061_fixes.py`)

Three weak points of v0.6 had fixes that could be stated in advance, and the rules were written into the
experiment before it ran:

1. **Mixed training cohort.** The priors are fitted on 60 septic H_dyn, 30 septic H_level and 60 stable patients
   (two to one for the working hypothesis). The straight-decline shape then gets its share from the data: 29%, against
   the hand-set 20% of v0.6.0. Cross-validation picked wider priors (kappa 2.0 instead of 1.0).
2. **A calibration cohort of its own** for the time-to-shock interval (80 H_dyn + 40 H_level septic patients,
   2,545 scored hours). In v0.6.0 the conformal margin came from the patients the priors had been fitted to, which
   makes it too small. New margin: 1.45 h.
3. **A stricter alarm rule**: at most 2 false-alarm stays of the 60 stable training stays (3.3%), at least 95%
   sensitivity, then the longest median lead time. Grid: threshold 0.5 / 0.7 / 0.9, CUSUM budget 0.05 / 0.02 /
   0.01, repeat test off / on. Picked: threshold 0.5, budget 0.05, no repeat test (training: 100% sensitivity,
   15.1 h lead time, 2 of 60 false-alarm stays).

Evaluation in real time on three cohorts: the test cohort used since exp. 10 (seed 21), a fresh cohort that no
version had seen (seed 31, 30 septic + 60 stable) and an H_level cohort (seed 41, 30 septic).

| Cohort | Monitor | Log-loss | AUROC | Time-to-shock error (signed) | 80% interval: coverage / width with the shipped margin | Sensitivity | Median lead time | False-alarm stays |
|---|---|---|---|---|---|---|---|---|
| test, seed 21 | v0.5 | 0.157 | 0.981 | 8.0 h (+8.0) | - | 100% | 15.8 h | 4 of 30 |
| test, seed 21 | v0.6.0 | 0.088 | 0.988 | 2.4 h (+1.3) | 0.74 / 12.0 h | 100% | 12.7 h | 3 of 30 |
| test, seed 21 | **v0.6.1** | 0.094 | 0.989 | 3.0 h (+2.3) | **0.82** / 23.4 h | 100% | 10.9 h | **0 of 30** |
| fresh, seed 31 | v0.5 | 0.110 | 0.976 | 10.3 h (+10.3) | - | 100% | 11.6 h | 11 of 60 |
| fresh, seed 31 | v0.6.0 | 0.064 | 0.982 | 2.7 h (+2.5) | 0.67 / 13.1 h | 100% | 10.9 h | 6 of 60 |
| fresh, seed 31 | **v0.6.1** | 0.068 | 0.984 | 4.0 h (+4.0) | **0.74** / 24.2 h | 100% | 9.5 h | **1 of 60** |
| H_level, seed 41 | v0.5 | 0.610 | 0.917 | 8.5 h (-7.7) | - | 100% | 21.6 h | - |
| H_level, seed 41 | v0.6.0 | 0.670 | 0.976 | 3.3 h (-2.4) | 0.37 / 6.0 h | 100% | 20.8 h | - |
| H_level, seed 41 | **v0.6.1** | **0.444** | 0.973 | **2.8 h (-1.9)** | **0.75** / 9.8 h | 100% | 19.8 h | - |

(The H_level cohort has septic patients only, so its log-loss is not comparable with the other two.)

What each fix did:

- **False alarms**, the clearest result: 3 to 0 of 30 on the test cohort and 6 to 1 of 60 on the fresh one, with every
  septic patient still alarmed. The cost is about 1.5 h of lead time. The repeat test changed nothing here (same
  false alarms, 0.3 h less lead time), so it stays off.
- **The interval**: coverage rises from 0.37-0.74 to 0.74-0.82. Under H_level the v0.6.0 interval was badly
  overconfident (37% instead of 80%). It is still a few points short of 80% on two cohorts: the conformal guarantee
  holds for the mixed population the margin was computed on, not for each kind of patient separately, and the
  forecast now leans late for H_dyn patients (+2 to +4 h) and early for H_level ones (-2 h).
- **H_level**: log-loss 0.67 to 0.44 and the best timing of the three versions.
- **The price**: the hedge between the two hypotheses makes the forecast for H_dyn patients less sharp. The timing
  error goes from 2.4-2.7 h to 3.0-4.0 h and the interval from 12-13 h to 23-24 h. It is still two to three times
  better than v0.5, but it is a real cost, paid for not knowing which mechanism patients follow. Phase 3 data will
  settle it: if the Bayes factor favours H_dyn, the training mix can go back towards H_dyn and the sharper v0.6.0
  forecast returns.

`docs/results/eb_prior.json` now holds v0.6.1; v0.6.0 is kept as `eb_prior_v060.json`.

The same v0.6.1 priors on the seven altered simulators of section 26 (exp. 22, v0.5 alarm rule for every arm) and in
the reruns of section 28:

| Simulator | Log-loss v0.5 / v0.6.0 / **v0.6.1** | Time-to-shock error v0.5 / v0.6.0 / **v0.6.1** |
|---|---|---|
| training configuration | 0.142 / 0.090 / **0.097** | 7.3 / 2.7 / **3.0 h** |
| vascular follower 2x slower | 0.173 / 0.097 / **0.108** | 10.2 / 3.1 / **3.9 h** |
| vascular follower 2x faster | 0.095 / 0.100 / **0.092** | 2.5 / 1.9 / **2.1 h** |
| coupling c = 1.0 | 0.094 / 0.083 / **0.079** | 3.0 / 2.0 / **2.1 h** |
| drift 2x faster | 0.256 / 0.215 / **0.224** | 12.2 / 5.4 / **6.9 h** |
| test-to-test noise doubled | 0.155 / 0.140 / **0.143** | 5.3 / 3.3 / **4.3 h** |
| H_level | 0.169 / 0.231 / **0.163** | 7.0 / 5.2 / **4.5 h** |

v0.6.1 beats v0.5 in log-loss and in timing on all seven, including H_level, where v0.6.0 was worse than v0.5.
Against v0.6.0 it trades about 0.01 of log-loss and 0.3-1.5 h of timing on the H_dyn variants for H_level.

| Experiment | Monitor | Occlusions per day (stable) | Sensitivity | Median lead time | False-alarm stays |
|---|---|---|---|---|---|
| virtual trial, 40 + 40 | v0.6.0 priors | 24 | 100% | 15.3 h | 3 of 40 |
| virtual trial, 40 + 40 | **v0.6.1 priors** | 24 | 100% | 13.5 h (IQR 9.3-20.2) | **0 of 40** |
| adaptive scheduling, 20 + 20 | v0.6.1 priors, hourly | 24.3 | 100% | 11.5 h | 1 of 20 |
| adaptive scheduling, 20 + 20 | v0.6.1 priors, adaptive | 11.4 (8.7) | 100% | 9.5 h | 0 of 20 |

## 30. Passive trends again, with matched controls (`exp25_passive_matched.py`)

The plan with its decision rule was written before the run, and the changes made afterwards are listed in it:
[infomatrix/analysis_plan.md](infomatrix/analysis_plan.md).

![Trends before sepsis](figures/infomatrix/passive_test.png)

654 sepsis cases (onset at hour 42 to 230), each with 20 never-septic patients of the same hospital read at the same hour;
4,316 different control stays. Trend = Kendall tau of the indicator over the 24 h that end 6 h before onset.

| Indicator | Matched AUROC | 90% interval | p (Holm, 8 tests) | Hospital A / B |
|---|---|---|---|---|
| heart rate, variance | 0.524 | 0.503-0.544 | 0.44 | 0.533 / 0.520 |
| heart rate, AR(1) | 0.486 | 0.465-0.506 | 0.96 | 0.539 / 0.465 |
| MAP, variance | 0.497 | 0.476-0.517 | 1.00 | 0.481 / 0.503 |
| MAP, AR(1) | 0.510 | 0.489-0.531 | 1.00 | 0.508 / 0.511 |
| breathing rate, variance | 0.478 | 0.457-0.499 | 0.59 | 0.492 / 0.472 |
| breathing rate, AR(1) | 0.494 | 0.474-0.514 | 1.00 | 0.497 / 0.493 |
| SpO2, variance | 0.520 | 0.499-0.540 | 0.60 | 0.507 / 0.524 |
| SpO2, AR(1) | 0.520 | 0.500-0.540 | 0.59 | 0.522 / 0.520 |

- All eight intervals lie inside 0.45-0.55, the range fixed in advance as "no useful signal".
- The data do contain a sign of sepsis at the same hour: the plain mean heart rate gives 0.570 (95% CI 0.537-0.602).
- The method can see slowing down. Artificial slowing with 1.5 times the patient's own SD, added to real records, is
  found by the heart rate AR(1) in every run; with 1 SD in 60% of runs; with 0.5 SD never. Variance is much less
  sensitive (65% of runs at 3 SD).
- Shuffled labels give 0.500. Twelve variants of the window settings give 0.457-0.531.
- At the hour of onset itself (lead 0) the trend of the heart rate variance reaches 0.540 (95% CI 0.517-0.564, p = 0.001
  before correction). That is weak and gives no warning time.
- 637 of the 1,291 eligible cases have no 20 controls; 610 of them are in hospital A, where no never-septic record goes past
  hour 58. After hour 58 the controls come from 221 unusually long stays of hospital B. With onset up to hour 58 (308
  cases, many controls in both hospitals) the eight AUROC values are 0.483-0.519, and all 90% intervals are still inside
  0.45-0.55. After hour 58 (346 cases) they are 0.456-0.535 and some intervals are wider than the range.
- All 732 cases with onset at hour 78 or later, compared with their own trend 36 h earlier: 0.464-0.531, nothing
  significant.

What this does not show: hourly charting says nothing about signals sampled every second, the endpoint is sepsis and not
septic shock, and weak slowing (below about 1 SD) would have been missed. Ghalati et al. (Sci Rep 2019;9:12888) report
transitions a median of 35 h before septic shock in MIMIC-III with a different method, a model's surprise loss, and
found variance and autocorrelation weaker than their measure.

This result motivates an active probe. It does not prove that an active probe works.

## 31. Is recovery after an occlusion slower in sepsis? Published measurements (`exp26_vot_literature.py`)

![Published occlusion tests](figures/infomatrix/vot_literature.png)

Five published studies give the StO2 recovery slope with its spread and group sizes.

| Comparison | Studies | Pooled Hedges g (95% CI, Hartung-Knapp) |
|---|---|---|
| sepsis vs healthy volunteers | 4 | -1.89 (-3.27 to -0.52) |
| sepsis vs patients without infection | 3 | -0.87 (-2.28 to 0.54) |
| septic shock vs sepsis without shock | 2 | -0.90 (-3.17 to 1.38) |

By the rule fixed in advance the statement "recovery is slower in sepsis" is confirmed, but the support is thin:

- the first pooling, with three studies, gave -2.14 (-4.44 to 0.16) and was "not confirmed". A broader search found one
  more study that fits the unchanged rule, and that changed the outcome. Leave any one of the four out and the interval
  includes 0 again;
- in the largest study (Shapiro 2011) patients with sepsis but without shock recovered as fast as patients without
  infection (3.9 against 3.8 %/s). Only septic shock was slower (2.4 %/s);
- all these are comparisons between groups of people who are already ill or healthy. We found no published hourly tests in
  the same patient in the hours before shock, which is what SepRx would have to measure.
