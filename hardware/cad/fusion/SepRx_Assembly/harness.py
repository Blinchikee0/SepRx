"""Cables of the bench rig, wire by wire.

Ends and colours come from hardware/electronics/cables.py, so every wire of the wiring table exists here once and touches
the two pins that the circuit gives it. Only the way through the box is written down in this file: a cable is a row of
points in the middle of the bundle, and every wire keeps its place beside that line.
"""
import math

import cables
import components as c
import csg

GAUGE = 0.5                         # radius of a wire with its insulation


def _add(a, b, k=1.0):
    return tuple(p + k * q for p, q in zip(a, b))


def _unit(v):
    n = math.sqrt(sum(t * t for t in v))
    return tuple(t / n for t in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def flat(n, pitch=1.3):
    """Wires side by side. The first one is on the right when you look along the cable."""
    return [(((n - 1) / 2 - k) * pitch, 0.0) for k in range(n)]


def round_bundle(n, r=GAUGE):
    if n == 1:
        return [(0.0, 0.0)]
    outer = n - 1 if n > 5 else n
    big = 1.06 * r / math.sin(math.pi / outer)
    ring = [(big * math.cos(2 * math.pi * k / outer), big * math.sin(2 * math.pi * k / outer)) for k in range(outer)]
    return ring + [(0.0, 0.0)] * (n - outer)


def beside(points, offset):
    """The line that runs beside a polyline at a constant offset (right, up), without twisting."""
    out, side = [], None
    for k, q in enumerate(points):
        a, b = points[max(k - 1, 0)], points[min(k + 1, len(points) - 1)]
        d = _unit(_add(b, a, -1))
        if side is None:
            side = _unit(_cross(d, (0, 0, 1))) if abs(d[2]) < 0.99 else (1.0, 0.0, 0.0)
        side = _unit(_add(side, d, -sum(p * t for p, t in zip(side, d))))
        out.append(_add(_add(q, side, offset[0]), _cross(side, d), offset[1]))
    return out


class Harness:
    def __init__(self, item_class, placed):
        self.Item, self.placed, self.items, self.count = item_class, placed, [], 0

    def add(self, title, net, color, points, links, r=GAUGE, des=""):
        self.count += 1
        part = c.Part(title, "SPX-H-71-%03d" % self.count, [(net, color, csg.chain(points, r))], "MISC", "%.0f mm" % length(points), kind="wire", tag="soft")
        part.points = points
        self.items.append(self.Item(part, des or "W-" + net, links=links))

    def wire(self, a, b, net, color, middle=(), leave=4.0, arrive=4.0, bend=2.5, r=GAUGE, core=None):
        """One wire between two pins. `core` is a finished piece of line in the middle that is not rounded again."""
        (ref1, pin1), (ref2, pin2) = a, b
        start, end = self.placed[ref1], self.placed[ref2]
        p, q = start.pin(pin1), end.pin(pin2)
        p1, q1 = _add(p, start.way(pin1), leave), _add(q, end.way(pin2), arrive)
        if core:
            head, tail = csg.rounded([p, p1, *core[:2]], bend, 3), csg.rounded([*core[-2:], q1, q], bend, 3)
            points = head[:-1] + core[1:-1] + tail[1:] if len(core) > 2 else head[:-1] + tail[1:]
        else:
            points = csg.rounded([p, p1, *middle, q1, q], bend, 3)
        self.add("Wire %s, %s.%s to %s.%s" % (net, ref1, pin1, ref2, pin2), net, color, points, [(a, b)], r)

    def cable(self, connector, trunk, places, bend=8.0, first=None, leave=4.0, arrive=4.0, r=GAUGE, sheath=None):
        """All wires of a connector. `first` picks the pin at the far end when a wire serves several."""
        line = csg.rounded(trunk, bend, 3) if len(trunk) > 2 else [tuple(map(float, t)) for t in trunk]
        todo = [w for w in cables.wires(connector) if w.ends]
        for w, place in zip(todo, places):
            goal = (first or {}).get(w.pin, w.ends[0])
            if goal not in w.ends:
                raise ValueError("%s.%s does not go to %s.%s" % (connector, w.pin, *goal))
            self.wire((connector, w.pin), goal, w.net, w.color, leave=leave, arrive=arrive, r=r, core=beside(line, place))
        if sheath:
            name, outer, inner = sheath
            tube = csg.chain(line, outer) - csg.chain(line, inner)
            self.items.append(self.Item(c.Part(name, "SPX-H-70-%s" % connector, [("Sheath", "dark", tube)], "MISC", "Shielded cable", tag="soft"), "Cable " + connector))
        return line


def bench(item_class, placed, optode, pod):
    """All wires of the rig. `optode` and `pod` turn a position in the sensor head and in the temperature pod into one of the assembly."""
    h = Harness(item_class, placed)

    # inside the box
    h.cable("J4", [(-50, -9, 30), (-64, -28, 32), (-73, -46, 32)], flat(8))
    h.cable("J5", [(-19, -8, 28), (-24, -22, 31), (-33, -32, 32)], round_bundle(3), sheath=("Shielded cable J5 to U6", 2.0, 1.5))
    h.cable("J6", [(-42, 9, 29), (-34, 8, 29.5), (-10, 7, 29), (-1, -8, 25), (3, -32, 21)], flat(3)[::-1])
    h.cable("J7", [(-76, 5, 50), (-76, -38, 55)], flat(4)[::-1], first={"1": ("LED1", "K")}, arrive=3.0)
    for a, b in (("LED1", "LED2"), ("LED2", "LED3")):
        p, q = placed[a].pin("K"), placed[b].pin("K")
        h.wire((a, "K"), (b, "K"), "GND", "black", [(p[0] + 2, p[1] - 5, p[2] - 4), (q[0] - 2, q[1] - 5, q[2] - 4)], 1.5, 1.5, 1.5)
    x1, x2, x3 = placed["J8"].pin("1")[0], placed["J8"].pin("2")[0], placed["J10"].pin("7")[0]
    sw1, sw2 = placed["SW1"].pin("1"), placed["SW1"].pin("2")
    y8, y7 = placed["J10"].pin("8")[1], placed["J10"].pin("7")[1]
    h.wire(("J8", "1"), ("SW1", "2"), "5V_SW", "red", [(x1 - 4, 30, 38), (x1 - 6, sw2[1], sw2[2])], 6, 3)
    h.wire(("J8", "2"), ("J10", "8"), "GND", "black", [(x2 - 7, 39.5, 33), (x2 - 8, y8, 45), (x2 - 5, y8, 52)], 5, 3)
    h.wire(("J10", "7"), ("SW1", "1"), "VBUS", "red", [(x3 - 7, y7, 52), (x3 - 12, 36, 52), (x3 - 12, sw1[1], sw1[2])], 3, 3)
    h.cable("J9", [(79.5, 31, 30), (79.5, 15, 31), (70, 2, 31), (68.5, -12, 31), (71, -31, 31), (92, -36, 29)], flat(2))
    h.cable("J11", [(83.5, 19, 26), (72, 7, 26), (62, -8, 26), (51, -18.5, 21)], flat(2)[::-1])
    stop = csg.rounded([(66, 25, 34), (38, 22, 34), (20, 9, 36)], 8, 3)
    ways = {"11": [(-3, -5, 38)], "21": [(9, -5, 38)], "12": [(-10, -7, 40), (-15.6, -16, 39), (-15.6, -60, 38)], "22": [(14.5, -7, 38), (15.4, -16, 38), (15.4, -60, 38)]}
    for w, place in zip(cables.wires("J12"), flat(4)[::-1]):
        goal = w.ends[0]
        h.wire(("J12", w.pin), goal, w.net, w.color, beside(stop, place) + ways[goal[1]], 6, 4)

    # flat ribbon between the boards
    j1, j2 = placed["J1"], placed["J2"]
    bodies, links = [], []
    for k in range(14):
        a, b = j1.pin(str(k + 1)), j2.pin(str(k + 1))
        y, z = a[1] + (0.635 if k % 2 else -0.635), a[2]
        bodies.append(("Conductor %d" % (k + 1), "grey" if k else "red", csg.segment((min(a[0], b[0]) - 3, y, z), (max(a[0], b[0]) + 3, y, z), 0.62)))
        links.append((("J1", str(k + 1)), ("J2", str(k + 1))))
    h.items.append(item_class(c.Part("Ribbon cable 14 wires", "SPX-H-701", bodies, "PCB", "Length %d mm, red edge at pin 1" % cables.RIBBON_LENGTH, tag="soft"), "W1", links=links))

    # shielded cable to the sensor head
    gate = optode(8, 15, 16.5)
    trunk = [(-77, -12, 33), (-85, -35, 45), (-94, -40, 45), (-133, -40, 45), (-140, -110, 60), (gate[0], -150, gate[2]), optode(8, 9.5, 16.5)]
    line = csg.rounded(trunk, 18, 3)
    ends = {"1": (("D1", "A"), [optode(5, 6, 18)]), "2": (("U7A", "8"), [optode(15, 6.5, 15)]), "3": (("D1", "K"), [optode(2, 8, 18.2)]),
            "4": (("D2", "K"), [optode(-5, 6, 17.5), optode(-5, -2, 18)]), "5": (("U7A", "5"), []), "6": (("U7B", "5"), [optode(16, 9.8, 14), optode(25, 8, 14)]),
            "7": (("U8", "1"), [optode(20, 11.4, 15.6), optode(40, 10.4, 15.6), optode(42.3, 4, 15.6)]),
            "8": (("U8", "5"), [optode(18, 10.8, 17.4), optode(30, 10, 15.6), optode(32.2, 3, 15.6)]),
            "9": (("U8", "4"), [optode(18, 11.8, 16.6), optode(33, 11.2, 15.6), optode(34.7, 4, 15.6)])}
    for w, place in zip(cables.wires("J3"), round_bundle(9)):
        goal, middle = ends[w.pin]
        if goal not in w.ends:
            raise ValueError("J3.%s" % w.pin)
        core = beside(line, place)
        p, q = placed["J3"].pin(w.pin), placed[goal[0]].pin(goal[1])
        tail = csg.rounded([core[-2], core[-1], *middle, _add(q, placed[goal[0]].way(goal[1]), 2.2), q], 2.0, 3)
        points = csg.rounded([p, _add(p, (0, 0, 1), 5), core[0], core[1]], 2.5, 3)[:-1] + core[1:-1] + tail[1:]
        h.add("Wire %s, J3.%s to %s.%s" % (w.net, w.pin, *goal), w.net, w.color, points, [(("J3", w.pin), goal)], 0.45)
    p = placed["J3"].pin("10")
    h.add("Shield wire, J3.10 to the cable shield", "GND", "white", csg.rounded([p, _add(p, (0, 0, 1), 6), (-71, -8, 31), _add(line[0], (0.9, 0, 2.2))], 2.5, 3), [(("J3", "10"), ("shield", "J3"))], 0.45)
    tube = csg.chain(line, 3.0) - csg.chain(line, 2.6)
    h.items.append(item_class(c.Part("Optode cable, 9 wires and shield", "SPX-H-70-J3", [("Sheath", "dark", tube)], "MISC", "%.0f mm" % length(line), tag="soft"), "Cable J3"))

    # inside the sensor head
    h.wire(("D1", "A"), ("D2", "A"), "+5V", "red", (), 2.0, 2.0, 1.5, 0.45)
    h.wire(("D2", "A"), ("U7A", "1"), "+5V", "red", [optode(6, -5.5, 16.6), optode(16, -3.8, 15.6)], 2.0, 4.0, 1.5, 0.45)
    h.wire(("U7B", "8"), ("U8", "3"), "GND", "black", [optode(35.5, 4, 14.8), optode(37.3, 0, 15.2)], 3.6, 3.0, 1.5, 0.45)
    h.wire(("U8", "1"), ("U8", "11"), "+3V3", "orange", [optode(43.5, -3, 17.2), optode(38, 3, 17.2)], 2.4, 2.4, 1.5, 0.45)

    # temperature cable: U8 to U10B, then down through the slot to U10A
    line = csg.rounded([optode(27, -7, 16.4), optode(19, -0.5, 16.4), optode(8, 0, 16.5), optode(-13, 0, 16.5), optode(-22, 0, 16.5), pod(13.5, 0, 14.6)], 5, 3)
    chain = [("1", "1", "+3V3"), ("3", "2", "GND"), ("4", "3", "I2C_SCL"), ("5", "4", "I2C_SDA")]
    for (near, far, net), place in zip(chain, round_bundle(4, 0.4)):
        color = cables.WIRE_COLOR[net]
        h.wire(("U8", near), ("U10B", far), net, color, leave=3.4, arrive=1.6, bend=1.5, r=0.38, core=beside(line, place))
        n = int(far)
        a, b = placed["U10B"].pin(far), placed["U10A"].pin(far)
        side = (2.5 - n) * 1.5
        h.wire(("U10B", far), ("U10A", far), net, color, [pod(12.6 - 0.2 * n, side, 15.4), pod(14.2, side, 13.6), pod(14.2, side, 5.2), pod(12, side + 1.0, 4.2), (b[0] + 1.5, b[1] - 1.5, b[2] - 2.0)],
               1.8, 1.4, 1.2, 0.38)
    h.wire(("U10A", "2"), ("U10A", "6"), "GND", "black", [pod(0, 5.0, 4.1)], 1.6, 1.6, 1.0, 0.38)
    h.wire(("U10B", "1"), ("U10B", "6"), "+3V3", "orange", [pod(0, -8.0, 14.6)], 1.4, 1.4, 1.0, 0.38)
    cover = csg.rounded([optode(-13, 0, 16.5), optode(-22, 0, 16.5), pod(13.5, 0, 14.6)], 5, 3)
    h.items.append(item_class(c.Part("Temperature cable, 4 wires", "SPX-H-70-U10", [("Sheath", "white", csg.chain(cover, 1.6) - csg.chain(cover, 1.25))], "MISC", "", tag="soft"), "Cable U10"))
    return h.items
