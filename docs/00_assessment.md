# 00. What is new here, what is not, and what I had to correct

The project started with a technical report on SEPSIS-λ (27 November 2026). This document goes through that report with
a calculator and a simulator: which claims hold, which need other numbers, and which parts of the idea had been
published before. Section 4a and nothing else uses data from real patients. The literature below was collected from
memory while the concept was written, so check each reference before citing it; the references that were verified are in
the Infomatrix documentation.

## 1. In short

| Question | My rating | Why |
|---|---|---|
| Is the whole loop new (probe, alarm, blood test for the immune state)? | 8 of 10 | I found no published system that does all three |
| Are the parts new? | 4 to 6 of 10 | cuff tests with near-infrared light, critical slowing down, sepsis endotypes and cell deformability all exist separately |
| Can it be tested? | yes | the square-root law of section 4 can turn out wrong |
| Can the patch be built? | with work | four numbers in the report had to change (section 3) |
| Can the ImmunoChip be built? | uncertain | the TNF sensor would have to be about a hundred times better than a typical one (section 3.7) |
| Is there clinical use? | possible, 5 to 10 years away | it would take trials in several hospitals |

If I had to keep only one thing, I would keep the hypothesis and drop the device. It says something specific: if sepsis
tips over the way a saddle-node bifurcation does, then the recovery rate has to fall to zero along a square root of the
time that is left. A measurement can contradict that.

## 2. What others have done

- Systems near a transition recover slowly. This was shown for lakes and climate (Scheffer et al., Nature 2009; Dakos et
  al., PLoS ONE 2012), and physicians proposed it for disease (Olde Rikkert et al., Crit Care Med 2016; Scheffer et al.,
  PNAS 2018).
- Measuring it with a push has been done in a living system: Veraart et al. (Nature 2012) disturbed cyanobacteria and
  timed the return. I know of nobody who has done it hourly and automatically in people.
- The law "return time grows as (mu - mu_c)^(-1/2)" is from Wissel (Oecologia, 1984).
- The cuff test itself, called the vascular occlusion test or VOT, has been used in sepsis research for years, always as
  a single examination.
- The immune endotypes MALS and immunoparalysis, and treatment chosen by them, come from the PROVIDE and ImmunoSep
  studies.

What the report added to this: the cuff test as a time series in which every patient is their own control; an alarm that
leads to a blood test and not straight to treatment, so that a false alarm costs little; and an immune test at the
bedside.

Working on the code added more:

1. a calculation (Cramer-Rao bounds and a robustness test) of what a push gives you that watching does not;
2. a forecast of the time to shock built on the square-root law, and a Bayes factor that tells the law from a plain
   decline;
3. a forecast that also knows the flat part before the decline and the region where the law stops being valid, which cut
   the timing error from 8-10 h to 3-4 h;
4. a schedule that closes the cuff only when the answer is worth it (63% fewer closures);
5. a personal reference from the patient's first tests, which makes the recovery rate about five times more exact;
6. an alarm whose false alarm rate is set in advance;
7. a check that the measured curve could have come from the model at all;
8. blood pressure from the same cuff, and a test for a cuff that did not close completely;
9. a map of which sensor and which waiting time the ImmunoChip needs.

## 3. Corrections to the report

### 3.1. Which passive signal is confused by what

The report said that both variance and autocorrelation mix the recovery rate with the noise strength D. For
autocorrelation this is wrong. In an Ornstein-Uhlenbeck process the lag-1 autocorrelation is
$\varphi = e^{\lambda_1\Delta t}$, with no D in it. The mixing appears only after measurement noise, coloured noise or a
drift is added. How bad it gets, for a true rate of -0.02 per second:

| Situation | AR(1) by least squares | gamma(2)/gamma(1) | One active probe |
|---|---|---|---|
| textbook process plus measurement noise | +207% | +5% | -1% |
| noise strength changes with time | +110% | +12% | 0% |
| coloured noise, 60 s | +120% | -96%, looks like slowing | +1% |
| the rate itself drifts in the window | +467% | +97% | +14% |

The probe does not win on precision. By the Cramer-Rao bound two minutes of probing are worth about one hour of
watching, and six hours of watching are worth more, as long as nothing changes during those six hours. Near a collapse
something always changes. So the argument for the probe is that its answer is not biased.

### 3.2. A straight line to zero

The report extrapolated $\lambda_1(t)$ to zero with a straight line. Near a fold $\lambda_1 \propto -\sqrt{t_c - t}$, so
the line misses. The square of the rate is what falls linearly with time. The forecast uses that form
([04](04_mathematics.md), section 6).

### 3.3. "Inflate to systolic plus 30"

For that you need the systolic pressure. The cuff can supply it: pulsations in the cuff during inflation give blood
pressure, the way an automatic cuff at the pharmacy does it. In the simulated rig the estimate is 0.5 to 4 mmHg too low.
An hourly blood pressure comes for free.

### 3.4. Where the light sensor sits

Under the inflated bladder the sensor would look at squeezed tissue. It has to sit about 2 cm further down the arm. The
forearm also has two bones with an artery between them that a narrow cuff may not close. A complete closure shows as a
straight fall of the oxygen curve; with a leak the fall flattens. The ratio of the two halves of the fall is now a
quality check (above 0.98 when closed, 0.79 to 0.85 when leaking). Close to a collapse, recovery is slow, and 120 s of
recording may be too short for it; three time constants are the minimum.

### 3.5. The battery

200 mAh do not last seven days. The scenario in the report needs about 700 mAh. If the patch computes the features
itself and does not send the raw signal, 460 mAh are enough, and with the adaptive schedule 320. I planned for 500
(`hardware/power_budget.py`).

### 3.6. 24 closures a day

Nobody knows how an arm takes that for a week, and it is the first thing a safety study would have to find out. The
adaptive schedule needs about 9 closures a day (7.3 in stable patients), misses nobody in the simulation, and gives up
part of the warning time: 5.8 h of lead time against 10.0 h. With the later forecast it is 11.4 closures and 9.5 h.

### 3.7. TNF in 30 minutes

White blood cells need time to make TNF: first the signal, then the RNA, then the protein, so the amount starts like
$t^3$. After 30 minutes my model has about 100 pg/mL, roughly 2 pM. A typical aptamer binds with K_d around 1 nM, which
means 0.2% of it is occupied, less than the noise.

| Sensor and waiting time | AUROC with ferritin and TNF |
|---|---|
| K_d 1 nM, 30 min | 0.80 |
| K_d 100 pM, 60 min | 0.975 |
| K_d 10 pM, 30 min | 0.98 |

Either the sensor gets much better (amplification, magnetic beads), or the test takes an hour, or a second channel
helps: how soft the cells are before and after contact with LPS. That last one is my own suggestion and has not been
tested.

### 3.8. Where to read the eigenvalue

The report wanted the leading eigenvalue at the current state. In a neural model trained on simulated cuff tests that
eigenvalue says nothing about recovery while the arm is at rest, and a lot right after the cuff opens. That makes sense,
because at rest the relevant motion is not excited. The first number I got for it (Spearman 0.76) was a lucky random
seed, which came out when I trained eight models. Four times more training data made the readout stable
([06](06_results.md), sections 20 and 27).

## 4. The hypothesis, written so that it can fail

> H_dyn: the speed of reoxygenation after a standard occlusion follows the leading eigenvalue of the patient's dynamics,
> and falls as $k(t)=a+b\sqrt{(t_c-t)_+}$ when shock approaches.
>
> H_level: the speed is one more marker of severity. It goes down too, roughly in a straight line.

The square root holds close to the fold. For forecasting I use a wider family that contains it (docs/04, section 16.1),
but the test between the two hypotheses compares the pure law with the straight line.

In a simulated study with 40 patients per arm the median log Bayes factor was +22.4 when H_dyn was true and -5.0 when
H_level was. A threshold of 5 finds H_dyn every time and is wrong in 10% of the H_level patients
(`seprx.ews.tipping.bayes_factor_sqrt_vs_linear`). It is ready to be the endpoint of a real study. Both outcomes would
be worth knowing. If the line wins, the patch is a useful marker without the theory, and the ImmunoChip does not depend
on it anyway.

## 4a. First contact with real data

On 40,336 stays of PhysioNet 2019, hourly vital signs did not show slowing down before sepsis: AUROC 0.478 to 0.524 for
eight indicators six hours before onset, 654 cases with 20 matched controls each. My first attempt in November had
compared some patients at the wrong hour; the matching fixed that and the answer stayed the same.

A model with "dynamics" features looked much better at first (AUPRC 0.108 to 0.183). The gain came from one feature, the
correlation of heart rate and pressure on filled-in series, and that feature knew the nurses' schedule, not the heart.
On measured hours it adds nothing (0.115 to 0.120).

This is an argument for trying an active probe. It is no evidence that one works. For that see the published cuff tests
in [06_results.md](06_results.md), section 31.

## 5. Projects that could grow out of this without patients or money

| # | Topic | Needs |
|---|---|---|
| P1 | Watching against probing: information bounds and robustness | this code |
| P2 | The square-root law as a test of critical slowing down in sepsis | this code, MIMIC-IV access |
| P3 | Fewer cuff closures through adaptive scheduling | this code |
| P4 | Recovery rate is less sensitive to skin colour than the oxygen value | this code, later volunteers with consent |
| P5 | Learning the recovery rate without labels | this code, no graphics card |
| P6 | What the ImmunoChip sensor must achieve | this code |
| P7 | The bench rig: does a known recovery time come out right? | 200 to 300 USD of parts |
| P8 | No slowing down in 40,000 ICU stays, and the charting trap | this code, open data |

P8 is the strongest today because it stands on real data. P7 is the next step that matters most.

## 6. Limits

The simulator repeats the assumptions of the report, so it cannot confirm them. TNF kinetics and cell images are
assumptions too, waiting for measurements. And the ratings in section 1 are one person's opinion.
