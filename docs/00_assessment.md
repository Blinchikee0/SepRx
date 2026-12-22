# 00. Originality and research potential of SEPSIS-λ

Based on the SEPSIS-λ technical report (27.11.2026) and on the calculations and simulations in this repository.
All numbers below come from the simulator (`seprx.physio`) with stated assumptions, except section 4a, which uses the
public PhysioNet 2019 data. Nothing here has been tested on people. This is an assessment of the concept and the
tools, not a clinical claim.

## 1. Summary

| Criterion | Rating | Notes |
|---|---|---|
| Novelty of the loop "active probing, then alarm, then functional endotype" | high (8/10) | I could not find a complete system like this in the literature |
| Novelty of the individual parts | medium (4-6/10) | VOT with NIRS, critical slowing down, endotypes and deformability cytometry are each known |
| Testability | high | there is a falsifiable prediction (square-root law, section 4) and failure criteria stated in advance |
| Engineering feasibility, patch | medium | doable, but four parameters from the report need to change (section 3) |
| Engineering feasibility, ImmunoChip | low to medium | the bottleneck is TNF sensor sensitivity at 30 min (section 3.7) |
| Potential for competitions and papers | very high | at least 5 separate projects that need no patients (section 5) |
| Clinical potential | high but far off | 5-10 years and multicentre trials |

The strongest part of the project is not the device but the hypothesis, because it makes a sharp prediction. If sepsis
is a saddle-node bifurcation, then the recovery rate after a standard perturbation should fall to zero following a
square-root law at the moment of collapse. That can be tested, and the project can be built around that test.

## 2. What is new and what is already known

Already known (which is good, there is something to build on):

- Critical slowing down as an early warning of transitions in ecology and climate (Scheffer et al., Nature 2009;
  Dakos et al., PLoS ONE 2012). In medicine, "dynamic indicators of resilience" (Olde Rikkert et al., Crit Care Med
  2016; Scheffer et al., PNAS 2018, "Quantifying resilience of humans and other animals").
- Measuring resilience actively, through the recovery rate after a perturbation, has been shown in a living system
  (Veraart et al., Nature 2012, cyanobacteria). So "perturb the system and measure the response" is an accepted idea,
  but nobody has done it hourly and automatically in human physiology.
- The law "return time scales as (mu - mu_c)^(-1/2)" near the threshold: Wissel, Oecologia 1984.
- VOT with NIRS and its prognostic value in sepsis: the Crit Care papers (2011, 2016) cited in the report.
- MALS and immunoparalysis endotypes and endotype-guided treatment: PROVIDE, ImmunoSep (JAMA).

New in SEPSIS-λ:

1. Automated VOT as a time series (the tau_rec trajectory, each patient is their own control).
2. The patch alarm triggers a blood draw, not a treatment, which lowers the cost of a false alarm.
3. A functional endotype at the bedside instead of flow cytometry.

Added in this repository (not in the report):

4. An information-theoretic argument for active over passive measurement (Cramer-Rao bounds plus robustness).
5. A Bayesian tipping forecast built on the square-root law, and a Bayes factor as the Phase 3 endpoint.
6. Bayesian adaptive scheduling of occlusions (optimal experimental design): 63% fewer occlusions.
11. A personal prior from the patient's own first tests, which makes the recovery-rate estimate five times more
    accurate and its intervals honest (v0.4-v0.5); since v0.6 it starts at the third test.
12. A tipping model that knows where the square-root law holds: a plateau before the drift starts and saturation far
    from the fold, with both sizes learned by empirical Bayes, and trained on a mix of patients from both hypotheses
    (v0.6.1). The time-to-shock forecast error falls from 8-10 h to 3-4 h, and false alarms from 4 of 30 to 0 of 30
    stable stays (experiments 21 and 24).
7. A self-starting CUSUM with a false alarm budget calibrated by the Brook-Evans method.
8. A model-data consistency check using a parametric bootstrap of DMD (guards against out-of-distribution data).
9. Oscillometry on the same cuff (so "SBP + 30" needs no external BP monitor) and a QC check for incomplete occlusion.
10. A design space study for the ImmunoChip: which aptamer affinity and incubation time are actually needed.

## 3. Where the report needs fixing (checked by calculation)

### 3.1. "Variance and autocorrelation contain lambda_1 multiplied by D" is not accurate

For an Ornstein-Uhlenbeck process the lag-1 autocorrelation is $\varphi = e^{\lambda_1\Delta t}$ and does not depend
on D. Only the variance depends on D. The two get mixed up only because of (a) measurement noise, (b) coloured noise,
(c) non-stationarity. A reviewer will spot this. The correct statement and a numerical check are in
[04_mathematics.md](04_mathematics.md) section 3 and experiment 1:

| Scenario (lambda = -0.02 1/s) | AR(1) OLS bias | gamma(2)/gamma(1) bias | Active probe bias |
|---|---|---|---|
| ideal OU plus measurement noise | +207% | +5% | -1% |
| non-stationary noise D(t) | +110% | +12% | 0% |
| coloured noise (tau = 60 s) | +120% | -96% (false "slowing") | +1% |
| lambda drifting inside the window | +467% | +97% | +14% |

In terms of precision (Cramer-Rao bounds), one 2-minute probe is about as good as an hour of passive recording, and 6
hours of passive recording is even better, provided the system stays stationary for 6 hours, which it does not near
collapse. So the real advantage of active probing is that it is unbiased and robust, not that it is more precise.
That is how it should be written.

### 3.2. "Extrapolating lambda_1(t) to zero" uses the wrong functional form

Near a saddle-node $\lambda_1 \propto -\sqrt{\mu-\mu_c}$, and with a linear drift in $\mu(t)$ we get
$\lambda_1 \propto -\sqrt{t_c - t}$. A linear extrapolation of lambda_1 is biased. The quantity that is linear in time
is $\lambda_1^2$. The Bayesian forecast in this repo uses that form with a floor ([04](04_mathematics.md), section 6).

### 3.3. "SBP + 30 mmHg" requires knowing SBP

Solution: every inflation is also an oscillometric BP measurement (fixed-ratio method). Implemented in Python and in
the firmware. On the simulated bench the online estimate is off by -4 to -0.5 mmHg. As a side effect the patch gets
an hourly BP reading.

### 3.4. Cuff and optics geometry

- Optics under the bladder measure compressed tissue. The optical head should sit about 2 cm distal to the bladder.
- The forearm has two bones and interosseous arteries, and a narrow cuff needs more pressure. Occlusion completeness
  has to be checked: with full occlusion the desaturation is linear, with residual inflow it is exponential and slows
  down. There is now a QC feature, "desaturation slowdown" (normal 0.98 or more, incomplete occlusion 0.79-0.85).
- A 120 s recovery window is too short near collapse because tau grows. The window should be adaptive, at least
  3 tau_rec.

### 3.5. A 200 mAh battery for 7 days does not add up

`hardware/power_budget.py`: the report's scenario needs about 700 mAh. With on-device processing about 460, and with
adaptive scheduling as well about 320 mAh. Recommendation: a 500 mAh LiPo (503035) and only features over BLE.

### 3.6. 24 occlusions a day is the main Phase 0 risk

Bayesian adaptive scheduling (experiment 7; v0.6 forecaster: 11.8 a day with a median lead time of 10.6 h, see
docs/06, section 28). With the default priors: 9.0 occlusions a day (7.3 in stable patients) instead of 24, with
100% sensitivity and a median lead time of 5.8 h instead of 10.0 h (6.3 h in v0.5). The trade-off can be tuned.

### 3.7. 30 min incubation with an aptamer TNF sensor is the riskiest part

TNF secretion in whole blood after LPS is a cascade (signalling, mRNA, protein) and starts like $t^3$. After 30 min
there is little protein (about 100 pg/mL in our model, roughly 2 pM of trimer). A typical aptamer has K_d around 1 nM,
which gives about 0.2% occupancy, below the noise. Experiment 4 (ferritin and TNF only): K_d = 1 nM at 30 min gives
AUROC 0.80; K_d of 10 pM or lower at 30 min gives 0.975; K_d = 100 pM at 60 min gives 0.97. So either a sensor with
K_d of 10 pM or lower (a sandwich with amplification, magnetic bead pre-concentration), or a 60 min incubation, or an
extra channel: "functional mechanophenotyping" (leukocyte deformability before and after LPS; our proposal, not yet
tested).

### 3.8. "lambda_1 is the Jacobian eigenvalue at the estimated state": which state matters

Experiment 6: the Jacobian of the learned latent SDE at the resting point does not track k_rec (Spearman -0.32), but
at the current state right after cuff release it does (Spearman +0.76, p = 5e-10), without labels. The hyperaemic mode
is not excited at rest, which is exactly why an active probe is needed. One more argument for the report's idea.

Later check (v0.4, exp. 15): with 8 seeds the eigenvalue readout turned out to be unstable, its sign changes with the
seed, so the single-seed 0.76 was a lucky draw. Reading the rate from the model's simulated response after release
instead is stable (positive on all 8 seeds, 0.76 for the top three by validation ELBO). The conclusion above holds for
that readout.

## 4. The central hypothesis in falsifiable form

> H_dyn: the reoxygenation rate after a standard occlusion reflects the dominant eigenvalue of the systemic dynamics,
> and as septic shock approaches it decreases as $k(t)=a+b\sqrt{(t_c-t)_+}$.
>
> H_level: it is "just a good severity biomarker" that declines without a singularity (roughly linearly).

The square-root form is the asymptotic one, valid close to the fold. For forecasting, v0.6 uses a family that contains
it and also allows a plateau before the drift and saturation far from the fold (docs/04, section 16.1); the Bayes
factor below still tests the pure law against a linear decline, so the falsifiable statement is unchanged.

The Bayes factor between the two families has a closed form (`seprx.ews.tipping.bayes_factor_sqrt_vs_linear`).
Virtual Phase 3 (experiment 2, 40 patients per arm, v0.5 monitor): median log BF +22.4 under H_dyn and -5.0 under H_level. With a
threshold of log BF > 5 the power is 100% and the false positive rate 10%. This is a ready pre-registered endpoint, and
either outcome is a result: confirmation is new knowledge about sepsis, rejection means the patch stays a biomarker and
the ImmunoChip stands on its own.

## 4a. First check on real data (v0.2, PhysioNet 2019, 40,336 patients)

- Passive critical slowing down trends in hourly vital signs do not predict sepsis 6 h ahead: matched AUROC 0.478-0.524
  for eight indicators, 654 cases with 20 controls each (v0.7; the first look in v0.2 had a flaw in its controls, see
  [06_results.md](06_results.md), sections 15 and 30).
- A strong early warning model does not get physiological information from them either. The apparent gain
  (AUPRC 0.108 to 0.183) came entirely from the HR-MAP correlation computed on forward-filled series. That feature
  encodes the nurses' charting pattern. Computed only on hours that were actually measured, it adds nothing
  (0.115 to 0.120).
- So hourly ICU data do not carry a usable resilience signal. That motivates an active probe but does not prove that one
  works; for that, see the published occlusion tests in [06_results.md](06_results.md), section 31. A separate methods lesson: "dynamics" features on forward-filled series are easy to
  confuse with charting artefacts.
- For a research project this is a finished result on open data (CC BY 4.0) with no credentialing or ethics approval
  needed: [06_results.md](06_results.md), sections 15 and 30.

## 5. Research projects that need no patients and no money

| # | Project | What you need | Level |
|---|---|---|---|
| P1 | Active vs passive measurement of resilience: Cramer-Rao bounds and robustness | this code | school or student conference, complex systems paper |
| P2 | The square-root law as a falsifiable test of critical slowing down in sepsis, with a Phase 3 plan | code plus MIMIC-IV (after the ethics course) | paper or preprint |
| P3 | Bayesian adaptive probing: 63% fewer occlusions without missing a patient | code | biomedical engineering conference |
| P4 | Dynamic NIRS metrics are less sensitive to skin tone (StO2 bias up to -4 points, k_rec 2% or less) | code plus a bench test on volunteers (with consent) | a very current fairness topic |
| P5 | Self-supervised eigenvalue identification with a latent neural SDE | code, no GPU needed | ML workshop |
| P6 | ImmunoChip sensor requirements from a design space study | code | engineering competition |
| P7 | Bench rig (step 2 of the report): repeatability of tau_rec on yourself under exercise or cooling | about 150-250 USD of parts | invention competition |
| P8 | Is there a critical slowing down signal in routine ICU data? A negative result on 40k patients and the charting artefact trap | code plus open PhysioNet 2019 data (one command to download) | the strongest candidate: real data, an honest negative result and a methods lesson |

Suggested plan: for the next competition, P1 + P2 (theory and simulation, no risk) and P7 (bench rig, on yourself
only, after calibration and after checking the safety layers). Clinical phases only with a medical co-author and an
ethics committee.

## 6. Limits of this assessment

- The simulator was built to reproduce the report's hypotheses. It does not prove that they hold in nature.
- The immune synthetic data (TNF kinetics, cell morphology) rest on assumptions that have to be replaced by
  measurements.
- The literature references were written from memory and must be checked before submitting anything.
