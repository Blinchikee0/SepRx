"""Purchased components as solid models. Lengths in millimetres.

The `size` field says where the dimensions come from:
    model       a published 3D model is used, see hardware/cad/vendor
    datasheet   read from the manufacturer's drawing, board file or product page
    standard    standard package or thread
    listing     taken from a shop listing
    measure     not confirmed, measure the real part before printing or drilling for it
"""
import re

from csg import ball, box, cyl, cyl_x, cyl_y, hexa, rbox, ring, segment, stock, tube, union

COLOR = {
    "pcb_green": (28, 98, 62), "pcb_blue": (30, 62, 128), "pcb_red": (168, 34, 40), "pcb_black": (34, 36, 40),
    "black": (38, 38, 42), "dark": (70, 73, 78), "white": (236, 236, 232), "grey": (150, 154, 160), "steel": (186, 190, 196),
    "gold": (206, 164, 70), "copper": (196, 118, 70), "red": (200, 32, 34), "blue": (40, 84, 170), "yellow": (240, 190, 40),
    "green": (60, 168, 84), "amber": (238, 150, 38), "tan": (212, 182, 138), "clear": (206, 214, 220),
    "silicone": (214, 226, 232), "petg": (92, 104, 120), "petg_light": (176, 186, 198), "skin": (226, 184, 156),
    "cuff": (44, 62, 96), "foam": (226, 222, 206), "orange": (232, 112, 36), "violet": (120, 82, 160), "brown": (112, 66, 36),
}


class Part:
    """One component of the design: a name, a part number and its bodies as (label, colour, solid).

    Colour None means a ready model with colours of its own.
    `pins` says where a wire or a solder joint touches each pin: number as in the circuit -> (x, y, z). `way` is the
    direction in which a wire leaves the part.
    """

    def __init__(self, name, number, bodies, ref="", source="", size="standard", kind="bought", tag="", pins=None, way=(0, 0, 1)):
        self.name, self.number, self.bodies, self.pins, self.way = name, number, bodies, pins or {}, way
        self.ref, self.source, self.size, self.kind, self.tag = ref, source, size, kind, tag

    def description(self):
        bits = [self.source, {"bought": "purchased part", "printed": "custom part", "reference": "reference only", "wire": "length on the drawing"}[self.kind]]
        if self.kind == "bought":
            bits.append("size: " + self.size)
        return "; ".join(b for b in bits if b)


_CACHE = {}


def once(fn):
    """Return the same Part object for the same arguments, so Fusion gets one component and many instances."""
    def wrapped(*args, **kw):
        key = (fn.__name__, args, tuple(sorted(kw.items())))
        if key not in _CACHE:
            _CACHE[key] = fn(*args, **kw)
        return _CACHE[key]
    return wrapped


def _line_of_pins(numbers, x, y, dx=0.0, dy=0.0, z=0.0):
    return {str(n): (x + k * dx, y + k * dy, z) for k, n in enumerate(numbers)}


def _two_rows(half, pitch, y):
    """Chip with two rows of pins, numbered against the clock from the lower left corner."""
    first = -(half - 1) * pitch / 2
    return {**_line_of_pins(range(1, half + 1), first, -y, pitch), **_line_of_pins(range(half + 1, 2 * half + 1), -first, y, -pitch)}


def _row(n, pitch, solid, along="x", start=None):
    first = -(n - 1) * pitch / 2 if start is None else start
    return union(*[solid.translate((first + i * pitch, 0, 0) if along == "x" else (0, first + i * pitch, 0)) for i in range(n)])


# Boards
@once
def esp32_devkit():
    """x runs along the board, the USB ports are at -x. Positions from the Espressif dimension drawing of version 1.1.

    The antenna hangs over the edge of the board by 6.3 mm and the pin rows are 3.3 mm off its centre.
    """
    L, W, T = 62.74, 25.4, 1.6
    chips = box(5.0, 5.0, 0.85, -11.3, -0.9, T)
    ready = union(stock("wroom1", (24.88, 0, T), (0, 0, -90)), stock("sot223", (4.9, -0.75, T), (0, 0, -90)), stock("ws2812", (-2.4, 5.2, T)),
                  *[stock("micro_usb", (-28.5, y, T), (0, 0, -90)) for y in (-6.7, 6.7)], *[stock("button_smd", (-17.5, y, T), (0, 0, 90)) for y in (-5.2, 5.2)],
                  *[stock("pins22", (29.97, y, 0), (180, 0, 90)) for y in (-11.43, 11.43)])
    return Part("ESP32-S3-DevKitC-1-N8R8", "SPX-E-101", [("PCB", "pcb_black", rbox(L, W, T, 1.0)), ("USB bridge", "black", chips), ("Module, ports, headers", None, ready)],
                "U1", "Espressif drawing DXF_ESP32-S3-DevKitC-1_V1.1: board 62.74 x 25.40 mm, 69.9 mm with the antenna and ports", "model",
                pins={**_line_of_pins(["L%d" % k for k in range(1, 23)], 29.97, 11.43, -2.54), **_line_of_pins(["R%d" % k for k in range(1, 23)], 29.97, -11.43, -2.54)})


@once
def perfboard(name, wide=()):
    """90 x 70 mm, 31 x 26 holes. `wide` lists the holes that are drilled out for thick leads."""
    grid = union(*[cyl(0.5, 3, (c - 15) * 2.54, (r - 12.5) * 2.54, -0.7) for c in range(31) for r in range(26)])
    holes = [cyl(1.6, 5, sx * 41, sy * 31, -1) for sx in (-1, 1) for sy in (-1, 1)] + [cyl(0.75, 5, x, y, -1) for x, y in wide]
    return Part("Perfboard 90 x 70 mm, " + name, "SPX-E-100-" + name[0].upper(), [("Board", "pcb_green", rbox(90, 70, 1.6, 1.0) - grid - union(*holes))], "PCB",
                "Double-sided, 31 x 26 holes at 2.54 mm, corner holes drilled to 3.2 mm", "standard")


@once
def optode_carrier(holes, shift):
    """The columns of holes are moved by `shift`, so that the pins of both detectors fit."""
    leds = [(-18.0, s * 3.5) for s in (-1, 1)]
    free = [(x + shift, y) for x, y in holes if all((x + shift - u) ** 2 + (y - v) ** 2 > 3.9 ** 2 for u, v in leds)]
    b = box(56, 20, 1.6) - union(*[cyl(3.1, 5, u, v, -1) for u, v in leds]) - union(*[cyl(0.5, 3, x, y, -0.7) for x, y in free])
    return Part("Optode carrier board", "SPX-E-120", [("Board", "pcb_green", b)], "PCB", "Cut from 2.54 mm perfboard, 56 x 20 mm", "standard")


@once
def socket_strip(n):
    return Part("Female header 1 x %d" % n, "SPX-E-2%02d" % n, [("Header", None, stock("socket%d" % n, (-1.27 * (n - 1), 0, 0), (0, 0, 90)))],
                "MISC", "2.54 mm pitch, 8.5 mm high", "model")


@once
def mprls():
    """The air port stands at x = 0.08, y = 0.69. A pin row is soldered to the lower side."""
    ready = union(stock("adafruit_mprls", (-8.89, -8.255, 0)), stock("pins07", (7.62, -5.715, 0), (180, 0, 90)))
    return Part("Adafruit MPRLS pressure sensor", "SPX-E-102", [("Module", None, ready)], "U2", "Adafruit 3965, 17.8 x 16.5 x 7.4 mm", "model",
                pins=_line_of_pins(range(1, 8), -7.62, -5.715, 2.54))


@once
def xgzp6847a():
    half = rbox(13.0, 13.0, 1.6, 0.2)
    pcb = half & box(14.6, 14.6, 1.6).rotate((0, 0, 45))
    body = box(7, 7, 3.5, 0, 0, 2.1)
    port = cyl(1.5, 6.0, 0, 0, 5.6) - cyl(0.6, 8, 0, 0, 5.0)
    pins = union(*[_row(3, 2.54, box(0.64, 0.64, 8.3, 0, y, -8.3)) for y in (-5.0, 5.0)])
    plastic = union(*[box(7.6, 2.4, 2.3, 0, y, -2.3) for y in (-5.0, 5.0)])
    return Part("CFSensor XGZP6847A040KPG", "SPX-E-103",
                [("PCB", "pcb_green", pcb), ("Sensor", "black", body + port), ("Pin plastic", "black", plastic), ("Pins", "steel", pins)],
                "U3", "CFSensor datasheet: 13 x 13 mm, port 3.0 mm, rows 10.0 mm apart", "datasheet", pins=_two_rows(3, 2.54, 5.0))


@once
def ads1256():
    pcb = rbox(60, 35, 1.6, 1.0) - union(*[cyl(1.6, 5, sx * 27, sy * 14.5, -1) for sx in (-1, 1) for sy in (-1, 1)])
    ready = union(stock("ssop28", (2, 0, 1.6), (0, 0, 90)), stock("soic8", (13, 9, 1.6)), stock("hc49s", (-10.4, 9, 1.6)),
                  stock("pins08", (-21.5, 8.89, 1.6)), stock("pins2x08", (20.2, 8.89, 1.6)))
    return Part("ADS1256 24-bit ADC module", "SPX-E-104", [("PCB", "pcb_blue", pcb), ("Chips and headers", None, ready)], "U6", "Module about 60 x 35 mm with four holes", "listing",
                pins={**_line_of_pins(range(1, 9), -21.5, 8.89, dy=-2.54, z=17.2), "9": (22.74, 8.89, 17.2), "10": (22.74, 6.35, 17.2), "11": (20.2, 8.89, 17.2)})


@once
def dupont(cols, rows):
    """Crimp housing pushed on a pin header. z = 0 is the top of the plastic of the header."""
    pins = union(*[box(0.9, 0.9, 7, (i - (cols - 1) / 2) * 2.54, (j - (rows - 1) / 2) * 2.54, -1) for i in range(cols) for j in range(rows)])
    return Part("Dupont housing %d x %d" % (cols, rows), "SPX-E-4%d%d" % (cols, rows), [("Housing", "black", box(2.54 * cols - 0.1, 2.54 * rows - 0.1, 14.0) - pins)], "PCB",
                "2.54 mm pitch, 14 mm long", "standard")


# Passive parts of the SparkFun board: x, y in mm from its board file, 1 = along y
AD8232_0603 = ((16.9, 17.3, 0), (16.9, 15.6, 0), (22.7, 9.4, 0), (20.6, 21.8, 1), (25.2, 21.5, 1), (29.0, 11.8, 0), (26.0, 11.8, 0), (20.6, 14.4, 1), (28.2, 21.6, 0),
               (28.3, 18.9, 1), (26.0, 9.4, 0), (22.7, 11.8, 0), (16.9, 13.8, 0), (16.9, 18.9, 0), (24.9, 24.0, 0), (21.8, 24.0, 0), (28.2, 23.1, 0), (22.7, 7.4, 0),
               (16.9, 12.1, 0), (16.9, 10.3, 0), (21.7, 26.0, 0), (30.7, 16.5, 1))


@once
def ad8232():
    """The jack points to -y and stands 7.24 mm off the middle. Four 3.3 mm holes, 30.48 x 22.86 mm apart."""
    def at(x, y):                          # board file coordinates, turned by 180 degrees
        return 17.78 - x, 13.97 - y

    pcb = box(35.56, 27.94, 1.6) - union(*[cyl(1.65, 5, sx * 15.24, sy * 11.43, -1) for sx in (-1, 1) for sy in (-1, 1)])
    pcb = pcb - union(*[cyl(0.5, 5, 6.35 - 2.54 * k, 12.7, -1) for k in range(6)])
    jx = at(10.541, 0)[0]
    bore = cyl_y(1.8, 16, jx, -17, 4.1)
    jack = box(6.0, 14.5, 5.0, jx, -6.47, 1.6) + cyl_y(2.5, 2.5, jx, -16.22, 4.1) - bore
    small = union(*[box(*((0.8, 1.6) if turned else (1.6, 0.8)), 0.6, *at(x, y), 1.6) for x, y, turned in AD8232_0603])
    ready = stock("led_0603", (*at(8.38, 8.38), 1.6), (0, 0, 90))
    return Part("SparkFun AD8232 heart rate monitor", "SPX-E-105",
                [("PCB", "pcb_red", pcb), ("AD8232", "black", box(4, 4, 0.8, *at(24.384, 16.129), 1.6)), ("3.5 mm jack", "black", jack),
                 ("Resistors and capacitors", "tan", small), ("LED", None, ready)],
                "U9", "SparkFun SEN-12650, sizes from the published board file: 35.56 x 27.94 mm; wires soldered into the holes", "datasheet",
                pins=_line_of_pins(range(1, 7), 6.35, 12.7, -2.54, z=1.0))


@once
def lis3dh():
    ready = stock("adafruit_lis3dh", (12.7, -8.89, 0), (0, 0, 90))
    return Part("Adafruit LIS3DH accelerometer", "SPX-E-106", [("Module", None, ready)], "U8", "Adafruit 2809, 25.4 x 17.8 x 4.5 mm", "model",
                pins={**_line_of_pins(range(1, 7), 6.35, 6.35, -2.54, z=1.0), **_line_of_pins(range(7, 13), 6.35, -6.35, -2.54, z=1.0)})


@once
def tmp117():
    """The milled slot around the sensor keeps the heat of the rest of the board away from it."""
    pcb = rbox(25.4, 17.78, 1.57, 2.54) - union(*[cyl(1.25, 5, sx * 10.16, sy * 6.35, -1) for sx in (-1, 1) for sy in (-1, 1)])
    pcb = pcb - union(*[cyl(0.5, 5, -6.35 + 2.54 * k, -6.35, -1) for k in range(6)])
    slot = union(box(0.51, 4.7, 5, -2.67, 0.95, -1), box(0.51, 4.7, 5, 2.67, 0.95, -1), box(5.84, 0.51, 5, 0, 3.18, -1))
    ready = union(stock("wson6", (0, 0, 1.57)), stock("jst_sh4", (10.03, 0, 1.57)), stock("jst_sh4", (-10.03, 0, 1.57), (0, 0, 180)))
    return Part("Adafruit TMP117 temperature sensor", "SPX-E-107", [("PCB", "pcb_black", pcb - slot), ("Sensor and sockets", None, ready)],
                "U10", "Adafruit 4821, sizes from the published board file: 25.4 x 17.8 x 4.5 mm", "datasheet",
                pins=_line_of_pins(range(1, 7), -6.35, -6.35, 2.54, z=1.0))


# Semiconductors and passives. z = 0 is the top of the board they stand on.
@once
def dip8(name, number, ref, source=""):
    ready = union(stock("dip8_socket", (-3.81, -3.81, 0), (0, 0, 90)), stock("dip8", (-3.81, -3.81, 3.65), (0, 0, 90)))
    return Part(name, number, [("Chip in a socket", None, ready)], ref, source or "DIP-8 in a socket", "model", pins=_two_rows(4, 2.54, 3.81))


@once
def opt101():
    """DIP-8 lying on its back: z = 0 is the window side, the leads point up. Seen from above the pins run clockwise."""
    body = box(9.53, 6.52, 3.5)
    legs = union(*[_row(4, 2.54, box(0.5, 0.3, 5.5, 0, y, 2.0) + box(0.5, 0.7, 0.3, 0, y * 0.93, 1.75)) for y in (-3.81, 3.81)])
    return Part("TI OPT101P photodiode with amplifier", "SPX-E-108",
                [("Clear body", "clear", body - box(2.29, 2.29, 0.4, 0, 0, -0.1)), ("Photodiode 2.29 x 2.29", "violet", box(2.29, 2.29, 0.3)),
                 ("Leads", "steel", legs)], "U7", "TI OPT101 datasheet, DIP-8 9.53 x 6.52 mm", "datasheet",
                pins={**_line_of_pins(range(1, 5), 3.81, -3.81, -2.54, z=7.2), **_line_of_pins(range(5, 9), -3.81, 3.81, 2.54, z=7.2)})


@once
def led5(name, number, ref, color, source=""):
    """5 mm LED, z = 0 is the flange side, the lens points to -z."""
    model = {"red": "led5_red", "green": "led5_green", "amber": "led5_yellow", "violet": "led5_ir"}[color]
    return Part(name, number, [("LED", None, stock(model, (-1.27, 0, 4.0), (180, 0, 0)))], ref, source or "5 mm round LED, T-1 3/4", "model",
                pins={"K": (-1.27, 0, 6.2), "A": (1.27, 0, 6.2)})


@once
def to220(name="IRLZ44N", ref="Q1-Q4"):
    return Part(name + " MOSFET", "SPX-E-109", [("TO-220", None, stock("to220_cut", (-2.54, 0, 0)))], ref, "TO-220AB", "model", pins=_line_of_pins((1, 2, 3), -2.54, 0, 2.54))


@once
def to92(name="2N3904", ref="Q5-Q8"):
    return Part(name + " transistor", "SPX-E-110", [("TO-92", None, stock("to92", (-2.54, 0, 0)))], ref, "TO-92 with the leads bent to 2.54 mm", "model", pins=_line_of_pins((1, 2, 3), -2.54, 0, 2.54))


def ohms(value):
    number, unit = re.match(r"([\d.]+)([kM]?)", value).groups()
    return float(number) * {"": 1, "k": 1e3, "M": 1e6}[unit]


CODE = ("black", "brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white")


def color_code(value):
    """Five rings of a 1% resistor: three digits, power of ten, tolerance."""
    digits, power = ohms(value), 0
    while digits < 100:
        digits, power = digits * 10, power - 1
    while digits >= 1000:
        digits, power = digits / 10, power + 1
    return [CODE[int(d)] for d in "%.0f" % digits] + [{-1: "gold", -2: "steel"}.get(power) or CODE[power], "brown"]


@once
def resistor(value):
    """`value` as in the circuit, for example 10k or 27 0.5 W."""
    half = "0.5 W" in value
    model, span, r, spots = ("resistor_half", 12.7, 1.62, (-3.0, -1.7, -0.6, 0.5, 3.0)) if half else ("resistor", 10.16, 1.27, (-2.05, -1.15, -0.4, 0.35, 2.05))
    rings = [("Ring %d" % (k + 1), color, cyl_x(r, 0.45, x - 0.225, 0, r - 0.02)) for k, (x, color) in enumerate(zip(spots, color_code(value)))]
    word = value.split()[0]
    return Part("Resistor %sOhm, %s W 1%%" % (word[:-1] + " " + word[-1] if word[-1] in "kM" else word + " ", "1/2" if half else "1/4"), "SPX-E-111-" + word,
                [("Resistor", None, stock(model, (-span / 2, 0, 0)))] + rings, "R", "Axial, %.2f mm between the leads" % span, "model",
                pins={"1": (-span / 2, 0, 0), "2": (span / 2, 0, 0)})


@once
def ceramic(value):
    return Part("Ceramic capacitor " + value, "SPX-E-112-" + value.replace(" ", ""), [("Capacitor", None, stock("ceramic", (-2.5, 0, 0)))], "C", "Radial, 5 mm pitch", "model",
                pins={"1": (-2.5, 0, 0), "2": (2.5, 0, 0)})


CANS = {"100 uF 16 V": (6.3, 11.0, 2.54), "100 uF low leak": (6.3, 11.0, 2.54), "10 uF low leak": (5.0, 11.0, 2.54), "470 uF 16 V": (10.0, 16.0, 5.08)}


@once
def electrolytic(value):
    d, h, span = CANS[value]
    can = cyl(d / 2, h, 0, 0, 0.3)
    stripe = cyl(d / 2 + 0.05, h - 1.5, 0, 0, 0.8) & box(d, d * 0.35, h, d / 2, 0, 0)
    legs = union(*[cyl(0.3, 3.4, s * span / 2, 0, -3.0) for s in (-1, 1)])
    return Part("Electrolytic capacitor " + value, "SPX-E-123-" + re.sub(r"\W", "", value), [("Can", "blue", can), ("Minus stripe", "white", stripe - can), ("Leads", "steel", legs)], "C",
                "Radial %.0f x %.0f mm" % (d, h), pins={"1": (-span / 2, 0, 0), "2": (span / 2, 0, 0)})


@once
def trimmer():
    return Part("Trimmer 10 kOhm, 25 turns", "SPX-E-113", [("Trimmer", None, stock("trimmer", (2.54, 0, 0)))], "RV1", "Bourns 3296W", "model", pins=_line_of_pins((1, 2, 3), 2.54, 0, -2.54))


@once
def diode(label, number, model, span, ref):
    return Part(label, number, [("Diode", None, stock(model, (-span / 2, 0, 0)))], ref, "Schottky, axial, %.2f mm pitch" % span, "model", pins={"K": (-span / 2, 0, 0), "A": (span / 2, 0, 0)})


@once
def polyfuse():
    body = cyl_y(5.1, 3.0, 0, -1.5, 11.7)
    legs = union(*[segment((s * 2.55, 0, -3), (s * 2.55, 0, 8.5), 0.26) for s in (-1, 1)])
    return Part("Resettable fuse 1.6 A hold", "SPX-E-114", [("Body", "yellow", body), ("Leads", "steel", legs)], "F1", "Bourns MF-R160: 10.2 x 16.8 x 3.0 mm at most, 5.1 mm pitch", "datasheet",
                pins={"1": (-2.55, 0, 0), "2": (2.55, 0, 0)})


@once
def jst_xh(n):
    """JST XH top-entry header with the crimp housing plugged in."""
    a = 2.5 * (n - 1) + 4.9
    plug = box(a - 1.9, 3.9, 8.6, 0, -0.5, 1.2) - _row(n, 2.5, box(0.9, 0.9, 7.0, 0, 0, 1.0))
    return Part("JST XH connector, %d pins" % n, "SPX-E-3%02d" % n, [("Header", None, stock("xh%d" % n, (-1.25 * (n - 1), 0, 0))), ("Plug", "white", plug)],
                "PCB", "JST B%dB-XH-A, 2.50 mm pitch" % n, "model", pins=_line_of_pins(range(1, n + 1), -1.25 * (n - 1), 0, 2.5, z=9.0))


@once
def idc14():
    plug = box(20.2, 6.0, 10.0, 0, 0, 2.2) - union(*[_row(7, 2.54, box(0.9, 0.9, 8, 0, y, 1.5)) for y in (-1.27, 1.27)])
    return Part("IDC box header 2 x 7 with plug", "SPX-E-314", [("Header", None, stock("idc14", (-7.62, -1.27, 0), (0, 0, 90))), ("Plug", "dark", plug)], "PCB", "2.54 mm pitch", "model",
                pins={str(k + 1): (-7.62 + 2.54 * (k // 2), 1.27 if k % 2 else -1.27, 12.6) for k in range(14)})


@once
def buzzer():
    return Part("Active buzzer 5 V", "SPX-E-115", [("Buzzer", None, stock("buzzer", (-3.8, 0, 0)))], "BZ", "12 x 9.5 mm, 7.6 mm pitch", "model", pins={"1": (-3.8, 0, 0), "2": (3.8, 0, 0)})


# Panel parts
@once
def stop_button():
    """22 mm latching mushroom head with two NC blocks. z = 0 is the outer face of the panel (3 mm lid)."""
    head = cyl(20, 5, 0, 0, 30.5) + cyl(20, 4, 0, 0, 35.5, r2=12)
    neck = cyl(14.5, 16, 0, 0, 14.5) + cyl(12.5, 9.5, 0, 0, 5)
    thread = cyl(11.0, 14, 0, 0, -14)
    collar = rbox(29.5, 46.5, 9, 3, 0, 0, -13) - cyl(11.0, 40, 0, 0, -20)
    blocks = union(*[box(13.5, 42, 30, x, 0, -43) for x in (-7.2, 7.2)])
    screws = union(*[cyl_y(1.9, 1.2, x, y, -34) for x in (-7.2, 7.2) for y in (-22.0, 20.8)])
    pins = {"11": (-7.2, 21.6, -34), "12": (-7.2, -21.6, -34), "21": (7.2, 21.6, -34), "22": (7.2, -21.6, -34)}
    return Part("Emergency STOP, 2 NC", "SPX-M-201",
                [("Mushroom head", "red", head), ("Neck", "red", neck), ("Bezel", "steel", cyl(14.7, 5)), ("Threaded body", "dark", thread),
                 ("Fixing collar", "steel", collar), ("NC contact blocks", "dark", blocks), ("Terminal screws", "gold", screws)],
                "S1", "Schneider XB4BS8444: head 40 mm, 39.5 mm above and 43 mm below the panel face, hole 22.5 mm", "datasheet",
                pins=pins, way={"11": (0, 1, 0), "21": (0, 1, 0), "12": (0, -1, 0), "22": (0, -1, 0)})


@once
def rocker():
    """KCD11 rocker switch, z = 0 is the outer panel face, body goes to -z."""
    bezel = rbox(15.0, 10.5, 2.0, 0.8)
    key = box(11.0, 7.0, 3.6, 0, 0, 1.0).rotate((0, 6, 0))
    body = box(13.0, 8.5, 12.0, 0, 0, -12)
    tabs = union(*[box(0.8, 4.7, 8.0, x, 0, -20) for x in (-3.8, 3.8)])
    return Part("Power switch KCD11", "SPX-M-202", [("Bezel", "black", bezel), ("Key", "red", key), ("Body", "black", body), ("Terminals", "steel", tabs)],
                "SW1", "Panel hole 13.2 x 8.5 mm assumed", "measure", pins={"1": (3.8, 0, -19.4), "2": (-3.8, 0, -19.4)}, way=(0, 0, -1))


@once
def usbc_inlet():
    """Lies flat, x = 0 is the front edge with the socket, z = 0 the lower side. Two 2.5 mm holes at x = -2.54, y = +-7.62."""
    return Part("USB-C 5 V power inlet", "SPX-M-203", [("Module", None, stock("adafruit_usbc", (-13.97, 10.16, 0), (0, 0, -90)))],
                "J10", "Adafruit 4090 breakout, 20.3 x 14.0 mm, with 5.1 kOhm on both CC pins", "model",
                pins=_line_of_pins(range(1, 9), -11.43, 8.89, dy=-2.54, z=1.0))


@once
def gland_pg7():
    """PG7 cable gland along +x, x = 0 is the outer wall face, the inside of the box is +x (3 mm wall)."""
    bore = cyl_x(3.3, 60, -30, 0, 0)
    hexagon = hexa(15.0, 5.0).rotate((0, 90, 0)).translate((-5.0, 0, 0))
    dome = cyl_x(7.0, 9.0, -14.0, 0, 0, r2=7.4)
    thread = cyl_x(6.2, 11.0, 0, 0, 0)
    nut = hexa(17.0, 5.0).rotate((0, 90, 0)).translate((3.0, 0, 0)) - cyl_x(6.2, 20, 0, 0, 0)
    return Part("Cable gland PG7", "SPX-M-204", [("Body", "black", union(hexagon, dome, thread) - bore), ("Lock nut", "dark", nut)], "MISC", "Thread 12.5 mm, hole 12.8 mm, cable 3 to 6.5 mm")


# Pneumatics
@once
def pump():
    """MAP-AM-265, x = 0 is the tip of the air port, the axis runs along +x."""
    head = cyl_x(13.5, 24.6, 8.0, 0, 0)
    motor = cyl_x(12.2, 30.8, 32.6, 0, 0) + cyl_x(3.25, 1.7, 63.4, 0, 0)
    port = cyl_x(2.05, 8.0, 0, 0, 0) - cyl_x(0.6, 9, -1, 0, 0)
    tabs = union(*[box(3.7, 2.0, 0.5, 65.25, y, -0.25) for y in (-9.15, 9.15)])
    return Part("Air pump MAP-AM-265", "SPX-P-301", [("Pump head", "white", head), ("Motor", "steel", motor), ("Air port", "white", port), ("Terminals", "gold", tabs)],
                "M1", "MinebeaMitsumi drawing: 27 dia x 67.1 mm, port 4.1 mm, 3 to 7 V", "datasheet",
                pins={"1": (66.6, 9.15, 0), "2": (66.6, -9.15, 0)}, way=(1, 0, 0))


@once
def valve():
    """KSV05A, x = 0 is the front face of the frame, the barb points to +x."""
    frame = box(20, 12, 10, -10, 0, -5) - box(17.6, 20, 7.6, -10, 0, -3.8)
    coil = cyl_x(4.3, 17.4, -18.7, 0, 0)
    barb = cyl_x(1.9, 5.5, 0, 0, 0) - cyl_x(0.75, 8, -1, 0, 0)
    vent = cyl_x(1.6, 1.2, -21.2, 0, 0) - cyl_x(0.7, 4, -22, 0, 0)
    leads = union(*[cyl_x(0.5, 7, -3, 4.6, z) for z in (3.6, 1.6)])
    return Part("Normally open valve KSV05A", "SPX-P-302", [("Frame", "steel", frame), ("Coil", "white", coil), ("Barb", "gold", barb), ("Vent", "gold", vent), ("Leads", "white", leads)],
                "V1", "Koge KSV05A: 3 V, 75 mA, 40 Ohm; outline 20 x 12 x 10 mm", "listing", pins={"1": (3.6, 4.6, 3.6), "2": (3.6, 4.6, 1.6)}, way=(1, 0, 0))


@once
def relief_valve():
    """Inline relief valve, x = 0 is the tip of the barb, the vent is at the far end."""
    barb = cyl_x(1.9, 7, 0, 0, 0)
    body = cyl_x(5.0, 15, 7, 0, 0)
    cap = cyl_x(5.8, 6, 20, 0, 0) - cyl_x(2.0, 10, 22, 0, 0)
    return Part("Pressure relief valve 40 kPa", "SPX-P-303", [("Barb", "gold", barb), ("Body", "steel", body), ("Adjusting cap", "gold", cap)], "V2", "Set to open at about 300 mmHg", "measure")


@once
def tee():
    """Barbed T for 3 mm tube. The run is along x, the branch points to +z."""
    run = cyl_x(1.9, 20, -10, 0, 0) + cyl_x(2.3, 1.2, -9.5, 0, 0) + cyl_x(2.3, 1.2, 8.3, 0, 0)
    branch = cyl(1.9, 10) + cyl(2.3, 1.2, 0, 0, 8.3)
    hub = ball(3.0)
    bore = cyl_x(1.1, 30, -15, 0, 0) + cyl(1.1, 15)
    return Part("T connector 3 mm", "SPX-P-304", [("Body", "white", union(run, branch, hub) - bore)], "T1", "Barbed, for 3 mm tube", "measure")


@once
def bulkhead():
    """Luer panel fitting along x. x = 0 is the inner wall face, the wall is 3 mm thick."""
    barb = cyl_x(1.9, 9, -11, 0, 0)
    nut = hexa(11.0, 3.0).rotate((0, 90, 0)).translate((-3.0, 0, 0))
    stem = cyl_x(3.95, 3.0, 0, 0, 0)
    flange = hexa(11.0, 3.0).rotate((0, 90, 0)).translate((3.0, 0, 0))
    lock = cyl_x(3.9, 8.0, 6.0, 0, 0)
    bore = cyl_x(1.1, 40, -15, 0, 0)
    return Part("Luer panel fitting", "SPX-P-305", [("Fitting", "white", union(barb, stem, flange, lock) - bore), ("Nut", "steel", nut - cyl_x(3.95, 10, -5, 0, 0))], "T1", "8 mm panel hole", "measure")


@once
def luer_plug():
    body = cyl_x(4.6, 9.0, 0, 0, 0) + cyl_x(1.9, 9.0, 9.0, 0, 0)
    return Part("Luer lock plug with barb", "SPX-P-306", [("Body", "white", body - cyl_x(1.1, 40, -10, 0, 0) - cyl_x(4.0, 7.0, -1, 0, 0))], "T1", "For the cuff hose", "measure")


@once
def gauge():
    """Aneroid reference gauge, the connector points to -y, the dial to +z."""
    case = cyl(25, 22) - cyl(23, 3, 0, 0, 20.5)
    dial = cyl(23, 0.6, 0, 0, 20.5)
    needle = box(1.2, 18, 0.5, 0, 6, 21.3).rotate((0, 0, -40))
    stem = cyl_y(1.9, 14, 0, -38, 10)
    return Part("Aneroid reference gauge", "SPX-P-307", [("Case", "steel", case), ("Dial", "white", dial), ("Needle", "red", needle), ("Stem", "gold", stem)], "REF", "0 to 300 mmHg, used for calibration", "measure")


# Fasteners
@once
def insert_m3():
    return Part("Heat-set insert M3 x 5.7", "SPX-F-401", [("Insert", "gold", cyl(2.09, 5.7, 0, 0, -5.7) - cyl(1.25, 10, 0, 0, -8))], "MISC", "4.2 mm hole")


@once
def screw_m3(length):
    s = cyl(2.75, 2.0) + cyl(1.24, length, 0, 0, -length) - hexa(2.0, 3, 0, 0, 0.9)
    return Part("Screw M3 x %d pan head" % length, "SPX-F-4%02d" % (10 + length), [("Screw", "steel", s)], "MISC", "Modelled at the thread core diameter")


@once
def screw_m2(length):
    s = cyl(1.9, 1.4) + cyl(0.82, length, 0, 0, -length) - hexa(1.3, 3, 0, 0, 0.7)
    return Part("Screw M2 x %d" % length, "SPX-F-4%02d" % (40 + length), [("Screw", "steel", s)], "MISC", "Modelled at the thread core diameter")


@once
def screw_m25(length):
    s = cyl(2.25, 1.7) + cyl(1.02, length, 0, 0, -length) - hexa(1.5, 3, 0, 0, 0.8)
    return Part("Screw M2.5 x %d" % length, "SPX-F-4%02d" % (70 + length), [("Screw", "steel", s)], "MISC", "Cuts its own thread in the printed shelf")


# Around the arm
@once
def forearm():
    body = cyl_x(45.0, 300, -140, 0, 0) + cyl_x(31.0, 90, -230, 0, 0, r2=45.0)
    return Part("Forearm dummy, radius 45 mm", "SPX-R-901", [("Forearm", "skin", body)], "", "Reference shape for the layout", kind="reference")


@once
def cuff():
    """Small adult cuff. The origin is the edge next to the optode, the bladder starts 10 mm further."""
    bladder = cyl_x(49.0, 100, 10, 0, 0) - cyl_x(46.2, 140, -10, 0, 0)
    sleeve = cyl_x(51.0, 120, 0, 0, 0) - cyl_x(45.0, 140, -10, 0, 0) - bladder
    flap = (cyl_x(52.6, 114, 3, 0, 0) - cyl_x(51.0, 140, -10, 0, 0)) & box(140, 120, 60, 60, 0, 0)
    port = cyl(1.9, 14, 60, 0, 49)
    hole = cyl(2.0, 90, 60, 0, 40)
    return Part("Forearm cuff, bladder 100 x 220 mm", "SPX-P-308", [("Bladder", "grey", bladder), ("Sleeve", "cuff", sleeve - hole), ("Velcro flap", "black", flap - hole), ("Hose stub", "white", port)],
                "CUFF", "Small adult cuff for 20 to 28 cm, one tube", "measure", tag="soft")


@once
def strap():
    """20 mm strap around a 90 mm arm. The axis is x, the open side is up."""
    band = (cyl_x(46.8, 20, -10, 0, 0) - cyl_x(45.1, 40, -20, 0, 0)) - box(60, 41, 60, 0, 0, 20)
    return Part("Elastic strap 20 mm", "SPX-M-205", [("Strap", "black", band)], "MISC", "Velcro end", tag="soft")


@once
def foam_pad():
    return Part("Insulating foam 25 x 17 x 4 mm", "SPX-M-206", [("Foam", "foam", box(25, 17, 4) - box(16, 5, 9, 0, 7.6, -1) - box(16, 5, 9, 0, -7.6, -1))], "U10", "Known heat resistance between the two sensors", tag="soft")


@once
def thermal_pad(h):
    return Part("Thermal pad 8 x 8 mm", "SPX-M-207", [("Pad", "blue", box(8, 8, h))], "U10", "Between the skin and the lower TMP117", tag="soft")


@once
def window_sheet(x, y):
    return Part("Clear PET window 0.5 mm", "SPX-M-208", [("Window", "clear", box(x, y, 0.5))], "MISC", "Between the skin side and the detector")


@once
def power_bank():
    body = rbox(68, 140, 16, 8) - box(8.0, 6, 3.2, 0, -70, 6.4)
    return Part("USB power bank 5 V 2 A", "SPX-E-116", [("Case", "white", body), ("Button", "grey", cyl(3, 0.6, 24, -55, 16))], "PWR", "Battery only, never from the mains", "measure")


@once
def ecg_electrode():
    return Part("ECG electrode Ag/AgCl", "SPX-E-117", [("Foam", "white", cyl(22, 1.0)), ("Gel", "clear", cyl(9, 0.4, 0, 0, -0.4)), ("Snap", "steel", cyl(1.9, 3.0, 0, 0, 1.0) + cyl(5.0, 0.6, 0, 0, 1.0))], "U9", "Disposable", "measure")


@once
def usbc_plug():
    """x = 0 is the front face of the plug body, the metal tongue points to -x."""
    tongue = box(6.6, 8.3, 2.4, -3.3, 0, -1.2)
    return Part("USB-C plug of the power cable", "SPX-M-209", [("Tongue", "steel", tongue), ("Body", "white", box(22, 12.0, 6.3, 11, 0, -3.15))], "MISC", "Body 12.4 x 6.5 mm at most by the USB Type-C standard", "standard")


@once
def ecg_plug():
    """3.5 mm plug along +y, y = 0 is the tip."""
    tip = cyl_y(1.74, 13.5, 0, 0, 0)
    grip = cyl_y(4.6, 20, 0, -20, 0)
    return Part("3.5 mm ECG lead plug", "SPX-E-118", [("Contacts", "gold", tip), ("Grip", "black", grip)], "U9", "Three-lead cable", "measure")


_CABLES = {}


def line(name, points, r, color, bend=8.0, bore=0.0, ref="T1", number="SPX-P-310", steps=5):
    """Tube (with a bore) or cable (solid) along a path in assembly coordinates."""
    solid = tube(points, r, bend, steps)
    if bore:
        solid = solid - tube(points, bore, bend, steps)
    k = _CABLES[number] = _CABLES.get(number, 0) + 1
    return Part(name, "%s-%02d" % (number, k), [(name, color, solid)], ref, "Cut to length", tag="soft")


# Wearable patch v1
@once
def chip(name, number, ref, sx, sy, sz, color="black", source="", size="datasheet"):
    return Part(name, number, [("Package", color, box(sx, sy, sz))], ref, source, size)


@once
def chip_model(name, number, ref, model, source, turn=0):
    return Part(name, number, [("Package", None, stock(model, (0, 0, 0), (0, 0, turn)))], ref, source, "model")


@once
def patch_pcb():
    b = rbox(58.0, 31.0, 0.8, 2.4)
    return Part("Patch rigid-flex PCB", "SPX-W-501", [("PCB", "pcb_green", b)], "PCB", "Polyimide, 4 layers", kind="printed")


@once
def lipo():
    return Part("LiPo 503035, 500 mAh", "SPX-W-502", [("Cell", None, stock("adafruit_lipo500", (-18, -14.5, 0)))], "BAT", "Adafruit 1578, 36 x 29 x 4.75 mm", "model")


@once
def micro_pump():
    body = rbox(20, 20, 3.5, 2.0) + cyl(1.6, 1.5, 0, 0, 3.5)
    return Part("Piezo micro pump", "SPX-W-503", [("Body", "steel", body)], "M1", "20 x 20 mm class, at least 30 kPa", "measure")


@once
def micro_valve():
    return Part("Miniature normally open valve", "SPX-W-504", [("Body", "steel", box(15, 5.0, 4.8)), ("Port", "gold", cyl_x(0.8, 2.0, 7.5, 0, 2.4))], "V1", "Envelope 15 x 5 x 5 mm", "measure")


@once
def patch_window():
    return Part("PMMA window 6 x 0.8 mm", "SPX-W-505", [("Window", "clear", cyl(3.0, 0.8))], "D1", "Glued with optical epoxy")


@once
def silicone_cord():
    c = rbox(61.2, 34.2, 0.9, 3.6) - rbox(59.4, 32.4, 5, 2.7, z=-1)
    return Part("Silicone sealing cord 1 mm", "SPX-W-506", [("Cord", "red", c)], "ENC", "", tag="soft")


@once
def patch_band():
    """Band around the forearm, the axis is x. The patch sits in a window at x = 0, the bladder starts 20 mm behind it."""
    sleeve = (cyl_x(47.2, 84, -42, 0, 0) - cyl_x(45.2, 200, -100, 0, 0)) - box(63, 36, 60, 0, 0, 20)
    cuff_ = cyl_x(49.5, 62, 50, 0, 0) - cyl_x(45.2, 200, -50, 0, 0)
    bridge = cyl_x(46.8, 10, 41, 0, 0) - cyl_x(45.2, 200, -50, 0, 0)
    return Part("Band with TPU bladder", "SPX-W-507", [("Sleeve", "cuff", sleeve + bridge), ("Bladder 60 x 200", "grey", cuff_)], "BAND", "Bladder 60 x 200 mm, 20 mm from the optical head", kind="printed", tag="soft")


@once
def arm_segment():
    return Part("Forearm segment, radius 45 mm", "SPX-R-902", [("Forearm", "skin", cyl_x(45.0, 200, -65, 0, 0))], "", "Reference shape", kind="reference")


# ImmunoChip reader
@once
def extrusion(length):
    """20 x 20 aluminium profile with T slots, along z."""
    def slot(w, a, b):
        return union(*[box(w, b - a, length + 2, 0, s * (a + b) / 2, -1) + box(b - a, w, length + 2, s * (a + b) / 2, 0, -1) for s in (-1, 1)])

    core = box(20, 20, length) - slot(6.2, 8.1, 11) - slot(11.5, 6.1, 8.2) - slot(6.8, 3.9, 6.2) - cyl(2.1, length + 2, 0, 0, -1)
    return Part("Aluminium profile 2020, %d mm" % length, "SPX-C-6%02d" % (length // 10), [("Profile", "steel", core)], "FRAME", "20 x 20 mm, slot 6")


@once
def panel(name, number, sx, sy, sz, color="petg_light", holes=None):
    s = box(sx, sy, sz)
    return Part(name, number, [("Panel", color, s - holes if holes is not None else s)], "FRAME", "3 mm aluminium", kind="printed")


@once
def raspberry_pi5():
    """Positions and heights measured on the STEP model that Raspberry Pi publishes, origin moved to the middle of the board."""
    def block(sx, sy, h, x, y, z=1.3):
        return box(sx, sy, h, x - 42.5, y - 28.0, z)

    pcb = rbox(85, 56, 1.3, 3.0) - union(*[cyl(1.35, 5, x - 42.5, y - 28, -1) for x in (3.5, 61.5) for y in (3.5, 52.5)])
    usb = union(*[block(17.5, 14.5, 16.2, 79.2, y) - box(9, 12.6, 5.4, 44.2, y - 28, 3) - box(9, 12.6, 5.4, 44.2, y - 28, 10.5) for y in (29.0, 47.0)])
    lan = block(21.2, 15.6, 13.2, 77.25, 10.25) - box(11, 11.8, 9.5, 43, -17.75, 3.0)
    power = block(8.9, 7.3, 3.3, 11.2, 2.5) + union(*[block(7.0, 8.0, 3.2, x, 2.6) for x in (25.8, 39.2)])
    flat = block(3.0, 16.7, 4.0, 48.6, 8.5) + block(3.0, 16.7, 4.0, 54.8, 8.5) + block(3.0, 13.7, 4.0, 2.6, 30.0)
    chips = block(17, 17, 2.35, 33.15, 22.75) + block(14.5, 10, 1.04, 33.15, 39.2) + block(12, 12, 1.24, 58.5, 35.1) + block(10.8, 13.0, 1.74, 12.3, 42.7)
    pins = union(*[block(0.64, 0.64, 8.5, 32.5 + 2.54 * (i - 9.5), 52.5 + s * 1.27) for i in range(20) for s in (-1, 1)])
    return Part("Raspberry Pi 5", "SPX-C-601",
                [("PCB", "pcb_green", pcb), ("USB ports", "steel", usb), ("Ethernet", "steel", lan), ("USB-C and HDMI", "steel", power), ("Flat cable sockets", "white", flat),
                 ("Chips", "grey", chips), ("GPIO base", "black", block(50.8, 5.08, 2.54, 32.5, 52.5)), ("GPIO pins", "gold", pins)],
                "CPU", "85 x 56 mm, blocks measured on the STEP model of Raspberry Pi Ltd", "datasheet")


@once
def pi_camera():
    """z = 0 is the lower side of the board, the lens mount points to +z. The tripod mount is taken off."""
    holes = union(*[cyl(1.25, 5, sx * 15, sy * 15, -1) for sx in (-1, 1) for sy in (-1, 1)])
    body = rbox(35.4, 35.4, 10.4, 3.0, 0, 0, 1.4) - union(*[cyl(3.4, 12, sx * 15, sy * 15, 1.3) for sx in (-1, 1) for sy in (-1, 1)])
    mount = cyl(18.0, 1.2, 0, 0, 11.8) + cyl(15.4, 5.8, 0, 0, 13.0)
    bore = cyl(11.2, 30, 0, 0, 3.0) + cyl(12.7, 10, 0, 0, 13.2)
    return Part("Raspberry Pi Global Shutter Camera", "SPX-C-602", [("PCB", "pcb_black", box(38, 38, 1.4) - holes), ("Housing", "black", body - bore), ("CS mount", "steel", mount - bore),
                                                                     ("IMX296", "violet", box(6.3, 6.3, 0.9, 0, 0, 1.6))], "CAM1", "Raspberry Pi drawing: 38 x 38 mm, 18.8 mm high without the back cover", "datasheet")


@once
def objective():
    body = cyl(10.1, 5.0) + cyl(12.0, 26.0, 0, 0, -26.0) + cyl(11.0, 12.0, 0, 0, -38.0, r2=12.0)
    front = cyl(6.0, 5.5, 0, 0, -43.5, r2=11.0)
    return Part("Objective 20x / 0.4", "SPX-C-603", [("Body", "steel", body), ("Front", "steel", front), ("Ring", "green", cyl(12.1, 2.0, 0, 0, -20) - cyl(12.0, 9, 0, 0, -22))], "OPT2", "RMS thread, 45 mm parfocal length")


@once
def optical_tower():
    base = rbox(69, 60, 8, 3.0, 15.5, 0) - cyl(14, 20, 0, 0, -5)
    column = box(16, 40, 100.5, 28, 0, 7.5) - union(*[box(40, 22, 22, 28, 0, 14 + 32 * k) for k in range(3)])
    lens_tube = cyl(17, 52, 0, 0, 36) - cyl(13.5, 80, 0, 0, 30)
    arms = union(*[box(18, 20, 6, 13, 0, z) for z in (38, 72)]) - cyl(15.0, 200, 0, 0, 0)
    ring_seat = cyl(14.0, 4.0, 0, 0, 84) - cyl(10.2, 10, 0, 0, 80)
    return Part("Optical tower, OpenFlexure class", "SPX-C-604", [("Tower", "petg", base + column), ("Lens tube", "black", union(lens_tube, arms, ring_seat))],
                "OPT1", "Simplified outline of a printed microscope body", "measure", kind="printed")


@once
def strobe_bracket():
    legs = union(*[box(20, 5, 16, 0, y, 0) for y in (-17.5, 17.5)])
    plate = box(24, 40, 3, 0, 0, 16) - cyl(6, 10, 0, 0, 12)
    return Part("Strobe bracket", "SPX-C-614", [("Bracket", "petg", legs + plate)], "LED1", "PETG", kind="printed")


@once
def heat_sink():
    plug = box(15, 16, 7.8, -4.8, 0, 0)
    sink = union(box(18, 30, 2.5, 0, 0, -2.5), *[box(1.2, 30, 7.5, -8.4 + 2.8 * i, 0, -10) for i in range(7)])
    return Part("Aluminium spreader with heat sink", "SPX-C-615", [("Spreader", "steel", plug), ("Heat sink", "grey", sink)], "TEC", "Carries the heat of the Peltier element out of the dock", "measure", kind="printed")


@once
def strobe():
    star = hexa(20.0, 1.6, 0, 0, 0)
    sink = union(cyl(14, 3, 0, 0, 1.6), *[box(28 if abs(y) < 8 else 18, 1.2, 14, 0, y, 4.6) for y in (-10, -6, -2, 2, 6, 10)])
    return Part("Strobe LED on a star board", "SPX-C-605", [("Star board", "white", star), ("LED", "yellow", box(3.5, 3.5, 2.0, 0, 0, -2.0)), ("Heat sink", "black", sink)], "LED1", "Pulses of 1 to 5 us", "measure")


@once
def emstat_pico():
    carrier = rbox(60, 40, 1.6, 1.5)
    module = box(30.5, 18.0, 1.0, -8, 0, 5.0) + box(27, 15, 1.6, -8, 0, 6.0)
    sockets = union(*[box(28, 2.2, 3.4, -8, y, 1.6) for y in (-7.6, 7.6)])
    return Part("EmStat Pico potentiostat on a carrier", "SPX-C-606", [("Carrier", "pcb_blue", carrier), ("Sockets", "black", sockets), ("EmStat Pico", "pcb_green", module), ("Cell connector", "white", box(6, 14, 7, 25, 0, 1.6))], "POT", "Module 30.5 x 18 mm", "measure")


@once
def syringe_pump():
    """The motor axis, the lead screw and the two guide rods lie in one plane, 21.2 mm above the base."""
    a = 8 + 21.15
    base = rbox(132, 48, 8, 2.0, -1)
    ends = box(8, 46, 50, -24, 0, 8) + box(8, 46, 50, 58, 0, 8) - cyl_x(11.3, 20, -34, 0, a) - cyl_x(3.4, 40, 40, 0, 47)
    rods = union(*[cyl_x(3, 78, -22, y, a) for y in (-16, 16)]) + cyl_x(4, 66, -10, 0, a)
    coupling = cyl_x(6.5, 14, -20, 0, a) - cyl_x(2.5, 9, -21, 0, a) - cyl_x(4, 9, -10, 0, a)
    carriage = box(12, 44, 32, 12, 0, 9.5) - union(*[cyl_x(3.05, 100, -40, y, a) for y in (-16, 16)]) - cyl_x(4.05, 100, -40, 0, a) + box(6, 12, 13, 9, 0, 41)
    syringe = cyl_x(3.2, 50, 20, 0, 47) + cyl_x(7.0, 1.4, 20, 0, 47) + cyl_x(2.0, 6, 70, 0, 47)
    return Part("Syringe pump, 1 ml", "SPX-C-607", [("Base", "petg", base), ("NEMA 17 motor", None, stock("adafruit_nema17", (-44.5, 0, a), (0, 0, -90))), ("End plates", "petg", ends),
                                                     ("Rods and lead screw", "steel", rods), ("Coupling", "grey", coupling), ("Carriage", "petg", carriage), ("Syringe", "clear", syringe)],
                "FLOW", "Open-source design, simplified", "measure", kind="printed")


@once
def peltier():
    return Part("Peltier element 20 x 20 mm", "SPX-C-608", [("Ceramics", "white", box(20, 20, 0.8) + box(20, 20, 0.8, 0, 0, 3.0)), ("Pellets", "dark", box(18, 18, 2.2, 0, 0, 0.8))], "TEC", "20 x 20 x 3.8 mm")


@once
def drv8871():
    return Part("DRV8871 motor driver board", "SPX-C-609", [("Module", None, stock("adafruit_drv8871", (12.065, -10.16, 0), (0, 0, 90)))], "TEC", "Adafruit 3190, 24.1 x 20.3 mm, H-bridge for the Peltier element", "model")


@once
def pogo_block():
    pins = _row(8, 2.0, cyl(0.76, 14.0))
    tips = _row(8, 2.0, cyl(0.4, 1.4, 0, 0, 14.0))
    return Part("Pogo pin row, 8 x 2 mm", "SPX-C-610", [("Barrels", "gold", pins), ("Tips", "gold", tips)], "DOCK", "Mill-Max 0906 class")


@once
def oring():
    return Part("O-ring 1.5 x 1", "SPX-C-611", [("O-ring", "black", ring(1.25, 0.5))], "DOCK", "Reader port seal", tag="soft")


@once
def touch_display():
    glass = box(194, 5.8, 110.8, 0, 0, 0)
    active = box(154.6, 0.4, 86.4, 0, -3.0, 13)
    board = box(120, 12, 72, 0, 8.9, 20)
    return Part("Touch display 7 inch", "SPX-C-612", [("Glass", "black", glass - active), ("Active area", "blue", active), ("Back frame", "steel", board)], "DISP", "Raspberry Pi 7 inch display, 194 x 111 x 20 mm")


@once
def reader_psu():
    body = box(99, 82, 30) - union(*[box(3, 60, 5, -36 + 9 * i, 0, 28) for i in range(8)])
    return Part("Power supply 24 V 50 W", "SPX-C-613", [("Case", "steel", body), ("Terminals", "black", box(9, 60, 12, 54, 0, 4))], "PSU", "Mean Well LRS-50 class, 99 x 82 x 30 mm")


# Printed and custom parts wrap the geometry of printed.py
@once
def custom(name, number, fn, color="petg", source="PETG", ref="ENC"):
    return Part(name, number, [(name, color, fn())], ref, source, kind="printed")


def reset():
    _CACHE.clear()
    _CABLES.clear()
