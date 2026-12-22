# 01. How the system works

## The loop

```mermaid
flowchart LR
  A[Admission<br/>suspected infection] --> B[Patch on<br/>first 12 tests = own baseline]
  B --> C[VOT cycle<br/>every 1-4 h, adaptive]
  C --> D{Alarm?<br/>CUSUM or<br/>P shock in 12 h >= 0.5}
  D -- no --> C
  D -- yes --> E[Draw 100 uL<br/>EDTA blood]
  E --> F[ImmunoChip<br/>45-60 min]
  F --> G[3 probabilities +<br/>conformal set]
  G --> H[Physician decides]
  H --> I[Follow-up:<br/>same tau_rec]
  I --> C
```

An alarm triggers a blood draw, not a treatment. The bedside screen shows numbers with their uncertainty and makes no
recommendation (`seprx/pipeline/closed_loop.py`, `doctor_screen_text`).

## Physics of one measurement

![how it works](figures/how_it_works.png)

## One VOT cycle (about 4-5 minutes)

```mermaid
sequenceDiagram
  participant FSM as Firmware (FSM)
  participant HW as Hardware safety
  participant Cuff as Cuff
  participant NIRS as NIRS 760/850
  FSM->>NIRS: BASELINE 60 s (motion restarts the window)
  FSM->>HW: ARM pulse, 555 window opens (~120 s)
  FSM->>Cuff: INFLATE: NO valve closed, pump on
  Cuff-->>FSM: oscillations give SBP (0.55 a_max)
  FSM->>Cuff: target = min(SBP + 30, 220)
  FSM->>Cuff: HOLD 60 s (top-up on leak)
  NIRS-->>FSM: desaturation (linear means full occlusion)
  FSM->>Cuff: DEFLATE: valve open
  NIRS-->>FSM: RECOVERY 120 s, k_rec and tau_rec
  Note over HW: STOP, 250 mmHg comparator or end of<br/>the 555 window cut pump and valve power
```

## Data flow

| Stage | Module | What it does | Output |
|---|---|---|---|
| Raw signals | `firmware/bench_esp32` | cuff pressure at 100 Hz, NIRS frames at ~10 Hz (dark/760/850 x 2 detectors), motion, ECG | CSV over USB or BLE |
| Optics | `seprx/physio/nirs.py` | SRS gives StO2, MBLL gives dHbO2/dHHb | StO2(t) |
| QC | `seprx/signal/vot.py` | motion, complete occlusion, stable baseline, fit quality | pass/fail with reasons |
| Model fit | `seprx/signal/vot.py` | exact ODE solution, MAP fit with a personal prior refreshed at 3, 6 and 10 tests, Laplace or bootstrap SE | k_rec, SE, tau_rec, m, h, tau_h |
| Model check | `seprx/koopman`, `pipeline` | DMD on data vs DMD on bootstrap replicates of the fit | z score, "lower confidence" flag |
| Alarm | `seprx/ews/cusum.py`, `pipeline` | self-starting CUSUM with a false-alarm budget, or the forecast over its threshold; optional repeat test 15 min later before the alarm is raised | alarm yes/no, repeat test request |
| Forecast | `seprx/ews/tipping.py` | square-root law near the fold, saturating far from it, plateau before onset: P(shock within 6/12/24 h), time quantiles | probabilities, intervals |
| Scheduling | `seprx/ews/adaptive.py` | expected information gain, is the next occlusion worth it | yes/no with reason |
| Endotype | `seprx/endotype`, `seprx/ml` | ferritin + TNF kinetics + cells | 3 probabilities + conformal set |
| Screen | `seprx/pipeline/closed_loop.py` | summary, including the calibration status (population or personal profile) | text or figure |

## Three independent safety layers for the occlusion

| Layer | Mechanism | Catches | Independent of |
|---|---|---|---|
| L1 software | FSM: 220 mmHg cap, abort at 240, valve closed at most 92 s, at least 10 min rest and at most 24 per 24 h (aborted cycles count too), 1 s watchdog | logic errors, leaks, sensor faults | |
| L2 hardware | 555 window (~120 s) in series with the pump and valve MOSFETs. The 555 RESET is pulled low by an LM393 comparator on a separate pressure sensor (250 mmHg) and by the NC STOP chain | MCU hang, firmware bug, failure of the main sensor, broken STOP wire | firmware |
| L3 physics | normally open valve (no power means the cuff vents), mechanical relief valve at ~300 mmHg, Velcro | electronics or power failure | electronics |

The L1 scenarios are checked by the host simulator in `firmware/bench_esp32/host_sim` (10 of 10 pass).

## Where things are computed

- On the patch: StO2, QC, VOT fit, HRV features. Only features go over BLE (power budget and privacy).
- At the bedside (gateway or tablet): forecast, CUSUM, scheduling, screen.
- In the ImmunoChip reader: cell video never leaves the device. Only probabilities and the set are exported.
