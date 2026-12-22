# 09. Working with real intensive care data

Two data sets are supported. PhysioNet 2019 is open and takes an evening. MIMIC-IV needs a course and a contract, and
gives what the first one lacks: septic shock as the endpoint and more frequent values.

## PhysioNet/CinC Challenge 2019

```powershell
python -m seprx.data.physionet2019 download --dest data/physionet2019
```
```powershell
python -m seprx.data.physionet2019 build --dest data/physionet2019
```
```powershell
python experiments/exp25_passive_matched.py
```

The first command fetches 40,336 files (CC BY 4.0) and compares each with its MD5 sum, the second turns them into
tables, the third answers whether vital signs slow down before sepsis ([06_results.md](06_results.md), section 30).
`python experiments/exp12_physionet2019.py` trains the early warning models of section 15.

### Two traps in this data set

**Who may be a control?** Records without sepsis end at about hour 58, while sepsis can begin much later. Read the
controls at the end of their stay and you compare sick patients with people who are about to go home. The matching
therefore takes only patients who were still there at the same hour, in the same hospital:

```python
                n_ok = int(np.searchsorted(-hours, -t, side="right"))
                if n_ok >= N_CONTROLS:
                    sets.append((pid, list(pids[rng.choice(n_ok, size=N_CONTROLS, replace=False)]), int(t), s))
```

`hours` holds the lengths of all stays without sepsis, longest first, and `t` is the hour of the case. `n_ok` is the
number of stays that reach it.

**What does a gap mean?** If missing values are filled with the last one, a "correlation" between pulse and pressure
turns into a record of when nurses wrote them down. It nearly doubled the score of my model and had nothing to do with
the heart (section 15).

## MIMIC-IV

### Access

1. Register on physionet.org, take the CITI course "Data or Specimens Only Research" and upload the certificate.
2. Sign the Data Use Agreement of MIMIC-IV.
3. Download the modules `icu` and `hosp`, or link a Google account and use BigQuery.

The data must not be published, shared or put into the repository. Pasting them into a cloud chatbot counts as sharing.

### Tables to export

The names of the datasets depend on the version: `physionet-data.mimiciv_3_1_icu`, `mimiciv_3_1_hosp` and
`mimiciv_3_1_derived` for 3.1, `mimiciv_icu`, `mimiciv_hosp` and `mimiciv_derived` for 2.x.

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

`icustays.csv.gz` and `chartevents.csv.gz` come from the `icu` module as they are. The second is huge, so the program
reads it piece by piece.

### Run

```powershell
python -m seprx.data.mimic --icu D:\mimic-iv\icu --derived D:\mimic-derived --out mimic_results
```

Without access you can still see how it works, on invented data:

```powershell
python -m seprx.data.mimic --synthetic 160 --out mimic_synth
```

### What the program does (`seprx/data/mimic.py`)

Shock is the first vasopressor in a patient with sepsis whose lactate is above 2 mmol/L within six hours of it. Septic
patients without vasopressors are the controls, read at an hour drawn from the shock times that their stay reaches.
Heart rate, pressure, breathing and oxygen are reduced to hourly medians, and a moving average that looks only backwards
removes slow trends. In windows of 12 hours it computes variance, autocorrelation, the ratio gamma(2)/gamma(1) and the
correlation of pulse and pressure, then the direction of each over 24 hours (Kendall's tau), and compares both groups 0,
6, 12, 24 and 36 hours before shock.

On 160 invented stays with 58 shocks the best indicator gives AUROC 0.70, 0.61, 0.63, 0.58 and 0.64 at these times.
Those numbers test the program and nothing else. Until version 0.7 short stays were read at their end, and the first
number was 0.87. The difference is the size of the first trap above.

The best of 13 indicators always looks good. With real data, choose indicator and lead time beforehand and call the rest
exploration. Match controls by hour as `exp25` does. And do not expect too much: on PhysioNet the same indicators gave
0.48-0.52.

## Questions worth asking with MIMIC-IV

1. Ghalati et al. (2019) saw transitions 35 hours before shock with another measure. Does that hold with controls
   matched by hour?
2. AR(1) and gamma(2)/gamma(1) react differently to measurement noise ([04_mathematics.md](04_mathematics.md), section
   3). Do they disagree on real patients?
3. How do the indicators compare with NEWS2 and qSOFA in the same hours? The code does not have these scores yet.
4. Does any "dynamic" feature survive a check against the pattern of charting?
