"""Purchased components as solid models. Lengths in millimetres.

The `size` field says where the dimensions come from:
    datasheet   read from the manufacturer's drawing or product page
    standard    standard package or thread
    listing     taken from a shop listing
    measure     not confirmed, measure the real part before printing or drilling for it
"""
from csg import ball, box, cyl, cyl_x, cyl_y, hexa, rbox, ring, segment, tube, union

COLOR = {
    "pcb_green": (28, 98, 62), "pcb_blue": (30, 62, 128), "pcb_red": (168, 34, 40), "pcb_black": (34, 36, 40),
    "black": (38, 38, 42), "dark": (70, 73, 78), "white": (236, 236, 232), "grey": (150, 154, 160), "steel": (186, 190, 196),
    "gold": (206, 164, 70), "copper": (196, 118, 70), "red": (200, 32, 34), "blue": (40, 84, 170), "yellow": (240, 190, 40),
    "green": (60, 168, 84), "amber": (238, 150, 38), "tan": (212, 182, 138), "clear": (206, 214, 220),
    "silicone": (214, 226, 232), "petg": (92, 104, 120), "petg_light": (176, 186, 198), "skin": (226, 184, 156),
    "cuff": (44, 62, 96), "foam": (226, 222, 206), "orange": (232, 112, 36), "violet": (120, 82, 160),
}


class Part:
    """One component of the design: a name, a part number and its coloured bodies."""

    def __init__(self, name, number, bodies, ref="", source="", size="standard", kind="bought", tag=""):
        self.name, self.number, self.bodies = name, number, bodies
        self.ref, self.source, self.size, self.kind, self.tag = ref, source, size, kind, tag

    def description(self):
        bits = [self.source, {"bought": "purchased part", "printed": "custom part", "reference": "reference only"}[self.kind]]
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


def _row(n, pitch, solid, along="x", start=None):
    first = -(n - 1) * pitch / 2 if start is None else start
    return union(*[solid.translate((first + i * pitch, 0, 0) if along == "x" else (0, first + i * pitch, 0)) for i in range(n)])


def _qt(x, y, z, face):
    """JST SH 4-pin socket (STEMMA QT), 6.0 x 4.25 x 2.95 mm, opening towards +x or -x."""
    return box(4.25, 6.0, 2.95, x, y, z) - box(3.0, 4.6, 1.7, x + face * 1.2, y, z + 0.7)


# Boards
@once
def esp32_devkit():
    L, W, T = 62.74, 25.4, 1.6
    pcb = rbox(L, W, T, 1.0)
    mx = L / 2 - 12.75
    module = box(25.5, 18.0, 0.8, mx, 0, T)
    shield = box(17.6, 15.8, 2.3, mx - 3.0, 0, T + 0.8)
    usb = union(*[box(5.6, 7.6, 2.7, -L / 2 + 1.8, y, T) - box(4.0, 6.4, 1.6, -L / 2 - 0.6, y, T + 0.5) for y in (-6.5, 6.5)])
    chips = box(5, 5, 0.9, -12, 5, T) + box(6.5, 3.5, 1.7, -12, -5, T)
    keys = union(*[box(3.8, 3.0, 1.6, -20.5, y, T) for y in (-3.2, 3.2)])
    pins = union(*[_row(22, 2.54, box(0.64, 0.64, 10.8, 0, y, -8.3)) for y in (-11.43, 11.43)])
    plastic = union(*[box(55.9, 2.5, 2.5, 0, y, -2.5) for y in (-11.43, 11.43)])
    return Part("ESP32-S3-DevKitC-1-N8R8", "SPX-E-101",
                [("PCB", "pcb_black", pcb), ("WROOM-1 module", "pcb_black", module), ("Shield", "steel", shield),
                 ("Micro-USB ports", "steel", usb), ("Bridge and LDO", "black", chips), ("BOOT and RST", "grey", keys),
                 ("RGB LED", "white", box(3.5, 3.5, 1.6, -4, 0, T)), ("Header plastic", "black", plastic), ("Pins", "gold", pins)],
                "U1", "Espressif, PCB drawing 62.74 x 25.40 mm", "datasheet")


@once
def perfboard():
    b = rbox(90, 70, 1.6, 1.0) - union(*[cyl(1.6, 5, sx * 41, sy * 31, -1) for sx in (-1, 1) for sy in (-1, 1)])
    return Part("Perfboard 90 x 70 mm", "SPX-E-100", [("Board", "pcb_green", b)], "PCB",
                "Double-sided, 2.54 mm grid, corner holes drilled to 3.2 mm", "standard")


@once
def optode_carrier():
    b = box(56, 20, 1.6) - union(cyl(3.1, 5, -18, 3.5, -1), cyl(3.1, 5, -18, -3.5, -1))
    return Part("Optode carrier board", "SPX-E-120", [("Board", "pcb_green", b)], "PCB", "Cut from 2.54 mm perfboard, 56 x 20 mm", "standard")


@once
def socket_strip(n):
    s = box(2.54 * n, 2.5, 8.5) - _row(n, 2.54, box(0.9, 0.9, 7.0, 0, 0, 2.0))
    return Part("Female header 1 x %d" % n, "SPX-E-2%02d" % n, [("Body", "black", s), ("Tails", "gold", _row(n, 2.54, box(0.6, 0.6, 4.4, 0, 0, -4.4)))],
                "MISC", "2.54 mm pitch, 8.5 mm high")


@once
def mprls():
    pcb = rbox(17.8, 16.7, 1.6, 1.5) - union(cyl(1.25, 5, -6.4, 5.8, -1), cyl(1.25, 5, 6.4, 5.8, -1))
    sensor = box(5, 5, 1.9, 0, 1, 1.6)
    port = cyl(1.25, 4.0, 0, 1, 3.5) - cyl(0.6, 5, 0, 1, 3.6)
    pins = _row(7, 2.54, box(0.64, 0.64, 8.6, 0, -7.0, -7.0) )
    return Part("Adafruit MPRLS pressure sensor", "SPX-E-102",
                [("PCB", "pcb_black", pcb), ("Sensor", "white", sensor), ("Port", "steel", port),
                 ("Header plastic", "black", box(17.7, 2.5, 2.5, 0, -7.0, -2.5)), ("Pins", "gold", pins)],
                "U2", "Adafruit 3965, 17.8 x 16.7 x 7.5 mm", "datasheet")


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
                "U3", "CFSensor datasheet: 13 x 13 mm, port 3.0 mm, rows 10.0 mm apart", "datasheet")


@once
def ads1256():
    pcb = rbox(60, 35, 1.6, 1.0) - union(*[cyl(1.6, 5, sx * 27, sy * 14.5, -1) for sx in (-1, 1) for sy in (-1, 1)])
    chip = box(10.2, 5.3, 1.8, 2, 0, 1.6)
    legs = box(9.0, 7.8, 0.3, 2, 0, 1.6)
    xtal = rbox(11.0, 4.6, 3.5, 2.2, -8, 9, 1.6)
    ref = box(5.0, 4.0, 1.6, 12, 8, 1.6)
    p1 = _row(8, 2.54, box(0.64, 0.64, 11.0, -21.5, 0, -0.6), "y")
    p2 = union(*[_row(8, 2.54, box(0.64, 0.64, 11.0, x, 0, -0.6), "y") for x in (20.2, 22.74)])
    base = box(2.5, 20.3, 2.5, -21.5, 0, 1.6) + box(5.0, 20.3, 2.5, 21.47, 0, 1.6)
    return Part("ADS1256 24-bit ADC module", "SPX-E-104",
                [("PCB", "pcb_blue", pcb), ("ADS1256", "black", chip), ("Legs", "steel", legs), ("Crystal", "steel", xtal),
                 ("ADR03 reference", "black", ref), ("Header plastic", "black", base), ("Pins", "gold", p1 + p2)],
                "U6", "Module about 60 x 35 mm with four holes", "listing")


@once
def ad8232():
    pcb = rbox(27.9, 35.6, 1.6, 1.0)
    jack = box(6.2, 12.0, 5.0, 0, -11.8, 1.6) - cyl_y(1.8, 12, 0, -19, 4.1)
    nose = cyl_y(2.5, 1.6, 0, -19.4, 4.1) - cyl_y(1.8, 4, 0, -20, 4.1)
    pins = _row(6, 2.54, box(0.64, 0.64, 9.0, 0, 15.5, -0.6))
    return Part("SparkFun AD8232 heart rate monitor", "SPX-E-105",
                [("PCB", "pcb_red", pcb), ("AD8232", "black", box(4, 4, 0.8, 0, 3, 1.6)), ("3.5 mm jack", "black", jack + nose),
                 ("Header plastic", "black", box(15.2, 2.5, 2.5, 0, 15.5, 1.6)), ("Pins", "gold", pins)],
                "U9", "SparkFun SEN-12650, 35.6 x 27.9 mm assumed", "measure")


@once
def lis3dh():
    pcb = rbox(20.6, 20.3, 1.6, 2.5) - union(*[cyl(1.25, 5, sx * 7.7, sy * 7.6, -1) for sx in (-1, 1) for sy in (-1, 1)])
    return Part("Adafruit LIS3DH accelerometer", "SPX-E-106",
                [("PCB", "pcb_black", pcb), ("LIS3DH", "black", box(3, 3, 1.0, 0, 0, 1.6)),
                 ("STEMMA QT", "white", _qt(-8.0, 0, 1.6, -1) + _qt(8.0, 0, 1.6, 1))],
                "U8", "Adafruit 2809, 20.6 x 20.3 mm", "listing")


@once
def tmp117():
    pcb = rbox(25.5, 17.7, 1.6, 2.0) - union(*[cyl(1.25, 5, sx * 10.2, sy * 6.3, -1) for sx in (-1, 1) for sy in (-1, 1)])
    return Part("Adafruit TMP117 temperature sensor", "SPX-E-107",
                [("PCB", "pcb_black", pcb), ("TMP117", "black", box(2, 2, 0.8, 0, 0, 1.6)),
                 ("STEMMA QT", "white", _qt(-10.4, 0, 1.6, -1) + _qt(10.4, 0, 1.6, 1))],
                "U10", "Adafruit 4821, 25.5 x 17.7 x 4.6 mm", "listing")


# Semiconductors and passives. z = 0 is the top of the board they stand on.
@once
def dip8(name, number, ref, source=""):
    socket = box(10.2, 10.0, 4.2) - box(7.4, 5.0, 10, 0, 0, 1.2)
    chip = box(9.6, 6.4, 3.4, 0, 0, 4.7) - cyl(0.9, 2, -4.8, 0, 7.6)
    legs = union(*[_row(4, 2.54, box(1.2, 0.3, 2.3, 0, y, 4.2)) for y in (-3.4, 3.4)])
    return Part(name, number, [("Socket", "black", socket), ("Chip", "dark", chip), ("Legs", "steel", legs)], ref, source or "DIP-8 in a socket")


@once
def opt101():
    """DIP-8 lying on its back: z = 0 is the window side, the leads point up."""
    body = box(9.53, 6.52, 3.5)
    legs = union(*[_row(4, 2.54, box(0.5, 0.3, 5.5, 0, y, 2.0) + box(0.5, 0.7, 0.3, 0, y * 0.93, 1.75)) for y in (-3.81, 3.81)])
    return Part("TI OPT101P photodiode with amplifier", "SPX-E-108",
                [("Clear body", "clear", body - box(2.29, 2.29, 0.4, 0, 0, 0.6 - 0.7)), ("Photodiode 2.29 x 2.29", "violet", box(2.29, 2.29, 0.3)),
                 ("Leads", "steel", legs)], "U7", "TI OPT101 datasheet, DIP-8 9.53 x 6.52 mm", "datasheet")


@once
def led5(name, number, ref, color, source=""):
    """5 mm LED, z = 0 is the flange side, the lens points to -z."""
    body = cyl(2.5, 5.1, 0, 0, -5.1) + ball(2.5, 0, 0, -5.1)
    flange = cyl(2.9, 1.0) - box(1, 10, 3, 3.0, 0, -1)
    leads = union(*[box(0.5, 0.5, 6.0, x, 0, 1.0) for x in (-1.27, 1.27)])
    return Part(name, number, [("Lens", color, body + flange), ("Leads", "steel", leads)], ref, source or "5 mm round LED, T-1 3/4")


@once
def to220(name="IRLZ44N", ref="Q1-Q4"):
    tab = box(10.2, 1.3, 15.5, 0, 1.6, 4.0) - cyl_y(1.85, 5, 0, 0, 16.8)
    body = box(10.2, 4.4, 9.0, 0, 0, 4.0) - box(20, 1.31, 30, 0, 1.6, 0)
    legs = _row(3, 2.54, box(0.8, 0.5, 7.4, 0, -0.4, -3.0))
    return Part(name + " MOSFET", "SPX-E-109", [("Tab", "steel", tab), ("Body", "black", body), ("Leads", "steel", legs)], ref, "TO-220AB")


@once
def to92(name="2N3904", ref="Q5-Q8"):
    body = cyl(2.4, 4.8, 0, 0, 3.0) - box(10, 5, 10, 0, 3.7, 0)
    legs = _row(3, 2.54, box(0.45, 0.45, 6.0, 0, 0, -3.0))
    return Part(name + " transistor", "SPX-E-110", [("Body", "black", body), ("Leads", "steel", legs)], ref, "TO-92")


@once
def resistor(label="1/4 W resistor", number="SPX-E-111", span=10.16):
    body = cyl_x(1.15, 6.4, -3.2, 0, 1.4)
    bands = union(*[cyl_x(1.22, 0.7, x, 0, 1.4) for x in (-2.3, -1.0, 0.3, 1.9)])
    leads = segment((-span / 2, 0, 1.4), (-3.2, 0, 1.4), 0.3) + segment((3.2, 0, 1.4), (span / 2, 0, 1.4), 0.3)
    leads = leads + cyl(0.3, 4.4, -span / 2, 0, -3.0) + cyl(0.3, 4.4, span / 2, 0, -3.0)
    return Part(label, number, [("Body", "tan", body), ("Bands", "red", bands), ("Leads", "steel", leads)], "R", "Axial 6.4 x 2.3 mm, values in the wiring diagram")


@once
def ceramic(value="100 nF", number="SPX-E-112"):
    body = box(5.0, 2.5, 4.5, 0, 0, 2.0)
    legs = union(*[cyl(0.25, 5.0, x, 0, -3.0) for x in (-2.54, 2.54)])
    return Part("Ceramic capacitor " + value, number, [("Body", "amber", body), ("Leads", "steel", legs + segment((-2.54, 0, 2), (2.54, 0, 2), 0.25))], "C", "Radial, 5 mm pitch")


@once
def electrolytic(label, number, d, h, ref):
    can = cyl(d / 2, h, 0, 0, 0.3)
    stripe = cyl(d / 2 + 0.05, h - 1.5, 0, 0, 0.8) & box(d, d * 0.35, h, d / 2, 0, 0)
    legs = union(*[cyl(0.3, 3.4, x, 0, -3.0) for x in (-1.25, 1.25)])
    return Part(label, number, [("Can", "blue", can), ("Minus stripe", "white", stripe - can), ("Leads", "steel", legs)], ref, "Radial %.0f x %.0f mm" % (d, h))


@once
def trimmer():
    body = box(9.53, 4.83, 10.0, 0, 0, 0.3)
    screw = cyl(1.1, 1.5, 3.4, 0, 10.0) - box(3, 0.5, 2, 3.4, 0, 11.0)
    return Part("Trimmer 10 kOhm, 25 turns", "SPX-E-113", [("Body", "blue", body), ("Screw", "gold", screw), ("Leads", "steel", _row(3, 2.54, cyl(0.25, 3.4, 0, 0, -3.0)))],
                "RV1", "Bourns 3296W outline")


@once
def diode(label, number, d, length, span, ref):
    z = d / 2 + 0.2
    body = cyl_x(d / 2, length, -length / 2, 0, z)
    band = cyl_x(d / 2 + 0.05, 1.0, length / 2 - 1.6, 0, z)
    leads = segment((-span / 2, 0, z), (-length / 2, 0, z), 0.4) + segment((length / 2, 0, z), (span / 2, 0, z), 0.4)
    leads = leads + cyl(0.4, z + 3.0, -span / 2, 0, -3.0) + cyl(0.4, z + 3.0, span / 2, 0, -3.0)
    return Part(label, number, [("Body", "black", body - band), ("Cathode band", "white", band), ("Leads", "steel", leads)], ref, "Schottky, axial")


@once
def polyfuse():
    body = rbox(13.0, 3.2, 13.0, 1.0, 0, 0, 1.5)
    return Part("Resettable fuse 1.6 A hold", "SPX-E-114", [("Body", "yellow", body), ("Leads", "steel", union(cyl(0.4, 5, -2.55, 0, -3), cyl(0.4, 5, 2.55, 0, -3)))], "F1", "Radial PPTC, 5.1 mm pitch", "measure")


@once
def jst_xh(n):
    """JST XH top-entry header with the crimp housing plugged in."""
    a = 2.5 * (n - 1) + 4.9
    header = box(a, 5.75, 7.0) - box(a - 1.6, 4.2, 10, 0, 0, 1.0)
    plug = box(a - 1.9, 3.9, 8.6, 0, 0, 1.2)
    return Part("JST XH connector, %d pins" % n, "SPX-E-3%02d" % n,
                [("Header", "white", header), ("Plug", "white", plug), ("Tails", "steel", _row(n, 2.5, box(0.64, 0.64, 3.4, 0, 0, -3.4)))], "PCB", "2.50 mm pitch")


@once
def idc14():
    shell = box(25.4, 8.9, 9.0) - box(23.0, 6.6, 10, 0, 0, 2.0)
    plug = box(20.2, 6.0, 10.0, 0, 0, 2.2)
    pins = union(*[_row(7, 2.54, box(0.6, 0.6, 3.2, 0, y, -3.2)) for y in (-1.27, 1.27)])
    return Part("IDC box header 2 x 7 with plug", "SPX-E-314", [("Shell", "black", shell), ("Plug", "dark", plug), ("Tails", "gold", pins)], "PCB", "2.54 mm pitch")


@once
def buzzer():
    body = cyl(6.0, 9.5, 0, 0, 0.2) - cyl(1.2, 5, 0, 0, 7)
    return Part("Active buzzer 5 V", "SPX-E-115", [("Body", "black", body), ("Pins", "steel", union(cyl(0.3, 3.2, -3.8, 0, -3), cyl(0.3, 3.2, 3.8, 0, -3)))], "BZ", "12 x 9.5 mm")


# Panel parts
@once
def stop_button():
    """22 mm latching mushroom head with two NC blocks. z = 0 is the outer face of the panel (3 mm lid)."""
    head = cyl(20, 9, 0, 0, 22) + cyl(20, 5, 0, 0, 31, r2=13)
    neck = cyl(11, 18, 0, 0, 5)
    bezel = cyl(14.7, 5, 0, 0, 0.0)
    thread = cyl(11.0, 14, 0, 0, -14)
    collar = rbox(29.5, 46, 9, 3, 0, 0, -13) - cyl(11.0, 40, 0, 0, -20)
    blocks = union(*[box(13.5, 44, 32, x, 0, -45) for x in (-7.2, 7.2)])
    screws = union(*[cyl_y(1.9, 1.2, x, y, -36) for x in (-7.2, 7.2) for y in (-23.0, 21.8)])
    return Part("Emergency STOP, 2 NC", "SPX-M-201",
                [("Mushroom head", "red", head), ("Neck", "red", neck), ("Bezel", "steel", bezel), ("Threaded body", "dark", thread),
                 ("Fixing collar", "steel", collar), ("NC contact blocks", "dark", blocks), ("Terminal screws", "gold", screws)],
                "S1", "Schneider XB4BS8444 class: 47 x 40 x 82 mm, hole 22.5 mm; depth behind the panel assumed 48 mm", "measure")


@once
def rocker():
    """KCD11 rocker switch, z = 0 is the outer panel face, body goes to -z."""
    bezel = rbox(15.0, 10.5, 2.0, 0.8)
    key = box(11.0, 7.0, 3.6, 0, 0, 1.0).rotate((0, 6, 0))
    body = box(13.0, 8.5, 12.0, 0, 0, -12)
    tabs = union(*[box(0.8, 4.7, 8.0, x, 0, -20) for x in (-3.8, 3.8)])
    return Part("Power switch KCD11", "SPX-M-202", [("Bezel", "black", bezel), ("Key", "red", key), ("Body", "black", body), ("Terminals", "steel", tabs)],
                "SW1", "Panel hole 13.2 x 8.5 mm assumed", "measure")


@once
def usbc_inlet():
    """USB-C power inlet with two screw ears, z = 0 is the outer panel face."""
    flange = rbox(24.0, 9.0, 1.6, 2.0) - union(cyl(1.6, 5, -9, 0, -1), cyl(1.6, 5, 9, 0, -1)) - rbox(8.4, 2.7, 5, 1.3, 0, 0, -1)
    body = box(11.0, 6.0, 14.0, 0, 0, -14) - rbox(8.4, 2.7, 9, 1.3, 0, 0, -7)
    board = box(10.0, 1.2, 8.0, 0, -2.2, -22)
    return Part("USB-C 5 V power inlet", "SPX-M-203", [("Flange", "black", flange), ("Socket", "steel", body), ("CC resistor board", "pcb_green", board)],
                "J10", "Panel socket with 5.1 kOhm CC resistors, ears 18 mm apart assumed", "measure")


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
                "M1", "MinebeaMitsumi drawing: 27 dia x 67.1 mm, port 4.1 mm, 3 to 7 V", "datasheet")


@once
def valve():
    """KSV05A, x = 0 is the front face of the frame, the barb points to +x."""
    frame = box(20, 12, 10, -10, 0, -5) - box(17.6, 20, 7.6, -10, 0, -3.8)
    coil = cyl_x(4.3, 17.4, -18.7, 0, 0)
    barb = cyl_x(1.9, 5.5, 0, 0, 0) - cyl_x(0.75, 8, -1, 0, 0)
    vent = cyl_x(1.6, 1.2, -21.2, 0, 0) - cyl_x(0.7, 4, -22, 0, 0)
    return Part("Normally open valve KSV05A", "SPX-P-302", [("Frame", "steel", frame), ("Coil", "white", coil), ("Barb", "gold", barb), ("Vent", "gold", vent)],
                "V1", "Koge KSV05A: 3 V, 75 mA, 40 Ohm; outline 20 x 12 x 10 mm", "listing")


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


# Around the arm
@once
def forearm():
    body = cyl_x(45.0, 240, -140, 0, 0) + cyl_x(31.0, 90, -230, 0, 0, r2=45.0)
    return Part("Forearm dummy, radius 45 mm", "SPX-R-901", [("Forearm", "skin", body)], "", "Reference shape for the layout", kind="reference")


@once
def cuff():
    bladder = cyl_x(49.0, 50, 5, 0, 0) - cyl_x(46.2, 80, -10, 0, 0)
    sleeve = cyl_x(51.0, 60, 0, 0, 0) - cyl_x(45.0, 80, -10, 0, 0) - (cyl_x(49.0, 50, 5, 0, 0) - cyl_x(46.2, 80, -10, 0, 0))
    flap = (cyl_x(52.6, 56, 2, 0, 0) - cyl_x(51.0, 80, -10, 0, 0)) & box(80, 120, 60, 30, 0, 0)
    port = cyl(1.9, 14, 30, 0, 49)
    return Part("Forearm cuff, bladder 50 x 150 mm", "SPX-P-308", [("Bladder", "grey", bladder), ("Sleeve", "cuff", sleeve - cyl(2.0, 90, 30, 0, 40)), ("Velcro flap", "black", flap - cyl(2.0, 90, 30, 0, 40)), ("Hose stub", "white", port)],
                "CUFF", "Paediatric cuff, one tube", "measure", tag="soft")


@once
def strap():
    """20 mm strap around a 90 mm arm. The axis is x, the open side is up."""
    band = (cyl_x(46.8, 20, -10, 0, 0) - cyl_x(45.1, 40, -20, 0, 0)) - box(60, 41, 60, 0, 0, 20)
    return Part("Elastic strap 20 mm", "SPX-M-205", [("Strap", "black", band)], "MISC", "Velcro end", tag="soft")


@once
def foam_pad():
    return Part("Insulating foam 25 x 17 x 4 mm", "SPX-M-206", [("Foam", "foam", box(25, 17, 4))], "U10", "Known heat resistance between the two sensors", tag="soft")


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
def patch_pcb():
    b = rbox(58.0, 31.0, 0.8, 2.4)
    return Part("Patch rigid-flex PCB", "SPX-W-501", [("PCB", "pcb_green", b)], "PCB", "Polyimide, 4 layers", kind="printed")


@once
def lipo():
    cell = rbox(35.0, 30.0, 5.0, 1.0)
    return Part("LiPo 503035, 500 mAh", "SPX-W-502", [("Cell", "steel", cell), ("Tape", "yellow", box(3.0, 30.0, 5.2, 16.0, 0, -0.1))], "BAT", "5.0 x 30 x 35 mm", "standard")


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
    """20 x 20 aluminium profile along z."""
    core = box(20, 20, length)
    slots = union(*[box(6.2, 6.0, length + 2, 0, s * 10, -1) + box(6.0, 6.2, length + 2, s * 10, 0, -1) for s in (-1, 1)])
    return Part("Aluminium profile 2020, %d mm" % length, "SPX-C-6%02d" % (length // 10), [("Profile", "steel", core - slots - cyl(2.1, length + 2, 0, 0, -1))], "FRAME", "20 x 20 mm, slot 6")


@once
def panel(name, number, sx, sy, sz, color="petg_light", holes=None):
    s = box(sx, sy, sz)
    return Part(name, number, [("Panel", color, s - holes if holes is not None else s)], "FRAME", "3 mm aluminium", kind="printed")


@once
def raspberry_pi5():
    pcb = rbox(85, 56, 1.4, 3.0) - union(*[cyl(1.35, 5, x, y, -1) for x in (-39, 19) for y in (-24.5, 24.5)])
    ports = union(box(21.2, 16.0, 13.5, 34.5, -18.0, 1.4), box(17.5, 13.3, 15.5, 36.5, 2.0, 1.4), box(17.5, 13.3, 15.5, 36.5, 20.0, 1.4))
    small = box(9.0, 7.4, 3.2, -31.3, -25.0, 1.4) + box(7.6, 7.0, 3.0, -16.7, -25.0, 1.4) + box(7.6, 7.0, 3.0, -3.3, -25.0, 1.4)
    gpio = box(51, 5.0, 8.5, -10, 24.5, 1.4)
    cooler = union(box(56, 38, 2, -13, 0, 4.0), *[box(1.0, 38, 7, -38 + 5 * i, 0, 6.0) for i in range(11)])
    return Part("Raspberry Pi 5", "SPX-C-601", [("PCB", "pcb_green", pcb), ("USB and Ethernet", "steel", ports), ("USB-C and HDMI", "steel", small), ("GPIO header", "black", gpio), ("Active cooler", "grey", cooler)], "CPU", "85 x 56 mm")


@once
def pi_camera():
    pcb = box(38, 38, 1.4) - union(*[cyl(1.25, 5, sx * 15, sy * 15, -1) for sx in (-1, 1) for sy in (-1, 1)])
    mount = cyl(15.0, 11.0, 0, 0, 1.4) - cyl(12.7, 20, 0, 0, 3.0)
    return Part("Raspberry Pi Global Shutter Camera", "SPX-C-602", [("PCB", "pcb_black", pcb), ("CS mount", "steel", mount), ("IMX296", "violet", box(6.3, 6.3, 0.9, 0, 0, 1.4))], "CAM1", "38 x 38 mm")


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
    base = rbox(130, 48, 8, 2.0)
    motor = box(34, 42.3, 42.3, -46, 0, 8)
    ends = box(8, 46, 46, -24, 0, 8) + box(8, 46, 46, 58, 0, 8)
    rods = union(*[cyl_x(3, 78, -22, y, 18) for y in (-16, 16)]) + cyl_x(2.5, 78, -24, 0, 18)
    carriage = box(12, 44, 20, 0, 0, 9.5) - union(*[cyl_x(3.05, 100, -40, y, 18) for y in (-16, 16)]) - cyl_x(2.55, 100, -40, 0, 18)
    syringe = cyl_x(4.4, 44, 18, 0, 40) + cyl_x(1.2, 12, 62, 0, 40)
    return Part("Syringe pump, 1 ml", "SPX-C-607", [("Base", "petg", base), ("NEMA 17 motor", "dark", motor), ("End plates", "petg", ends - cyl_x(4.5, 40, 40, 0, 40)), ("Rods and lead screw", "steel", rods), ("Carriage", "petg", carriage), ("Syringe", "clear", syringe)],
                "FLOW", "Open-source design, simplified", "measure", kind="printed")


@once
def peltier():
    return Part("Peltier element 20 x 20 mm", "SPX-C-608", [("Ceramics", "white", box(20, 20, 0.8) + box(20, 20, 0.8, 0, 0, 3.0)), ("Pellets", "dark", box(18, 18, 2.2, 0, 0, 0.8))], "TEC", "20 x 20 x 3.8 mm")


@once
def drv8871():
    return Part("DRV8871 motor driver board", "SPX-C-609", [("PCB", "pcb_black", box(24.4, 19.4, 1.6)), ("DRV8871", "black", box(5, 4, 1.6, 2, 0, 1.6)), ("Terminals", "blue", box(7, 7, 8.5, -7, 5, 1.6) + box(7, 7, 8.5, -7, -5, 1.6))], "TEC", "Peltier H-bridge", "measure")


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
