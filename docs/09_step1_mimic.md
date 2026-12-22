# 09. Step 1: a passive baseline on real data

Quick route with no credentialing (v0.2): the open PhysioNet/CinC Challenge 2019 data (40,336 patients, CC BY 4.0).

```powershell
python -m seprx.data.physionet2019 download --dest data/physionet2019
```
```powershell
python -m seprx.data.physionet2019 build --dest data/physionet2019
```
```powershell
python experiments/exp12_physionet2019.py
```

Results are in [06_results.md](06_results.md), section 15. The MIMIC-IV route below needs credentialed access, but it
gives septic shock as an endpoint and denser charting.

## MIMIC-IV

The report says step 1 needs no money, no permits and no patients. You only need PhysioNet access.

### Getting access

1. Create an account on physionet.org, take the CITI course "Data or Specimens Only Research" and upload the
   certificate.
2. Sign the MIMIC-IV Data Use Agreement.
3. Download the `icu` and `hosp` modules, or link a Google account and work in BigQuery.

MIMIC data must not be committed to the repository, published, or shared, and that includes pasting it into cloud
LLMs.

### Exporting the derived tables (BigQuery)

Dataset names depend on the version: `physionet-data.mimiciv_3_1_icu` / `mimiciv_3_1_hosp` / `mimiciv_3_1_derived`
(v3.1) or `mimiciv_icu` / `mimiciv_hosp` / `mimiciv_derived` (v2.x).

```sql
-- sepsis3.csv
SELECT stay_id, sepsis3, suspected_infection_time, sofa_time
FROM `physionet-data.mimiciv_3_1_derived.sepsis3`;

-- vasoactive_agent.csv
SELECT stay_id, starttime, endtime, norepinephrine, epinephrine, dopamine, phenylephrine, vasopressin
FROM `physionet-data.mimiciv_3_1_derived.vasoactive_agent`;

-- lactate.csv (lactate linked to the ICU stay)
SELECT ie.stay_id, le.charttime, le.valuenum
FROM `physionet-data.mimiciv_3_1_hosp.labevents` le
JOIN `physionet-data.mimiciv_3_1_icu.icustays` ie
  ON le.hadm_id = ie.hadm_id
 AND le.charttime BETWEEN DATETIME_SUB(ie.intime, INTERVAL 6 HOUR) AND ie.outtime
WHERE le.itemid = 50813 AND le.valuenum IS NOT NULL;
```

`icustays.csv.gz` and `chartevents.csv.gz` come from the `icu` module (chartevents is streamed and filtered by itemid).

### Running it

```powershell
python -m pip install pandas
```
```powershell
python -m seprx.data.mimic --icu D:\mimic-iv\icu --derived D:\mimic-derived --out mimic_results
```

To check the pipeline without data:

```powershell
python -m seprx.data.mimic --synthetic 160 --out mimic_synth
```

### What it computes (`seprx/data/mimic.py`)

- Shock: the first vasopressor in a Sepsis-3 patient with lactate above 2 mmol/L within 6 h either side.
- Controls: Sepsis-3 without vasopressors, aligned to a pseudo-onset drawn from the shock onsets that the stay reaches.
- Signals: HR, MAP, RR, SpO2 as hourly medians, detrended causally (EMA, no look-ahead).
- Indicators (12 h window): variance, AR(1), gamma(2)/gamma(1), HR-MAP cross-correlation.
- Trend: Kendall tau of each indicator over the 24 h before "onset minus lead time".
- Score: shock vs control AUROC for lead times of 0, 6, 12, 24 and 36 h.

### Result on synthetic data (a pipeline check, not evidence)

160 stays, 58 shocks: best indicator AUROC 0.70 (0 h), 0.61 (6 h), 0.63 (12 h), 0.58 (24 h), 0.64 (36 h).
Before v0.7, controls with short stays were read at the end of the stay, and the same data gave 0.87 at 0 h: part of that
number came from the unfair comparison.
Picking the best of 13 indicators is optimistic (multiple comparisons). On real data, state the indicator and lead
time in advance and treat the rest as exploratory.

On PhysioNet 2019 the same kind of analysis with matched controls gave AUROC of 0.48-0.52, i.e. nothing (section 30 of
the results). Before trusting a MIMIC result, match the controls by hour in the same way (`exp25`). Keep that in mind before expecting much from MIMIC.

## How this fits the project

This is the baseline the patch has to beat. For a research project:

1. Reproduce or refute "critical transitions more than 35 h ahead" on MIMIC-IV.
2. Show that gamma(2)/gamma(1) (robust to measurement noise) and AR(1) lead to different conclusions, which follows
   directly from [04_mathematics.md](04_mathematics.md), section 3.
3. Compare with NEWS2 and qSOFA on the same windows (the next extension of the code).
4. Check every "dynamics" feature against charting frequency, as in exp12c. On PhysioNet that check is what turned an
   apparent gain into an artefact.
