"""Where every part of SepRx sits. Three assemblies: bench rig, wearable patch v1, ImmunoChip reader.

build() returns a list of (assembly name, x offset, groups); groups is a list of (group name, items) and an item
is Item(part, reference designator, position, rotation). Lengths in millimetres, angles in degrees.
"""
import hashlib
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", "electronics"))
import boards  # noqa: E402
import cables  # noqa: E402
import circuit as ct  # noqa: E402
import components as c  # noqa: E402
import csg  # noqa: E402
import harness  # noqa: E402
import printed as p  # noqa: E402
from components import custom, line  # noqa: E402


class Item:
    """`links` is filled for wires only: one group of joined pins per conductor, a pin is (designator, number)."""

    def __init__(self, part, des="", at=(0, 0, 0), rot=(0, 0, 0), links=()):
        self.part, self.des, self.at, self.rot, self.links = part, des, at, rot, tuple(links)

    def pin(self, number):
        return csg.apply(csg.pose(self.at, self.rot), self.part.pins[number])

    def way(self, number):
        way = self.part.way
        return csg.turn(csg.pose(self.at, self.rot), way[number] if isinstance(way, dict) else way)


TOP = p.DECK + p.BOARD["T"]        # upper face of the two perfboards



def part_for(ref):
    """The component for a designator. Values of resistors and capacitors are taken from the circuit."""
    value = ct.PARTS[ref].value
    fixed = {"U1": c.esp32_devkit, "U2": c.mprls, "U3": c.xgzp6847a, "RV1": c.trimmer, "F1": c.polyfuse, "BZ1": c.buzzer, "J1": c.idc14, "J2": c.idc14}
    chips = {"U4": ("LM393 dual comparator", "SPX-E-124"), "U5": ("TLC555 CMOS timer", "SPX-E-125"), "U11": ("LM358 dual op-amp", "SPX-E-121")}
    if ref in fixed:
        return fixed[ref]()
    if ref in chips:
        return c.dip8(*chips[ref], ref)
    if ref[0] == "R":
        return c.resistor(value)
    if ref[0] == "C":
        return c.electrolytic(value) if "uF" in value else c.ceramic(value)
    if ref[0] == "Q":
        return c.to220() if value == "IRLZ44N" else c.to92()
    if ref[0] == "D":
        return c.diode("Diode 1N5822", "SPX-E-122", "do201ad", 15.24, "D5") if value == "1N5822" else c.diode("Diode 1N5819", "SPX-E-129", "do41", 10.16, "D3-D6")
    if ref[0] == "J":
        return c.jst_xh(len(ct.PARTS[ref].nets))
    raise KeyError(ref)


POWER_NETS = ("+5V", "GND", "5V_SW", "5V_MCU", "PUMP_D", "PUMP_M", "VALVE_D", "VALVE_M", "VALVE_P")


def solder_side(key, origin, z, up=False):
    """Wires between the pins of one board, two layers deep."""
    out = []
    for k, (net, first, last, path) in enumerate(boards.routes(key)):
        r = 0.4 if net in POWER_NETS else 0.28
        pts = [(origin[0] + x, origin[1] + y, z + (1 if up else -1) * (0.6 + 0.85 * layer)) for x, y, layer in path]
        color = cables.WIRE_COLOR.get(net, "grey" if k % 2 else "white")
        body = csg.chain(pts, r)
        name = "Wire %s, %s.%s to %s.%s" % (net, *first, *last)
        out.append(Item(c.Part(name, "SPX-H-72-%s%03d" % (key[0].upper(), k + 1), [(net, color, body)], "MISC", "Solder side", kind="wire", tag="soft"), "W-" + net, links=[(tuple(first), tuple(last))]))
    return out


def board(key, grid, origin, title, wide=()):
    items = [Item(c.perfboard(key, tuple(wide)), title, (origin[0], origin[1], p.DECK))]
    for ref, (hole, turn) in boards.PLACE[key].items():
        part = part_for(ref)
        x, y = boards.seat(grid, part, hole, turn)
        items.append(Item(part, ref, (origin[0] + x, origin[1] + y, TOP + {"U1": 11.04, "U2": 2.54, "U3": 2.3}.get(ref, 0.0)), (0, 0, turn)))
    return items + solder_side(key, origin, p.DECK)


def main_board():
    o = p.MAIN_AT
    d5 = c.diode("Diode 1N5822", "SPX-E-122", "do201ad", 15.24, "D5")
    x, y = boards.seat(boards.MAIN, d5, *boards.PLACE["main"]["D5"])
    items = board("main", boards.MAIN, o, "Main board", [(x + q[0], y + q[1]) for q in d5.pins.values()])
    u1 = next(i for i in items if i.des == "U1")
    for name in ("L", "R"):
        (x1, y1, _), (x2, _, _) = u1.pin(name + "1"), u1.pin(name + "22")
        items.append(Item(c.socket_strip(22), "Socket for U1", ((x1 + x2) / 2, y1, TOP)))
    return items


def safety_board():
    return board("safety", boards.SAFETY, p.SAFE_AT, "Safety board")


def pneumatics():
    y, z = p.LINE
    px, py, pz = p.PUMP_AT
    rx = px - 6.5
    u2, u3 = (boards.seat(boards.SAFETY, part, *boards.PLACE["safety"][ref]) for ref, part in (("U2", c.mprls()), ("U3", c.xgzp6847a())))
    m, g = (p.SAFE_AT[0] + u2[0] + 0.08, p.SAFE_AT[1] + u2[1] + 0.69), (p.SAFE_AT[0] + u3[0], p.SAFE_AT[1] + u3[1])
    mid = (m[0] + g[0]) / 2
    up = 50.0

    def hose(name, pts, bend=8.0):
        return Item(line(name, pts, 2.5, "silicone", bend, bore=1.5))

    return [
        Item(c.pump(), "M1", p.PUMP_AT), Item(c.valve(), "V1", (p.VALVE_X, y, z)),
        Item(c.tee(), "T1", (p.T1_X, y, z)), Item(c.tee(), "T2", (p.T2_X, y, z)),
        Item(c.tee(), "T3", (rx, py, 44.0), (0, 90, 0)), Item(c.relief_valve(), "V2", (rx + 11.5, py, 44.0)),
        Item(c.tee(), "T4", (mid, m[1], up), (90, 0, 0)), Item(c.bulkhead(), "J20", (100.0, y, z)),
        hose("Hose pump to T3", [(px + 6.5, py, pz), (rx, py, pz), (rx, py, 37.0)], 7.0),
        hose("Hose T3 to T1", [(rx, py, 51.0), (rx, py, 61.0), (rx, y, 61.0), (p.T1_X, y, 61.0), (p.T1_X, y, z + 7)]),
        hose("Hose T3 to relief valve", [(rx + 7, py, 44.0), (rx + 14, py, 44.0)]),
        hose("Hose valve to T1", [(p.VALVE_X + 1.2, y, z), (p.T1_X - 7, y, z)]),
        hose("Hose T1 to T2", [(p.T1_X + 7, y, z), (p.T2_X - 7, y, z)]),
        hose("Hose T2 to panel", [(p.T2_X + 7, y, z), (94.0, y, z)]),
        hose("Hose T2 to T4", [(p.T2_X, y, z + 7), (p.T2_X, y, up), (mid, y, up), (mid, m[1] - 7, up)]),
        hose("Hose T4 to MPRLS", [(mid - 7, m[1], up), (m[0], m[1], up), (m[0], m[1], TOP + 7.2)], 4.0),
        hose("Hose T4 to XGZP6847A", [(mid + 7, g[1], up), (g[0], g[1], up), (g[0], g[1], TOP + 9.6)], 4.0),
    ]


def enclosure():
    H, lid = p.BOX["H"], p.BOX["lid"]
    items = [Item(custom("Bench box base", "SPX-B-001", p.bench_box_base, "petg_light", "PETG, 3 walls, 25% infill"), "Base"),
             Item(custom("Bench box lid", "SPX-B-002", p.bench_box_lid, "petg", "PETG"), "Lid", (0, 0, H)),
             Item(c.stop_button(), "S1", (*p.STOP_AT, H + lid))]
    inlet, switch = p.INLET, p.SWITCH
    edge = p.BOX["L"] / 2 - p.BOX["wall"] - 0.2
    items.append(Item(c.usbc_inlet(), "J10", (edge, inlet[0], p.SHELF_Z)))
    items += [Item(c.screw_m25(6), "Screw", (edge - 2.54, inlet[0] + s * 7.62, p.SHELF_Z + 1.57)) for s in (-1, 1)]
    items.append(Item(c.rocker(), "SW1", (103.0, switch[0], switch[1]), (90, 0, 90)))
    items.append(Item(c.gland_pg7(), "Gland", (-103.0, p.GLAND[0], p.GLAND[1])))
    for (x, y), color, name in zip(p.LAMPS, ("green", "amber", "red"), ("LED1", "LED2", "LED3")):
        items.append(Item(c.led5("5 mm LED " + color, "SPX-E-13%d" % (p.LAMPS.index((x, y)) + 1), "BZ", color), name, (x, y, H), (180, 0, 0)))
    for (cx, cy), (hx, hy) in ((p.MAIN_AT, p.BOARD["hole"]), (p.SAFE_AT, p.BOARD["hole"]), (p.ADC_AT, p.ADC_HOLE), (p.ECG_AT, p.ECG_HOLE)):
        for x, y in p._corners(hx, hy):
            items.append(Item(c.insert_m3(), "Insert", (cx + x, cy + y, p.DECK)))
            items.append(Item(c.screw_m3(6), "Screw", (cx + x, cy + y, TOP)))
    for x, y in p._corners(*p.CORNER):
        items.append(Item(c.insert_m3(), "Insert", (x, y, H)))
        items.append(Item(c.screw_m3(8), "Screw", (x, y, H + lid)))
    return items


def boards_front():
    ax, ay = p.ADC_AT
    ex, ey = p.ECG_AT
    return [Item(c.ads1256(), "U6", (ax, ay, p.DECK)), Item(c.dupont(1, 8), "Dupont", (ax - 21.5, ay, p.DECK + 4.14)),
            Item(c.dupont(2, 2), "Dupont", (ax + 21.47, ay + 7.62, p.DECK + 4.14)), Item(c.ad8232(), "U9", (ex, ey, p.DECK))]


ARM_AT = (0.0, -200.0, 50.0)
OPT_AT = (-60.0, -200.0, 93.4)
POD_AT = (-104.0, -200.0, 93.5)
CUFF_X = 6.0                         # the bladder starts 20 mm from the optode holder


def in_optode(x, y, z):
    return (OPT_AT[0] + x, OPT_AT[1] + y, OPT_AT[2] + z)


def in_pod(x, y, z):
    return (POD_AT[0] + x, POD_AT[1] + y, POD_AT[2] + z)


def optode_head():
    o, at = p.OPT, in_optode
    xc = o["xc"]
    grid = boards.OPTODE
    grid.shift = (o["pd1_x"] + 1.27 - xc) % boards.PITCH
    top = o["carrier_z"] + o["carrier"][2]
    items = [Item(custom("Optode holder", "SPX-B-003", p.optode_holder, "black", "PETG or TPU, black, 100% infill"), "Holder", at(0, 0, 0)),
             Item(custom("Optode cover", "SPX-B-004", p.optode_cover, "dark", "PETG, black"), "Cover", at(0, 0, o["H"])),
             Item(c.optode_carrier(tuple((x - grid.shift, y) for x, y in grid.holes()), grid.shift), "Optode board", at(xc, 0, o["carrier_z"])),
             Item(c.led5("LED 760 nm", "SPX-E-134", "D1", "red", "5 mm, 20 to 40 mW"), "D1", at(0, o["led_y"], top)),
             Item(c.led5("LED 850 nm", "SPX-E-135", "D2", "violet", "5 mm, TSHG or SFH 4550 class"), "D2", at(0, -o["led_y"], top))]
    for des, x in (("U7A", o["pd1_x"]), ("U7B", o["pd2_x"])):
        items.append(Item(c.window_sheet(10.0, 8.4), "Window", at(x, 0, o["pocket_z"])))
        items.append(Item(c.opt101(), des, at(x, 0, o["pocket_z"] + 0.5)))
    for ref, (hole, turn) in boards.PLACE["optode"].items():
        part = part_for(ref)
        x, y = boards.seat(grid, part, hole, turn)
        items.append(Item(part, ref, at(xc + x, y, top), (0, 0, turn)))
    items += solder_side("optode", at(xc, 0, 0), at(0, 0, top)[2], up=True)
    items.append(Item(c.lis3dh(), "U8", at(36.0, 0, o["H"] + o["cover_h"] - 1.8), (180, 0, 0)))
    for x, y in p.OPT_SCREWS:
        items.append(Item(c.screw_m2(12), "Screw", at(x, y, o["H"] + 8)))
    for x in (xc - 16, xc + 16):
        items.append(Item(c.strap(), "Strap", (OPT_AT[0] + x, *ARM_AT[1:])))
    return items


def temperature_pod():
    d, q = p.POD, POD_AT
    z0, foam, t = d["lower_z"], d["foam"], d["board_t"]
    items = [Item(custom("Temperature pod", "SPX-B-005", p.temp_pod, "black", "PETG"), "Pod", q, (0, 0, 180)),
             Item(custom("Temperature pod cap", "SPX-B-006", p.temp_pod_cap, "dark", "PETG"), "Cap", (q[0], q[1], q[2] + d["H"]), (0, 0, 180)),
             Item(c.tmp117(), "U10A", (q[0], q[1], q[2] + z0 + t), (180, 0, 0)),
             Item(c.thermal_pad(round(z0 - 0.82 - d["sag"], 2)), "Pad", (q[0], q[1], q[2] + d["sag"])),
             Item(c.foam_pad(), "Foam", (q[0], q[1], q[2] + z0 + t)),
             Item(c.tmp117(), "U10B", (q[0], q[1], q[2] + z0 + t + foam)),
             Item(c.strap(), "Strap", (q[0], *ARM_AT[1:]))]
    return items


def arm_side():
    ax, ay, az = ARM_AT
    port = (CUFF_X + 60, ay, az + 62)
    y, z = p.LINE
    hose_x = 142.0

    def hose(name, pts, bend=16.0):
        return Item(line(name, pts, 2.5, "silicone", bend, bore=1.5))

    def cable(name, pts, r, color, bend=18.0, number="SPX-H-71"):
        return Item(line(name, pts, r, color, bend, ref="MISC", number=number))

    jx, jz = p.ECG_AT[0] + p.ECG_JACK[0], p.ECG_JACK[1]
    return [
        Item(c.forearm(), "Forearm", ARM_AT), Item(c.cuff(), "CUFF", (CUFF_X, ay, az)),
        Item(c.luer_plug(), "J21", (107.5, y, z)), Item(c.tee(), "T5", (hose_x, -72, z), (90, 0, 90)),
        Item(c.gauge(), "REF", (hose_x + 58, -72, z - 10), (0, 0, -90)),
        hose("Cuff hose, box side", [(121, y, z), (hose_x, y, z), (hose_x, -65, z)]),
        hose("Cuff hose, arm side", [(hose_x, -79, z), (hose_x, -135, z), (134, -150, 100), (port[0], ay + 20, 132), (port[0], ay, 128), (port[0], ay, port[2] - 4)]),
        hose("Hose to the gauge", [(hose_x + 7, -72, z), (hose_x + 24, -72, z)]),
        Item(c.power_bank(), "PWR", (205, 75, 0)),
        cable("USB-C power cable", [(205, 3, 8), (205, -22, 8), (165, -20, 20), (132, p.INLET[0], p.INLET[1]), (122, p.INLET[0], p.INLET[1])], 2.0, "white"),
        Item(c.usbc_plug(), "USB-C plug", (99.6, *p.INLET)),
        Item(c.ecg_plug(), "ECG plug", (jx, -74.8, jz)),
        cable("ECG lead cable", [(jx, -94.8, jz), (jx, -120, 6), (-125, -122, 5), (-165, -30, 4)], 1.8, "black"),
        *[Item(c.ecg_electrode(), "Electrode", (x0, y0, 0.4)) for x0, y0 in ((-165, -8), (-165, 45), (-165, 98))],
    ]


def patch():
    d = p.PATCH
    z = d["pcb_z"]
    under = z                       # component side facing the skin
    top = z + d["pcb"][2]

    def low(part, des, x, y):       # chip hanging from the lower side of the PCB
        return Item(part, des, (x, y, under), (180, 0, 0))

    chip, ready = c.chip, c.chip_model
    skin = [Item(custom("Patch housing base", "SPX-W-001", p.patch_base, "petg_light", "SLA resin, product: TPU with silicone"), "Base"),
            Item(custom("Patch housing lid", "SPX-W-002", p.patch_lid, "petg", "SLA resin"), "Lid", (0, 0, d["base_h"])),
            Item(c.silicone_cord(), "Seal", (0, 0, d["base_h"] - 0.2))]
    skin += [Item(c.screw_m2(8), "Screw", (x, y, d["H"])) for x, y in p.PATCH_LUGS]
    skin += [Item(c.patch_window(), "Window", (x, 0, 0)) for x in (d["led_x"], d["pd1_x"], d["pd2_x"])]
    boards = [Item(c.patch_pcb(), "PCB", (0, 0, z)),
              low(ready("nRF52840 module MDBT50Q", "SPX-W-511", "U1", "mdbt50q", "Raytac, 10.5 x 15.5 x 2.05 mm"), "U1", -22.6, 0),
              low(chip("LED 760 nm SMD", "SPX-W-512", "D1", 1.6, 1.6, 1.2, "red", "SMD LED", "standard"), "D1A", -15, 1.0),
              low(chip("LED 850 nm SMD", "SPX-W-513", "D1", 1.6, 1.6, 1.2, "violet", "SMD LED", "standard"), "D1B", -15, -1.0),
              low(chip("PIN photodiode", "SPX-W-514", "PD1-2", 5.0, 4.0, 0.9, "dark", "VEMD5510C class"), "PD1", d["pd1_x"], 0),
              low(chip("PIN photodiode", "SPX-W-514", "PD1-2", 5.0, 4.0, 0.9, "dark", "VEMD5510C class"), "PD2", d["pd2_x"], 0),
              low(chip("Optical front end MAX86141", "SPX-W-515", "U2", 2.05, 1.85, 0.6, "black", "WLP-20"), "U2", -4, 8),
              low(ready("ECG front end ADS1292R", "SPX-W-516", "U3", "vqfn32", "VQFN-32, 5 x 5 mm"), "U3", 24, 9),
              low(ready("Motion sensor BMI270", "SPX-W-517", "U4", "lga14", "Bosch LGA-14, 3.0 x 2.5 mm"), "U4", 24, 3),
              low(chip("Gauge pressure sensor", "SPX-W-518", "U7", 5.0, 5.0, 2.0, "steel", "0 to 400 mmHg class", "measure"), "U7", 24, -4),
              low(chip("Gauge pressure sensor", "SPX-W-523", "U8", 5.0, 5.0, 2.0, "steel", "Second sensor, read only by the supervisor", "measure"), "U8B", 24, -10.5),
              low(ready("Supervisor MCU STM32C011", "SPX-W-519", "U8", "tssop20", "TSSOP-20, 6.5 x 6.4 mm with pins", 90), "U8", 14, 10),
              low(chip("Charger BQ25125", "SPX-W-520", "CHG", 2.5, 2.5, 0.5, "black", "DSBGA-25"), "U9", 1, 10),
              low(ready("Fuel gauge MAX17048", "SPX-W-521", "CHG", "tdfn8", "TDFN-8, 2 x 2 mm"), "U12", 1, -10),
              low(ready("Temperature sensor TMP117", "SPX-W-522", "U5-6", "wson6", "WSON-6, 2 x 2 mm"), "U5", -5, -9),
              Item(ready("Temperature sensor TMP117", "SPX-W-522", "U5-6", "wson6", "WSON-6, 2 x 2 mm"), "U6", (8, 13, top))]
    power = [Item(c.lipo(), "BAT", (-10.6, 0, 6.4)), Item(c.micro_pump(), "M1", (18.4, -5.2, top)), Item(c.micro_valve(), "V1", (17, 8.6, top)),
             Item(line("Tube to the bladder", [(33.5, d["port"][0], d["port"][1]), (44, d["port"][0], d["port"][1]), (52, d["port"][0], 3)], 1.5, "silicone", 5.0, bore=0.9, ref="MISC", number="SPX-W-53"))]
    around = [Item(c.arm_segment(), "Forearm", (0, 0, -45.3)), Item(c.patch_band(), "Band", (0, 0, -45.3))]
    return [("Housing", skin), ("Electronics", boards), ("Power and air", power), ("Band and arm", around)]


def reader():
    v, h = c.extrusion(160), c.extrusion(300)
    side, cross, short = c.extrusion(210), c.extrusion(260), c.extrusion(95)
    frame = [Item(v, "Post", (sx * 140, sy * 115, 20)) for sx in (-1, 1) for sy in (-1, 1)]
    frame += [Item(h, "Rail x", (-150, sy * 115, z), (0, 90, 0)) for sy in (-1, 1) for z in (10, 190)]
    frame += [Item(side, "Rail y", (sx * 140, -105, z), (-90, 0, 0)) for sx in (-1, 1) for z in (10, 111, 190)]
    frame += [Item(cross, "Cross rail", (-130, y, 111), (0, 90, 0)) for y in (-75, 40)]
    frame += [Item(short, "Dock rail", (-40, -65, 111), (-90, 0, 0))]
    cutout = c.box(124, 20, 76, 0, 0, 62)
    frame += [Item(c.panel("Bottom panel", "SPX-C-621", 300, 250, 3), "Panel", (0, 0, -3)),
              Item(c.panel("Front panel", "SPX-C-622", 300, 3, 200, "petg_light", cutout), "Panel", (0, -126.5, 0)),
              Item(c.panel("Back panel", "SPX-C-623", 300, 3, 200), "Panel", (0, 126.5, 0)),
              Item(c.touch_display(), "DISP", (0, -130.9, 45))]
    dx, dy, dz = -91.0, -20.0, 121.0
    ox = p.DOCK["card_x"]
    ax, ay = dx + ox - 12, dy + 5
    slot = dz + p.DOCK["slot_z"]
    optics = [Item(c.optical_tower(), "OPT1", (ax, ay, 0)), Item(c.pi_camera(), "CAM1", (ax, ay, 8)),
              Item(c.objective(), "OPT2", (ax, ay, slot - 45), (180, 0, 0)),
              Item(c.strobe_bracket(), "Bracket", (ax, ay, dz + p.DOCK["H"])), Item(c.strobe(), "LED1", (ax, ay, dz + p.DOCK["H"] + 19))]
    dock = [Item(custom("Reader dock", "SPX-C-001", p.reader_dock, "petg", "PETG, product: anodised aluminium", "DOCK"), "Dock", (dx, dy, dz)),
            Item(custom("ImmunoChip cartridge", "SPX-C-002", p.cartridge, "clear", "COC, prototype: PMMA", "CARD"), "Cartridge", (dx + ox, dy, slot)),
            Item(c.pogo_block(), "Pogo pins", (dx + ox + 34, dy + 20, slot - 15.4)),
            Item(c.peltier(), "TEC", (dx + ox + 8, dy + 12, slot - 3.9)), Item(c.heat_sink(), "Heat sink", (dx + 7.8, dy + 12, dz))]
    dock += [Item(c.oring(), "O-ring", (dx + ox - 38, dy + y, slot - 0.5)) for y in (-20.0, -14.0, 20.0)]
    dock += [Item(c.screw_m3(20), "Screw", (dx + sx * 50, dy + sy * 30, dz + p.DOCK["H"])) for sx in (-1, 1) for sy in (-1, 1)]
    boxes = [Item(c.raspberry_pi5(), "CPU", (75, 50, 6)), Item(c.emstat_pico(), "POT", (-25, -75, 6)), Item(c.reader_psu(), "PSU", (62, -50, 0)),
             Item(c.syringe_pump(), "FLOW", (-55, 77, 0)), Item(c.drv8871(), "TEC driver", (-35, -25, 6))]
    return [("Frame", frame), ("Optics", optics), ("Dock and cartridge", dock), ("Modules", boxes)]


def build():
    c.reset()
    bench = [("Enclosure", enclosure()), ("Main board", main_board()), ("Safety board", safety_board()), ("ADC and ECG", boards_front()),
             ("Pneumatics", pneumatics()), ("Optode head", optode_head()), ("Temperature pod", temperature_pod())]
    placed = {i.des: i for _, items in bench for i in items if i.des in ct.PARTS}
    wires = harness.bench(Item, placed, in_optode, in_pod)
    sensor = ("J3", "D1", "D2", "U7A", "U7B", "U8", "U10A", "U10B")
    outside = [w for w in wires if w.des in ("Cable J3", "Cable U10") or any(ref in sensor for group in w.links for ref, _ in group)]
    bench += [("Box wiring", [w for w in wires if w not in outside]), ("Sensor cables", outside), ("Arm, cuff and accessories", arm_side())]
    return [("A Bench rig", 0.0, bench), ("B Wearable patch v1", 420.0, patch()), ("C ImmunoChip reader", 760.0, reader())]


def fingerprint(groups):
    """Changes when a part of this assembly gets another shape, colour or place."""
    h = hashlib.sha256()
    for title, items in groups:
        for it in items:
            h.update(repr((title, it.des, it.part.name, [round(float(v), 3) for v in (*it.at, *it.rot)])).encode())
            for label, color, solid in it.part.bodies:
                h.update(repr((label, color, csg.text(solid))).encode())
    return h.hexdigest()[:16]
