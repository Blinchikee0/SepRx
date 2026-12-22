# 08. From the simulator to patients

Everything up to now happened in a computer or in published data. This page describes the road from there to a patient,
what would stop the project on the way, and which rules apply.

## Study phases

The phases come from the original report. The last column is what the work in this repository added.

| Phase | Who | Question | Main measure | It has failed if | Added here |
|---|---|---|---|---|---|
| -1 | nobody | do the methods work on simulated and public data? | [06_results.md](06_results.md) | | this repository |
| 0 | 20 healthy people, 7 days | is the cuff tolerated? | skin and circulation problems, early removals | more than 20% take it off early | about 9 tests a day as the main group, 24 as a stress group |
| 1 | 60 intensive care patients | does the patch measure the same as a laboratory device? | Bland-Altman, repeatability | the disagreement is larger than a clinically relevant change | check for complete occlusion, quotas by skin type, bias of oxygen value and recovery rate |
| 2 | 200 septic patients | does the chip agree with a cytometer? | Cohen's kappa, sensitivity for immunoparalysis | kappa below 0.6 | share of contradictory answers, coverage per endotype |
| 3 | 400 patients, blinded | does the recovery rate warn of shock? | lead time, AUROC against NEWS2, alarms per patient and day | no better than NEWS2 | Bayes factor, square root against straight line, registered in advance |
| 4 | randomised trial | do patients do better? | treatment that fits the endotype, SOFA on day 9 | no difference | |

How many people are enough (`seprx/stats/agreement.py`)?

- Phase 1: with 126 pairs the limits of agreement are known to within 0.3 standard deviations. The 60 pairs of the
  report give 0.43.
- Phase 2: to show a kappa above 0.6 when it is really 0.8 takes 85 patients (80% power, 43% with immunoparalysis). The
  other 115 leave room for subgroups such as skin type or hospital.

Phase 3 has to be blinded. A doctor who sees the forecast will treat earlier, the shock will not come, and a correct
prediction will be counted as a false alarm.

## Rules that are not up for discussion

- Measuring anybody other than oneself needs the approval of an ethics committee, written consent and a physician in the
  team. For minors, parents have to agree as well.
- MIMIC-IV and eICU require the CITI course and a signed agreement. Their data never go into this repository.
- Raw signals stay on the device where possible, only computed values leave it, and videos of cells never leave the
  reader.
- Light sensors have a history of working worse on dark skin. Recruitment therefore needs quotas by skin type, the
  comparison between groups has to be planned in advance, and the conformal sets can be calibrated per group
  (`mondrian="group"`).

## Showing the work at a competition

The documents for Infomatrix 2027 are in [infomatrix/](infomatrix/README.md). For any other event the story is the same:

1. Can one see a septic shock coming by timing how fast the body recovers from a small push?
2. The hypothesis is the square-root law, and a straight decline would refute it ([00_assessment.md](00_assessment.md),
   section 4).
3. Hourly charts of 40,336 stays do not show it. Published cuff tests point in the right direction, weakly.
4. The simulator says that hourly tests would be enough, if the hypothesis holds.
5. A bench rig is designed, with drawings, circuit and firmware, and waits to be built.

Before handing anything in, read every source that is cited, check the rules on outside help and software tools and
declare what they ask for, and note the version of the code (a git tag). The sources of the Infomatrix documentation
were compared with PubMed and Crossref in December 2026.
