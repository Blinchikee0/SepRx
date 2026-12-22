"""Where every part of SepRx sits. Three assemblies: bench rig, wearable patch v1, ImmunoChip reader.

build() returns a list of (assembly name, x offset, groups); groups is a list of (group name, items) and an item
is Item(part, reference designator, position, rotation). Lengths in millimetres, angles in degrees.
"""
import components as c
import printed as p
from components import custom, line


class Item:
    def __init__(self, part, des="", at=(0, 0, 0), rot=(0, 0, 0)):
        self.part, self.des, self.at, self.rot = part, des, at, rot


TOP = p.DECK + p.BOARD["T"]        # upper face of the two perfboards

# Resistors of the main board: designator -> column, row
MAIN_R = {"R%d" % (13 + i): (i % 3, i // 3) for i in range(12)}
SAFE_R = {ref: (i % 4, i // 4) for i, ref in enumerate(["R%d" % n for n in list(range(1, 13)) + list(range(25, 35))])}


def _on(origin, x, y, z=0.0):
    return (origin[0] + x, origin[1] + y, TOP + z)


def main_board():
    o = p.MAIN_AT
    items = [Item(c.perfboard(), "Main board", (o[0], o[1], p.DECK))]

    def put(part, des, x, y, z=0.0, rz=0.0):
        items.append(Item(part, des, _on(o, x, y, z), (0, 0, rz)))

    kx, ky = -13.63, 15.0
    for s in (-1, 1):
        put(c.socket_strip(22), "Socket for U1", kx, ky + s * 11.43)
    put(c.esp32_devkit(), "U1", kx, ky, 11.0)
    put(c.dip8("LM358 dual op-amp", "SPX-E-121", "U11"), "U11", 30, 22)
    put(c.ceramic(), "C6", 40, 21, rz=90)
    for des, x in (("Q6", 24), ("Q7", 31), ("Q8", 38)):
        put(c.to92(), des, x, 8)
    for des, (col, row) in MAIN_R.items():
        put(c.resistor(), des, -38 + 13 * col, -0.6 - 3.4 * row)
    put(c.diode("Diode 1N5822", "SPX-E-122", 5.3, 9.5, 15.24, "D5"), "D5", 2.5, -5)
    put(c.electrolytic("Capacitor 100 uF 16 V", "SPX-E-123", 6.3, 11.0, "C"), "C7", 17.5, -2.8)
    put(c.buzzer(), "BZ1", *p.BUZZER_LOCAL)
    put(c.idc14(), "J1", 21, -20.2, rz=90)
    put(c.jst_xh(10), "J3", -23, -30)
    put(c.jst_xh(8), "J4", 3, -30)
    put(c.jst_xh(3), "J5", 32, -30)
    put(c.jst_xh(3), "J6", 6, -19)
    put(c.jst_xh(5), "J7", -24, -20)
    return items


def safety_board():
    o = p.SAFE_AT
    items = [Item(c.perfboard(), "Safety board", (o[0], o[1], p.DECK))]

    def put(part, des, x, y, z=0.0, rz=0.0):
        items.append(Item(part, des, _on(o, x, y, z), (0, 0, rz)))

    put(c.mprls(), "U2", 4, -26, 2.5)
    put(c.xgzp6847a(), "U3", 32, -25, 2.3)
    put(c.dip8("LM393 dual comparator", "SPX-E-124", "U4"), "U4", -32, -1.5)
    put(c.dip8("TLC555 CMOS timer", "SPX-E-125", "U5"), "U5", -17, -1.5)
    for des, x in (("Q1", -30), ("Q2", -17), ("Q3", -4), ("Q4", 9)):
        put(c.to220(), des, x, 26)
    put(c.to92(), "Q5", 11, 0)
    put(c.trimmer(), "RV1", 10, -10)
    put(c.electrolytic("Capacitor 100 uF 16 V low leakage", "SPX-E-126", 6.3, 11.0, "C"), "C1", -5.5, -1)
    put(c.electrolytic("Capacitor 10 uF 25 V low leakage", "SPX-E-127", 5.0, 11.0, "C"), "C2", 2.5, -1)
    put(c.electrolytic("Capacitor 470 uF 16 V", "SPX-E-128", 10.0, 16.0, "C"), "C3", 38, 21)
    put(c.polyfuse(), "F1", 24, 27)
    for des, y in (("C4", 7), ("C5", 13), ("C8", 19)):
        put(c.ceramic(), des, 11, y, rz=90)
    put(c.ceramic(), "C14", 20.5, -14.5)
    put(c.ceramic(), "C15", -14, -16)
    put(c.ceramic("10 nF", "SPX-E-138"), "C9", -14, -12)
    put(c.resistor(), "R37", -14, -20)
    for des, (col, row) in SAFE_R.items():
        put(c.resistor(), des, -33.5 + 11.6 * col, 5.9 + 2.9 * row)
    d = c.diode("Diode 1N5819", "SPX-E-129", 2.7, 5.2, 10.16, "D3-D6")
    put(d, "D3", -33.5 + 23.2, 5.9 + 14.5)
    put(d, "D4", -33.5 + 34.8, 5.9 + 14.5)
    put(d, "D6", -14, -24)
    put(c.idc14(), "J2", -32, -20.2, rz=90)
    put(c.jst_xh(2), "J8", 38, 9)
    put(c.jst_xh(2), "J9", 26, 9)
    put(c.jst_xh(2), "J11", 38, -4)
    put(c.jst_xh(4), "J12", 24, -4)
    return items


def pneumatics():
    y, z = p.LINE
    px, py, pz = p.PUMP_AT
    rx = px - 6.5
    sx, sy = p.SAFE_AT[0], p.SAFE_AT[1]
    m, g = (sx + 4, sy - 25), (sx + 32, sy - 25)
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
    items.append(Item(c.usbc_inlet(), "J10", (103.0, inlet[0], inlet[1]), (90, 0, 90)))
    items.append(Item(c.rocker(), "SW1", (103.0, switch[0], switch[1]), (90, 0, 90)))
    items.append(Item(c.gland_pg7(), "Gland", (-103.0, p.GLAND[0], p.GLAND[1])))
    for (x, y), color, name in zip(p.LAMPS, ("green", "amber", "red"), ("LED1", "LED2", "LED3")):
        items.append(Item(c.led5("5 mm LED " + color, "SPX-E-13%d" % (p.LAMPS.index((x, y)) + 1), "BZ", color), name, (x, y, H), (180, 0, 0)))
    for (cx, cy), (hx, hy) in ((p.MAIN_AT, p.BOARD["hole"]), (p.SAFE_AT, p.BOARD["hole"]), (p.ADC_AT, p.ADC_HOLE)):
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
    return [Item(c.ads1256(), "U6", (ax, ay, p.DECK)), Item(c.ad8232(), "U9", (ex, ey, 7.0))]


def wiring():
    mx, my = p.MAIN_AT
    sx, sy = p.SAFE_AT
    z = TOP + 9.9
    j1, j2 = mx + 21, sx - 32
    ry = my - 20.2
    ribbon = c.Part("Ribbon cable 14 wires", "SPX-H-701", [("Ribbon", "grey", c.box(j2 - j1 + 6, 17.8, 0.9, (j1 + j2) / 2, ry, TOP + 12.4))], "PCB", "Length 60 mm", tag="soft")
    ax, ay = p.ADC_AT
    ex, ey = p.ECG_AT
    lamps = [(x, y) for x, y in p.LAMPS]

    def wire(name, pts, r, color, bend=10.0):
        return Item(line(name, pts, r, color, bend, ref="MISC", number="SPX-H-71"))

    items = [Item(ribbon, "W1"),
             wire("ADC digital cable", [(ax - 21.5, ay, 20), (ax - 21.5, ay + 12, 30), (mx + 3, my - 38, 31), (mx + 3, my - 30, z)], 2.4, "violet"),
             wire("ADC analog cable, shielded", [(ax + 21.5, ay, 20), (ax + 21.5, ay + 14, 28), (mx + 32, my - 40, 29), (mx + 32, my - 30, z)], 1.8, "dark"),
             wire("ECG board cable", [(ex, ey + 15.5, 16), (ex - 4, ey + 24, 21), (mx + 10, my - 36, 26), (mx + 6, my - 19, z)], 1.6, "orange"),
             wire("Lamp cable", [(mx - 24, my - 20, z), (mx - 24, my - 32, 48), (lamps[1][0], lamps[1][1] + 6, 58), (lamps[1][0], lamps[1][1], 62.5)], 1.8, "green"),
             wire("STOP cable", [(0, -30, 24), (12, -12, 32), (sx + 20, sy - 14, 44), (sx + 24, sy - 4, z)], 2.0, "blue"),
             wire("Pump cable", [(p.PUMP_AT[0] + 67, p.PUMP_AT[1], 20.5), (97, -40, 30), (96, sy - 20, 42), (sx + 26, sy, 38), (sx + 26, sy + 9, z)], 1.5, "red"),
             wire("Valve cable", [(p.VALVE_X - 20, p.LINE[0], 17), (8, -8, 34), (40, sy - 6, 41), (sx + 38, sy - 14, 38), (sx + 38, sy - 4, z)], 1.4, "yellow"),
             wire("Power cable, inlet to switch", [(81, p.INLET[0], p.INLET[1]), (74, 40, 52), (74, 28, 51), (82, p.SWITCH[0], p.SWITCH[1])], 1.5, "red"),
             wire("Power cable, switch to board", [(82, p.SWITCH[0] - 1.5, 47), (72, 26, 44), (sx + 38, sy + 5, 36), (sx + 38, sy + 9, z)], 1.7, "red")]
    return items


ARM_AT = (0.0, -200.0, 50.0)
OPT_AT = (-60.0, -200.0, 93.4)
POD_AT = (-104.0, -200.0, 93.5)
CUFF_X = 16.0


def optode_head():
    o, q = p.OPT, OPT_AT
    xc = o["xc"]

    def at(x, y, z):
        return (q[0] + x, q[1] + y, q[2] + z)

    top = o["carrier_z"] + o["carrier"][2]
    items = [Item(custom("Optode holder", "SPX-B-003", p.optode_holder, "black", "PETG or TPU, black, 100% infill"), "Holder", at(0, 0, 0)),
             Item(custom("Optode cover", "SPX-B-004", p.optode_cover, "dark", "PETG, black"), "Cover", at(0, 0, o["H"])),
             Item(c.optode_carrier(), "Optode board", at(xc, 0, o["carrier_z"])),
             Item(c.led5("LED 760 nm", "SPX-E-134", "D1", "red", "5 mm, 20 to 40 mW"), "D1", at(0, o["led_y"], top)),
             Item(c.led5("LED 850 nm", "SPX-E-135", "D2", "violet", "5 mm, TSHG or SFH 4550 class"), "D2", at(0, -o["led_y"], top))]
    for des, x, rx in (("U7A", o["pd1_x"], 22.2), ("U7B", o["pd2_x"], 37.6)):
        items.append(Item(c.window_sheet(10.0, 8.4), "Window", at(x, 0, o["pocket_z"])))
        items.append(Item(c.opt101(), des, at(x, 0, o["pocket_z"] + 0.5)))
        items.append(Item(c.resistor(), "R35" if des == "U7A" else "R36", at(rx, 0, top), (0, 0, 90)))
    for des, x, y in (("C12", 14.6, 7.0), ("C13", 29.8, 7.0)):
        items.append(Item(c.ceramic(), des, at(x, y, top)))
    for des, x in (("C10", 18.2), ("C11", 33.6)):
        items.append(Item(c.ceramic("10 pF", "SPX-E-139"), des, at(x, 0, top), (0, 0, 90)))
    items.append(Item(c.lis3dh(), "U8", at(38.5, 0, o["H"] + o["cover_h"] - 1.8), (180, 0, 0)))
    for x, y in p.OPT_SCREWS:
        items.append(Item(c.screw_m2(12), "Screw", at(x, y, o["H"] + 8)))
    for x in (xc - 16, xc + 16):
        items.append(Item(c.strap(), "Strap", (q[0] + x, *ARM_AT[1:])))
    return items


def temperature_pod():
    d, q = p.POD, POD_AT
    z0, foam = d["lower_z"], d["foam"]
    items = [Item(custom("Temperature pod", "SPX-B-005", p.temp_pod, "black", "PETG"), "Pod", q, (0, 0, 180)),
             Item(custom("Temperature pod cap", "SPX-B-006", p.temp_pod_cap, "dark", "PETG"), "Cap", (q[0], q[1], q[2] + d["H"]), (0, 0, 180)),
             Item(c.tmp117(), "U10A", (q[0], q[1], q[2] + z0 + 1.6), (180, 0, 0)),
             Item(c.thermal_pad(z0 - 0.8 - d["sag"]), "Pad", (q[0], q[1], q[2] + d["sag"])),
             Item(c.foam_pad(), "Foam", (q[0], q[1], q[2] + z0 + 1.6)),
             Item(c.tmp117(), "U10B", (q[0], q[1], q[2] + z0 + 1.6 + foam)),
             Item(c.strap(), "Strap", (q[0], *ARM_AT[1:]))]
    return items


def arm_side():
    ax, ay, az = ARM_AT
    port = (CUFF_X + 30, ay, az + 62)
    q = OPT_AT
    y, z = p.LINE
    hose_x = 142.0

    def hose(name, pts, bend=16.0):
        return Item(line(name, pts, 2.5, "silicone", bend, bore=1.5))

    def cable(name, pts, r, color, bend=18.0, number="SPX-H-71"):
        return Item(line(name, pts, r, color, bend, ref="MISC", number=number))

    hole = (q[0] + 8, q[1] + 15, q[2] + p.OPT["H"] + 6.5)
    return [
        Item(c.forearm(), "Forearm", ARM_AT), Item(c.cuff(), "CUFF", (CUFF_X, ay, az)),
        Item(c.luer_plug(), "J21", (107.5, y, z)), Item(c.tee(), "T5", (hose_x, -72, z), (90, 0, 90)),
        Item(c.gauge(), "REF", (hose_x + 58, -72, z - 10), (0, 0, -90)),
        hose("Cuff hose, box side", [(121, y, z), (hose_x, y, z), (hose_x, -65, z)]),
        hose("Cuff hose, arm side", [(hose_x, -79, z), (hose_x, -135, z), (120, -165, 105), (port[0], ay + 20, 132), (port[0], ay, 128), (port[0], ay, port[2] - 4)]),
        hose("Hose to the gauge", [(hose_x + 7, -72, z), (hose_x + 24, -72, z)]),
        cable("Optode cable, 9 wires and shield", [(p.MAIN_AT[0] - 23, p.MAIN_AT[1] - 30, TOP + 9.9), (p.MAIN_AT[0] - 23, -9, 40), (-86, p.GLAND[0], p.GLAND[1]),
                                                   (-135, p.GLAND[0], p.GLAND[1]), (-140, -110, 60), (hole[0], -150, hole[2]), (hole[0], hole[1] - 5, hole[2])], 3.0, "dark"),
        cable("Temperature cable", [(POD_AT[0] + 12, ay, q[2] + 13.5), (q[0] - 14, ay, hole[2])], 1.6, "white", 4.0),
        Item(c.power_bank(), "PWR", (205, 75, 0)),
        cable("USB-C power cable", [(205, 3, 8), (205, -22, 8), (165, -20, 20), (130, p.INLET[0], p.INLET[1]), (102, p.INLET[0], p.INLET[1])], 2.0, "white"),
        Item(c.ecg_plug(), "ECG plug", (0, -75.6, 11.1)),
        cable("ECG lead cable", [(0, -95.5, 11.1), (0, -120, 6), (-125, -122, 5), (-165, -30, 4)], 1.8, "black"),
        *[Item(c.ecg_electrode(), "Electrode", (x0, y0, 0.4)) for x0, y0 in ((-165, -8), (-165, 45), (-165, 98))],
    ]


def patch():
    d = p.PATCH
    z = d["pcb_z"]
    under = z                       # component side facing the skin
    top = z + d["pcb"][2]

    def low(part, des, x, y):       # chip hanging from the lower side of the PCB
        return Item(part, des, (x, y, under), (180, 0, 0))

    chip = c.chip
    skin = [Item(custom("Patch housing base", "SPX-W-001", p.patch_base, "petg_light", "SLA resin, product: TPU with silicone"), "Base"),
            Item(custom("Patch housing lid", "SPX-W-002", p.patch_lid, "petg", "SLA resin"), "Lid", (0, 0, d["base_h"])),
            Item(c.silicone_cord(), "Seal", (0, 0, d["base_h"] - 0.2))]
    skin += [Item(c.screw_m2(8), "Screw", (x, y, d["H"])) for x, y in p.PATCH_LUGS]
    skin += [Item(c.patch_window(), "Window", (x, 0, 0)) for x in (d["led_x"], d["pd1_x"], d["pd2_x"])]
    boards = [Item(c.patch_pcb(), "PCB", (0, 0, z)),
              low(chip("nRF52840 module MDBT50Q", "SPX-W-511", "U1", 10.5, 15.5, 2.05, "steel", "Raytac, 10.5 x 15.5 x 2.05 mm"), "U1", -22.6, 0),
              low(chip("LED 760 nm SMD", "SPX-W-512", "D1", 1.6, 1.6, 1.2, "red", "SMD LED", "standard"), "D1A", -15, 1.0),
              low(chip("LED 850 nm SMD", "SPX-W-513", "D1", 1.6, 1.6, 1.2, "violet", "SMD LED", "standard"), "D1B", -15, -1.0),
              low(chip("PIN photodiode", "SPX-W-514", "PD1-2", 5.0, 4.0, 0.9, "dark", "VEMD5510C class"), "PD1", d["pd1_x"], 0),
              low(chip("PIN photodiode", "SPX-W-514", "PD1-2", 5.0, 4.0, 0.9, "dark", "VEMD5510C class"), "PD2", d["pd2_x"], 0),
              low(chip("Optical front end MAX86141", "SPX-W-515", "U2", 2.05, 1.85, 0.6, "black", "WLP-20"), "U2", -4, 8),
              low(chip("ECG front end ADS1292R", "SPX-W-516", "U3", 5.0, 5.0, 1.0, "black", "VQFN-32, 5 x 5 mm"), "U3", 24, 9),
              low(chip("Motion sensor BMI270", "SPX-W-517", "U4", 3.0, 2.5, 0.83, "black", "LGA-14"), "U4", 24, 3),
              low(chip("Gauge pressure sensor", "SPX-W-518", "U7", 5.0, 5.0, 2.0, "steel", "0 to 400 mmHg class", "measure"), "U7", 24, -4),
              low(chip("Gauge pressure sensor", "SPX-W-518", "U7", 5.0, 5.0, 2.0, "steel", "0 to 400 mmHg class", "measure"), "U8B", 24, -10.5),
              low(chip("Supervisor MCU STM32C011", "SPX-W-519", "U8", 6.5, 4.4, 1.1, "black", "TSSOP-20"), "U8", 14, 10),
              low(chip("Charger BQ25125", "SPX-W-520", "CHG", 2.5, 2.5, 0.5, "black", "DSBGA-25"), "U9", 1, 10),
              low(chip("Fuel gauge MAX17048", "SPX-W-521", "CHG", 2.0, 2.0, 0.75, "black", "TDFN-8"), "U12", 1, -10),
              low(chip("Temperature sensor TMP117", "SPX-W-522", "U5-6", 2.0, 2.0, 0.75, "black", "WSON-6, 2 x 2 mm"), "U5", -5, -9),
              Item(chip("Temperature sensor TMP117", "SPX-W-522", "U5-6", 2.0, 2.0, 0.75, "black", "WSON-6, 2 x 2 mm"), "U6", (8, 13, top))]
    power = [Item(c.lipo(), "BAT", (-11.0, 0, 6.3)), Item(c.micro_pump(), "M1", (18.4, -5.2, top)), Item(c.micro_valve(), "V1", (17, 8.6, top)),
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
             ("Pneumatics", pneumatics()), ("Internal wiring", wiring()), ("Optode head", optode_head()), ("Temperature pod", temperature_pod()),
             ("Arm, cuff and accessories", arm_side())]
    return [("A Bench rig", 0.0, bench), ("B Wearable patch v1", 420.0, patch()), ("C ImmunoChip reader", 760.0, reader())]
