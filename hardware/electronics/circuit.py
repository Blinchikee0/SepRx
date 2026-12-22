"""The circuit of the bench rig: parts, nets and the layout of the schematic sheets.

This file is the only place where connections are written down. schematics.py turns it into drawings, a wiring
table and a schematic that Fusion can open. check() compares the drawn wires with the declared nets.

Pin numbers count as on the real part. For the modules they follow the published board files: header holes from left
to right as printed on the board.

Coordinates are in units of 2.54 mm, y points up.
"""
from __future__ import annotations

import collections
import math

POWER = ("+5V", "+3V3", "GND")


class Symbol:
    def __init__(self, pins, art, name=(0, 1.0), value=(0, -1.0), body=None):
        self.pins = pins            # number -> (x, y, outward dx, outward dy, printed name)
        self.art = art
        self.name, self.value, self.body = name, value, body


def _two(span, art, body, h=1.0):
    return Symbol({"1": (-span, 0, -1, 0, ""), "2": (span, 0, 1, 0, "")}, art, (0, h), (0, -h), body)


def resistor():
    return _two(2, [("rect", -1.1, -0.4, 1.1, 0.4), ("line", -2, 0, -1.1, 0), ("line", 1.1, 0, 2, 0)], (-1.1, -0.4, 1.1, 0.4))


def fuse():
    return _two(2, [("rect", -1.1, -0.4, 1.1, 0.4), ("line", -2, 0, 2, 0)], (-1.1, -0.4, 1.1, 0.4))


def capacitor(polar=False):
    art = [("line", -1, 0, -0.18, 0), ("line", 0.18, 0, 1, 0), ("line", -0.18, -0.75, -0.18, 0.75), ("line", 0.18, -0.75, 0.18, 0.75)]
    if polar:
        art += [("line", -0.75, 0.5, -0.35, 0.5), ("line", -0.55, 0.3, -0.55, 0.7)]
    return _two(1, art, (-0.2, -0.75, 0.2, 0.75), 1.3)


def diode(kind="plain"):
    art = [("poly", [(-0.5, 0.55), (-0.5, -0.55), (0.45, 0)]), ("line", 0.45, 0.55, 0.45, -0.55), ("line", -1, 0, -0.5, 0), ("line", 0.45, 0, 1, 0)]
    if kind == "schottky":
        art += [("line", 0.45, 0.55, 0.7, 0.55), ("line", 0.45, -0.55, 0.2, -0.55)]
    if kind == "led":
        art += [("line", 0.0, 0.7, 0.5, 1.2), ("line", 0.5, 1.2, 0.25, 1.15), ("line", 0.5, 1.2, 0.45, 0.95),
                ("line", 0.5, 0.6, 1.0, 1.1), ("line", 1.0, 1.1, 0.75, 1.05), ("line", 1.0, 1.1, 0.95, 0.85)]
    s = Symbol({"A": (-1, 0, -1, 0, ""), "K": (1, 0, 1, 0, "")}, art, (0, 1.7 if kind == "led" else 1.1), (0, -1.1), (-0.5, -0.55, 0.5, 0.55))
    return s


def npn(b="2", c="3", e="1"):
    art = [("circle", 0.35, 0, 1.45), ("line", -2, 0, -0.35, 0), ("line", -0.35, -0.85, -0.35, 0.85), ("line", -0.35, 0.35, 1, 1.2), ("line", 1, 1.2, 1, 2),
           ("line", -0.35, -0.35, 1, -1.2), ("line", 1, -1.2, 1, -2), ("poly", [(1.0, -1.2), (0.45, -1.1), (0.72, -0.7)])]
    return Symbol({b: (-2, 0, -1, 0, "B"), c: (1, 2, 0, 1, "C"), e: (1, -2, 0, -1, "E")}, art, (2.1, 0.45), (2.1, -0.45), (-0.35, -1.2, 1.0, 1.2))


def nmos(g="1", d="2", s="3"):
    art = [("circle", 0.35, 0, 1.45), ("line", -2, 0, -0.55, 0), ("line", -0.55, -0.8, -0.55, 0.8), ("line", -0.25, 0.5, -0.25, 1.0), ("line", -0.25, -0.25, -0.25, 0.25),
           ("line", -0.25, -1.0, -0.25, -0.5), ("line", -0.25, 0.75, 1, 0.75), ("line", 1, 0.75, 1, 2), ("line", -0.25, -0.75, 1, -0.75), ("line", 1, -2, 1, 0),
           ("line", -0.25, 0, 1, 0), ("poly", [(-0.2, 0), (0.25, 0.25), (0.25, -0.25)])]
    return Symbol({g: (-2, 0, -1, 0, "G"), d: (1, 2, 0, 1, "D"), s: (1, -2, 0, -1, "S")}, art, (2.1, 0.45), (2.1, -0.45), (-0.55, -1.0, 1.0, 1.0))


def amplifier(plus, minus, out, plus_on_top):
    y = 1 if plus_on_top else -1
    art = [("line", -2, 2, -2, -2), ("line", -2, -2, 2, 0), ("line", 2, 0, -2, 2), ("line", -3, 1, -2, 1), ("line", -3, -1, -2, -1), ("line", 2, 0, 3, 0),
           ("text", -1.5, y, "+", 0.8), ("text", -1.5, -y, "-", 0.8)]
    return Symbol({plus: (-3, y, -1, 0, "+"), minus: (-3, -y, -1, 0, "-"), out: (3, 0, 1, 0, "")}, art, (0.2, 2.1), (0.2, -2.1), (-2, -1.4, 1.2, 1.4))


def supply(vcc, gnd):
    art = [("line", 0, 2, 0, 1.2), ("line", 0, -2, 0, -1.2), ("rect", -1.2, -1.2, 1.2, 1.2), ("text", 0, 0.7, "V+", 0.55), ("text", 0, -0.7, "V-", 0.55)]
    return Symbol({vcc: (0, 2, 0, 1, ""), gnd: (0, -2, 0, -1, "")}, art, (1.6, 0.45), (1.6, -0.45), (-1.2, -1.2, 1.2, 1.2))


def potentiometer():
    art = [("rect", -0.4, -1.1, 0.4, 1.1), ("line", 0, 2, 0, 1.1), ("line", 0, -2, 0, -1.1), ("line", 0.4, 0, 2, 0), ("poly", [(0.4, 0), (0.95, 0.25), (0.95, -0.25)])]
    return Symbol({"1": (0, 2, 0, 1, ""), "3": (0, -2, 0, -1, ""), "2": (2, 0, 1, 0, "")}, art, (-0.8, 0.45), (-0.8, -0.45), (-0.4, -1.1, 0.4, 1.1))


def contact(a, b, closed=True):
    art = [("line", -2, 0, -0.9, 0), ("line", 0.9, 0, 2, 0), ("circle", -0.8, 0, 0.12), ("circle", 0.8, 0, 0.12)]
    art += [("line", -0.8, 0.12, 0.95, 0.35), ("line", 0.8, 0.0, 0.8, 0.45)] if closed else [("line", -0.7, 0.08, 0.7, 0.8)]
    return Symbol({a: (-2, 0, -1, 0, ""), b: (2, 0, 1, 0, "")}, art, (0, 1.3), (0, -0.9), (-0.9, -0.1, 0.9, 0.5))


def load(letter, square=False):
    art = [("line", 0, 2, 0, 1.2), ("line", 0, -2, 0, -1.2), ("text", 0, 0, letter, 0.9)]
    art.append(("rect", -1.2, -1.2, 1.2, 1.2) if square else ("circle", 0, 0, 1.2))
    return Symbol({"1": (0, 2, 0, 1, ""), "2": (0, -2, 0, -1, "")}, art, (-1.6, 0.45), (-1.6, -0.45), (-1.2, -1.2, 1.2, 1.2))


def terminal(number):
    return Symbol({number: (0, 0, 0, 0, "")}, [("rect", -0.32, -0.32, 0.32, 0.32)], (0, 0.75), None, None)


def block(width, left=(), right=()):
    """Rectangle with pins; left and right are lists of (number, name, row), the first row is y = 0."""
    rows = [r for _, _, r in list(left) + list(right)]
    x, top, bottom = width / 2, 1.0, min(rows) - 1.0
    art, pins = [("rect", -x, bottom, x, top)], {}
    for side, items in ((-1, left), (1, right)):
        for number, name, row in items:
            pins[number] = (side * (x + 1), row, side, 0, name)
            art += [("line", side * x, row, side * (x + 1), row), ("text", side * (x - 0.3), row, name, 0.62, "left" if side < 0 else "right"),
                    ("text", side * (x + 0.5), row + 0.32, number, 0.42)]
    return Symbol(pins, art, (0, top + 1.35), (0, top + 0.55), (-x, bottom, x, top))


def rows(names, step=1):
    return [(num, name, -step * i) for i, (num, name) in enumerate(names)]


class Part:
    def __init__(self, ref, value, gates, nets, bom, where, nc=()):
        self.ref, self.value, self.gates, self.nets, self.bom, self.where, self.nc = ref, value, gates, nets, bom, where, set(nc)

    @property
    def symbols(self):
        return self.gates


PARTS: "collections.OrderedDict[str, Part]" = collections.OrderedDict()


def add(ref, value, symbol, nets, bom=None, where="", nc=()):
    gates = symbol if isinstance(symbol, dict) else {"": symbol}
    PARTS[ref] = Part(ref, value, gates, {str(k): v for k, v in nets.items()}, bom or ref, where, [str(n) for n in nc])


def terminals(ref, value, nets, bom="PCB", where=""):
    add(ref, value, {str(k): terminal(str(k)) for k in nets}, nets, bom, where)


MAIN, SAFE, HEAD, POD, PANEL, BOX = "main board", "safety board", "optode head", "temperature pod", "box panel", "box"

# Power and controller
add("J10", "USB-C inlet 5 V", block(8, right=[("7", "VBUS", 0), ("8", "GND", -2)]), {7: "VBUS", 8: "GND"}, "J10", PANEL)
add("SW1", "KCD11", contact("1", "2", closed=False), {1: "VBUS", 2: "5V_SW"}, "SW1", PANEL)
terminals("J8", "XH-2", {1: "5V_SW", 2: "GND"}, where=SAFE)
add("F1", "PPTC 1.6 A", fuse(), {1: "5V_SW", 2: "+5V"}, "F1", SAFE)
add("C3", "470 uF 16 V", capacitor(True), {1: "+5V", 2: "GND"}, "C", SAFE)
add("D5", "1N5822", diode("schottky"), {"A": "+5V", "K": "5V_MCU"}, "D5", MAIN)
add("C7", "100 uF 16 V", capacitor(True), {1: "5V_MCU", 2: "GND"}, "C", MAIN)

J1_ROW = ["3V3", "3V3", "RST", "GPIO4", "GPIO5", "GPIO6", "GPIO7", "GPIO15", "GPIO16", "GPIO17", "GPIO18", "GPIO8", "GPIO3", "GPIO46", "GPIO9",
          "GPIO10", "GPIO11", "GPIO12", "GPIO13", "GPIO14", "5V", "G"]
J3_ROW = ["G", "TX", "RX", "GPIO1", "GPIO2", "GPIO42", "GPIO41", "GPIO40", "GPIO39", "GPIO38", "GPIO37", "GPIO36", "GPIO35", "GPIO0", "GPIO45",
          "GPIO48", "GPIO47", "GPIO21", "GPIO20", "GPIO19", "G", "G"]
GPIO = {4: "LED_760", 5: "LED_850", 6: "PUMP_EN", 7: "VALVE_EN", 16: "SAFE_ARM", 17: "SAFE_OK_SENSE", 18: "STOP_SENSE", 8: "I2C_SDA", 9: "I2C_SCL",
        3: "ECG_ADC", 10: "ADC_CS", 11: "SPI_MOSI", 12: "SPI_SCLK", 13: "SPI_MISO", 14: "ADC_DRDY", 1: "P_SAFETY_ADC", 2: "BUZZER", 39: "LED_OCCL",
        38: "LED_ARMED", 21: "OVERP_SENSE"}
_net = dict({"GPIO%d" % k: v for k, v in GPIO.items()}, **{"3V3": "+3V3", "G": "GND", "5V": "5V_MCU"})
_left = [("L%d" % (i + 1), n) for i, n in enumerate(J1_ROW)]
_right = [("R%d" % (i + 1), n) for i, n in enumerate(J3_ROW)]
add("U1", "ESP32-S3-DevKitC-1-N8R8", block(18, rows(_left), rows(_right)), {num: _net[n] for num, n in _left + _right if n in _net}, "U1", MAIN,
    [num for num, n in _left + _right if n not in _net])

RIBBON = {1: "+5V", 2: "+5V", 3: "GND", 4: "GND", 5: "+3V3", 6: "STOP_SENSE", 7: "I2C_SDA", 8: "I2C_SCL", 9: "PUMP_EN", 10: "VALVE_EN", 11: "SAFE_ARM",
          12: "SAFE_OK_SENSE", 13: "OVERP_SENSE", 14: "P_SAFETY_ADC"}
_ribbon = block(6, [(str(n), "", -(n // 2)) for n in range(1, 15, 2)], [(str(n), "", -(n // 2 - 1)) for n in range(2, 15, 2)])
add("J1", "IDC 2x7", _ribbon, RIBBON, "PCB", MAIN)
add("J2", "IDC 2x7", _ribbon, RIBBON, "PCB", SAFE)

for ref, color in (("LED1", "green, power"), ("LED2", "amber, window open"), ("LED3", "red, valve closed")):
    add(ref, color, diode("led"), {"A": ref + "_A", "K": "GND"}, "BZ", PANEL)
terminals("J7", "XH-5", {1: "GND", 2: "LED1_A", 3: "LED2_A", 4: "LED3_A", 5: "GND"}, where=MAIN)
add("R24", "1k", resistor(), {1: "+5V", 2: "LED1_A"}, "R", MAIN)
add("R22", "330", resistor(), {1: "LED_ARMED", 2: "LED2_A"}, "R", MAIN)
add("R23", "330", resistor(), {1: "LED_OCCL", 2: "LED3_A"}, "R", MAIN)
add("BZ1", "5 V active", load("BZ", True), {1: "+5V", 2: "BUZZ_C"}, "BZ", MAIN)
add("Q8", "2N3904", npn(), {2: "BUZZ_B", 3: "BUZZ_C", 1: "GND"}, "Q5-Q8", MAIN)
add("R21", "1k", resistor(), {1: "BUZZER", 2: "BUZZ_B"}, "R", MAIN)
add("U9", "AD8232 module", block(12, [("2", "3.3V", 0), ("1", "GND", -2), ("3", "OUTPUT", -4)], [("4", "LO-", 0), ("5", "LO+", -2), ("6", "SDN", -4)]),
    {2: "+3V3", 1: "GND", 3: "ECG_ADC"}, "U9", BOX, (4, 5, 6))
terminals("J6", "XH-3", {1: "+3V3", 2: "GND", 3: "ECG_ADC"}, where=MAIN)

# Safety chain
add("U3", "XGZP6847A040KPG", block(10, [("1", "NC", 0), ("2", "NC", -1), ("6", "NC", -2)], [("4", "VDD", 0), ("5", "OUT", -2), ("3", "VSS", -4)]),
    {4: "+5V", 5: "P_SAFE_RAW", 3: "GND"}, "U3", SAFE, (1, 2, 6))
add("U2", "MPRLS module, 0x18", block(12, [("2", "3Vo", 0), ("6", "EOC", -2), ("7", "RST", -4)], [("1", "VIN", 0), ("3", "GND", -1), ("4", "SCL", -2), ("5", "SDA", -3)]),
    {1: "+3V3", 3: "GND", 4: "I2C_SCL", 5: "I2C_SDA"}, "U2", SAFE, (2, 6, 7))
add("R1", "10k", resistor(), {1: "P_SAFE_RAW", 2: "P_CMP"}, "R", SAFE)
add("R2", "20k", resistor(), {1: "P_CMP", 2: "GND"}, "R", SAFE)
add("R3", "100k", resistor(), {1: "P_SAFE_RAW", 2: "P_SAFETY_ADC"}, "R", SAFE)
add("R4", "200k", resistor(), {1: "P_SAFETY_ADC", 2: "GND"}, "R", SAFE)
add("C8", "100 nF", capacitor(), {1: "P_SAFETY_ADC", 2: "GND"}, "C", SAFE)
add("RV1", "10k 25 turns", potentiometer(), {1: "+5V", 2: "THR_W", 3: "GND"}, "RV1", SAFE)
add("R5", "10k", resistor(), {1: "THR_W", 2: "P_THR"}, "R", SAFE)
add("R6", "1M", resistor(), {1: "P_THR", 2: "WIN_RESET"}, "R", SAFE)
add("U4", "LM393", {"A": amplifier("3", "2", "1", False), "B": amplifier("5", "6", "7", False), "P": supply("8", "4")},
    {2: "P_CMP", 3: "P_THR", 1: "WIN_RESET", 6: "P_CMP", 5: "P_THR", 7: "OVERP_SENSE", 8: "+5V", 4: "GND"}, "U4", SAFE)
add("R27", "10k", resistor(), {1: "+3V3", 2: "OVERP_SENSE"}, "R", SAFE)
add("R7", "2.2k", resistor(), {1: "+5V", 2: "STOP_1"}, "R", SAFE)
add("S1", "STOP, 2 x NC", {"A": contact("11", "12"), "B": contact("21", "22")}, {11: "STOP_1", 12: "WIN_RESET", 21: "+3V3", 22: "STOP_SENSE"}, "S1", PANEL)
terminals("J12", "XH-4", {1: "STOP_1", 2: "WIN_RESET", 3: "+3V3", 4: "STOP_SENSE"}, where=SAFE)
add("R8", "22k", resistor(), {1: "WIN_RESET", 2: "GND"}, "R", SAFE)
add("U5", "TLC555", block(10, [("4", "RESET", 0), ("2", "TRIG", -6), ("7", "DISCH", -12), ("6", "THRES", -14)],
                          [("8", "VDD", 0), ("3", "OUT", -4), ("5", "CONT", -10), ("1", "GND", -14)]),
    {4: "WIN_RESET", 2: "WIN_TRIG", 7: "WIN_RC", 6: "WIN_RC", 8: "+5V", 3: "SAFE_OK", 5: "WIN_CV", 1: "GND"}, "U5", SAFE)
add("R12", "1M", resistor(), {1: "+5V", 2: "WIN_RC"}, "R", SAFE)
add("C1", "100 uF low leak", capacitor(True), {1: "WIN_RC", 2: "GND"}, "C", SAFE)
add("C2", "10 uF low leak", capacitor(True), {1: "WIN_RC", 2: "GND"}, "C", SAFE)
add("C9", "10 nF", capacitor(), {1: "WIN_CV", 2: "GND"}, "C", SAFE)
add("R10", "4.7k", resistor(), {1: "SAFE_ARM", 2: "ARM_B"}, "R", SAFE)
add("R11", "10k", resistor(), {1: "ARM_B", 2: "GND"}, "R", SAFE)
add("Q5", "2N3904", npn(), {2: "ARM_B", 3: "ARM_C", 1: "GND"}, "Q5-Q8", SAFE)
add("R9", "10k", resistor(), {1: "+5V", 2: "ARM_C"}, "R", SAFE)
add("C15", "100 nF", capacitor(), {1: "ARM_C", 2: "WIN_TRIG"}, "C", SAFE)
add("R37", "10k", resistor(), {1: "+5V", 2: "WIN_TRIG"}, "R", SAFE)
add("D6", "1N5819", diode("schottky"), {"A": "WIN_TRIG", "K": "+5V"}, "D3-D6", SAFE)
add("R25", "10k", resistor(), {1: "SAFE_OK", 2: "SAFE_OK_SENSE"}, "R", SAFE)
add("R26", "20k", resistor(), {1: "SAFE_OK_SENSE", 2: "GND"}, "R", SAFE)
for ref in ("C4", "C5", "C14"):
    add(ref, "100 nF", capacitor(), {1: "+5V", 2: "GND"}, "C", SAFE)

# Pump and valve
add("M1", "MAP-AM-265", load("M"), {1: "+5V", 2: "PUMP_D"}, "M1", BOX)
terminals("J9", "XH-2", {1: "+5V", 2: "PUMP_D"}, where=SAFE)
add("D3", "1N5819", diode("schottky"), {"A": "PUMP_D", "K": "+5V"}, "D3-D6", SAFE)
add("R32", "27 0.5 W", resistor(), {1: "+5V", 2: "VALVE_P"}, "R", SAFE)
add("V1", "KSV05A, open at rest", load("V", True), {1: "VALVE_P", 2: "VALVE_D"}, "V1", BOX)
terminals("J11", "XH-2", {1: "VALVE_P", 2: "VALVE_D"}, where=SAFE)
add("D4", "1N5819", diode("schottky"), {"A": "VALVE_D", "K": "+5V"}, "D3-D6", SAFE)
for upper, lower, en, drain, mid, rg, rp1, rp2 in (("Q1", "Q2", "PUMP_EN", "PUMP_D", "PUMP_M", "R33", "R28", "R29"),
                                                   ("Q3", "Q4", "VALVE_EN", "VALVE_D", "VALVE_M", "R34", "R30", "R31")):
    add(upper, "IRLZ44N", nmos(), {1: en, 2: drain, 3: mid}, "Q1-Q4", SAFE)
    add(lower, "IRLZ44N", nmos(), {1: lower + "_G", 2: mid, 3: "GND"}, "Q1-Q4", SAFE)
    add(rg, "100", resistor(), {1: "SAFE_OK", 2: lower + "_G"}, "R", SAFE)
    add(rp1, "10k", resistor(), {1: en, 2: "GND"}, "R", SAFE)
    add(rp2, "10k", resistor(), {1: lower + "_G", 2: "GND"}, "R", SAFE)

# LED drivers and converter
add("U11", "LM358", {"A": amplifier("3", "2", "1", True), "B": amplifier("5", "6", "7", True), "P": supply("8", "4")},
    {3: "SET_760", 2: "SENSE_760", 1: "DRV_760", 5: "SET_850", 6: "SENSE_850", 7: "DRV_850", 8: "+5V", 4: "GND"}, "U11", MAIN)
add("C6", "100 nF", capacitor(), {1: "+5V", 2: "GND"}, "C", MAIN)
for wl, r, q in (("760", ("R13", "R14", "R15", "R16"), "Q6"), ("850", ("R17", "R18", "R19", "R20"), "Q7")):
    add(r[0], "56k", resistor(), {1: "LED_" + wl, 2: "SET_" + wl}, "R", MAIN)
    add(r[1], "10k", resistor(), {1: "SET_" + wl, 2: "GND"}, "R", MAIN)
    add(r[2], "1k", resistor(), {1: "DRV_" + wl, 2: "BASE_" + wl}, "R", MAIN)
    add(q, "2N3904", npn(), {2: "BASE_" + wl, 3: "LED%s_K" % wl, 1: "SENSE_" + wl}, "Q5-Q8", MAIN)
    add(r[3], "10 1%", resistor(), {1: "SENSE_" + wl, 2: "GND"}, "R", MAIN)
OPTODE = {1: "+5V", 2: "GND", 3: "LED760_K", 4: "LED850_K", 5: "PD1", 6: "PD2", 7: "+3V3", 8: "I2C_SDA", 9: "I2C_SCL", 10: "GND"}
OPTODE_NAMES = {1: "+5V", 2: "GND", 3: "LED 760 cathode", 4: "LED 850 cathode", 5: "PD1 signal", 6: "PD2 signal", 7: "3.3 V", 8: "SDA", 9: "SCL", 10: "shield"}
add("J3", "XH-10, cable to the optode", block(16, right=rows([(str(k), OPTODE_NAMES[k]) for k in OPTODE], 2)), OPTODE, "PCB", MAIN)
_adc = [("1", "5V"), ("2", "GND"), ("3", "SCLK"), ("4", "DIN"), ("5", "DOUT"), ("6", "DRDY"), ("7", "CS"), ("8", "PDWN"), ("9", "AIN0"), ("10", "AIN1"), ("11", "AINCOM")]
ADC = {1: "+5V", 2: "GND", 3: "SPI_SCLK", 4: "SPI_MOSI", 5: "SPI_MISO", 6: "ADC_DRDY", 7: "ADC_CS", 8: "+3V3", 9: "PD1", 10: "PD2", 11: "GND"}
add("U6", "ADS1256 module", block(14, rows(_adc, 2)), ADC, "U6", BOX)
terminals("J4", "XH-8", {k: ADC[k] for k in range(1, 9)}, where=MAIN)
terminals("J5", "XH-3", {k - 8: ADC[k] for k in (9, 10, 11)}, where=MAIN)

# Optode head and temperature pod
add("D1", "760 nm", diode("led"), {"A": "+5V", "K": "LED760_K"}, "D1", HEAD)
add("D2", "850 nm", diode("led"), {"A": "+5V", "K": "LED850_K"}, "D2", HEAD)
_opt = block(12, [("1", "VS", 0), ("8", "COM", -4), ("3", "-V", -8)], [("2", "-IN", 0), ("4", "1M", -4), ("5", "OUT", -8)])
# the light at 30 mm is about 90 times weaker. With 10M at 15 mm the amplifier would sit at its upper limit
for ref, rf, ohm, cf, cd, n, text in (("U7A", "R35", "1M", "C10", "C12", "1", "15 mm"), ("U7B", "R36", "10M", "C11", "C13", "2", "30 mm")):
    add(ref, "OPT101P, " + text, _opt, {1: "+5V", 8: "GND", 3: "GND", 2: "PD%s_IN" % n, 5: "PD" + n}, "U7", HEAD, (4,))
    add(rf, ohm, resistor(), {1: "PD%s_IN" % n, 2: "PD" + n}, "U7", HEAD)
    add(cf, "10 pF", capacitor(), {1: "PD%s_IN" % n, 2: "PD" + n}, "U7", HEAD)
    add(cd, "100 nF", capacitor(), {1: "+5V", 2: "GND"}, "C", HEAD)
add("U8", "LIS3DH module, 0x19", block(12, [("1", "VIN", 0), ("3", "GND", -1), ("4", "SCL", -2), ("5", "SDA", -3), ("11", "SDO", -4)],
                                          [("2", "3Vo", 0), ("6", "INT", -1), ("12", "CS", -2), ("7", "I2", -3), ("10", "A1", -4), ("9", "A2", -5), ("8", "A3", -6)]),
    {1: "+3V3", 3: "GND", 4: "I2C_SCL", 5: "I2C_SDA", 11: "+3V3"}, "U8", HEAD, (2, 6, 7, 8, 9, 10, 12))
for ref, addr, strap, text in (("U10A", "0x48", "GND", "skin side"), ("U10B", "0x49", "+3V3", "outer side")):
    add(ref, "TMP117 module, %s, %s" % (addr, text), block(12, [("1", "VIN", 0), ("2", "GND", -1), ("3", "SCL", -2), ("4", "SDA", -3), ("6", "ADDR", -4)], [("5", "INT", 0)]),
        {1: "+3V3", 2: "GND", 3: "I2C_SCL", 4: "I2C_SDA", 6: strap}, "U10", POD, (5,))


class Sheet:
    def __init__(self, key, title, notes=()):
        self.key, self.title, self.notes = key, title, list(notes)
        self.items, self.wires, self.tags, self.marks = [], [], [], []

    def put(self, ref, x, y, rot=0, gate="", side=1):
        self.items.append((ref, gate, x, y, rot, side))

    def pin(self, spec):
        ref, num = spec.split(".")
        for r, g, x, y, rot, _ in self.items:
            if r == ref and num in PARTS[ref].gates[g].pins:
                px, py = place(PARTS[ref].gates[g].pins[num][:2], x, y, rot)
                return px, py
        raise KeyError(spec)

    def wire(self, net, *points):
        self.wires.append((net, [self.pin(p) if isinstance(p, str) else p for p in points]))

    def tag(self, net, x, y, dx=1, dy=0):
        self.tags.append((net, x, y, dx, dy))


def spin(v, rot):
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
    return v[0] * c - v[1] * s, v[0] * s + v[1] * c


def place(v, x, y, rot):
    a, b = spin(v, rot)
    return round(a + x, 3), round(b + y, 3)


def sheets():
    out = []

    s = Sheet("1_power_controller", "Power, controller, lamps, ECG", [
        "Battery only: a 5 V power bank on J10. Never a mains charger while the cuff or electrodes are on a person.",
        "D5 stops the USB port of U1 from feeding the pump rail. The board of J10 carries the 5.1k resistors that C to C cables need.",
        "GPIO38 also drives the RGB LED on the DevKit (board v1.1). It may light up, this does no harm."])
    y = 74
    s.put("J10", 9, y), s.put("SW1", 20, y), s.put("J8", 25, y, gate="1"), s.put("F1", 30, y), s.put("C3", 37, y - 4, 270), s.put("D5", 46, y), s.put("C7", 51, y - 4, 270)
    s.put("J8", 25, y - 2, gate="2")
    s.wire("VBUS", "J10.7", "SW1.1"), s.wire("5V_SW", "SW1.2", "J8.1", "F1.1"), s.wire("+5V", "F1.2", "D5.A"), s.wire("+5V", (37, y), "C3.1"), s.wire("+5V", (42, y), (42, y + 2))
    s.tag("+5V", 42, y + 2, 0, 1)
    s.wire("5V_MCU", "D5.K", (54, y)), s.wire("5V_MCU", (51, y), "C7.1"), s.tag("5V_MCU", 54, y)
    s.wire("GND", "J10.8", "J8.2", (28, y - 2)), s.tag("GND", 28, y - 2)
    s.put("U1", 32, 58)
    s.put("J1", 75, 58)
    s.put("U9", 109, 73)
    for k, (num, pin, net) in enumerate((("1", "2", "+3V3"), ("2", "1", "GND"), ("3", "3", "ECG_ADC"))):
        s.put("J6", 97, 73 - 2 * k, gate=num)
        s.wire(net, "U9." + pin, (94, 73 - 2 * k)), s.tag(net, 94, 73 - 2 * k, -1)
    for k, (r, led, term) in enumerate((("R24", "LED1", "2"), ("R22", "LED2", "3"), ("R23", "LED3", "4"))):
        yy = 38 - 5 * k
        s.put(r, 72, yy), s.put("J7", 77, yy, gate=term), s.put(led, 82, yy)
        s.wire(led + "_A", r + ".2", "J7." + term, led + ".A"), s.wire("GND", led + ".K", (87, yy))
    s.put("J7", 87, 24, gate="1", side=-2), s.put("J7", 90, 24, gate="5")
    s.wire("GND", (87, 38), (87, 24)), s.wire("GND", (87, 24), (90, 24)), s.wire("GND", (87, 24), (87, 22)), s.tag("GND", 87, 22, 0, -1)
    s.put("BZ1", 108, 38), s.put("Q8", 107, 31), s.put("R21", 101, 31)
    s.wire("BUZZ_C", "BZ1.2", "Q8.3"), s.wire("BUZZ_B", "R21.2", "Q8.2")
    out.append(s)

    s = Sheet("2_safety", "Pressure sensors and the hardware safety chain", [
        "SAFE_OK is high only while the 120 s window runs, STOP is released with its wire intact and U3 reads below the limit.",
        "RV1: set P_THR to 0.516 of the +5V rail (2.58 V at 5.00 V). The comparator then trips at 252 mmHg and releases at 247 mmHg.",
        "Window: 1.1 x R12 x (C1 + C2) = 121 s. Time it with a stopwatch before every session, leaky capacitors make it longer.",
        "C15 passes only the edge of SAFE_ARM. A processor that hangs with GPIO16 high cannot hold the window open."])
    s.put("U3", 10, 72), s.put("R1", 26, 70), s.put("R2", 31, 66, 270), s.put("R3", 26, 58), s.put("R4", 31, 54, 270), s.put("C8", 36, 54, 270)
    s.wire("P_SAFE_RAW", "U3.5", "R1.1"), s.wire("P_SAFE_RAW", (21, 70), (21, 58), "R3.1")
    s.put("U4", 56, 69, gate="A"), s.put("U4", 56, 52, gate="B")
    s.wire("P_CMP", "R1.2", "U4.2"), s.wire("P_CMP", (31, 70), "R2.1"), s.wire("P_CMP", (45, 70), (45, 53), "U4.6")
    s.wire("P_SAFETY_ADC", "R3.2", (39, 58)), s.wire("P_SAFETY_ADC", (31, 58), "R4.1"), s.wire("P_SAFETY_ADC", (36, 58), "C8.1"), s.tag("P_SAFETY_ADC", 39, 58, 0, 1)
    s.put("RV1", 38, 44, side=-1), s.put("R5", 44, 44)
    s.wire("THR_W", "RV1.2", "R5.1"), s.wire("P_THR", "R5.2", (49, 44), (49, 68), "U4.3"), s.wire("P_THR", (49, 51), "U4.5")
    s.put("R6", 56, 62)
    s.wire("P_THR", (49, 62), "R6.1"), s.wire("WIN_RESET", "R6.2", (62, 62), (62, 69))
    s.put("R7", 66, 76), s.put("J12", 70, 76, gate="1"), s.put("S1", 75, 76, gate="A"), s.put("J12", 80, 76, gate="2"), s.put("R8", 86, 65, 270)
    s.wire("STOP_1", "R7.2", "J12.1", "S1.11"), s.wire("WIN_RESET", "S1.12", "J12.2", (82, 76), (82, 69))
    s.put("U5", 100, 48)
    s.wire("WIN_RESET", "U4.1", (90, 69), (90, 48), "U5.4"), s.wire("WIN_RESET", (86, 69), "R8.1")
    s.put("R27", 63, 56, 270)
    s.wire("OVERP_SENSE", "U4.7", (66, 52)), s.wire("OVERP_SENSE", (63, 52), "R27.2"), s.tag("OVERP_SENSE", 66, 52)
    s.put("R10", 62, 36), s.put("R11", 66, 32, 270, side=-1), s.put("Q5", 70, 36), s.put("R9", 71, 46, 270), s.put("C15", 76, 42), s.put("R37", 81, 46, 270), s.put("D6", 86, 46, 90)
    s.wire("ARM_B", "R10.2", "Q5.2"), s.wire("ARM_B", (66, 36), "R11.1"), s.wire("ARM_C", "Q5.3", "R9.2"), s.wire("ARM_C", (71, 42), "C15.1")
    s.wire("WIN_TRIG", "C15.2", "U5.2"), s.wire("WIN_TRIG", (81, 42), "R37.2"), s.wire("WIN_TRIG", (86, 42), "D6.A")
    s.put("R12", 85, 36), s.put("C1", 91, 29, 270), s.put("C2", 84, 29, 270)
    s.wire("WIN_RC", "R12.2", "U5.7"), s.wire("WIN_RC", (91, 36), "C1.1"), s.wire("WIN_RC", (91, 34), "U5.6"), s.wire("WIN_RC", (91, 32), (84, 32), "C2.1")
    s.put("C9", 112, 35, 270), s.put("R25", 113, 44), s.put("R26", 117, 40, 270, side=-1)
    s.wire("WIN_CV", "U5.5", (112, 38), "C9.1"), s.wire("SAFE_OK", "U5.3", "R25.1"), s.wire("SAFE_OK", (110, 44), (110, 47)), s.tag("SAFE_OK", 110, 47, 0, 1)
    s.wire("SAFE_OK_SENSE", "R25.2", (117, 44), "R26.1"), s.wire("SAFE_OK_SENSE", (117, 44), (117, 47)), s.tag("SAFE_OK_SENSE", 117, 47, 0, 1)
    s.put("U2", 14, 38)
    for ref, x in (("C4", 14), ("C5", 21), ("C14", 28)):
        s.put(ref, x, 25, 270)
    s.put("U4", 37, 25, gate="P")
    out.append(s)

    s = Sheet("3_pump_valve", "Pump, valve and STOP feedback", [
        "Two transistors in series: the upper one belongs to the firmware, the lower one to the hardware window (SAFE_OK).",
        "V1 is normally open: without current the cuff empties. R32 lowers the coil voltage to 3 V (75 mA).",
        "The 10k pull-downs keep the pump off and the valve open while U1 restarts or when the ribbon cable is unplugged.",
        "A 40 kPa mechanical relief valve sits next to the pump and needs no power."])
    for x, m, q1, q2, rg, rp1, rp2, d, j, en, dn, mid, plus in ((36, "M1", "Q1", "Q2", "R33", "R28", "R29", "D3", "J9", "PUMP_EN", "PUMP_D", "PUMP_M", "+5V"),
                                                               (76, "V1", "Q3", "Q4", "R34", "R30", "R31", "D4", "J11", "VALVE_EN", "VALVE_D", "VALVE_M", "VALVE_P")):
        s.put(m, x, 62), s.put(j, x, 66, gate="1", side=2), s.put(j, x, 58, gate="2", side=2), s.put(d, x + 7, 62, 90)
        s.put(q1, x - 1, 50), s.put(q2, x - 1, 38), s.put(rg, x - 10, 38), s.put(rp1, x - 8, 46, 270, side=-1), s.put(rp2, x - 6, 34, 270, side=-1)
        s.wire(plus, j + ".1", m + ".1"), s.wire(dn, m + ".2", j + ".2", q1 + ".2"), s.wire(dn, (x, 56), (x + 7, 56), d + ".A"), s.wire(mid, q1 + ".3", q2 + ".2")
        s.wire(en, q1 + ".1", (x - 12, 50)), s.wire(en, (x - 8, 50), rp1 + ".1"), s.tag(en, x - 12, 50, -1)
        s.wire(q2 + "_G", rg + ".2", q2 + ".1"), s.wire(q2 + "_G", (x - 6, 38), rp2 + ".1")
    s.wire("+5V", "J9.1", (36, 70)), s.tag("+5V", 36, 70, 0, 1), s.wire("+5V", (36, 68), (43, 68), "D3.K")
    s.put("R32", 76, 71, 270), s.wire("VALVE_P", "R32.2", "J11.1")
    s.wire("+5V", "D4.K", (83, 74)), s.tag("+5V", 83, 74, 0, 1)
    s.put("J2", 106, 66)
    s.put("J12", 98, 36, gate="3"), s.put("S1", 103, 36, gate="B"), s.put("J12", 108, 36, gate="4")
    s.wire("+3V3", (96, 36), "J12.3", "S1.21"), s.tag("+3V3", 96, 36, -1), s.wire("STOP_SENSE", "S1.22", "J12.4", (110, 36)), s.tag("STOP_SENSE", 110, 36, 0, 1)
    out.append(s)

    s = Sheet("4_led_adc", "LED current drivers and the 24-bit converter", [
        "LED current = 3.3 V x 10k / (56k + 10k) / 10 Ohm = 50 mA. Measure it once as 0.50 V across R16 and R20.",
        "The shield of the optode cable goes to GND at J3 only. Cut the cable to 37 cm, not longer.",
        "AINCOM must be tied to GND. If the converter module has no such pin, check the link on the board with a multimeter."])
    for y0, wl, r, q, g, p, n, o in ((66, "760", ("R13", "R14", "R15", "R16"), "Q6", "A", "3", "2", "1"), (42, "850", ("R17", "R18", "R19", "R20"), "Q7", "B", "5", "6", "7")):
        s.put("U11", 32, y0, gate=g), s.put(r[0], 16, y0 + 1), s.put(r[1], 21, y0 - 3, 270), s.put(r[2], 40, y0), s.put(q, 47, y0), s.put(r[3], 48, y0 - 9, 270)
        s.wire("SET_" + wl, r[0] + ".2", "U11." + p), s.wire("SET_" + wl, (21, y0 + 1), r[1] + ".1"), s.wire("DRV_" + wl, "U11." + o, r[2] + ".1"), s.wire("BASE_" + wl, r[2] + ".2", q + ".2")
        s.wire("SENSE_" + wl, q + ".1", r[3] + ".1"), s.wire("SENSE_" + wl, (48, y0 - 5), (27, y0 - 5), (27, y0 - 1), "U11." + n)
        s.wire("LED%s_K" % wl, q + ".3", (48, y0 + 4)), s.tag("LED%s_K" % wl, 48, y0 + 4, 0, 1)
    s.put("U11", 14, 26, gate="P"), s.put("C6", 24, 26, 270)
    s.put("J3", 67, 66)
    s.put("U6", 108, 66)
    for k in range(11):
        yy, net = 66 - 2 * k, ADC[k + 1]
        s.put("J4" if k < 8 else "J5", 96, yy, gate=str(k + 1 if k < 8 else k - 7))
        s.wire(net, "U6.%d" % (k + 1), (93, yy)), s.tag(net, 93, yy, -1)
    out.append(s)

    s = Sheet("5_optode_temperature", "Optode head and temperature pod", [
        "All wires on this sheet come from J3 on the main board. The temperature pod hangs on the same I2C wires.",
        "Leave pin 4 of the OPT101 open: R35 (1 MOhm, near) and R36 (10 MOhm, far) set the gain. Keep them and C10, C11 right at the pins.",
        "I2C addresses: MPRLS 0x18, LIS3DH 0x19 (SDO to 3.3 V), TMP117 0x48 and 0x49."])
    for k, (u, rf, cf, cd, n) in enumerate((("U7A", "R35", "C10", "C12", "1"), ("U7B", "R36", "C11", "C13", "2"))):
        y0 = 68 - 22 * k
        s.put(u, 40, y0), s.put(rf, 53, y0 - 4, 270), s.put(cf, 60, y0 - 4, 270), s.put(cd, 22, y0 - 4, 270)
        s.wire("PD%s_IN" % n, u + ".2", (60, y0), cf + ".1"), s.wire("PD%s_IN" % n, (53, y0), rf + ".1")
        s.wire("PD" + n, u + ".5", (67, y0 - 8)), s.wire("PD" + n, (53, y0 - 8), rf + ".2"), s.wire("PD" + n, (60, y0 - 8), cf + ".2"), s.tag("PD" + n, 67, y0 - 8)
    s.put("D1", 14, 26), s.put("D2", 36, 26)
    s.put("U8", 98, 68), s.put("U10A", 98, 52), s.put("U10B", 98, 36)
    out.append(s)
    return out


def _on(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    return min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= y <= max(y1, y2) + 1e-6 and abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) < 1e-6


def layout(sheet):
    """Wires, labels, open pins and junction dots of a sheet. Pins without a drawn wire get a short stub with a label."""
    wires, tags, open_pins, pins = list(sheet.wires), list(sheet.tags), [], []
    for ref, gate, x, y, rot, _ in sheet.items:
        part = PARTS[ref]
        for num, (px, py, dx, dy, _) in part.gates[gate].pins.items():
            at, out = place((px, py), x, y, rot), spin((dx, dy), rot)
            if num in part.nc:
                open_pins.append(at)
                continue
            net = part.nets[num]
            pins.append((ref, gate, num, net, at))
            if not any(_on(at, a, b) for _, pts in sheet.wires for a, b in zip(pts, pts[1:])):
                end = (round(at[0] + out[0], 3), round(at[1] + out[1], 3))
                wires.append((net, [at, end]))
                tags.append((net, end[0], end[1], out[0], out[1]))
    segs = [(net, a, b) for net, pts in wires for a, b in zip(pts, pts[1:])]
    stops = {p for _, a, b in segs for p in (a, b)} | {p[4] for p in pins}
    cut = []
    for net, a, b in segs:
        inner = sorted((p for p in stops if p not in (a, b) and _on(p, a, b)), key=lambda p: math.dist(a, p))
        chain = [a] + inner + [b]
        cut += [(net, p, q) for p, q in zip(chain, chain[1:]) if p != q]
    ends = collections.Counter(p for _, a, b in cut for p in (a, b))
    dots = [p for p, n in ends.items() if n > 2]
    return cut, tags, open_pins, dots, pins


def clusters(segs):
    """Groups of wire pieces that touch each other."""
    group = {}

    def root(p):
        while group.setdefault(p, p) != p:
            p = group[p]
        return p

    for _, a, b in segs:
        group[root(a)] = root(b)
    out = collections.defaultdict(list)
    for s in segs:
        out[root(s[1])].append(s)
    return list(out.values())


def nets():
    """Net name -> sorted list of 'part.pin'."""
    out = collections.defaultdict(list)
    for p in PARTS.values():
        for num, net in p.nets.items():
            out[net].append("%s.%s" % (p.ref, num))
    return {k: sorted(v) for k, v in sorted(out.items())}


def check():
    """Problems in the circuit description; an empty list means that the drawing and the nets agree."""
    bad, drawn, pieces = [], collections.Counter(), collections.Counter()
    for ref, p in PARTS.items():
        known = {n for g in p.gates.values() for n in g.pins}
        if known != set(p.nets) | p.nc:
            bad.append("%s: pins without a net or without a symbol: %s" % (ref, sorted(known ^ (set(p.nets) | p.nc))))
    for net, pins in nets().items():
        if len(pins) < 2:
            bad.append("%s has a single pin %s" % (net, pins))
    for s in sheets():
        segs, tags, open_pins, _, pins = layout(s)
        for ref, gate, *_ in s.items:
            drawn[ref, gate] += 1
        for net, a, b in segs:
            if a[0] != b[0] and a[1] != b[1]:
                bad.append("%s: slanted wire of %s at %s" % (s.key, net, a))
        for group in clusters(segs):
            names, points = {g[0] for g in group}, {p for _, a, b in group for p in (a, b)}
            if len(names) > 1:
                bad.append("%s: short circuit between %s" % (s.key, sorted(names)))
            net = group[0][0]
            here = [p for p in pins if any(_on(p[4], a, b) for _, a, b in group)]
            for ref, _, num, want, _ in here:
                if want != net:
                    bad.append("%s: %s.%s is drawn on %s but belongs to %s" % (s.key, ref, num, net, want))
            pieces[net] += 1
            if not any((t[1], t[2]) in points for t in tags):
                pieces[net, "no label"] += 1
            for p in open_pins:
                if any(_on(p, a, b) for _, a, b in group):
                    bad.append("%s: a wire of %s touches an unused pin at %s" % (s.key, net, p))
        for ref, gate, x, y, rot, _ in s.items:
            body = PARTS[ref].gates[gate].body
            if body:
                (x1, y1), (x2, y2) = place(body[:2], x, y, rot), place(body[2:], x, y, rot)
                x1, x2, y1, y2 = min(x1, x2) + 0.05, max(x1, x2) - 0.05, min(y1, y2) + 0.05, max(y1, y2) - 0.05
                for net, a, b in segs:
                    if max(a[0], b[0]) > x1 and min(a[0], b[0]) < x2 and max(a[1], b[1]) > y1 and min(a[1], b[1]) < y2:
                        bad.append("%s: the wire %s runs through %s" % (s.key, net, ref))
    for ref, p in PARTS.items():
        for g in p.gates:
            if drawn[ref, g] != 1:
                bad.append("%s gate '%s' is drawn %d times" % (ref, g, drawn[ref, g]))
    for net in nets():
        if pieces[net] == 0:
            bad.append("%s is not drawn" % net)
        if pieces[net] > 1 and pieces[net, "no label"]:
            bad.append("%s is drawn in %d places and one of them has no label" % (net, pieces[net]))
    return bad


if __name__ == "__main__":
    problems = check()
    print("\n".join(problems) or "no problems")
    print(len(PARTS), "parts,", len(nets()), "nets")
