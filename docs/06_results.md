# 06. Results

This is the lab notebook of the project: every experiment, what it was supposed to show, and what came out. The sections
stand in the order in which the work was done, so early ones are sometimes corrected by later ones, and then they say
so. If you only want today's numbers, read the first table.

Sections 15, 19, 22 and 30 use the PhysioNet records of real patients, section 31 uses published measurements. All the
others come from the simulator and test the method, not the medicine. Each script in `experiments/` has a fixed seed;
raw numbers are in `docs/results/*.json`. Labels like v0.5 mean the state of the code at that time
([CHANGELOG](../CHANGELOG.md)).

## Where things stand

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
| Whole device in simulation, firmware included: alarms before shock, median lead time, false alarms; calm / rough conditions | 12 of 12, 8.5 h, 0 of 12 / 12 of 12, 7.6 h, 0 of 12 | 32 |
| Recovery time measured through the firmware, median error / 95% of tests below | 0.5% / 1.3% | 32 |
| Firmware scenarios in the host simulator | 22 of 22 | 10 |

## 1. Watching or probing? (`exp01_passive_vs_active.py`)

![Watching and pushing: smallest error and bias](figures/exp01_passive_vs_active.png)

How much can one learn about the recovery rate by only watching, and how much by giving a push? In terms of pure
information a two-minute probe of 15 points equals about an hour of watching. Six hours of watching beat the probe, as
long as the patient does not change in those six hours. Close to a tipping point that is exactly what does not hold.
With fixed noise the lead of a single probe also shrinks on the way there, from 1.5x to 1.05x.

The larger difference is bias. I ran 120 repeats with a true rate of -0.02 per second and spoiled the data in four ways:

| Scenario | AR(1) OLS | gamma(2)/gamma(1) | Active probe |
|---|---|---|---|
| ideal | +207% | +5% | -1% |
| non-stationary D | +110% | +12% | 0% |
| coloured noise | +120% | -96% | +1% |
| lambda drifting in the window | +467% | +97% | +14% |

Watching fails quietly. Coloured noise, for example, looks just like the slowing one is searching for, and a monitor
built on it would give false alarms.

## 2. A simulated trial (`exp02_lead_time_and_hypothesis.py`, 40 patients per arm)

![Lead time and the test between two kinds of decline](figures/exp02_lead_time_hypothesis.png)

The complete monitor with hourly tests and default settings. Numbers of the first version are in brackets.

| Metric | Value |
|---|---|
| Sensitivity (alarm before shock) | 100% (100%) |
| Lead time, median (IQR) | 11.5 h, 8.1-18.2 (11.3 h, 8.9-16.9) |
| False alarms in stable patients | 0 of 40 stays (5% of stays, 0.017 per patient-day) |
| Valid tests after QC | 93% (95%) |
| log BF (square root vs linear), H_dyn / H_level | +22.4 / -5.0 (+19.5 / -5.1), medians |
| Threshold log BF > 5: power / false positives | 100% / 10% (100% / 10%) |

The alarm also works for patients who follow no square-root law at all, 18 h ahead, because it only asks whether
recovery gets slower. To tell the two hypotheses apart one needs the shape of the curve, which is what the Bayes factor
measures.

## 3. What a false alarm budget means (`seprx.ews.cusum`)

Choose how many false alarms per week you can live with, and the threshold h follows from it:

| P(false alarm within 7 days) | h | ARL0 (tests) | ARL at 1 sigma shift | 2 sigma |
|---|---|---|---|---|
| 5% | 6.20 | 3124 | 12.8 | 4.8 |
| 10% | 5.50 | 1536 | 11.4 | 4.3 |
| 20% (default) | 4.77 | 734 | 9.9 | 3.9 |
| 50% | 3.68 | 241 | 7.8 | 3.1 |

ARL is the average number of tests until an alarm. With the default, a real shift of two standard deviations is noticed
after about four tests.

## 4. How good must the TNF sensor be? (`exp04_endotype_design_space.py`)

![Endotype and quality of the TNF sensor](figures/exp04_endotype_design_space.png)

For a 30 minute test K_d has to be 10 pM or less, for an hour 100 pM or less; then ferritin and TNF alone reach an AUROC
of 0.97 or more. A typical aptamer (1 nM) after 30 minutes gives 0.80. The table with all combinations is in
[03_immunochip.md](03_immunochip.md).

## 5. Neural networks for the endotype (`exp05_deep_endotype.py`)

154 simulated patients for testing, alpha 0.1, three seeds with a cohort each. The first runs of this experiment were
not reproducible, since the pool of cell images came from an unseeded generator and the same code gave 0.83 one day and
0.90 the next. That is fixed; the raw file is `docs/results/exp05_three_seeds.json`.

| Model | Bal. acc. | AUROC | Coverage | Set size | Discordant | ECE |
|---|---|---|---|---|---|---|
| Classical, all features (L1, C by CV) | 0.894 ± 0.017 | 0.977 | 0.92 | 1.10 | 0.6% | 0.037 |
| Classical, ferritin + TNF (L1, C by CV) | 0.926 ± 0.016 | 0.983 | 0.93 | 1.07 | 0.2% | - |
| Deep, raw softmax, APS | 0.840 ± 0.057 | 0.971 | 0.97 | 1.50 | 17.5% | 0.073 |
| Deep, temperature scaled, LAC | 0.840 ± 0.057 | 0.971 | 0.93 | 1.23 | 2.2% | 0.071 |
| Mean of calibrated deep and classical, LAC | 0.904 ± 0.013 | 0.979 | 0.93 | 1.11 | 0.4% | 0.066 |
| Wide and deep, temperature scaled, LAC (v0.5) | 0.907 ± 0.006 | 0.981 | 0.93 | 1.09 | 0.9% | 0.042 |

The plain network is weaker than logistic regression and changes by 0.06 from seed to seed. Rescaling its probabilities
repairs the confidence but not the accuracy. Starting it from the fitted logistic regression helps a lot, seven points
and a tenth of the scatter, yet the regression alone still wins. More in [05_ml.md](05_ml.md).

## 6. A neural SDE that is never told the answer (`exp06_latent_sde.py`)

![Training curve and eigenvalue against the true rate](figures/exp06_latent_sde.png)

Trained on simulated cuff tests without labels, the model's leading eigenvalue after release had a rank correlation of
0.76 with the true recovery rate. At the resting point it was -0.32. The particle filter reproduced the oxygen signal to
0.14 points. This was one seed, and it was a lucky one: see section 20.

## 7. Fewer cuff closures (`exp07_adaptive_probing.py`, 20 + 20 patients)

| Mode | Occlusions/day (stable) | Sensitivity | Median lead time | False alarms |
|---|---|---|---|---|
| Every hour | 24.3 (24.3) | 100% | 10.0 h | 0% |
| Adaptive (EIG) | 9.0 (7.3) | 100% | 6.3 h | 0% |

The table is from v0.5 with the personal prior. In the first version the adaptive schedule missed one patient in twenty
(9.2 closures a day, 95% sensitivity, against 10.7 h of lead time hourly). With more exact fits it misses none. Later
forecasts change the trade: 9.0 closures and 5.8 h of lead time with default settings, 11.8 and 10.6 h with the v0.6
forecaster (section 28).

## 8. Skin colour (`exp08_skin_tone.py`)

One simulated person per skin type, 40 tests each, personal prior from 10 earlier tests:

| Skin type | StO2 bias (points) | k_rec bias (sd), population prior | k_rec bias (sd), personal prior |
|---|---|---|---|
| I | 0.0 | +1.2% (2.3%) | +1.4% (0.4%) |
| II | -0.4 | +1.1% (2.0%) | +1.0% (0.5%) |
| III | -0.8 | +1.6% (1.8%) | +1.0% (0.5%) |
| IV | -1.5 | +0.6% (3.1%) | -1.8% (0.8%) |
| V | -2.6 | -1.5% (3.4%) | +1.9% (0.3%) |
| VI | -4.0 | -1.7% (3.5%) | +1.6% (0.4%) |

Melanin lowers the oxygen reading by up to 4 points. The recovery rate stays within 2% for everybody and shows no trend
with skin type; the 1-2% that remain belong to the person. With the personal prior the scatter between tests of one
person falls five to eight times. The model treats melanin as an even layer, which real skin is not.

## 9. The demo (`python -m seprx demo --out demo.png`)

![Recovery time, forecast and blood test of one simulated patient](figures/demo_screen.png)

A simulated patient drifts towards shock while the monitor runs with the learned settings
(`--priors docs/results/eb_prior.json`). Alarm at hour 18, shock at hour 28. The blood test says MALS with 0.92, and the
90% set contains only MALS. If it contained the opposite endotype as well, the screen would read "DISCORDANT, do not use
for drug choice"; `test_report_flags_mals_plus_immunoparalysis_as_discordant` checks that.

## 10. Firmware on a simulated cuff (`firmware/bench_esp32/host_sim`)

All 22 scenarios end the way they should. Thirteen test the sequence of one cuff test: a normal one (true systolic
pressure 120, estimate 119.1, closed for exactly 60.0 s), STOP while the cuff is closed, a leak, a slipping cuff, a dead
timer, the pause between tests, the pause after an aborted test and after a restart, 24 tests a day, pressure sensors
that disagree, a systolic pressure above the limit, a timer window that is too short, and a sweep over pressures of
95-185 and heart rates of 55-120 (error of the estimate -4.1 to -0.5 mmHg). Nine test the whole program with its
sensors, commands and data lines: unplugged sensors, a valve that sticks, a restart with air in the cuff, noise on the
cable, changing weather.

Real faults were found and fixed along the way, which was worth more than the passing tests:

- A test stopped halfway did not start the 10 minute pause and was not counted, so the arm could be squeezed again 30
  seconds later.
- The daily counter never went back, and after 24 tests the device refused to work until somebody restarted it. It now
  counts over the last 24 hours.
- A restart erased pause and counter. Both are now kept in flash memory.
- If the hose of the control sensor was blocked, the pump kept running until the separate circuit cut in at 252 mmHg.
  Now the firmware compares its two sensors and gives up after half a second of disagreement.
- The cuff sensor measures absolute pressure, and its zero was taken once, at power-on. A change of weather by 7 mmHg
  then looked like air in the cuff, and no test was possible any more. The zero now follows while the cuff is at rest.
- The light sensor could be dead and the cuff would still have closed, for a measurement that cannot exist.
- Both light detectors had the same amplification. In the light model the near one, which gets 90 times more light,
  would have been far beyond its limit. Its resistor is now 1 MOhm instead of 10.

## 11. Does the interval for the time to shock tell the truth? (`exp09_calibrated_time_to_tip.py`)

40 patients to calibrate, 40 to test, about 250 forecasts in each group, 3-24 h before shock:

| Interval | Nominal | Actual coverage | Median width |
|---|---|---|---|
| Bayesian 10-90% | 80% | 68.5% (under-covers: the model describes the fold, the event is observed shock) | 47.5 h |
| plus CQR correction (+2.8 h) | 80% | 86.6% | 53.1 h |

It did not. An interval that claims 80% was right in 68.5% of the cases, mostly because the model predicts the fold and
the world shows shock, which comes a little later. The conformal correction repairs the coverage. The point forecast was
off by 18.6 h (median) at that time, so the screen shows probabilities for 6, 12 and 24 h and an interval, never "shock
in N hours". The correction is a parameter, `SepRxMonitor(ttt_cqr_margin_h=2.8)`, and has to be found again on local
data.

## 12. Why two detectors (`fig_how_it_works.py`)

![Section through the arm, light paths, depth and one test](figures/how_it_works.png)

According to diffusion theory (mu_a = 0.2 1/cm, mu_s' = 8 1/cm), the near detector gets 73% of its sensitivity from the
upper 5 mm, that is from skin and fat. For the far detector it is 52%, and for the difference between them 34%. The path
is 4.8 (15 mm) and 5.1 (30 mm) times longer than the straight line.

## 13. Fitting one cuff test: least squares or priors? (200 records, skin types I-VI)

| Variant | RMSE of log k_rec | Bias | 95% CI coverage | 68% CI coverage | Time |
|---|---|---|---|---|---|
| v0.1: least squares, one start | 4.79% | -0.57% | 0.875 | - | 79 ms* |
| multi-start (rejected) | 6.52% | +1.21% | 0.850 | - | 578 ms* |
| v0.2: MAP with weak priors, one pass, Laplace SE | 4.08% | +0.04% | 0.890 | - | 77 ms* (18 ms on an idle machine) |

\* timed while other experiments were running.

Starting least squares from many points and keeping the best sum of squares made things worse. The lowest sum of squares
follows the noise. Weak priors on the two badly determined parameters helped. The 95% interval still covers too
little, because the likelihood is a curved ridge. A bootstrap was the obvious remedy (`exp13_vot_uncertainty.py`, 120
other records):

| SE | 68% interval coverage | 95% interval coverage | Median abs(z) (0.67 if calibrated) | Time per fit |
|---|---|---|---|---|
| Laplace (default) | 0.59 | 0.80 | 0.80 | ~20-80 ms |
| parametric bootstrap, 30 replicates (v0.3) | 0.61 | 0.85 | 0.80 | ~2 s |

It helped a little. What remains is bias, and no error bar can fix that by getting wider. Section 18 finds where the
bias comes from.

## 14. Learning the settings of forecast and alarm (`exp10_empirical_bayes.py`)

Trained on 60 + 60 simulated patients (seed 1001), tested on 30 + 30 others (seed 21). Intervals are conformal with
cross-validation over patients, nominal 80%.

| Variant | Log-loss P(12 h) | AUROC | Median time error | Conformal width | Coverage | Lead time | False alarms/day |
|---|---|---|---|---|---|---|---|
| v0.1 hand-set priors | 0.177 | 0.978 | 14.9 h | 52.7 h | 0.81 | 10.1 h | 0 |
| EB, p_no_tip tuned on the same data | 0.272 | 0.959 | 8.5 h | 32.6 h | 0.81 | 13.1 h | 0.033 |
| EB, cross-validated (kappa = 5, p = 0.2) | 0.175 | 0.976 | 17.1 h | 55.5 h | 0.81 | 13.1 h | 0.033 |
| v0.2: EB combined | 0.175 | 0.976 | 8.5 h | 32.6 h | 0.81 | 13.1 h | 0.033 |

Shock is seen 2.5 h after the fold. The scatter of a healthy baseline is 0.074, not the 0.12 I had assumed, so the alarm
had been too timid. Tuning on the same patients that supply the estimates overfits badly (log-loss 0.27). Narrow priors
are better for the time and wide ones for the probability, so v0.2 keeps both models. False alarms: 3 of 30 stable
stays, inside the budget of 20%.

## 15. Real patients: PhysioNet/CinC Challenge 2019 (`exp12_physionet2019.py`)

40,336 intensive care stays from two hospitals (A: 20,336, B: 20,000), 1,552,210 hours, 2,932 cases of sepsis by the
Sepsis-3 definition. The data are open (CC BY 4.0); all 40,336 files passed the MD5 check. Citation: Reyna MA et al.,
Crit Care Med 48(2):210-217 (2020); doi:10.13026/v64v-d857.

### Q1. Do vital signs slow down before sepsis?

The answer moved to section 30. The first analysis (v0.2 to v0.6.1) reported a best AUROC of 0.52, but it contained a
mistake: a control patient whose stay was shorter than the drawn hour was read at the end of the stay, just before going
home. It also had no intervals, no correction for eight indicators, and no proof that the method could find anything at
all. The new analysis has all of these. The answer did not change.

### Q2-Q3. An early warning model, and a feature that knew too much

Gradient boosting on 207 features that look only backwards in time. The threshold comes from out-of-fold predictions on
the training patients.

| Scenario | Features | AUROC | AUPRC | Utility (test) | Utility (OOF, train) |
|---|---|---|---|---|---|
| within (70/30 by patient) | clinical | 0.836 | 0.108 | 0.394 | 0.390 |
| | clinical + CSD (forward-filled) | 0.857 | 0.201 | 0.453 | 0.431 |
| hospital A to B | clinical | 0.724 | 0.057 | 0.199 | 0.404 |
| | clinical + CSD (forward-filled) | 0.772 | 0.091 | 0.297 | 0.443 |
| hospital B to A | clinical | 0.758 | 0.081 | 0.272 | 0.361 |
| | clinical + CSD (forward-filled) | 0.781 | 0.115 | 0.328 | 0.405 |

The new threshold closed the gap between training and test: before, the clinical model showed 0.72 in training and
0.380 in the test, now 0.390 and 0.394.

Between hospitals the model became worse, from 0.254 to 0.199 (A to B) and from 0.303 to 0.272 (B to A). Two things had
changed at once. Training now ran for 600 rounds and fitted the first hospital too closely, and the threshold was tuned
to the probabilities of that hospital, which mean something else in the other one. Section 19 found the culprit, a
mistake in early stopping.

Then there is the jump from 0.108 to 0.201 when the "dynamics" features are added. It is statistically solid (`exp12b`,
bootstrap over patients: AUPRC +0.093 [0.078, 0.107], utility +0.065 [0.052, 0.079]). It would have been a nice result.
I took the features apart to see which of them did it (`exp12b`, `exp12c`):

| Added to the clinical features | AUPRC | Utility |
|---|---|---|
| nothing (clinical only) | 0.115 | 0.379 |
| variance / AR(1) / gamma2/gamma1 / 12 h changes (each on its own) | 0.118-0.124 | 0.373-0.377 |
| HR-MAP correlation on forward-filled series | 0.204 | 0.437 |
| charting frequency (number of measurements in 6/12/24 h) | 0.119 | 0.381 |
| charting frequency + correlation (forward-filled) | 0.202 | 0.441 |
| HR-MAP correlation on measured hours only | 0.120 | 0.380 |
| charting frequency + correlation on measured hours | 0.117 | 0.377 |

One pair of features does nearly everything: the correlation between heart rate and blood pressure, computed on series
in which gaps had been filled with the last value. Wherever pressure was not measured the filled series is flat, so the
"correlation" encodes when somebody wrote numbers down and whether they wrote both. Computed on measured hours it is
worthless. Counting the measurements does not reproduce the effect either; the pattern is in the joint timing.
Indicators with a physiological meaning add 0.003 to 0.009.

So hourly charts hold no usable sign of slowing down, neither as a trend nor inside a strong model. That is a reason to
try an active probe. It is also a warning for anybody who computes dynamic features on filled-in hospital data.

For scale: the best teams of the Challenge reached about 0.36 on a hidden test set that I cannot access, so 0.39 here is
in the same range and not a comparison. That the features use no future values is checked by `test_features_are_causal`;
three leaks in the first version were found and removed.

## 16. A stable, structured SDE (`exp11_structured_sde.py`), which did not help

The idea: if the drift is linear and stable by construction, its rates should be identifiable. Rank correlation of the
readout with the true rate on unseen tests:

| Variant | Readout along the path after release (seeds 0 / 1) | Eigenvalues of A(w) |
|---|---|---|
| free MLP drift | 0.07 / 0.69, unstable | - |
| A(w) with a skew-symmetric part + NN correction | 0.49 / 0.73 (mean 0.61) | 0.35 / 0.35 |
| A(w) diagonal + NN correction | 0.34 / 0.35 | 0.35 / 0.35 |
| A(w) purely linear (no correction) | 0.35 / 0.35 | 0.35 / -0.05; clearly worse fit (-ELBO -103 to -115 vs -170 to -190) |
| free MLP drift + free bits on w (v0.3) | 0.56 / 0.79 (mean 0.67) | - |
| A(w) diagonal + NN correction + free bits (v0.3) | -0.31 / 0.66 | 0.35 / 0.36 |

The number 0.353 turns up in three different architectures. That is the signature of a collapsed latent variable: the
model ignores it, and the matrix hardly depends on the data. Free bits, the textbook cure, gave 0.56 and 0.79 with two
seeds and looked like the solution. With eight seeds it was not (section 20).

## 17. Faster code, same answers (`benchmarks/bench.py`)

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

The v0.2 column uses only one of the two forecast models. With the separate timing model of section 14 the median error
of the time to shock went from 14.9 to 8.5 h and the interval from 52.7 to 32.6 h.

## 18. Let the patient be their own reference (`exp13_vot_uncertainty.py`, `exp14_personal_prior_monitor.py`)

Why did the intervals of section 13 cover too little? Over 300 records the standardised error had a mean of +0.84, not
zero, and followed two fitted parameters almost perfectly (tau_h: +0.95, S_a: -0.94). The prior pulls the arterial
saturation towards 0.95. What the light sensor reports as arterial saturation depends on the skin in front of it, so
every patient was pulled a little, each in their own direction.

A wider interval would hide this. The better answer is that the same arm gets measured again and again. `patient_prior`
fits the first ten tests together. S_a and tau_h are shared, everything else is free, and the result becomes the prior
for later tests (its standard error times 1.5, at least 0.003 for S_a and 0.07 for log tau_h). I chose these settings on
one group (seed 7) and checked them on another (seed 2026): 60 people of random physiology and skin type, some of them
septic, 10 later tests each.

| Fit of a later test | RMSE of log k_rec | Bias | 68% interval coverage | 95% interval coverage |
|---|---|---|---|---|
| population prior (as before) | 3.6% | -0.1% | 0.60 | 0.86 |
| personal prior from the first 10 tests | 0.7% | +0.3% | 0.70 | 0.95 |
| v0.6 rerun (second start in the fit, section 25): population prior | 2.6% | +0.4% | 0.61 | 0.88 |
| v0.6 rerun: personal prior | 0.7% | +0.3% | 0.70 | 0.95 |

Five times less error, and intervals that mean what they say. With the improved fit of section 25 the population prior
reaches 2.6%; the personal prior stays at 0.7%.

What does the whole monitor gain? The same 40 + 40 + 40 patients as in section 2, with the first ten tests fitted again
once the prior is known:

| Monitor | RMSE of log k_rec | Sensitivity | Median lead time | False alarms | Median log BF (H_dyn / H_level) | Power / false positives at log BF > 5 |
|---|---|---|---|---|---|---|
| population prior | 4.2% | 100% | 11.3 h | 0 | +19.6 / -5.1 | 100% / 10% |
| personal prior | 1.2% | 100% | 11.5 h | 0 | +22.4 / -5.0 | 100% / 10% |

The alarm hardly notices, since the patient's own ups and downs are larger than the error of the fit. The test between
the hypotheses does. In a real study the personal prior would matter most there and in comparisons between devices.

## 19. Early stopping by patient (`exp16_physionet_transfer.py`)

The poor transfer between hospitals in section 15 had a simple cause. The library holds out a random 10% of rows to
decide when to stop. Rows are hours, and hours of the same patient ended up on both sides. The validation loss therefore
never stopped falling and training ran to its limit. With whole patients held out it stops after 90-250 rounds. Two
smaller changes came with it: features that count measurements, and averaging of the three out-of-fold models.

| Scenario | Features | v0.3 | v0.4 | AUROC v0.4 | Best possible threshold (uses test labels) |
|---|---|---|---|---|---|
| within, 70/30 by patient | clinical | 0.394 | 0.404 | 0.842 | 0.414 |
| | clinical + CSD (+ charting in v0.4) | 0.453 | 0.459 | 0.861 | 0.466 |
| hospital A to B | clinical | 0.199 | 0.291 | 0.780 | 0.294 |
| | clinical + CSD (+ charting in v0.4) | 0.297 | 0.375 | 0.817 | 0.377 |
| hospital B to A | clinical | 0.272 | 0.301 | 0.767 | 0.316 |
| | clinical + CSD (+ charting in v0.4) | 0.328 | 0.359 | 0.791 | 0.370 |

![PhysioNet models](figures/physionet_models.png)

Everything improved, and the transfer from A to B most (+0.09). The threshold brought from the first hospital is within
0.002-0.015 of the best one possible, so tuning it again would gain little. What remains between the hospitals is a
worse ranking, 0.77-0.82 against 0.84-0.86.

One idea failed: keeping the share of flagged hours constant and not the probability. It lowered the score to 0.23-0.34,
because sepsis is not equally common in the two hospitals.

## 20. The SDE again, now with eight seeds (`exp15_sde_seed_selection.py`)

Trained on 160 tests, validated on 32, tested on 64. Three ways to read the rate out of the same trained model, none of
which uses labels:

| Readout | Mean Spearman over 8 seeds | Worst seed | Best seed by validation ELBO | Rank average of top 3 by ELBO |
|---|---|---|---|---|
| largest eigenvalue along the path (v0.1-v0.3) | -0.01 | -0.83 | -0.62 | -0.11 |
| eigenvalue of the mode the decoder sees most | -0.47 | -0.62 | -0.59 | -0.57 |
| recovery rate of the simulated, decoded signal (v0.4) | +0.55 | +0.01 | +0.71 | +0.76 |

The eigenvalue changes its sign from seed to seed like a tossed coin. The good numbers of sections 6 and 16 were luck.
Letting the model run forward from the moment of release and timing its own output is positive for all eight, and the
better a model fits, the better it reads out (0.69 between the two). So one can train several, keep the three with the
best validation score and average their ranks: 0.76.

The structured drift with free bits and 16 seeds:

| Readout, structured model | Mean over 16 seeds | Worst seed | Best seed by validation ELBO | Top 3 by ELBO |
|---|---|---|---|---|
| largest eigenvalue | +0.64 | -0.31 (2 of 16 negative) | +0.88 | +0.86 |
| simulated recovery rate | +0.66 | +0.08 (1 of 16 below 0.49) | +0.79 | +0.77 |

After eight seeds the simulated rate looked safe, with 0.49 as its worst value. The next eight included one at 0.08. No
single model can be trusted, whichever readout one uses; the average of the best three can. Pooling all 24 models
(`exp15b_sde_pool.py`):

| Models kept by validation ELBO | 1 | 3 | 5 | 8 | all 24 |
|---|---|---|---|---|---|
| Spearman of the rank-averaged simulated rate with k_rec | 0.79 | 0.78 | 0.74 | 0.75 | 0.71 |

For comparison, the plain mechanistic fit is wrong by less than 1%. It stays in the device, and the SDE stays a research
tool.

## 21. The pipeline with better fits (`exp18_pipeline_v04.py`)

Forecast and alarm had learned their settings from the old, noisier fits. Here they learn again from fits with a
personal prior, on the patients of section 14:

| Pipeline | Brier P(shock in 12 h) | Log-loss | AUROC | Median time-to-shock error | CQR interval width / coverage | Median lead time | False alarms per day |
|---|---|---|---|---|---|---|---|
| v0.3: population prior for every fit | 0.0507 | 0.175 | 0.976 | 8.5 h | 32.6 h / 0.81 | 13.1 h | 0.033 |
| v0.4: personal prior after 10 tests, priors re-learned | 0.0462 | 0.156 | 0.981 | 8.0 h | 32.9 h / 0.81 | 14.1 h | 0.044 |

Slightly better probabilities, half an hour less timing error, an alarm one hour earlier, and one more false alarm (4 of
30 stable stays), since the baseline is now known more tightly (0.066 against 0.072) and the alarm is more sensitive.
The first row reproduces section 14 exactly. The settings of that time are kept in `docs/results/eb_prior_v05.json`.

## 22. Four attempts to get past 0.46

All of them were judged on out-of-fold predictions of the training patients, so the test patients were not used for
choosing.

| Attempt | Experiment | Out-of-fold utility (train) | Test utility |
|---|---|---|---|
| v0.4 model (section 19) | exp16 | 0.451 | 0.459 |
| + 34 clinical features: shock index, pulse pressure, BUN/creatinine, worst value so far, deviation from the stay's own mean, change of labs since the first value, SIRS / qSOFA-like / partial SOFA counts | exp17 | 0.443 | not run (rejected) |
| same + deeper trees (63 leaves, learning rate 0.03) | exp17 | 0.450 | not run |
| same + positive class weight 3 | exp17 | 0.448 | not run |
| cost-sensitive training: each hour weighted by how much the utility gains from a correct decision, hours after onset + 3 h dropped | exp19 | 0.451 (0.452 with square-root weights) | 0.460 (3 seeds); across hospitals A to B 0.358, B to A 0.382 (v0.4: 0.375, 0.359) |
| GRU sequence model over the whole stay | exp20 | 0.332 | 0.335 (AUROC 0.79) |
| GRU + boosting ensemble, weight chosen out-of-fold (0.25) | exp20 | 0.456 | 0.460 |

The 34 clinical features make sense to a doctor, and the trees had already found them. Training on the score itself
changes nothing in the ranking. The recurrent network is much weaker and adds nothing to the mix. I read this as the
ceiling of hourly charts. To get further one needs other information, for instance the continuous signals in MIMIC-IV or
an active test.

## 23. Why the forecast was late (`exp21_realtime_pipeline.py`)

The v0.5 forecast was not randomly wrong. It was late, by about the same amount every time:

| True time to shock | Median signed error of the v0.5 forecast |
|---|---|
| 0-6 h | +0.4 h |
| 6-12 h | +11.0 h |
| 12-18 h | +12.7 h |
| 18-24 h | +8.9 h |

The square root holds near the fold only, and before the decline starts the patient sits on a plateau. A model that
knows neither explains the slow beginning by putting shock too far into the future. The new one has a length of the
decline D and a saturation S, both learned from the training patients (docs/04, section 16.1). Most weight went to D of
12-40 h and S of 10-40 h. The pure law keeps 8%, a straight decline a fixed 20% (section 26).

![Forecaster v0.6](figures/forecaster_v06.png)

Scored in real time on the test patients of sections 14 and 21, with every setting taken from the training patients:

| Monitor | Log-loss P(shock in 12 h) | Brier | AUROC | Median time-to-shock error (signed) | 80% CQR width / coverage | Sensitivity | Median lead time | False-alarm stays | Tests per day |
|---|---|---|---|---|---|---|---|---|---|
| v0.5 priors and settings | 0.157 | 0.046 | 0.981 | 8.0 h (+8.0 h) | 32.9 h / 0.81 | 100% | 15.8 h | 4 of 30 | 23.8 |
| v0.6 priors, v0.5 alarm settings | 0.088 | 0.026 | 0.988 | 2.4 h (+1.3 h) | 14.2 h / 0.81 | 100% | 15.8 h | 4 of 30 | 23.8 |
| **v0.6** (priors, schedule 3/6/10, alarm settings from training) | **0.088** | **0.025** | **0.988** | **2.4 h (+1.3 h)** | **14.2 h / 0.81** | 100% | 12.7 h | 3 of 30 | 23.8 |
| v0.6 with the repeat test before an alarm | 0.087 | 0.025 | 0.988 | 2.3 h (+1.3 h) | 14.0 h / 0.81 | 100% | 12.1 h | 2 of 30 | 24.2 |
| v0.6 without its two guards (section 26) | 0.081 | 0.024 | 0.989 | 2.0 h (+0.9 h) | 12.9 h / 0.80 | 100% | 12.7 h | 3 of 30 | 23.8 |

- Over the last day the forecast is off by 2.4 h where it had been 8 h late, and the interval is 2.3 times narrower with
  the same coverage. If the margin of the interval is taken from the 30 training patients, coverage falls to 0.74.
  Thirty patients are too few for that, and the margin has to be estimated again wherever the device is used.
- Two guards against a wrong model (section 26) cost 0.007 in log-loss and 0.4 h here.
- What had looked like physiological noise was one third misfit: it fell from 0.078 to 0.053.
- With the old alarm settings the new forecast keeps the old lead time of 15.8 h and the old 4 false alarms. The new
  settings come next.

## 24. Playing it in real time (`exp21_realtime_pipeline.py`)

Until now, forecasts at hour 8 had been computed with a prior that included test 10. That is not how a device lives.
From here on, each number is what the screen would have shown at that moment (docs/04, section 16.2). For v0.5 the
difference was below 0.001 in log-loss, so the older results were not flattered.

Alarm settings, 18 combinations on 60 + 60 training patients. The rule: longest lead time with at most 5% false-alarm
stays and at least 95% sensitivity.

| P(shock in 12 h) threshold | CUSUM budget (7 days) | Repeat test | Sensitivity | Median lead time | False-alarm stays (of 60) |
|---|---|---|---|---|---|
| 0.5 | 0.2 | no (v0.5) | 100% | 14.3 h | 11 |
| 0.5 | 0.2 | yes | 100% | 13.7 h | 4 |
| 0.7 | 0.05 | **no (picked)** | 100% | 13.4 h | 3 |
| 0.7 | 0.05 | yes | 100% | 13.0 h | 3 |

- The old settings gave a false alarm in 18% of the stable stays, as their budget of 20% permits.
- Repeating a suspicious test after 15 minutes removes false alarms that come from a single high value: 11 become 4, for
  0.6 h of lead time and half a closure more per day. With the strict budget the alarm ignores single values anyway, so
  the rule did not choose it. On the test patients it would have helped (3 to 2 of 30), but choosing it for that reason
  would be tuning on the test. It is available as `confirm_alarm=True`.

How soon is the personal prior useful? Error of the rate as shown on the screen, by test number:

| Personal prior | RMSE, tests 1-2 | Tests 3-5 | Tests 6-9 | Tests 10-12 | Median error, tests 3-9 |
|---|---|---|---|---|---|
| none | 2.8%, 1.8% | 2.4-3.8% | 1.9-3.2% | 3.1-3.4% | 0.9-1.3% |
| after 10 tests (v0.5) | 2.8%, 1.8% | 2.4-3.8% | 1.9-3.2% | 2.4%, 0.8%, 0.9% | 0.9-1.3% |
| at 3, 6 and 10 tests (v0.6) | 2.8%, 1.8% | 1.0-1.3% | 0.7-0.9% | 0.7% | 0.5-0.7% |
| from 3 tests only, frozen | 2.8%, 1.8% | 1.0-1.3% | 1.0-1.2% | 1.0-1.1% | 0.6-0.8% |

From the third test on, and refreshing it at the sixth and tenth is worth it. In the figure the error rises again after
test 22 for every version. Those are patients within three hours of shock, whose blood rush has almost vanished, and a
few fits miss (5.4% against 1.0% earlier; the median is 0.5% in both). For the forecast all this matters little
(log-loss 0.088, or 0.096 without any personal prior), because a patient varies by 5% from test to test and the fit is
wrong by 1-3%.

## 25. One patient who was always wrong (`exp23_skin_physiology.py`)

The average error was 4% and the median 0.5%, so somebody had to be far out. It was one stable patient with very dark
skin, whose rate came out 30-35% too low in every single test. The fit had settled in a second valley of the cost
surface, with a short blood rush and a high S_a. Started from a long blood rush, the same data gave a lower cost and the
right answer (0.0808, true value 0.0807, before 0.0597). Dark skin compresses the oxygen scale, here to 0.90, and that
opens the second valley.

`fit_vot` now tries both starts and keeps the better one, in about 80 ms. This is not the approach that failed in
section 13: that one varied S_a under plain least squares, this one varies the blood rush under the cost with priors,
where lower does mean better.

One person per skin type, as in section 8, had not been enough to see it. So: six types times 20 people, 10 tests for
the prior, 6 for the score.

| Fit | RMSE, all types | RMSE, type VI | People with mean bias over 5% | Worst person, type VI | 99th percentile of the error |
|---|---|---|---|---|---|
| one start, population prior (v0.5) | 4.1% | 7.8% | 5 of 120 (4 of them type VI) | -24% | 17.3% |
| two starts, population prior (v0.6) | 3.0% | 2.7% | 2 of 120 | -5.4% | 11.5% |
| one start, personal prior (v0.5) | 0.64% | 0.66% | 0 | +1.3% | 1.6% |
| two starts, personal prior (v0.6) | 0.64% | 0.66% | 0 | +1.3% | 1.6% |

In this group the personal prior alone had already removed the bias. For the patient who started all this it had not:
-32% before, 0.9% now. For all 60 test patients of section 23 the error after calibration fell from 4.3% to 0.67%, and
for type VI from 10.4% to 0.9%.

## 26. Is the new forecast good only at home? (`exp22_forecaster_robustness.py`)

It learned from one simulator and was tested on the same one. Here it meets seven others, 30 + 30 fresh patients each
(seed 22), with the v0.5 alarm rule for every version:

| Simulator | Log-loss v0.5 | v0.6 without guards | **v0.6** | AUROC v0.5 / v0.6 | Time-to-shock error v0.5 / v0.6 | 80% interval v0.5 / v0.6 |
|---|---|---|---|---|---|---|
| training configuration | 0.142 | 0.089 | **0.090** | 0.986 / 0.985 | 7.3 / 2.7 h | 26.1 / 11.8 h |
| vascular follower 2x slower | 0.173 | 0.096 | **0.097** | 0.982 / 0.984 | 10.2 / 3.1 h | 33.6 / 16.0 h |
| vascular follower 2x faster | 0.095 | 0.103 | 0.100 | 0.992 / 0.988 | 2.5 / 1.9 h | 12.7 / 10.0 h |
| coupling c = 1.0 | 0.094 | 0.086 | **0.083** | 0.993 / 0.992 | 3.0 / 2.0 h | 15.2 / 10.0 h |
| drift 2x faster | 0.256 | 0.220 | **0.215** | 0.917 / 0.903 | 12.2 / 5.4 h | 38.1 / 28.8 h |
| test-to-test noise doubled | 0.155 | 0.202 | **0.140** | 0.955 / 0.960 | 5.3 / 3.3 h | 25.4 / 17.6 h |
| H_level (no square root at all) | **0.169** | 0.627 | 0.231 | 0.986 / 0.990 | 7.0 / 5.2 h | 13.5 / 13.3 h |

- Timing is better everywhere, often two to three times.
- Without guards the model was too sure of itself in the two worlds that break its assumptions, more noise and another
  mechanism. Estimating the noise per patient solves the first. A straight line among the possible shapes softens the
  second, from 0.627 to 0.231, which is still behind v0.5 in log-loss and ahead in ranking and timing.
- How much belief to keep for the straight line is a choice:

| Share of the prior on the straight decline | 0.045 (training picks only) | 0.1 | **0.2 (shipped)** | 0.3 |
|---|---|---|---|---|
| Log-loss, training configuration | 0.088 | 0.089 | 0.090 | 0.092 |
| Log-loss, H_level | 0.297 | 0.263 | 0.231 | 0.210 |

The first column is from a development run with the same priors, the rest from this experiment. I took 0.2, which costs
0.001 at home. Real patients would have to decide what is right.

## 27. Four times more training data (`exp15_sde_seed_selection.py 8 structured_skew_freebits 640`)

Same model size, 150 epochs, 480 additional training tests, the same validation and test sets as in section 20:

| Readout | Training sequences | Mean over 8 seeds | Worst seed | Seeds with the wrong sign | Best by validation ELBO | Top 3 by ELBO, rank average | Corr(ELBO, readout quality) |
|---|---|---|---|---|---|---|---|
| eigenvalue of the slowest mode | 160 | 0.47 | -0.31 | 2 of 8 | 0.88 | 0.86 | 0.38 |
| eigenvalue of the slowest mode | 640 | **0.86** | **+0.63** | **0 of 8** | **0.92** | **0.91** | **0.74** |
| simulated rate | 160 | 0.65 | 0.49 | 0 | 0.79 | 0.77 | 0.10 |
| simulated rate | 640 | 0.70 | 0.54 | 0 | 0.68 | 0.67 | -0.31 |

The rows with 160 are the first 8 of the 16 seeds. The problem I had tried to solve with architecture and readouts was a
lack of data. With 640 tests the original eigenvalue works for every seed, and the validation score tells which model to
keep. The average of the best three reaches 0.91.

## 28. Trial and schedule with the v0.6 monitor (`exp02`, `exp07`)

Both scripts accept a file with settings, for example
`python experiments/exp02_lead_time_and_hypothesis.py 40 docs/results/eb_prior.json`. "Default" are hand-set priors,
"shipped" the learned ones.

| Experiment | Monitor | Occlusions per day (stable) | Sensitivity | Median lead time | False-alarm stays |
|---|---|---|---|---|---|
| virtual trial, 40 + 40 | default priors (v0.6 code) | 24 | 100% | 11.5 h (IQR 8.1-18.2) | 0 of 40 |
| virtual trial, 40 + 40 | shipped v0.6 priors | 24 | 100% | 15.3 h (IQR 10.7-22.3) | 3 of 40 |
| adaptive scheduling, 20 + 20 | default priors, hourly | 24.3 | 100% | 10.0 h | 0 of 20 |
| adaptive scheduling, 20 + 20 | default priors, adaptive | 9.0 (7.3) | 100% | 5.8 h | 0 of 20 |
| adaptive scheduling, 20 + 20 | shipped v0.6 priors, hourly | 24.3 | 100% | 12.0 h | 2 of 20 |
| adaptive scheduling, 20 + 20 | shipped v0.6 priors, adaptive | 11.8 (9.1) | 100% | 10.6 h | 1 of 20 |

- The default monitor gives the same trial as before (Bayes factor +22.4 and -5.0), so the new fit changed nothing
  there.
- Learned settings buy lead time with false alarms.
- The adaptive schedule profits most from the sharper forecast: 10.6 h of lead time where it had 5.8 h, for 11.8
  closures a day where it had 9.0.

## 29. Three weak points, fixed by rules set in advance (`exp24_v061_fixes.py`)

1. **Training on both hypotheses.** 60 septic patients with a tipping point, 30 with a plain decline, 60 stable. The
   straight line now earns its weight from data (29%, before a hand-set 20%). Cross-validation asked for wider priors
   (kappa 2.0, before 1.0).
2. **Separate patients for the interval.** 80 + 40 septic patients and 2,545 scored hours that the priors never saw. New
   margin: 1.45 h.
3. **A stricter alarm rule.** At most 2 false-alarm stays among 60 stable ones, at least 95% sensitivity, then the
   longest lead time. Chosen from thresholds 0.5 / 0.7 / 0.9, budgets 0.05 / 0.02 / 0.01, repeat test on or off:
   threshold 0.5, budget 0.05, no repeat (training: 100%, 15.1 h, 2 of 60).

Three groups to test on: the usual one (seed 21), a new one that no version had seen (seed 31, 30 + 60) and one in which
nobody has a tipping point (seed 41, 30 septic).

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

(The last group has only septic patients, so its log-loss cannot be compared with the others.)

- **False alarms** are the clearest gain: from 3 to 0 of 30 and from 6 to 1 of 60, with every septic patient still
  found, for about 1.5 h of lead time. The repeat test added nothing and stays off.
- **The interval** covers 0.74-0.82 where it had covered 0.37-0.74. Two groups are still a few points short of 80%. The
  guarantee holds for the mixture used to compute the margin, not for each kind of patient, and the forecast now runs 2
  to 4 h late for patients with a tipping point and 2 h early for the others.
- **The price** is a blunter forecast for patients with a tipping point: 3.0-4.0 h of error where it was 2.4-2.7 h, and
  an interval of 23-24 h where it was 12-13 h. That is what it costs not to know which story is true. If real patients
  favour the tipping point, the training mixture can move back.

The current settings are in `docs/results/eb_prior.json`, those of v0.6.0 in `eb_prior_v060.json`. On the seven foreign
simulators of section 26:

| Simulator | Log-loss v0.5 / v0.6.0 / **v0.6.1** | Time-to-shock error v0.5 / v0.6.0 / **v0.6.1** |
|---|---|---|
| training configuration | 0.142 / 0.090 / **0.097** | 7.3 / 2.7 / **3.0 h** |
| vascular follower 2x slower | 0.173 / 0.097 / **0.108** | 10.2 / 3.1 / **3.9 h** |
| vascular follower 2x faster | 0.095 / 0.100 / **0.092** | 2.5 / 1.9 / **2.1 h** |
| coupling c = 1.0 | 0.094 / 0.083 / **0.079** | 3.0 / 2.0 / **2.1 h** |
| drift 2x faster | 0.256 / 0.215 / **0.224** | 12.2 / 5.4 / **6.9 h** |
| test-to-test noise doubled | 0.155 / 0.140 / **0.143** | 5.3 / 3.3 / **4.3 h** |
| H_level | 0.169 / 0.231 / **0.163** | 7.0 / 5.2 / **4.5 h** |

v0.6.1 is ahead of v0.5 in both columns on all seven. Against v0.6.0 its timing is 0.1-1.5 h worse on the six that have
a tipping point, its log-loss there differs by about 0.01 in either direction, and it wins clearly on the one that has
none. The trial and the schedule of section 28 once more:

| Experiment | Monitor | Occlusions per day (stable) | Sensitivity | Median lead time | False-alarm stays |
|---|---|---|---|---|---|
| virtual trial, 40 + 40 | v0.6.0 priors | 24 | 100% | 15.3 h | 3 of 40 |
| virtual trial, 40 + 40 | **v0.6.1 priors** | 24 | 100% | 13.5 h (IQR 9.3-20.2) | **0 of 40** |
| adaptive scheduling, 20 + 20 | v0.6.1 priors, hourly | 24.3 | 100% | 11.5 h | 1 of 20 |
| adaptive scheduling, 20 + 20 | v0.6.1 priors, adaptive | 11.4 (8.7) | 100% | 9.5 h | 0 of 20 |

## 30. Real patients again, with matched controls (`exp25_passive_matched.py`)

The plan and the decision rule were written before the run; everything that changed afterwards is listed in
[infomatrix/analysis_plan.md](infomatrix/analysis_plan.md).

![Trends before sepsis](figures/infomatrix/passive_test.png)

654 cases with sepsis between hour 42 and hour 230. Each has 20 controls who never became septic, from the same
hospital, read at the same hour; the controls are 4,316 different stays. The quantity tested is the trend (Kendall's
tau) of an indicator over the 24 hours that end six hours before sepsis.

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

All eight intervals lie between 0.45 and 0.55, the range I had fixed beforehand as "no useful signal". Could the method
have missed something?

- The records do contain a sign of sepsis at that hour: the plain average heart rate gives 0.570 (95% interval
  0.537-0.602).
- Slowing that I added to real records is found. With 1.5 times the patient's own standard deviation, the
  autocorrelation of the heart rate finds it in every run, with 1.0 in 60% of the runs, with 0.5 never. Variance is much
  less sensitive (65% at 3.0).
- With shuffled labels the result is 0.500. Twelve other window settings give 0.457-0.531.
- At the hour of sepsis itself the variance of the heart rate reaches 0.540 (0.517-0.564, p = 0.001 before correction).
  Weak, and too late to warn anybody.
- 637 of 1,291 possible cases had fewer than 20 controls and were left out. 610 of them are in hospital A, where no
  patient without sepsis stayed beyond hour 58. After that hour all controls come from 221 unusually long stays in
  hospital B. With sepsis up to hour 58 (308 cases, plenty of controls in both hospitals) the eight values are
  0.483-0.519 and all intervals stay inside the range. After it (346 cases) they are 0.456-0.535 and some intervals are
  wider than the range.
- Compared with their own trend 36 hours earlier, 732 cases with sepsis from hour 78 on give 0.464-0.531, nothing
  significant.

This says nothing about signals recorded every second, about septic shock as the endpoint, or about slowing weaker than
about one standard deviation. Ghalati et al. (Sci Rep 2019;9:12888) report changes a median of 35 h before septic shock
in MIMIC-III with another measure, the surprise of a model, and also found variance and autocorrelation weaker.

The result is a reason to try an active probe. It is not evidence that one works.

## 31. Do septic patients recover more slowly after a cuff test? (`exp26_vot_literature.py`)

![Published occlusion tests](figures/infomatrix/vot_literature.png)

Five published studies report the slope of the recovery with its spread and the size of the groups. Pooled:

| Comparison | Studies | Pooled Hedges g (95% CI, Hartung-Knapp) |
|---|---|---|
| sepsis vs healthy volunteers | 4 | -1.89 (-3.27 to -0.52) |
| sepsis vs patients without infection | 3 | -0.87 (-2.28 to 0.54) |
| septic shock vs sepsis without shock | 2 | -0.90 (-3.17 to 1.38) |

By the rule I had set, "recovery is slower in sepsis" counts as confirmed. I would still be careful:

- With the first three studies the result was -2.14 (-4.44 to 0.16), "not confirmed". A wider search found a fourth that
  met the same criteria, and that turned the answer around. Remove any one of the four and the interval includes zero
  again.
- In the largest study (Shapiro 2011) septic patients without shock recovered as fast as patients without infection, 3.9
  against 3.8 %/s. Only those in shock were slow, 2.4 %/s.
- All studies compare groups of people who are already ill with others who are not. I found none that repeated the test
  every hour in one patient before shock. SepRx would have to do that.

## 32. The whole device on simulated patients (`exp27_device_in_the_loop.py`)

![Bedside screen](figures/bedside_screen.png)

All earlier experiments gave the monitor finished oxygen curves. Here nothing is finished. The firmware runs on a
simulated arm, inflates the cuff, searches for the blood pressure, switches its LEDs and sends lines. The bedside program
asks for the tests, checks the lines, fits the curves, plans the next test and raises the alarm. Only the arm and the
electronics around the processor are simulated.

12 septic patients with shock between hour 16 and 40, and 12 stable ones over 30 hours. Everything twice: calm, and with
rough handling. Rough means that 0.5% of the lines are lost and another 0.5% damaged, the arm moves in about every sixth
test, the light sensor is unplugged for an hour, and the rig restarts twice.

| | Calm | Rough |
|---|---|---|
| Alarm before shock | 12 of 12 | 12 of 12 |
| Lead time, median (shortest) | 8.5 h (5.4 h) | 7.6 h (5.1 h) |
| False alarms in stable patients | 0 of 12 | 0 of 12 |
| Tests a day in stable patients | 9.7 | 10.7 |
| Tests with a usable value | 383 of 383 | 341 of 400 |
| Error of the recovery time, median / 95% of tests below / worst | 0.5% / 1.3% / 2.1% | 0.4% / 1.4% / 2.0% |

- Disturbed tests are recognised and repeated. They cost about an hour of lead time, but none of them became a wrong
  value.
- The lead time is shorter than in section 29 (9.5 to 10.9 h). The groups here are small, and the adaptive schedule
  leaves up to four hours between tests in the quiet phase.
- An error of 0.5% is what the simulated arm allows. It has noise, movement, leaks and pulse waves, but no hair, no sweat
  and no cuff that sits a little differently after every turn. The mark for the real rig stays at 5%.
- The slowing was put into these patients by me. The experiment tests the device, not the hypothesis.

The first version of this chain measured up to 2.7% wrong, because the fit took the moment when the cuff reached its
target pressure as the start of the occlusion. The blood stops about four seconds earlier, when the pressure passes the
systolic value. The times now come from the pressure curve itself.
