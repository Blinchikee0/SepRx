# 03. ImmunoChip: a blood test for the immune state

> Blood and LPS belong in a BSL-2 laboratory, with ethics approval and a qualified person in charge. Never at home. The
> mechanics and the optics can be built and tested with water and plastic beads of 10 to 15 um.

Two septic patients can look the same and need opposite drugs. In one the immune system runs wild (MALS), in the other
it has given up (immunoparalysis). The ImmunoChip is a design for telling them apart from 100 uL of blood in about an
hour. Only the computer model of it exists.

## Cartridge

A card with the outline of a bank card, 85.6 x 54 x 3 mm ([drawing](../hardware/cad/drawings/cartridge.png)).

![Cartridge](../hardware/cad/renders/cartridge.png)

| Part of the card | Size | What it is for |
|---|---|---|
| Inlet | 8 mm wide, 2 mm deep, 100 uL, foil on top | the blood |
| Channels | 0.5 x 0.2 mm in the lower face, closed by a film with electrodes | bringing the sample to three zones |
| Zone A | pocket for a small chip with a 15 um gap | how soft are the white cells? |
| Zone B | 8 mm chamber with dried LPS and an electrode; 5 mm reference chamber | how much TNF do the cells make when provoked? |
| Zone C | 6 mm chamber with dried antibody; 4 mm reference | is ferritin above 4420 ng/mL? |
| Waste | 330 uL and a vent | nothing leaves the card |
| Edge | 3 air ports, contact pads, a cut corner | it fits only one way round |

## Reader

![Reader, opened](../hardware/cad/renders/assembly_reader_open.png)

A bench device of 300 x 250 x 200 mm. A strobe light with pulses of a few microseconds freezes the cells in the gap, a
20x objective and a camera record them, a potentiostat reads the electrodes and a Peltier element keeps zone B warm. For
a prototype the Raspberry Pi Global Shutter Camera is fast enough if the blood flows slowly. Parts:
[`immunochip_proto.csv`](../hardware/bom/immunochip_proto.csv).

## How good do the sensors have to be?

I simulated 2000 patients for each combination of sensor and waiting time, using only ferritin and TNF, and asked how
well the endotype can be recognised (AUROC, experiment 4):

| K_d of the aptamer | 30 min | 60 min | 120 min |
|---|---|---|---|
| 1 nM, a typical one | 0.80 | 0.85 | 0.93 |
| 100 pM | 0.91 | 0.975 | 0.98 |
| 10 pM | 0.98 | 0.985 | 0.98 |
| 1 pM | 0.98 | 0.98 | 0.98 |

With an ordinary aptamer 30 minutes are not enough. 10 pM would do, or 100 pM with an hour of patience. Published ways
to get there are a second antibody with an enzyme that amplifies the signal, collecting the TNF on magnetic beads first,
or counting single molecules.

Zone A can rescue a weak TNF sensor. At 1 nM and 30 minutes, adding the shape of the cells lifts the AUROC from 0.80 to
0.96, and measuring how soft they are before and after LPS to 0.98. All of this holds in the simulated cohort only.

Electrodes drift in whole blood. The model reads the signal at two frequencies and subtracts a reference channel with a
scrambled sequence, which cancels most of the drift (`seprx/endotype/tnf.py`, test `test_kdm_cancels_drift`).

## Saying "I don't know"

The answer is a set of possible endotypes. By construction the true one is inside at least 9 times out of 10, for each
endotype separately. If the set contains both MALS and immunoparalysis, the screen says that the result must not be used
to choose a drug.

| Classifier, three random seeds | Balanced accuracy | Average set size | Sets that mix the two opposites |
|---|---|---|---|
| ferritin and TNF, logistic regression with L1 | 0.926 ± 0.016 | 1.07 | 0.2% |
| images and kinetics, neural network as trained | 0.840 ± 0.057 | 1.50 | 17.5% |
| same network, probabilities rescaled | 0.840 ± 0.057 | 1.23 | 2.2% |
| network that starts from the logistic regression | 0.907 ± 0.006 | 1.09 | 0.9% |

The simple classifier wins, and the reader uses it. How the sets are built is in [05_ml.md](05_ml.md) and
[04_mathematics.md](04_mathematics.md), section 10.

## Order of work in a laboratory

1. A soft chip for zone A alone, with blood of healthy donors who gave consent: do cells change after LPS the way the
   model assumes?
2. The TNF electrode alone, in buffer, then plasma, then blood, aiming at 10 to 100 pM.
3. Ferritin with a standard immunoassay, compared with ELISA.
4. Only then one card with dried reagents.
