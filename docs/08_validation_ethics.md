# 08. Validation plan, ethics, and how to submit the work

## Phases (from the report, with changes from this repository)

| Phase | Who | What is tested | Primary metric | Failure criterion (stated in advance) | Added here |
|---|---|---|---|---|---|
| -1. Computational | none | methods, power | see [06_results.md](06_results.md) | none | this whole repository |
| 0. Patch safety | 20 healthy, 7 days | tolerability | skin and vascular adverse events, early removals | more than 20% remove it early | adaptive scheduling (~9/day) as the main arm, 24/day as a stress arm |
| 1. Physics | 60 ICU | patch tau_rec vs lab VOT | Bland-Altman, repeatability | limits of agreement wider than a clinically relevant shift | occlusion completeness QC; quotas by skin type; StO2 vs k_rec bias analysis |
| 2. Chip vs cytometry | 200 sepsis | endotype vs mHLA-DR + ferritin | Cohen's kappa, sensitivity for immunoparalysis | kappa below 0.6 | discordant rate as a secondary metric; per-class conformal coverage |
| 3. Tipping forecast | 400, blinded | lambda_1 to shock | lead time, AUROC vs NEWS2, alarms per patient-day | not better than NEWS2 | log BF (square root vs linear) as a pre-registered scientific endpoint |
| 4. Outcome | RCT | effect on outcomes | treatment matched to endotype, SOFA at day 9 | no difference | none |

Sample sizes for planning (`seprx/stats/agreement.py`):

- Phase 1, Bland-Altman: 126 pairs give a 95% CI half-width for the limits of agreement of 0.3 SD of the differences
  or less (the 60 pairs in the report give about 0.43 SD).
- Phase 2, kappa (immunoparalysis yes or no, prevalence 43%): to show kappa > 0.6 when the true kappa is 0.8 with 80%
  power you need 85 patients. The 200 in the report leave room for subgroups (skin type, sites).

Why Phase 3 is blinded: if clinicians see the forecast they will treat earlier, and a correct prediction will look
like a false positive. Apart from AUROC, the key metric is false alarms per patient-day.

## Ethics

- Any measurement on people other than the author's self-experiments needs ethics committee approval, informed consent
  and a medical co-author.
- MIMIC-IV and eICU require the research ethics course (CITI) and a signed data use agreement. Do not put the data in
  the repository.
- Personal data: processing on the device, only aggregates leave it. Cell video never leaves the reader.
- Fairness: recruitment with quotas by skin type, subgroup accuracy analysis stated in advance, and group-conditional
  conformal coverage (Mondrian by group, `mondrian="group"`).

## Submitting to a science competition

For Infomatrix 2027 (section Science and Data) everything is in [infomatrix/](infomatrix/README.md). In general:

1. Question: can we predict the transition to septic shock by measuring the recovery rate after a standard
   perturbation, and can we tell a dynamic mechanism apart from a plain biomarker?
2. Hypothesis in falsifiable form: the square-root law ([00_assessment.md](00_assessment.md), section 4).
3. Method: theory (CRLB, Whittle), simulation, Bayesian forecast, Bayes factor; the bench rig for repeatability.
4. Results: tables and figures from [06_results.md](06_results.md) plus your own bench data.
5. Limitations, stated honestly (simulator, synthetic data, no clinical data).
6. Next steps: MIMIC-IV, Phases 0-1 with a medical partner.

## Before you submit

- Read every paper you cite. The bibliographic data in the Infomatrix documentation were checked against PubMed and
  Crossref in December 2026.
- Read the competition rules on outside help and software tools, and declare what they ask for.
- Pin the code version (a git tag) and the experiment seeds.
