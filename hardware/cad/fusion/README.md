# SepRx in Autodesk Fusion

`SepRx_Assembly` is a Fusion script. It builds the complete device from native solids, with every bought part in its place:

| Assembly | Contents |
|---|---|
| A Bench rig | box, two boards with all components, converter, ECG module, pump, valve, relief valve, air tubes, cables, STOP button, optode head, temperature pod, cuff, gauge, power bank |
| B Wearable patch v1 | housing, PCB with chips, battery, pump, valve, band, forearm |
| C ImmunoChip reader | frame, optical tower with camera and objective, strobe, dock with cartridge, Peltier element, Raspberry Pi 5, potentiostat, syringe pump, display, power supply |

![Bench rig](../renders/assembly_bench_full.png)

![Reader, opened](../renders/assembly_reader_open.png)

## Run it

1. Fusion: Utilities > Add-Ins > Scripts and Add-Ins (Shift+S).
2. Press +, choose "Script or add-in from device" and pick the folder `SepRx_Assembly`.
3. Select SepRx_Assembly, press Run and wait for the final message. The progress window has a Cancel button.
4. The result opens as a new design. `SepRx.f3d`, `SepRx.step`, a picture and `build_log.txt` are saved in `SepRx_Assembly/out`.

The script only creates a new document and writes to its own `out` folder. If a boolean operation fails in your version of
Fusion, the part stays in separate bodies and the log names it.

The circuit diagram opens in Fusion as well: File > Open > Open from my computer > `hardware/electronics/seprx_bench.sch`.

## Files

| File | What |
|---|---|
| `SepRx_Assembly/csg.py` | small description language for solids, shared by Fusion and the mesh generator |
| `SepRx_Assembly/printed.py` | own parts: box, holder, pod, patch, cartridge, dock |
| `SepRx_Assembly/components.py` | bought parts with their sizes and sources |
| `SepRx_Assembly/assemblies.py` | where every part sits |
| `parts_list.csv` | every part with quantity, designators, reference in the parts list and where its size comes from |

`python hardware/cad/assembly.py check` looks for parts that run into each other. Hoses, cables and straps are soft and are left
out of this check.

## What to keep in mind

- Bought parts are simplified: outline, connectors, ports and holes are right, small details are left out.
- The column "size from" in `parts_list.csv` says how far a size can be trusted. "datasheet" means a drawing or data sheet of the
  maker, "listing" a shop page, "standard" a standard package, "measure" an estimate that you have to measure before printing.
- Nothing of this has been built yet.
