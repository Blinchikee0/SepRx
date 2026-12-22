# 03. ImmunoChip: cartridge, reader, sensor requirements

> Biosafety. Anything involving blood or LPS is done only in a BSL-2 lab, with ethics approval and under the
> supervision of a qualified person. Not at home. The mechanical and optical parts (reader, dock, cartridge mock-up)
> can be built and tested without blood, using a suspension of 10-15 um microspheres.

## Cartridge (`hardware/cad/stl/cartridge.stl`, drawing `drawings/cartridge.png`)

ID-1 card format: 85.6 x 54 x 3 mm.

| Feature | Dimensions | Purpose |
|---|---|---|
| Inlet well | 8 mm dia x 2.0 mm = 100 uL, foil seal (12 mm recess) | EDTA blood |
| Channels | 0.5 x 0.2 mm on the bottom face, closed with a 0.1 mm film that carries the electrodes | sample routing |
| Zone A | 6 x 3 mm pocket for a chiplet with a 15 um constriction (photolithography) | label-free deformability cytometry |
| Zone B | 8 mm x 0.8 mm chamber (40 uL) with dried LPS and a gold WE with a thiolated aptamer; 5 mm chamber with a scrambled sequence as the reference channel | TNF kinetics |
| Zone C | 6 mm x 0.6 mm chamber with dried anti-ferritin antibody; 4 mm reference | 4420 ng/mL cut-off |
| Waste | 330 uL plus vent | closed system |
| Interfaces | 3 pneumatic ports (1.2 mm), contact pads at the edge, pin and slot, keyed corner | only one way to insert it |

A product cartridge would be injection-moulded COC (low autofluorescence, does not absorb small molecules).
Prototype: milled PMMA or an SLA body with a PDMS chiplet on glass.

## Reader

Layout: `drawings/reader_layout.png` (300 x 250 x 200 mm), as a Fusion model in `hardware/cad/fusion`. Cartridge dock: `stl/reader_dock.stl`
(8 spring contacts, 3 ports with O-ring seats, a 20 x 20 mm Peltier pocket under zone B, a window under zone A).
BOM: [`hardware/bom/immunochip_proto.csv`](../hardware/bom/immunochip_proto.csv).

Optical path: strobed LED (1-5 us pulses), zone A, 20x objective, camera. For a prototype a global shutter camera
(Raspberry Pi GS Camera) with a narrow ROI is enough if the flow rate is lowered so that each cell shows up in several
frames. 2000 fps is the target for a product.

## What the design space study showed (experiment 4)

Synthetic cohort, PROVIDE endotype rule, 2000 patients per point, features are ferritin and TNF only. Rerun in v0.4
with the cross-validated L1 classifier:

| Aptamer K_d | 30 min | 60 min | 120 min |
|---|---|---|---|
| 1 nM (typical aptamer) | AUROC 0.80 | 0.85 | 0.93 |
| 100 pM | 0.91 | 0.975 | 0.98 |
| 10 pM | 0.98 | 0.985 | 0.98 |
| 1 pM | 0.98 | 0.98 | 0.98 |

Adding the zone A cell features at K_d = 1 nM and 30 min raises the AUROC to 0.96. With "functional
mechanophenotyping" (deformability before and after 15 min of LPS, which is our proposal) it reaches 0.98. Across the
36 design points the conformal sets almost never mix MALS with immunoparalysis (0% at 34 points, 0.2-0.6% at two).

Sensor requirement: K_d of 10 pM or lower at 30 min, or 100 pM or lower at 60 min. Otherwise the cell channel is
required. Ways to get to pM sensitivity: a sandwich format with enzymatic amplification, pre-concentration on magnetic
beads, or digital immunoassay. Drift in whole blood is handled by KDM (two SWV frequencies) plus the scrambled channel.
This is modelled in `seprx/endotype/tnf.py` and checked by `test_kdm_cancels_drift`.

## Output safety

The classifier is wrapped in conformal prediction with per-endotype coverage. If the set contains both MALS and
immunoparalysis, the reader shows "DISCORDANT: do not use for drug choice, repeat or send to a reference lab".

With the APS score, 5-7% of synthetic cases came out discordant. Since v0.2 the classical model uses LAC with
class-conditional coverage (Sadinle et al., 2019). It keeps the same guarantee of at least 90% coverage in each
endotype but gives smaller sets (1.06 vs 1.21) and almost no discordant cases on synthetic data (0% vs 3.7%).

The deep model (experiment 5, three seeds) was the weak spot: with its raw softmax and APS the sets were large (1.50)
and 17.5% discordant. Temperature scaling and class-conditional LAC bring that to 1.23 and 2.2%. The wide-and-deep
version (a logistic regression on ferritin and TNF plus a learned correction from the cells) gets 1.09 and 0.9%, with
balanced accuracy 0.907 ± 0.006 against 0.840 ± 0.057. The classical classifier (L1, C chosen by cross-validation)
remains the best: 0.926 ± 0.016, set size 1.07, 0.2% discordant. The safety rule stays in place either way.

## Development plan (from the report, refined)

1. PDMS chip: link deformability to the LPS response (blood from healthy donors, with consent and approval).
2. TNF sensor on its own, first in buffer, then plasma, then whole blood. Target K_d 10-100 pM.
3. Ferritin: standard immunoassay, compared against ELISA.
4. Only after that: COC, dried reagents, integration.
