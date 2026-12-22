# 01. How the system works

## From admission to answer

```mermaid
flowchart LR
  A[Admission<br/>suspected infection] --> B[Patch on<br/>first 12 tests = own baseline]
  B --> C[Cuff test<br/>every 1-4 h, adaptive]
  C --> D{Alarm?<br/>CUSUM or<br/>P shock in 12 h >= 0.5}
  D -- no --> C
  D -- yes --> E[Draw 100 uL<br/>EDTA blood]
  E --> F[ImmunoChip<br/>45-60 min]
  F --> G[3 probabilities +<br/>conformal set]
  G --> H[Physician decides]
  H --> I[Follow-up:<br/>same tau_rec]
  I --> C
```

The patch belongs on the arm of a patient who has just been admitted with a suspected infection. It spends the first
tests learning what is normal for this person and then watches for change. The screen shows numbers with their
uncertainty. It gives no advice about treatment, and that is on purpose (`doctor_screen_text` in
`seprx/pipeline/closed_loop.py`).

In code, one round of the loop is one call. This is the core of the demo in [`cli.py`](../seprx/cli.py):

```python
    for th in np.arange(0.0, t_end + 1e-9, 1.0):
        st = mon.ingest(float(th), pt.vot_record(float(th)))
        if st.request_probe and th + 0.25 < t_end:          # repeat test before an alarm is raised
            mon.ingest(float(th) + 0.25, pt.vot_record(float(th) + 0.25))
```

`pt` is a simulated patient. With the real rig its place is taken by a recorded session.

## One cuff test, 4 to 5 minutes

![How one measurement works](figures/how_it_works.png)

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

After release the tissue refills. Oxygen saturation S follows $dS/dt = q(t)(S_a - S) - m$, where q is the blood flow and
m the consumption. The equation has an exact solution, and the fit uses it directly
([`microvascular.py`](../seprx/physio/microvascular.py)):

```python
    Q = p.q0 * (tg + p.h * p.tau_h * (1.0 - np.exp(-tg / p.tau_h)))
    Qmax = Q[-1]                                  # Q is increasing
    # e^{-Q(t)} ∫ e^{Q(s)} ds computed stably as e^{Qmax-Q(t)} ∫ e^{Q(s)-Qmax} ds
    I = _cumtrapz(np.exp(Q - Qmax), tg)
    eQ = np.exp(-Q)
    return p.s_art - (p.s_art - s0) * eQ - p.m * I * np.exp(Qmax - Q)
```

The recovery rate is `q0 * (1 + h)`: resting flow times the rush of blood after release.

## What passes from one stage to the next

| Stage | Module | In | Out |
|---|---|---|---|
| Rig | `firmware/bench_esp32` | sensors | text lines over USB: pressure and ECG 100 times a second, light 9 times, temperature once |
| Cable | `seprx/io/protocol.py`, `seprx/io/cycle.py` | text lines | whole tests; damaged lines are thrown away, lost ones counted, times of the occlusion taken from the pressure |
| Optics | `seprx/physio/nirs.py` | light at 2 wavelengths and 2 distances | oxygen saturation of the tissue |
| Quality check | `seprx/signal/vot.py` | one test | accepted, or rejected with the reason (motion, open cuff, unstable rest, gaps, poor fit) |
| Fit | `seprx/signal/vot.py` | one test, the patient's earlier tests | recovery rate and its standard error |
| Second opinion | `seprx/koopman` | the recovery part of the curve | z score: could this curve have come from the model? |
| Alarm | `seprx/ews/cusum.py` | series of recovery times | alarm, with a false alarm rate chosen beforehand |
| Forecast | `seprx/ews/tipping.py` | the same series | probability of shock within 6, 12 and 24 h, interval for the time |
| Schedule | `seprx/ews/adaptive.py` | the forecast | is the next cuff closure worth it? |
| Endotype | `seprx/endotype`, `seprx/ml` | ferritin, TNF curve, cells | 3 probabilities and a set that holds the true class 9 times out of 10 |
| Bedside program | `seprx/bedside` | all of it, buttons | asks the rig for tests, stores every line, shows state, reason and advice in a browser |

In the wearable version only features leave the patch over radio, which saves the battery and keeps raw signals private.
Forecast and alarm run on a tablet or gateway at the bed. The bench rig sends everything over the cable, because raw
signals are what one wants to look at first. Videos of cells never leave the reader.

`python -m seprx live` connects these stages. The rig on the cable, the firmware on a simulated arm and a recording all
look the same to it, so what was tried in simulation is what later runs at the bed. The rig never starts a test alone,
and the program never overrules the rig: it asks, the rig accepts or says what is missing. After a pressed STOP or a
serious fault nothing happens until a person has pressed "Rig checked, continue".

## Three ways to open the cuff

| Layer | How | What it catches |
|---|---|---|
| Firmware | target at most 220 mmHg, abort at 240, valve closed for 92 s at most, 10 min of rest, 24 cycles in 24 h, abort if the two pressure sensors differ by more than 25 mmHg for half a second, watchdog of 1 s | leaks, wrong readings, mistakes in the logic |
| Separate circuit | a 555 timer lets current through for about 120 s per start; a comparator on its own pressure sensor cuts at 252 mmHg; so does the STOP button, and a broken STOP wire counts as pressed | a crashed processor, a firmware bug, a dead main sensor |
| Mechanics | the valve is open without power, a relief valve blows at about 300 mmHg, the cuff is held with Velcro | loss of power, broken electronics |

![Safety circuit](../hardware/electronics/schematic_2_safety.png)

The count of cycles and the rest period survive a restart, because the firmware keeps them in flash memory. The
simulator in `firmware/bench_esp32/host_sim` plays 22 failure and normal scenarios against the first layer. The second
and third layers can only be tested on the real rig, and the order for that is in
[`bench_wiring.md`](../hardware/electronics/bench_wiring.md).
