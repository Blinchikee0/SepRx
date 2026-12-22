# The device in Autodesk Fusion

![Bench rig](../renders/assembly_bench_full.png)

| Assembly | What it contains |
|---|---|
| A Bench rig | box, two boards with every resistor and wire, converter, ECG module, pump, valve, relief valve, tubes, cables, STOP button, sensor head, temperature pod, cuff, gauge, power bank |
| B Wearable patch v1 | housing, board with chips, battery, pump, valve, band, forearm |
| C ImmunoChip reader | frame, optical tower with camera and objective, strobe, dock with cartridge, Peltier element, Raspberry Pi 5, potentiostat, syringe pump, display, power supply |

## The quick way: open a file

In Fusion choose File > Open > Open from my computer and take `SepRx_bench.step`, `SepRx_patch.step` or
`SepRx_reader.step`. The files contain exact solids with names and colours. FreeCAD, SolidWorks and Onshape read them
too.

## The flexible way: run the script

The script builds the same model from its description. Use it if you want to change sizes.

1. In Fusion open Utilities > Add-Ins > Scripts and Add-Ins (Shift+S).
2. Press +, choose "Script or add-in from device" and select the folder `SepRx_Assembly`.
3. Select SepRx_Assembly and press Run. A window shows the progress and has a Cancel button.
4. When the final message appears, the model is open as a new design. `SepRx.f3d`, `SepRx.step`, a picture and
   `build_log.txt` are in `SepRx_Assembly/out`.

Run it from the repository, because it reads the models in `hardware/cad/vendor`. It opens a new document and writes to
its own `out` folder; your other designs are not touched. If your version of Fusion cannot join two bodies, the part
stays in pieces and the log names it.

The circuit opens in Fusion as well: `hardware/electronics/seprx_bench.sch`.

## How the model follows the circuit

![Opened box](../renders/assembly_bench_open.png)

The bench rig is not only a picture of the outside. Its electronics are built from the circuit file, so the two can be
compared pin by pin:

- A resistor takes its value from `circuit.py` and wears the matching colour rings. R13 is 56 kOhm in the schematic and
  green, blue, black, red, brown in the model.
- The boards have real holes, 31 x 26 on a grid of 2.54 mm. Every lead stands in a hole of its own.
- Each of the 199 wires on the solder side and each wire of a cable is a body with a colour. It starts and ends on the
  pins that its name says: `Wire SAFE_ARM, ...` can be followed from one board to the other.

A test walks along all these wires like a beeper on a multimeter. It joins the pins that a wire connects and compares
the groups with the nets of the circuit. An open connection or a short between two nets fails the test.

## How a part is described

Shapes are added, subtracted and moved in ordinary Python. Two examples from
[`components.py`](SepRx_Assembly/components.py). The pressure sensor has no published model, so it is drawn from its
data sheet:

```python
def xgzp6847a():
    half = rbox(13.0, 13.0, 1.6, 0.2)
    pcb = half & box(14.6, 14.6, 1.6).rotate((0, 0, 45))
    body = box(7, 7, 3.5, 0, 0, 2.1)
    port = cyl(1.5, 6.0, 0, 0, 5.6) - cyl(0.6, 8, 0, 0, 5.0)
```

A transistor has one, so it is loaded and only placed. The list of pins says where a wire can touch it:

```python
def to220(name="IRLZ44N", ref="Q1-Q4"):
    return Part(name + " MOSFET", "SPX-E-109", [("TO-220", None, stock("to220_cut", (-2.54, 0, 0)))], ref, "TO-220AB", "model",
                pins=_line_of_pins((1, 2, 3), -2.54, 0, 2.54))
```

| File | What it holds |
|---|---|
| `SepRx_Assembly/csg.py` | the few basic shapes and operations |
| `SepRx_Assembly/printed.py` | own parts: box, sensor head, pod, patch, cartridge, dock |
| `SepRx_Assembly/components.py` | bought parts |
| `SepRx_Assembly/boards.py`, `board_routes.json` | the hole of every part on the three boards, and the way of every wire below them |
| `SepRx_Assembly/harness.py` | cables between boards, modules and sensors, wire by wire |
| `SepRx_Assembly/assemblies.py` | where everything sits |
| `../vendor` | models of bought parts, with [sources and licences](../vendor/LICENCES.md) |
| `parts_list.csv` | 162 lines: every kind of part with quantity, designator and origin of its size |

## How far to trust the sizes

The column "size from" in `parts_list.csv` answers that part by part.

| Entry | Meaning |
|---|---|
| model | published 3D model from Adafruit or KiCad |
| datasheet | drawing, board file or data sheet of the maker |
| standard | standard size, for example a screw |
| listing | taken from a shop page |
| measure | my estimate; measure the real part before you print |

Parts drawn from a data sheet have the right outline, holes, ports and connectors, while small details are missing.
`python hardware/cad/assembly.py check` finds no solid parts that run into each other, and no wire or hose that runs
through one. Straps, foam and the arm are soft and stay out of the check. How a cable hangs in the real box is a guess;
which pins it joins is not. The model has not been compared with a real, built device, because there is none yet.

![Reader, opened](../renders/assembly_reader_open.png)
