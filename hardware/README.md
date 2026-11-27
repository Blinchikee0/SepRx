# hardware/

| Folder or file | What |
|---|---|
| `bom/bench_v0.csv` | bench rig (step 2): what to buy, about 150-250 USD |
| `bom/wearable_v1.csv` | wearable mock-up (step 3) |
| `bom/immunochip_proto.csv` | ImmunoChip reader prototype (step 4) |
| `cad/seprx_cad.py` | parametric models (manifold3d, mm) |
| `cad/build.py` | generator: `stl/` (printing), `drawings/` (A3 PNG sheets plus one PDF), `renders/` |
| `electronics/bench_wiring.md` | ESP32-S3 pin map, safety circuit, NIRS front end, test order |
| `power_budget.py` | power budget for patch v1 (all assumptions are in the code) |

## Parts

| Part | Purpose | Print it? |
|---|---|---|
| `optode_holder` | NIRS optode holder: LED plus 2 detectors at 15/30 mm, R45 underside | yes, black PETG or TPU |
| `bench_box_base`, `bench_box_lid` | bench controller box with the STOP button | yes, PETG |
| `patch_base`, `patch_lid` | wearable patch housing, 55 x 35 x 12 mm | SLA (prototype) |
| `cuff_bladder` | 60 x 200 mm cuff bladder template (welded TPU) | cutting template |
| `cartridge` | ImmunoChip ID-1 cartridge (macro geometry; the 15 um constriction is made by photolithography) | SLA for test fitting |
| `reader_dock` | reader dock: pogo pins, pneumatic ports, Peltier, objective window | PETG |
| `reader_layout` | reader layout, 300 x 250 x 200 (visualisation only) | no |

To rebuild after changing parameters:

```powershell
python hardware/cad/build.py
```
