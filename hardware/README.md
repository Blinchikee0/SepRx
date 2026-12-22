# Hardware

![Bench rig, exploded view](cad/renders/assembly_bench_exploded.png)

Two descriptions hold everything together. The shape of every part and its place are written in
[`cad/fusion/SepRx_Assembly`](cad/fusion/README.md), the circuit in [`electronics/circuit.py`](electronics/circuit.py).
Drawings, STL and STEP files, the Fusion model, schematics and wire lists are all made from these two, so they cannot
drift apart.

| Folder or file | What is in it |
|---|---|
| `bom/bench_v0.csv` | shopping list of the bench rig, about 200-300 USD |
| `bom/taobao_bench_v0.csv` | the same list with search words for Taobao |
| `bom/wearable_v1.csv`, `bom/immunochip_proto.csv` | parts of the wearable patch and of the ImmunoChip reader |
| `cad/fusion/` | complete assemblies: STEP files, script for Fusion, list of all parts |
| `cad/vendor/` | 3D models of bought parts from KiCad and Adafruit, with source and licence of each |
| `cad/stl/`, `cad/drawings/`, `cad/renders/` | files for printing, A3 drawings, pictures |
| `electronics/bench_wiring.md` | how to build the boards, wire the box and test the rig |
| `electronics/board_*.png`, `board_wires.csv` | where every part sits on the perfboards and which holes every wire joins |
| `power_budget.py` | battery calculation of the wearable patch |

## Parts to print or cut

| Part | What it is | Material |
|---|---|---|
| `optode_holder`, `optode_cover` | sensor head with two LEDs and detectors at 15 and 30 mm, curved for an arm of 45 mm radius | black PETG or TPU |
| `temp_pod`, `temp_pod_cap` | holder of the two temperature sensors | PETG |
| `bench_box_base`, `bench_box_lid` | box of the rig, 206 x 156 x 72 mm with lid | PETG |
| `patch_base`, `patch_lid` | housing of the wearable patch, 62 x 35 x 14 mm | SLA resin |
| `cuff_bladder` | bladder of the wearable patch, 60 x 200 mm | template for welding TPU film |
| `cartridge` | ImmunoChip card; the 15 um gap itself needs photolithography | SLA resin, only to test the fit |
| `reader_dock` | dock with spring contacts, air ports, Peltier element and window | PETG |
| `reader_layout` | outline of the reader, 300 x 250 x 200 mm | not for printing |

## After a change

```powershell
python hardware/cad/build.py
```
```powershell
python hardware/cad/assembly.py check
```
```powershell
python hardware/electronics/schematics.py
```
```powershell
python hardware/electronics/board_plan.py route
```

The first command writes STL files, drawings and pictures of the printed parts, the second looks for parts and wires that
run into each other, the third draws the circuit. The fourth is needed after a change of the circuit or of a place on a
board: it finds new ways for the wires on the solder side. For new STEP files run `python hardware/cad/step_export.py`; it
needs the package `cadquery-ocp-novtk`.

`python -m pytest tests/test_hardware.py` then compares everything with everything: values, pins, holes, wires, colours
and lengths in the model with the circuit, the circuit with the pins in the firmware, and both with the shopping list.
