# Analysis plan for the two real-data tests

Written on 22 December 2026, before `experiments/exp25_passive_matched.py` and `experiments/exp26_vot_literature.py`
were run. Anything that differs from this plan is listed at the end.

## What was already known when this plan was written

This is not a blind plan, and the documentation must say so.

- A first look at the passive indicators was done in November 2026 (experiment 12). It gave AUROC values between 0.49 and
  0.52. That look had three weaknesses: no confidence intervals, no correction for testing 13 indicators, and a wrong
  reference time for control patients (a control whose stay was shorter than the drawn time was compared at the end of
  the stay, just before discharge).
- The abstracts of the occlusion-test studies had been read, so the direction of the effect in them was known.

What is fixed here in advance is the matching, the primary indicators, the margin that counts as "no useful signal",
the controls, and the rule for calling the hypothesis confirmed or disproved.

## Hypothesis

From the concept report of 27 November 2026: the loss of resilience before septic shock cannot be measured reliably by
passively watching routine vital signs; it has to be measured by disturbing the system and timing the recovery.

It is split into two statements that data can disprove.

- **P (passive).** In the 24 hours before sepsis onset, the variance and the lag-1 autocorrelation of hourly vital signs do
  not rise more in patients who develop sepsis than in matched patients who do not. "Not more" means that the matched
  AUROC lies between 0.45 and 0.55.
- **A (active).** After a standard short occlusion of the arm, muscle oxygen saturation recovers more slowly in patients
  with sepsis than in people without it, and more slowly in septic shock than in sepsis without shock.

## Test P: matched case-control study on PhysioNet/CinC 2019

Data: 40,336 intensive care stays from two hospitals, hourly values, CC BY 4.0.

- Cases: stays with sepsis onset at least 42 h after the start of the record, so that a 36 h history exists at the primary
  lead time. Onset is the first hour with SepsisLabel = 1 plus 6 h (the Challenge moves the label 6 h earlier).
- Controls: stays that never become septic. Each case gets up to 4 controls from the same hospital whose record reaches
  the same hour. The control is read at the same hour since admission as its case. Every control is used once.
- Window: indicators in a 12 h rolling window on causally detrended values (6 h exponential average), then the Kendall
  tau of the indicator over the 24 h that end at "onset minus lead".
- Primary lead time: 6 h. Secondary: 0 h and 12 h.
- Primary indicators (8): variance and lag-1 autocorrelation of heart rate, mean arterial pressure, breathing rate and
  SpO2.
- Statistic: matched AUROC, the mean over cases of the share of its own controls that have a smaller trend (ties count
  one half). Confidence intervals come from the spread over matched sets.
- Two one-sided tests against 0.45 and 0.55. With the 90% interval inside (0.45, 0.55) the indicator is called
  "equivalent to chance". P values against 0.5 are corrected with the Holm method over the 8 primary tests.

Controls of the method:

1. Positive control A, does the data set contain any sign of sepsis at the same hour? The mean level of the same vital
   signs over the last 6 h is compared in the same matched sets.
2. Positive control B, would the method see slowing down if it were there? Artificial slowing (autocorrelation rising from
   0.2 to 0.9) is added to real control records, keeping their gaps, with increasing strength. The smallest strength that
   is detected with 80% power is reported.
3. Negative control: labels shuffled inside the matched sets must give 0.5.
4. Replication: the two hospitals are analysed separately.
5. Robustness: 12 variants (window 8, 12 and 16 h; trend 12 and 24 h; detrending 6 and 12 h).

Decision rule. Statement P is **confirmed** if all 8 primary indicators are equivalent to chance and positive control B
shows that slowing of moderate strength would have been detected. It is **disproved** if any primary indicator has an AUROC
of 0.55 or more with a Holm-corrected p below 0.05. Anything else is reported as **undecided**.

## Test A: published occlusion tests

- Source: PubMed, search terms "near-infrared spectroscopy", "vascular occlusion test", "sepsis", plus the studies named
  in the 2014 systematic review of Neto et al. Only studies that report the StO2 recovery slope for each group with a spread
  (SD or quartiles) and group sizes are used. The values are copied from the abstract or the open full text.
- Medians with quartiles are converted to mean and SD with the method of Wan et al. (2014).
- Comparisons: sepsis against healthy volunteers; sepsis against patients without infection; septic shock against sepsis
  without shock.
- Statistic: Hedges g for each study, random-effects pooling with the Hartung-Knapp interval, and the AUROC that two
  normal distributions with these means and SDs would give.

Decision rule. Statement A is **confirmed** if the pooled g is below 0 with a 95% interval that excludes 0 for sepsis against
healthy volunteers, and the two other comparisons point the same way.

## What neither test can show

Test P uses hourly charting, so it says nothing about signals sampled every second. Test A compares groups of people who
are already ill with people who are not; it does not show that the slope falls hours before shock. Only repeated
measurements in the same patient can show that, and nobody has published them.

## Changes made after the plan was written

1. **Matching (after the first run of test P).** The first run matched only 417 of 1,291 eligible cases. The reason is
   the data set: records of patients who never became septic stop at about 58 hours (99% are shorter), while sepsis starts
   as late as hour 336. With every control used once the long controls ran out. The result of that run was "undecided": the
   8 AUROC values were 0.471-0.524, none different from 0.5 after correction, but some 90% intervals were wider than the
   margin. Two things were changed. A case is now used only if at least 20 never-septic stays of the same hospital
   reach its hour, and it gets 20 of them; a control may serve several cases, and the standard error counts shared
   controls (two-way clustering by case and by control). The indicators, the lead time, the margin and the decision rule
   were not touched.
2. **Added test for late cases.** Cases with onset at hour 78 or later have no valid controls, so they are compared with
   themselves: the trend in the 24 h before "onset minus 6 h" against the trend 36 h earlier in the same patient. This is a
   secondary result and does not enter the decision rule.
3. **Positive control B** draws a new random control as the artificial case in every repetition. In the first run it was the
   same control each time, which left a fixed offset.
4. **Literature search (after the first pooling of test A).** The first pooling had three studies with volunteers and gave
   g = -2.14 with a 95% interval of -4.44 to 0.16. The search was then repeated with broader terms to make sure that no
   study that fits the inclusion rule was missed. The inclusion rule and the pooling method were not changed. One more
   study was found (Doerschug 2010, values in the open full text). It changed the outcome of the decision rule: the first
   pooling was "not confirmed", the final one gives g = -1.89 with an interval of -3.27 to -0.52 and is "confirmed".
   Because the outcome depends on one study, the pooling is also shown with each study left out in turn; in all four
   cases the interval includes 0. The documentation has to state both facts next to the result.
5. **A sentence that was too strong.** "Nobody has published them" in the section above should read "we found no published
   hourly measurements in the same patient before shock". Some of the pooled studies did repeat the test after admission.
6. **Early and late cases, and a correction to change 2.** Change 2 says that cases from hour 78 on have no valid controls.
   That is true for hospital A, where no never-septic record goes past hour 58, but not for hospital B: 267 of the 732
   late cases do have controls there. The within-patient test uses all 732. Because the late controls come from only 221
   unusually long stays, the main result is also shown separately for onset up to hour 58 and later. This is a robustness
   check and does not enter the decision rule.
