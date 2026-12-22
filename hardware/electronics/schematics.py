"""Drawings of the bench rig circuit, all made from circuit.py.

    python hardware/electronics/schematics.py

writes next to this file:
    schematic.pdf, schematic_*.png    circuit diagram, five sheets
    wiring_diagram.pdf/.svg/.png      which wire goes from where to where
    wiring_table.csv                  the same as a list, one line per wire
    seprx_bench.sch                   circuit diagram for Fusion (File > Open, EAGLE format)
"""
from __future__ import annotations

import csv
import pathlib
import re
import sys
from xml.sax.saxutils import quoteattr

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import circuit as ct  # noqa: E402

plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "svg.fonttype": "none", "svg.hashsalt": "seprx", "pdf.fonttype": 42})
W, H = 126.0, 86.0
INK, WIRE, LABEL = "#1c1c1c", "#1b5e20", "#0b3d91"
PT = 16.54 * 72 / W


def _text(ax, x, y, s, size, ha="center", va="center", color=INK, rot=0, bold=False):
    ax.text(x, y, s, fontsize=size * PT * 1.25, ha=ha, va=va, color=color, rotation=rot, fontweight="bold" if bold else "normal")


def _art(ax, art, x, y, rot):
    for a in art:
        kind, d = a[0], a[1:]
        if kind == "line":
            p, q = ct.place(d[:2], x, y, rot), ct.place(d[2:4], x, y, rot)
            ax.plot([p[0], q[0]], [p[1], q[1]], color=INK, lw=0.9, solid_capstyle="round")
        elif kind == "rect":
            p, q = ct.place(d[:2], x, y, rot), ct.place(d[2:4], x, y, rot)
            ax.add_patch(Rectangle((min(p[0], q[0]), min(p[1], q[1])), abs(p[0] - q[0]), abs(p[1] - q[1]), fc="white", ec=INK, lw=1.0, zorder=1.5))
        elif kind == "circle":
            ax.add_patch(Circle(ct.place(d[:2], x, y, rot), d[2], fc="none", ec=INK, lw=0.8))
        elif kind == "poly":
            ax.add_patch(Polygon([ct.place(p, x, y, rot) for p in d[0]], closed=True, fc=INK, ec=INK, lw=0.6, zorder=2.5))
        elif kind == "text":
            p = ct.place(d[:2], x, y, rot)
            _text(ax, p[0], p[1], d[2], d[3], ha=d[4] if len(d) > 4 else "center")


def _inside(title):
    """The title in the middle of a sentence; abbreviations keep their capitals."""
    return title if title[1].isupper() else title[0].lower() + title[1:]


def _caption(ref, gate, x, y, rot, side):
    """Positions of the name and the value: list of (x, y, text, alignment)."""
    part, sym = ct.PARTS[ref], ct.PARTS[ref].gates[gate]
    terminal = sym.value is None
    label = "%s.%s" % (ref, gate) if terminal else ref + (gate if gate and gate != "P" else "")
    if terminal:
        return [(x, y + 0.75, label, "center")] if abs(side) < 2 else [(x + 0.35 * side, y, label, "left" if side > 0 else "right")]
    if rot in (90, 270) and abs(sym.name[0]) < 0.5:
        dx = 1.3 * side
        return [(x + dx, y + 0.45, label, "left" if side > 0 else "right"), (x + dx, y - 0.45, part.value, "left" if side > 0 else "right")]
    ha = "left" if sym.name[0] > 1 else "right" if sym.name[0] < -0.5 else "center"
    return [(x + sym.name[0], y + sym.name[1], label, ha), (x + sym.value[0], y + sym.value[1], part.value, ha)]


def draw_sheet(sheet, number, total):
    fig = plt.figure(figsize=(16.54, 11.69))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, W)
    ax.set_ylim(0, W * 11.69 / 16.54)
    ax.axis("off")
    ax.add_patch(Rectangle((1.5, 1.5), W - 3, H, fc="none", ec=INK, lw=1.0))
    segs, tags, open_pins, dots, _ = ct.layout(sheet)
    for _, a, b in segs:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=WIRE, lw=1.1, solid_capstyle="round", zorder=1.2)
    for p in dots:
        ax.add_patch(Circle(p, 0.22, fc=WIRE, ec=WIRE, zorder=2))
    for ref, gate, x, y, rot, side in sheet.items:
        _art(ax, ct.PARTS[ref].gates[gate].art, x, y, rot)
        for k, (tx, ty, s, ha) in enumerate(_caption(ref, gate, x, y, rot, side)):
            _text(ax, tx, ty, s, 0.62 if k == 0 else 0.58, ha=ha, bold=k == 0, color=INK if k == 0 else "#444444")
    for x, y in open_pins:
        for s in (-1, 1):
            ax.plot([x - 0.25, x + 0.25], [y - 0.25 * s, y + 0.25 * s], color="#777777", lw=0.9)
    for net, x, y, dx, dy in tags:
        if net == "GND" and dy < 0:
            for k, w in enumerate((0.8, 0.5, 0.2)):
                ax.plot([x - w, x + w], [y - 0.28 * k, y - 0.28 * k], color=INK, lw=1.1)
        elif net in ("+5V", "+3V3") and dy > 0:
            ax.plot([x - 0.7, x + 0.7], [y, y], color="#b3261e", lw=1.4)
            _text(ax, x, y + 0.65, net, 0.6, color="#b3261e", bold=True)
        else:
            color = "#b3261e" if net in ("+5V", "+3V3") else INK if net == "GND" else LABEL
            if dx:
                _text(ax, x + 0.3 * dx, y, net, 0.6, ha="left" if dx > 0 else "right", color=color, bold=True)
            else:
                _text(ax, x, y + 0.3 * dy, net, 0.6, va="bottom" if dy > 0 else "top", rot=90, color=color, bold=True)
    for k, note in enumerate(sheet.notes):
        _text(ax, 4, 13.2 - 2.0 * k, "%d. %s" % (k + 1, note), 0.66, ha="left")
    ax.add_patch(Rectangle((W - 44, 1.5), 42.5, 7, fc="white", ec=INK, lw=1.0))
    _text(ax, W - 43, 6.6, "SepRx bench rig, " + _inside(sheet.title), 0.68, ha="left", bold=True)
    _text(ax, W - 43, 4.6, "Same label means same wire on every sheet", 0.6, ha="left")
    _text(ax, W - 43, 2.8, "Sheet %d of %d. Research prototype, not a medical device" % (number, total), 0.6, ha="left")
    return fig


# Wiring diagram

COLOR = {"red": "#d32f2f", "black": "#212121", "orange": "#ef6c00", "yellow": "#e0b400", "green": "#2e7d32", "blue": "#1565c0", "violet": "#7b1fa2",
         "grey": "#8a8a8a", "brown": "#6d4c41", "white": "#b9c0c7"}
WIRE_COLOR = {"+5V": "red", "5V_SW": "red", "GND": "black", "+3V3": "orange", "I2C_SDA": "blue", "I2C_SCL": "yellow", "SPI_SCLK": "yellow", "SPI_MOSI": "green",
              "SPI_MISO": "blue", "ADC_DRDY": "violet", "ADC_CS": "white", "PD1": "green", "PD2": "white", "LED760_K": "brown", "LED850_K": "violet",
              "ECG_ADC": "green", "LED1_A": "green", "LED2_A": "yellow", "LED3_A": "brown", "PUMP_D": "brown", "VALVE_P": "violet", "VALVE_D": "grey",
              "STOP_1": "white", "WIN_RESET": "yellow", "STOP_SENSE": "green"}

# cable: connector, title of the far side, parts that hang on it, wire length
CABLES = [
    ("J4", "U6  ADS1256 converter, digital side", ("U6",), "120 mm"), ("J5", "U6  ADS1256 converter, analog side", ("U6",), "100 mm, shielded"),
    ("J3", "Optode head and temperature pod", ("D1", "D2", "U7A", "U7B", "U8", "U10A", "U10B"), "300 mm, shielded"),
    ("J6", "U9  AD8232 ECG module", ("U9",), "80 mm"), ("J7", "Lamps in the lid", ("LED1", "LED2", "LED3"), "150 mm"),
    ("J8", "Power inlet J10 and switch SW1", ("SW1", "J10"), "80 mm"), ("J9", "M1  air pump MAP-AM-265", ("M1",), "120 mm"),
    ("J11", "V1  valve KSV05A, open at rest", ("V1",), "100 mm"), ("J12", "S1  STOP button, two NC contacts", ("S1",), "120 mm")]


def pin_name(ref, num):
    for g in ct.PARTS[ref].gates.values():
        if num in g.pins:
            name = g.pins[num][4]
            return name if name and name not in "+-" else num
    raise KeyError((ref, num))


def far_ends(connector, num, parts):
    """Pins of the listed parts that are on the same net as the connector pin."""
    net = ct.PARTS[connector].nets[num]
    out = []
    for ref in parts:
        hits = [n for n, x in ct.PARTS[ref].nets.items() if x == net]
        if ref == "U6":
            digital = connector == "J4"
            hits = [n for n in hits if (int(n) <= 8) == digital]
        out += [(ref, n) for n in hits]
    return net, out


def _describe(ends):
    words = {"A": "anode", "K": "cathode"}
    seen = {}
    for ref, num in ends:
        name = pin_name(ref, num)
        seen.setdefault(ref, []).append(words.get(num, name) if ref[0] in "DL" else name if ref[0] == "U" and not ref.startswith("U7") else num)
    plain = lambda ref: "pin " if ref[0] not in "DLU" or ref.startswith("U7") else ""  # noqa: E731
    return ",  ".join("%s %s%s" % (ref, plain(ref), " + ".join(v)) for ref, v in seen.items())


def wiring_rows():
    rows = []
    for conn, title, parts, length in CABLES:
        for num in ct.PARTS[conn].nets:
            net, ends = far_ends(conn, num, parts)
            if conn == "J3" and num == "10":
                rows.append((conn, num, net, "white", "cable shield, connect at J3 only", length, title))
                continue
            if conn == "J7" and num == "5":
                rows.append((conn, num, net, "", "spare", length, title))
                continue
            rows.append((conn, num, net, WIRE_COLOR[net], _describe(ends), length, title))
    return rows


def write_table(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["connector", "pin", "signal", "wire colour", "goes to", "length", "cable"])
        for r in wiring_rows():
            w.writerow(r)
        for num, net in ct.RIBBON.items():
            w.writerow(["J1", num, net, "ribbon", "J2 %d" % num, "60 mm", "Ribbon between the two boards"])
        for a, b, net, color in (("J10 1", "SW1 1", "VBUS", "red"),):
            w.writerow([a.split()[0], a.split()[1], net, color, b, "40 mm", "Inlet to switch"])


def draw_wiring():
    w, h, pitch = 218.0, 170.0, 2.6
    fig = plt.figure(figsize=(23.39, 23.39 * h / w))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    k = 23.39 * 72 / w

    def text(x, y, s, size=1.35, ha="left", color=INK, bold=False, va="center"):
        ax.text(x, y, s, fontsize=size * k * 0.92, ha=ha, va=va, color=color, fontweight="bold" if bold else "normal")

    def box(x, y, bw, bh, fc="white", ec=INK, lw=1.4, zorder=1.5):
        ax.add_patch(Rectangle((x, y), bw, bh, fc=fc, ec=ec, lw=lw, zorder=zorder))

    def cable(y, x1, x2, color):
        if color == "white":
            ax.plot([x1, x2], [y, y], color="#555555", lw=4.2, solid_capstyle="butt", zorder=1)
            ax.plot([x1, x2], [y, y], color="white", lw=2.6, solid_capstyle="butt", zorder=1.1)
        else:
            ax.plot([x1, x2], [y, y], color=COLOR[color], lw=3.6, solid_capstyle="butt", zorder=1)

    text(4, h - 5, "SepRx bench rig: complete wiring diagram", 2.6, bold=True)
    text(4, h - 9.2, "Numbers are connector pins. Every wire keeps its colour from end to end. Build and test the safety board first, without a person.", 1.4)
    xl, xm1, xm2, xs1, xs2, xr = 48, 70, 100, 120, 150, 172
    top, bottom = h - 15, 49
    box(xm1, bottom, xm2 - xm1, top - bottom, "#eaf4ec")
    box(xs1, bottom, xs2 - xs1, top - bottom, "#fdf0e6")
    text((xm1 + xm2) / 2, top - 2.6, "MAIN BOARD", 1.7, "center", bold=True)
    text((xm1 + xm2) / 2, top - 5.0, "U1, U11, Q6 to Q8, D5, BZ1", 1.15, "center")
    text((xs1 + xs2) / 2, top - 2.6, "SAFETY BOARD", 1.7, "center", bold=True)
    text((xs1 + xs2) / 2, top - 5.0, "U2 to U5, Q1 to Q5, RV1, F1, D3, D4, D6", 1.15, "center")

    gpio = {net: "GPIO%d" % n for n, net in ct.GPIO.items()}
    rows = wiring_rows()
    for side, conns, y in ((-1, ("J4", "J5", "J3", "J6", "J7"), top - 9.5), (1, ("J8", "J9", "J11", "J12"), top - 9.5)):
        for conn in conns:
            mine = [r for r in rows if r[0] == conn]
            n, title, length = len(mine), mine[0][6], mine[0][5]
            y1 = y - (n - 1) * pitch
            if side < 0:
                box(4, y1 - 1.5, xl - 4, (n - 1) * pitch + 5.6, "#f3f6fb")
                text(5.2, y + 2.5, title, 1.4, bold=True)
                box(xm1 - 0.8, y1 - 1.2, 3.8, (n - 1) * pitch + 2.4, "white")
                text(xm1 + 1.1, y + 2.2, conn, 1.35, "center", bold=True)
                text(59, y + 2.2, length, 1.1, "center", "#555555")
            else:
                box(xr, y1 - 1.5, w - 4 - xr, (n - 1) * pitch + 5.6, "#f3f6fb")
                text(xr + 1.2, y + 2.5, title, 1.4, bold=True)
                box(xs2 - 3.0, y1 - 1.2, 3.8, (n - 1) * pitch + 2.4, "white")
                text(xs2 - 1.1, y + 2.2, conn, 1.35, "center", bold=True)
                text(161, y + 2.2, length, 1.1, "center", "#555555")
            for i, (_, num, net, color, goal, _, _) in enumerate(mine):
                yy = y - i * pitch
                x1, x2 = (xl, xm1 - 0.8) if side < 0 else (xs2 + 0.8, xr)
                if color:
                    cable(yy, x1, x2, color)
                signal = net + ("  " + gpio[net] if net in gpio else "")
                if side < 0:
                    text(xl - 1.2, yy, goal, 1.2, "right")
                    text(xm1 + 1.1, yy, num, 1.2, "center", bold=True)
                    text(xm1 + 4.0, yy, signal, 1.2, color=LABEL)
                else:
                    text(xr + 1.2, yy, goal, 1.2)
                    text(xs2 - 1.1, yy, num, 1.2, "center", bold=True)
                    text(xs2 - 4.0, yy, signal, 1.2, "right", LABEL)
            y = y1 - 8.2
        if side > 0:
            y_right = y

    y = top - 40
    box(xm2 - 3.0, y - 13 * pitch - 1.2, 3.8, 13 * pitch + 2.4, "white")
    box(xs1 - 0.8, y - 13 * pitch - 1.2, 3.8, 13 * pitch + 2.4, "white")
    text(xm2 - 1.1, y + 2.4, "J1", 1.35, "center", bold=True)
    text(xs1 + 1.1, y + 2.4, "J2", 1.35, "center", bold=True)
    text((xm2 + xs1) / 2, y + 4.6, "ribbon, 60 mm", 1.1, "center", "#555555")
    for i, (num, net) in enumerate(ct.RIBBON.items()):
        yy = y - i * pitch
        cable(yy, xm2 + 0.8, xs1 - 0.8, "red" if i == 0 else "grey")
        text(xm2 - 1.1, yy, str(num), 1.2, "center", bold=True)
        text(xs1 + 1.1, yy, str(num), 1.2, "center", bold=True)
        text((xm2 + xs1) / 2, yy + 0.98, net, 0.95, "center", LABEL)

    # power bank and J10 to SW1
    box(xr, y_right - 14.6, w - 4 - xr, 15.6, "#fff8e1")
    text(xr + 1.2, y_right - 1.4, "Power path", 1.4, bold=True)
    for i, line in enumerate(("Power bank 5 V 2 A, USB-C cable to J10", "J10 1 (VBUS), red wire to SW1 1", "SW1 2 to J8 1, then F1 1.6 A, then +5V", "+5V through D5 to the 5V pin of U1", "3.3 V comes from the regulator of U1")):
        text(xr + 1.2, y_right - 4.0 - 2.1 * i, line, 1.2)

    # air
    box(4, 4, w - 8, 41, "#f7fbff")
    text(5.5, 42.4, "Air connections (silicone tube, 3 mm inside)", 1.6, bold=True)
    air = "#4a90b8"

    def node(x, y0, bw, s, sub=""):
        box(x - bw / 2, y0 - 3.2, bw, 6.4, "white", air, 1.8, 2.5)
        text(x, y0 + (0.9 if sub else 0), s, 1.3, "center", bold=True)
        if sub:
            text(x, y0 - 1.4, sub, 1.05, "center")

    def tube(*pts):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=air, lw=5, solid_joinstyle="round", zorder=2)

    y0 = 30
    tube((20, y0), (200, y0)), tube((48, y0), (48, 14)), tube((78, y0), (78, 14)), tube((164, y0), (164, 14))
    tube((109, y0), (109, 20)), tube((101, 14), (101, 20), (122, 20), (122, 14))
    node(18, y0, 24, "M1 pump", "at least 400 mmHg")
    node(48, 12, 26, "V2 relief valve", "opens at about 300 mmHg")
    node(78, 12, 26, "V1 valve", "open without current")
    node(101, 12, 15, "U2 MPRLS", "control"), node(122, 12, 21, "U3 XGZP6847A", "independent, safety")
    node(138, y0, 20, "Luer port", "right wall of the box")
    node(164, 12, 24, "Reference gauge", "0 to 300 mmHg")
    node(198, y0, 28, "Cuff on the forearm", "20 mm above the optode")
    for x, yy, s in ((48, y0, "T3"), (78, y0, "T1"), (109, y0, "T2"), (109, 20, "T4"), (164, y0, "T5")):
        ax.add_patch(Circle((x, yy), 1.3, fc="white", ec=air, lw=2, zorder=3))
        text(x + (0 if yy == y0 else 1.2), yy + 2.6, s, 1.2, "center" if yy == y0 else "left", bold=True)
    return fig


# EAGLE file

MM = 2.54
ROT = {0: None, 90: "R90", 180: "R180", 270: "R270"}
LAYERS = ((91, "Nets", 2), (92, "Busses", 1), (93, "Pins", 2), (94, "Symbols", 4), (95, "Names", 7), (96, "Values", 7), (97, "Info", 7), (98, "Guide", 6))


def _tag(element, **attrs):
    return "<%s %s/>" % (element, " ".join("%s=%s" % (k, quoteattr(str(v))) for k, v in attrs.items() if v is not None))


def _mm(v):
    return ("%.4f" % (v * MM)).rstrip("0").rstrip(".")


def _pin_id(num, name):
    return (re.sub(r"\s+", "_", name) + "@" + num) if name else num


def _symbol(name, sym):
    out = ['<symbol name="%s">' % name]
    for a in sym.art:
        kind, d = a[0], a[1:]
        if kind == "line":
            out.append(_tag("wire", x1=_mm(d[0]), y1=_mm(d[1]), x2=_mm(d[2]), y2=_mm(d[3]), width="0.1524", layer=94))
        elif kind == "rect":
            c = [(d[0], d[1]), (d[2], d[1]), (d[2], d[3]), (d[0], d[3])]
            out += [_tag("wire", x1=_mm(p[0]), y1=_mm(p[1]), x2=_mm(q[0]), y2=_mm(q[1]), width="0.254", layer=94) for p, q in zip(c, c[1:] + c[:1])]
        elif kind == "circle":
            out.append(_tag("circle", x=_mm(d[0]), y=_mm(d[1]), radius=_mm(d[2]), width="0.1524", layer=94))
        elif kind == "poly":
            out.append('<polygon width="0.1524" layer="94">' + "".join(_tag("vertex", x=_mm(p[0]), y=_mm(p[1])) for p in d[0]) + "</polygon>")
        elif kind == "text":
            align = {"left": "center-left", "right": "center-right"}.get(d[4] if len(d) > 4 else "", "center")
            out.append("<text x=\"%s\" y=\"%s\" size=\"%s\" layer=\"94\" align=\"%s\">%s</text>" % (_mm(d[0]), _mm(d[1]), _mm(d[3] * 0.85), align, d[2]) if d[2] else "")
    for num, (x, y, _, _, name_) in sym.pins.items():
        out.append(_tag("pin", name=_pin_id(num, name_), x=_mm(x), y=_mm(y), visible="off", length="point", direction="pas"))
    out.append(_tag("text", x="0", y="0", size="1.27", layer=95)[:-2] + ">&gt;NAME</text>")
    out.append(_tag("text", x="0", y="-1.27", size="1.27", layer=96)[:-2] + ">&gt;VALUE</text>")
    out.append("</symbol>")
    return "\n".join(o for o in out if o)


def write_eagle(path):
    symbols, devices, used = {}, {}, set()

    def unique(base):
        base = re.sub(r"[^A-Z0-9_-]+", "-", base.upper()).strip("-")
        name, n = base, 1
        while name in used:
            n += 1
            name = "%s-%d" % (base, n)
        used.add(name)
        return name

    device_of = {}
    for ref, part in ct.PARTS.items():
        gates = tuple((g or "G$1", repr((s.art, sorted(s.pins.items())))) for g, s in part.gates.items())
        if gates not in devices:
            generic = re.match(r"[A-Z]+", ref).group()
            base = generic if generic in ("R", "C", "F", "D", "LED") else part.value.split(",")[0]
            names = []
            for (g, key), s in zip(gates, part.gates.values()):
                if key not in symbols:
                    symbols[key] = (unique(base if len(gates) == 1 else base + "-" + g), s)
                names.append((g, symbols[key][0]))
            devices[gates] = (unique("DEV-" + base), generic, names)
        device_of[ref] = devices[gates][0]
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<!DOCTYPE eagle SYSTEM "eagle.dtd">', '<eagle version="7.7.0">', "<drawing>", "<settings>",
           '<setting alwaysvectorfont="no"/>', '<setting verticaltext="up"/>', "</settings>",
           '<grid distance="0.1" unitdist="inch" unit="inch" style="lines" multiple="1" display="no" altdistance="0.01" altunitdist="inch" altunit="inch"/>', "<layers>"]
    out += [_tag("layer", number=n, name=name, color=color, fill=1, visible="yes", active="yes") for n, name, color in LAYERS]
    out += ["</layers>", '<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">', "<libraries>", '<library name="seprx">',
            "<description>Symbols of the SepRx bench rig. Without footprints: the rig is built on perfboard.</description>", "<packages>", "</packages>", "<symbols>"]
    out += [_symbol(name, s) for name, s in symbols.values()]
    out += ["</symbols>", "<devicesets>"]
    for name, prefix, gates in devices.values():
        out.append('<deviceset name="%s" prefix="%s" uservalue="yes">' % (name, prefix))
        out.append("<gates>" + "".join(_tag("gate", name=g, symbol=s, x=_mm(12 * i), y="0") for i, (g, s) in enumerate(gates)) + "</gates>")
        out.append('<devices><device name=""><technologies><technology name=""/></technologies></device></devices>')
        out.append("</deviceset>")
    out += ["</devicesets>", "</library>", "</libraries>", "<attributes>", "</attributes>", "<variantdefs>", "</variantdefs>", "<classes>",
            '<class number="0" name="default" width="0" drill="0">', "</class>", "</classes>", "<parts>"]
    out += [_tag("part", name=ref, library="seprx", deviceset=device_of[ref], device="", value=p.value) for ref, p in ct.PARTS.items()]
    out += ["</parts>", "<sheets>"]
    for sheet in ct.sheets():
        segs, tags, _, dots, pins = ct.layout(sheet)
        out += ["<sheet>", "<description>%s</description>" % sheet.title, "<plain>"]
        c = [(1.5, 1.5), (W - 1.5, 1.5), (W - 1.5, H + 1.5), (1.5, H + 1.5)]
        out += [_tag("wire", x1=_mm(p[0]), y1=_mm(p[1]), x2=_mm(q[0]), y2=_mm(q[1]), width="0.254", layer=94) for p, q in zip(c, c[1:] + c[:1])]
        out.append('<text x="%s" y="%s" size="2.54" layer="94">SepRx bench rig, %s</text>' % (_mm(4), _mm(15.5), _inside(sheet.title)))
        out += ['<text x="%s" y="%s" size="1.778" layer="94">%d. %s</text>' % (_mm(4), _mm(12.8 - 2 * i), i + 1, n) for i, n in enumerate(sheet.notes)]
        out += ["</plain>", "<instances>"]
        for ref, gate, x, y, rot, side in sheet.items:
            out.append(_tag("instance", part=ref, gate=gate or "G$1", x=_mm(x), y=_mm(y), smashed="yes", rot=ROT[rot])[:-2] + ">")
            lines = _caption(ref, gate, x, y, rot, side)
            for (tx, ty, shown, ha), attr, layer in zip(lines, ("NAME", "VALUE"), (95, 96)):
                shift = 0 if ha != "center" else -0.2 * len(shown)          # texts start at the lower left corner, R180 at the right
                out.append(_tag("attribute", name=attr, x=_mm(tx + shift), y=_mm(ty + (0.27 if ha == "right" else -0.27)), size="1.4", layer=layer,
                                rot="R180" if ha == "right" else None))
            out.append("</instance>")
        out += ["</instances>", "<busses>", "</busses>", "<nets>"]
        groups = {}
        for g in ct.clusters(segs):
            groups.setdefault(g[0][0], []).append(g)
        for net, parts in sorted(groups.items()):
            out.append('<net name=%s class="0">' % quoteattr(net))
            for g in parts:
                pts = {p for _, a, b in g for p in (a, b)}
                out.append("<segment>")
                out += [_tag("pinref", part=ref, gate=gate or "G$1", pin=_pin_id(num, ct.PARTS[ref].gates[gate].pins[num][4])) for ref, gate, num, _, at in pins if at in pts]
                out += [_tag("wire", x1=_mm(a[0]), y1=_mm(a[1]), x2=_mm(b[0]), y2=_mm(b[1]), width="0.1524", layer=91) for _, a, b in g]
                out += [_tag("junction", x=_mm(p[0]), y=_mm(p[1])) for p in dots if p in pts]
                out += [_tag("label", x=_mm(x), y=_mm(y), size="1.4", layer=95, rot={(1, 0): None, (-1, 0): "R180", (0, 1): "R90", (0, -1): "R270"}[(round(dx), round(dy))])
                        for _, x, y, dx, dy in tags if (x, y) in pts]
                out.append("</segment>")
            out.append("</net>")
        out += ["</nets>", "</sheet>"]
    out += ["</sheets>", "</schematic>", "</drawing>", "</eagle>", ""]
    path.write_text("\n".join(out), encoding="utf-8", newline="\n")


def main():
    problems = ct.check()
    if problems:
        sys.exit("\n".join(problems))
    sheets = ct.sheets()
    with PdfPages(OUT / "schematic.pdf", metadata={"Title": "SepRx bench rig, schematic", "CreationDate": None}) as pdf:
        for i, s in enumerate(sheets):
            fig = draw_sheet(s, i + 1, len(sheets))
            pdf.savefig(fig)
            fig.savefig(OUT / ("schematic_%s.png" % s.key), dpi=130)
            plt.close(fig)
    fig = draw_wiring()
    fig.savefig(OUT / "wiring_diagram.pdf", metadata={"CreationDate": None})
    fig.savefig(OUT / "wiring_diagram.svg", metadata={"Date": None})
    fig.savefig(OUT / "wiring_diagram.png", dpi=110)
    plt.close(fig)
    write_table(OUT / "wiring_table.csv")
    write_eagle(OUT / "seprx_bench.sch")
    print("%d parts, %d nets, %d sheets" % (len(ct.PARTS), len(ct.nets()), len(sheets)))


if __name__ == "__main__":
    main()
