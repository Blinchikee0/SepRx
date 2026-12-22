# hardware/

| Folder or file | What |
|---|---|
| `bom/bench_v0.csv` | bench rig (step 2): what to buy, about 200-300 USD |
| `bom/wearable_v1.csv` | wearable mock-up (step 3) |
| `bom/immunochip_proto.csv` | ImmunoChip reader prototype (step 4) |
| `cad/fusion/` | the complete device for Fusion: script, parts list, how to run it |
| `cad/seprx_cad.py` | meshes of the printed parts (manifold3d, mm), made from `cad/fusion/SepRx_Assembly/printed.py` |
| `cad/assembly.py` | collision check of the full assembly, pictures, parts list |
| `cad/build.py` | generator: `stl/` (printing), `drawings/` (A3 PNG sheets plus one PDF), `renders/` |
| `electronics/bench_wiring.md` | wiring diagram, ESP32-S3 pin map, safety circuit, NIRS front end, test order |
| `electronics/circuit.py`, `schematics.py` | source of the circuit and the generator of all diagrams |
| `power_budget.py` | power budget for patch v1 (all assumptions are in the code) |

## Parts

| Part | Purpose | Print it? |
|---|---|---|
| `optode_holder`, `optode_cover` | NIRS optode holder: two LEDs plus 2 detectors at 15/30 mm, R45 underside | yes, black PETG or TPU |
| `temp_pod`, `temp_pod_cap` | holder for the two temperature sensors | yes, PETG |
| `bench_box_base`, `bench_box_lid` | bench controller box with the STOP button, 206 x 156 x 72 mm | yes, PETG |
| `patch_base`, `patch_lid` | wearable patch housing, 62 x 35 x 14 mm | SLA (prototype) |
| `cuff_bladder` | 60 x 200 mm cuff bladder template (welded TPU) | cutting template |
| `cartridge` | ImmunoChip ID-1 cartridge (macro geometry; the 15 um constriction is made by photolithography) | SLA for test fitting |
| `reader_dock` | reader dock: pogo pins, pneumatic ports, Peltier, objective window | PETG |
| `reader_layout` | reader layout, 300 x 250 x 200 (visualisation only) | no |

To rebuild after changing parameters:

```powershell
python hardware/cad/build.py
```
```powershell
python hardware/cad/assembly.py check
```
```powershell
python hardware/electronics/schematics.py
```
