# SepRx

Code, hardware and experiments for **SEPSIS-λ**, a research concept for catching septic shock early and telling
which immune state a septic patient is in.

![How one measurement works](docs/figures/how_it_works.png)

## The idea in short

Two questions matter for a patient with an infection: when will they tip into septic shock, and what is their
immune system doing (overreacting or shut down)?

1. **A forearm patch measures resilience directly.** Every hour or so it inflates a small cuff for 60 seconds, lets it
   go, and watches with near-infrared light how fast tissue oxygen comes back. A healthy system bounces back quickly.
   If shock is a tipping point (a saddle-node bifurcation), the recovery rate should fall towards zero along a
   square-root curve before shock. That gives a prediction that can be tested and proven wrong.
2. **An alarm triggers a blood test, not a treatment.** 100 uL of blood goes into a benchtop cartridge reader
   (ImmunoChip) that estimates the immune endotype (MALS, immunoparalysis or intermediate) in about an hour, as a
   conformal prediction set. When the set is ambiguous the reader says so instead of guessing.

This is not a medical device. Nothing here has been tested on patients. Read the safety rules in
[docs/07_build_guide.md](docs/07_build_guide.md) before building anything.

## What a run of the whole loop looks like

![Demo of the monitoring loop](docs/figures/demo_screen.png)

A simulated patient drifting towards shock. The recovery time (left) starts to climb, the forecaster (middle) raises
the probability of tipping, and the alarm fires at hour 18, 10 hours before shock. The blood test (right) gives MALS
with probability 0.92, and the 90% conformal set holds only MALS. Had it held both MALS and immunoparalysis, the
screen would say "DISCORDANT, do not use for drug choice". Reproduce it with
`python -m seprx demo --out demo.png --priors docs/results/eb_prior.json`.

## Results

### Real ICU data: hourly vital signs do not show it coming

The first thing to check was whether the idea is needed at all: maybe ordinary ICU vital signs already show the
critical slowing down. I tested that on the open PhysioNet/CinC 2019 data (40,336 ICU stays from two hospitals,
2,932 sepsis cases).

![PhysioNet results](docs/figures/realdata_physionet.png)

- **A.** Six hours before sepsis, trends in variance and autocorrelation of heart rate, blood pressure, breathing rate and
  SpO2 are at chance level: matched AUROC 0.48-0.52, and all eight 90% intervals stay inside 0.45-0.55, the range fixed in
  advance as "no useful signal". 654 cases, each with 20 patients of the same hospital read at the same hour. The mean
  heart rate does differ in the same patients (0.57), and artificial slowing added to real records is found, so the
  method is not blind.
- **B.** In a gradient boosting early warning model, one "dynamics" feature seemed to nearly double the AUPRC. It
  turned out to be an artefact: computed on forward-filled data it encodes when nurses chart, not how the heart and
  vessels interact. Computed only on hours that were actually measured, it adds nothing.

So routine hourly data do not carry a usable resilience signal. That is the reason to try an active probe, not a proof
that one works.

### Published occlusion tests: recovery is slower in sepsis, mostly in shock

![Published occlusion tests](docs/figures/infomatrix/vot_literature.png)

Four published studies compared the recovery slope in sepsis with healthy volunteers: pooled Hedges g -1.89 (95% CI -3.27
to -0.52). The support is thin. Without any one of the four studies the interval includes zero, and in the largest study
patients with sepsis but no shock recovered as fast as patients without infection. I found no published
hourly tests in the same patient before shock. Details: [docs/06_results.md](docs/06_results.md), sections 30 and 31.

The early warning model itself is strong. In v0.4 I found that its early stopping was split by row, so hours of the
same patient leaked into validation and training never stopped. With a validation set of whole patients:

![PhysioNet models](docs/figures/physionet_models.png)

Challenge utility 0.40 (clinical features) and 0.46 (all features) within a hospital, and the biggest gain where it
was weakest: trained on hospital A and tested on hospital B the utility went from 0.20 to 0.29 (clinical) and from
0.30 to 0.38 (all features). The threshold taken from the training hospital is within 0.002-0.015 of the best one
possible on the new hospital. Four further attempts (34 engineered clinical features, training on the utility
itself, deeper trees, a GRU sequence model and its ensemble with boosting) all end at the same 0.45-0.46, so this is
the ceiling of hourly charting data rather than of the model. Details: [docs/06_results.md](docs/06_results.md),
sections 15, 19 and 22.

### Simulation: active probing, forecasting, scheduling

| | |
|---|---|
| ![Active vs passive](docs/figures/exp01_passive_vs_active.png) | ![Lead time and hypothesis test](docs/figures/exp02_lead_time_hypothesis.png) |
| Passive indicators are biased by about 100% under coloured noise, drift or non-stationarity. One active probe stays within 14%. | Virtual trial with 40 + 40 patients: alarm before shock in all 40, median lead time 11.5 h, no false alarms in 40 stable stays, and the Bayes factor separates the square-root hypothesis from a plain biomarker. |

Other numbers from the simulator:

| Result | Value | Where |
|---|---|---|
| Occlusions needed per day with Bayesian adaptive scheduling, without missing a patient (lead time kept) | 9.0 instead of 24 (5.8 h); 11.4 with the v0.6.1 forecaster (9.5 h) | exp. 7 |
| TNF sensor affinity needed for a 30 min assay | K_d of 10 pM or better | exp. 4 |
| Recovery rate read out by a neural SDE without labels: with 4 times the training data every seed works (worst +0.63), ensemble of the 3 best by validation ELBO | Spearman 0.91 (was 0.77-0.86, with single seeds failing) | exp. 15, 15b |
| Error of k_rec over skin types I-VI crossed with 20 physiologies each (absolute StO2 is off by up to 4 points) | 3.0% from one test (type VI: 2.7%, was 7.8% before the fit fix), 0.64% with the personal prior | exp. 8, 23 |
| Coverage of the 80% time-to-shock interval before / after conformal correction | 68.5% / 86.6% | exp. 9 |

### Forecasting the time to shock (v0.6.1)

![Forecaster v0.6](docs/figures/forecaster_v06.png)

- **A.** The v0.5 forecast was 8-13 h late whenever shock was more than 6 h away. The square-root law it relied on
  holds only close to the tipping point; further away the slow vascular response limits the recovery rate, and before
  sepsis starts the patient sits on a plateau. The new model has both, with their sizes learned from training
  patients, plus a straight decline for the case that the critical-slowing hypothesis is wrong. Scored in real time:
  median time-to-shock error 8-10 h to 3-4 h, AUROC of P(shock within 12 h) 0.98 to 0.99. v0.6.0 was sharper
  (2.4-2.7 h) on patients that follow the square-root law, but overconfident when they do not: v0.6.1 learns from a
  mix of both kinds of patients and keeps its 80% interval honest under both (0.74-0.82 coverage, v0.6.0 0.37-0.74).
- **B.** The personal profile now starts at the third test and is refreshed at the 6th and 10th, so the recovery
  rate is accurate to about 1% from the third hour instead of the tenth.
- Alarm settings chosen on training patients with a rule fixed in advance (at most 2 false alarms in 60 stable
  stays): every septic patient alarmed, a median 9.5-11 h before shock, and false alarms in 0 of 30 and 1 of 60
  stable stays on two test cohorts (v0.6.0: 3 of 30 and 6 of 60; v0.5: 4 of 30 and 11 of 60).
- While checking these numbers I found one patient with very dark skin whose recovery rate came out 30% low on every
  test: the fit stopped in a second, wrong minimum. The fit now also starts from a second point and keeps the better
  answer, which brings the darkest skin type from 7.8% to 2.7% error on single tests.

### Honest uncertainty

![Calibration fixes](docs/figures/calibration_v03.png)

- **A.** The plain deep endotype network is badly calibrated and unstable (17.5% of its sets mix MALS with
  immunoparalysis, accuracy ±0.06 between seeds). Temperature scaling and a wide-and-deep head, which starts from the
  logistic regression on ferritin and TNF, bring it to 0.9% and ±0.01. The simple classifier on ferritin and TNF is
  still the best, and it is the one the reader uses.
- **B.** With a fixed population prior the recovery-rate fit was biased along a likelihood ridge, and its 95%
  interval covered the true value only 80-86% of the time. The patch measures the same person many times, so the
  monitor fits the patient's own tests jointly (from the third test on, refreshed at the 6th and 10th) and uses the
  result as a personal prior. On new virtual patients the error drops from 2.6% (3.6% before the v0.6 fit fix) to
  0.7%, and the 95% interval covers 95% of the time.

## Hardware

![Printed parts](docs/figures/hardware_gallery.png)

All printed parts are parametric and rebuild into STL files and A3 drawings with one command. The complete device with every
bought part in place is a [Fusion model](hardware/cad/fusion/README.md), and the cables are on one
[wiring diagram](hardware/electronics/wiring_diagram.pdf). A test compares the circuit, the model, the parts list and the firmware
pins. The rig itself is not built yet.

![Bench rig, open box](hardware/cad/renders/assembly_bench_open.png)

The bench rig uses off-the-shelf modules (ESP32-S3, ADS1256, OPT101, a blood pressure pump and a normally open
valve) for roughly 200-300 USD. Parts list: [hardware/bom/bench_v0.csv](hardware/bom/bench_v0.csv).

| Drawing | Safety circuit |
|---|---|
| ![Drawing of the optode holder](hardware/cad/drawings/optode_holder.png) | ![Safety chain](hardware/electronics/schematic_2_safety.png) |

The cuff can only stay inflated while three independent layers agree: the firmware (pressure cap, time limits,
watchdog), a hardware 555 timer window with its own pressure comparator and a hard-wired STOP button, and the physics
of a normally open valve plus a mechanical relief valve. The firmware state machine passes 10 of 10 scenarios in a
host simulator, and the Arduino part is compiled in CI with all warnings as errors.

## How to check it yourself

```powershell
python -m pip install -e ".[dev,ml,cad]"
```
```powershell
python -m pytest
```
```powershell
python -m seprx demo --out demo.png
```
```powershell
python hardware/cad/build.py
```

- 104 tests cover the physics, the estimators (against closed forms and Monte Carlo), causality of the real-data
  features, the conformal guarantees, the calibration code, the personal prior, the tipping model shapes, the
  real-time alarm logic, the bench log parser and the demo.
- GitHub Actions runs lint, the tests on Python 3.10 and 3.12, the CAD build, the firmware simulator and a compile
  check of the Arduino code on every push.
- Every number above comes from a script in `experiments/` with a fixed seed. Raw outputs are in `docs/results/`.
- Real data: `python -m seprx.data.physionet2019 download` fetches the PhysioNet 2019 files and checks their MD5
  sums, then `python experiments/exp25_passive_matched.py` reproduces section 30 in about half a minute and
  `python experiments/exp12_physionet2019.py` the early warning models of section 15.

## Documentation

| | |
|---|---|
| [00 Assessment](docs/00_assessment.md) | what is new, what is known, what in the original report had to change |
| [01 Architecture](docs/01_architecture.md) | the loop, one VOT cycle, data flow, safety layers |
| [02 Patch hardware](docs/02_patch_hardware.md) | parts, printed parts, cycle protocol, power budget |
| [03 ImmunoChip](docs/03_immunochip.md) | cartridge, reader, sensor requirements |
| [04 Maths](docs/04_mathematics.md) | fold and square-root law, Fisher information, VOT model, forecast, CUSUM, conformal sets |
| [05 ML](docs/05_ml.md) | latent neural SDE, cell encoder, endotype models, calibration |
| [06 Results](docs/06_results.md) | all experiments with tables, current numbers at the top |
| [07 Build guide](docs/07_build_guide.md) | from nothing to the first measurement |
| [08 Validation and ethics](docs/08_validation_ethics.md) | study phases, sample sizes, ethics |
| [09 Real ICU data](docs/09_step1_mimic.md) | PhysioNet 2019 and MIMIC-IV pipelines |
| [Poster](docs/poster/SepRx_poster.pdf) | A1 poster for a science fair |
| [Infomatrix 2027](docs/infomatrix/README.md) | documentation, analysis plan, slides, poster and checklist for the competition |

## Repository layout

```
seprx/          Python package
  physio/       simulators: fold dynamics, tissue oxygen during VOT, NIRS optics, oscillometry, virtual patients
  signal/       VOT fitting and quality control
  ews/          early warning: passive indicators, Fisher information, tipping forecast, CUSUM, adaptive scheduling
  koopman/      DMD cross-check
  conformal/    conformal prediction, temperature scaling
  endotype/     synthetic immune cohort, TNF sensor model, classical classifier
  ml/           latent neural SDE, Set Transformer, SimCLR encoder (needs torch)
  data/         PhysioNet 2019 and MIMIC-IV pipelines
  pipeline/     the closed loop and the clinician screen
experiments/    one script per experiment
hardware/       CAD, drawings, schematics, parts lists, power budget
firmware/       ESP32-S3 bench firmware and host simulator
tests/          pytest suite
```

## Limitations

- Apart from the PhysioNet analysis and the published occlusion tests, results come from simulators that were built around the hypotheses. They show
  that the methods work, not that the hypotheses are true.
- The immune side (TNF kinetics, cell images) is synthetic.
- The bench rig has not been built yet. The Arduino part of the firmware is compiled against stub headers in CI,
  not yet against the real ESP32 libraries.
- The references in the Infomatrix documentation were checked against PubMed and Crossref. Those in the older concept
  documents were not.

## Data and licence

PhysioNet/CinC Challenge 2019 data: Reyna MA et al., Crit Care Med 2020;48(2):210-217, doi:10.13026/v64v-d857
(CC BY 4.0). The data are not stored in this repository.

Code and designs: MIT licence, see [LICENSE](LICENSE). Research and teaching use only, not for clinical decisions.
