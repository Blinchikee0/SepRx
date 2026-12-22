# SepRx

SepRx is a forearm cuff with a light sensor, made to warn of septic shock before blood pressure falls. Every few hours
it closes for one minute, opens again and times how fast oxygen returns to the muscle. If a patient recovers more slowly
than in the first tests of the same stay, the screen at the bed says: call the doctor.

The repository holds the whole solution: the firmware of the device, the bedside program, the circuit, the CAD model,
the simulator they were tested on, and the analysis of real data that says how far the idea can be trusted today. The
project is also called SEPSIS-λ.

![How one measurement works: section through the arm, light paths, and the oxygen curve of one test](docs/figures/how_it_works.png)

The time constant of the oxygen rise is the number the whole project is about; the code calls it `tau_rec`. In a system
that is close to tipping over, recovery from a small push gets slower. If septic shock is a tipping point of this kind,
`tau_rec` should climb in the hours before it, along a curve that can be written down beforehand and checked.

When SepRx raises an alarm, nobody gets a drug because of it. The alarm asks for a drop of blood (100 uL), and a
second device on the bench, the ImmunoChip, estimates whether the immune system is overreacting or has shut down. If it
cannot tell, it says so.

**SepRx is not a medical device and has never been used on a patient.** The rig exists as drawings, code and a parts
list, it has not been built. Before building any of it, read the safety rules in
[docs/07_build_guide.md](docs/07_build_guide.md).

## See it work

```powershell
python -m pip install -e .
```
```powershell
python -m seprx live --sim
```

This opens the bedside screen with a simulated patient. It needs a C++ compiler (g++, clang, or
`python -m pip install ziglang`), because behind the screen runs the real firmware, compiled for the PC and connected
to a simulated arm instead of a real one. You can press STOP, unplug the light sensor or let the cuff leak and watch
what the program does about it.

![Bedside screen](docs/figures/bedside_screen.png)

With the real rig the command is `python -m seprx live --port COM5`. The page is served on this computer only and needs no
internet. Every line from the rig is stored, so a stay survives a restart of the program.

## Why a cuff, and does it work?

There are two kinds of results here, and they should not be mixed up. Two analyses use measurements of real people.
Everything else comes from a simulator that I wrote around the hypothesis, so it can show that a method works but never
that the hypothesis is true.

### Real data, part 1: watching is not enough

Maybe no cuff is needed. If patients lose resilience before sepsis, the ordinary hourly pulse and pressure readings
might already show it. I checked this on 40,336 intensive care stays published for the PhysioNet/CinC Challenge 2019.

![PhysioNet results](docs/figures/realdata_physionet.png)

Each of 654 sepsis cases was compared with 20 patients from the same hospital, read at the same hour of their stay. Six
hours before sepsis, the two textbook signs of slowing down (growing variance and growing autocorrelation) separate the
groups no better than a coin: AUROC 0.48 to 0.52 for all eight indicators. The method is able to find slowing when it is
there, because slowing that I added to real records by hand was detected.

The same data held a trap. In an early warning model one "dynamics" feature almost doubled the score. Control
experiments showed why: the feature had learned when nurses write down blood pressure. Computed on measured hours only,
it is worth nothing. Details are in [docs/06_results.md](docs/06_results.md), sections 15 and 30.

### Real data, part 2: published cuff tests point the right way, weakly

![Published occlusion tests](docs/figures/infomatrix/vot_literature.png)

Four published studies timed the recovery in septic patients and in healthy volunteers. Pooled, sepsis is slower by 1.89
standard deviations (Hedges g, 95% interval -3.27 to -0.52). I would not lean on that number: drop any one of the four
studies and the interval reaches zero, and in the largest study only patients already in shock were slow. I found no
study that repeated the test every hour in the same patient before shock. That is the measurement SepRx is made for.

### Simulator: would hourly tests give enough warning?

![Demo of the monitoring loop](docs/figures/demo_screen.png)

This is one simulated patient drifting towards shock. The recovery time climbs, the forecast follows, the alarm comes at
hour 18 and shock at hour 28. Over groups of simulated patients:

| Question | Answer | Where |
|---|---|---|
| Does the alarm come before shock? | in every simulated septic patient, a median of 9.5 to 11 h earlier | [section 29](docs/06_results.md) |
| How often is it false? | 1 of 90 stable stays | section 29 |
| How far off is the predicted hour of shock? | 3 to 4 h (median); it was 8 to 10 h before version 0.6 | sections 23, 29 |
| How exact is one recovery time? | 0.7% once the patient's own first tests are used as a reference, 2.6% before that | section 18 |
| Does skin colour matter? | the oxygen value shifts by up to 4 points, the recovery rate by less than 2% | sections 8, 25 |
| Are 24 cuff closures a day needed? | no, about 9 to 11 are enough if the schedule adapts to the risk | sections 7, 29 |
| How good must the TNF sensor be for a 30 min blood test? | K_d of 10 pM or better, far beyond a typical aptamer | section 4 |

![Forecaster](docs/figures/forecaster_v06.png)

The forecast knows two competing stories, a true tipping point and a plain slow decline, and it was trained on both.
That made it less sharp and more trustworthy: its 80% interval covers 74 to 82% in both cases.

The early warning model on real data deserves a line too. It scores a Challenge utility of 0.46 inside one hospital and
0.36 to 0.38 when it is trained in one hospital and used in the other. Engineered features, deeper trees, a loss built
from the score itself and a recurrent network all stopped at the same 0.46, so I take that as the limit of hourly
charts.

## The device

![Bench rig, open box](hardware/cad/renders/assembly_bench_open.png)

The CAD model has every bought part in its place, 284 placed parts in three assemblies. Where a maker or a library
publishes a 3D model of the part, that model is used; the rest is drawn from data sheets. You can open the STEP files
directly or let a script build the model in Fusion: [hardware/cad/fusion](hardware/cad/fusion/README.md). Wiring is on
one page:

![Wiring diagram](hardware/electronics/wiring_diagram.png)

A cuff that stays closed is dangerous, so three layers can open it, and they do not depend on each other. The firmware
limits pressure and time. A separate timer and a separate pressure sensor cut the current without asking the firmware.
And the valve itself is open when it has no power. This is the part of the firmware that decides to let go, from
[`vot_fsm.cpp`](firmware/bench_esp32/src/vot_fsm.cpp):

```cpp
  if (in.stop) return abort_("STOP pressed / STOP chain open", in.t_ms);
  if (in.overpressure) return abort_("hardware overpressure comparator", in.t_ms);
  if (!in.sensor_ok) return abort_("pressure sensor fault", in.t_ms);
  if (in.p_mmHg > cfg_.p_abort_mmHg) return abort_("software overpressure", in.t_ms);
```

The same source is compiled for the chip and for a PC. On the PC it has to survive 22 scenarios on a simulated arm: a
leak, a dead timer, STOP pressed, sensors that disagree or fall silent, a slipping cuff, a restart with air in the cuff
and so on. How the firmware is built and what it sends over the cable is described in
[firmware/bench_esp32](firmware/bench_esp32/README.md). The parts for the bench rig cost roughly 200 to 300 USD:
[parts list](hardware/bom/bench_v0.csv).

## Use the code

```powershell
python -m pip install -e ".[dev,ml,cad]"
```
```powershell
python -m seprx demo --out demo.png --priors docs/results/eb_prior.json
```
```powershell
python -m pytest
```

Measuring one simulated patient takes a few lines:

```python
from seprx.physio.patient import VirtualPatient
from seprx.signal.vot import fit_vot, patient_prior

patient = VirtualPatient(seed=1)
records = [patient.vot_record(float(hour)) for hour in range(4)]
fit = fit_vot(records[3], prior=patient_prior(records[:3]))
print(f"tau_rec = {fit.tau_rec:.1f} s, standard error {100 * fit.log_k_se:.1f} %, usable: {fit.ok}")
```

It prints `tau_rec = 17.1 s, standard error 0.9 %, usable: True`.

To repeat the real-data analysis, download the open data (checked against MD5 sums) and run one script, which needs
about a minute:

```powershell
python -m seprx.data.physionet2019 download
```
```powershell
python experiments/exp25_passive_matched.py
```

Every number in the documents comes from a script in `experiments/` with a fixed seed, and the raw output is in
`docs/results/`. GitHub runs the tests, the linter, the CAD build, the firmware scenarios and the build for the ESP32 on each push. One test
compares the circuit, the CAD model, the parts lists and the firmware pins with each other, because they are easy to
change one at a time and forget the rest.

## Where to read on

| Document | What you will find |
|---|---|
| [00 Assessment](docs/00_assessment.md) | what is new in the idea, what was known, what I had to correct in my first report |
| [01 Architecture](docs/01_architecture.md) | how the pieces fit together, from sensor to screen |
| [02 Patch hardware](docs/02_patch_hardware.md) | bench rig and wearable version, parts, one measurement cycle, battery |
| [03 ImmunoChip](docs/03_immunochip.md) | cartridge, reader, and how good its sensors have to be |
| [04 Mathematics](docs/04_mathematics.md) | all formulas, with the module and the test for each |
| [05 Machine learning](docs/05_ml.md) | what is learned, what is not, and what failed |
| [06 Results](docs/06_results.md) | every experiment with its table; current numbers at the top |
| [07 Build guide](docs/07_build_guide.md) | from an empty table to the first measurement |
| [08 Validation and ethics](docs/08_validation_ethics.md) | study phases, sample sizes, what needs approval |
| [09 ICU data](docs/09_step1_mimic.md) | how to run the analysis on PhysioNet 2019 and MIMIC-IV |
| [Infomatrix 2027](docs/infomatrix/README.md) | documents for the competition |

```
seprx/          Python package: bedside program, signal fitting, forecast and alarm, physiology simulator, endotyping, data loaders
experiments/    one script per experiment
hardware/       CAD model, 3D models of bought parts, drawings, circuit, parts lists
firmware/       ESP32-S3 program of the bench rig and the simulated arm
tests/          pytest suite
docs/           documents, figures, raw results
```

## What to doubt

- The simulator was built on the assumption it is used to explore. Good numbers from it are a reason to do the
  experiment, nothing more.
- All immune data here (TNF kinetics, cell images) are synthetic.
- The rig has not been built. The firmware compiles for the ESP32-S3 but has not yet run on a real one.
- References in the Infomatrix documents were checked against PubMed and Crossref. Those in the older concept documents
  were not.

## Data and licence

PhysioNet/CinC Challenge 2019: Reyna MA et al., Crit Care Med 2020;48(2):210-217, doi:10.13026/v64v-d857, CC BY 4.0. The
data are not stored here. Code and own designs are under the MIT licence ([LICENSE](LICENSE)). The 3D models of bought
parts come from KiCad and Adafruit and keep their own licences, see
[hardware/cad/vendor/LICENCES.md](hardware/cad/vendor/LICENCES.md). For research and teaching, not for clinical
decisions.
