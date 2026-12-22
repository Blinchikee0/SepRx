"""Layout of the three hand-wired boards: which hole every part sits in and how the solder side is wired.

Holes are named like on the printed perfboards: a letter for the row (A at the top) and a number for the column.
PLACE gives the hole of the first pin and the rotation. The wires on the solder side are in board_routes.json, made by
hardware/electronics/board_plan.py. Lengths in millimetres, seen from the component side.
"""
import json
import os

import csg

PITCH = 2.54
ROWS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class Grid:
    def __init__(self, key, title, columns, rows, shift=0.0):
        self.key, self.title, self.columns, self.rows, self.shift = key, title, columns, rows, shift

    def xy(self, hole):
        return (int(hole[1:]) - (self.columns + 1) / 2) * PITCH + self.shift, ((self.rows - 1) / 2 - ROWS.index(hole[0])) * PITCH

    def nearest(self, x, y):
        """Name of the closest hole and the distance to it."""
        col = round((x - self.shift) / PITCH + (self.columns + 1) / 2)
        row = round((self.rows - 1) / 2 - y / PITCH)
        if not (1 <= col <= self.columns and 0 <= row < self.rows):
            return None, 99.0
        hole = "%s%d" % (ROWS[row], col)
        u, v = self.xy(hole)
        return hole, ((u - x) ** 2 + (v - y) ** 2) ** 0.5

    def holes(self):
        return [self.xy("%s%d" % (r, c)) for r in ROWS[:self.rows] for c in range(1, self.columns + 1)]


MAIN = Grid("main", "Main board", 31, 26)
SAFETY = Grid("safety", "Safety board", 31, 26)
OPTODE = Grid("optode", "Optode carrier board", 21, 8)          # its shift is set by the detectors, see assemblies.py
GRIDS = {g.key: g for g in (MAIN, SAFETY, OPTODE)}

PLACE = {
    "main": {
        "U1": ("C22", 0), "U11": ("F26", 0), "C6": ("F31", 90), "Q6": ("H26", 0), "Q7": ("H29", 0), "Q8": ("L29", 0),
        "R13": ("N1", 0), "R14": ("N6", 0), "R15": ("N11", 0), "R17": ("P1", 0), "R18": ("P6", 0), "R19": ("P11", 0),
        "R22": ("R1", 0), "R23": ("R6", 0), "R24": ("R11", 0), "R16": ("K24", 0), "R20": ("J25", 0), "R21": ("L24", 0),
        "C7": ("P19", 0), "D5": ("N21", 0), "BZ1": ("Q28", 0),
        "J1": ("X25", 90), "J3": ("Y2", 0), "J4": ("Y14", 0), "J5": ("Y28", 0), "J6": ("U17", 0), "J7": ("U5", 0)},
    "safety": {
        "Q1": ("C3", 0), "Q2": ("C8", 0), "Q3": ("C13", 0), "Q4": ("C18", 0), "F1": ("C24", 0), "C3": ("E29", 0),
        "R1": ("E1", 0), "R2": ("F1", 0), "R5": ("G1", 0), "R6": ("H1", 0), "R3": ("I1", 0), "R4": ("J1", 0),
        "R27": ("E6", 0), "R7": ("F6", 0), "R8": ("G6", 0), "R12": ("H6", 0), "R25": ("I6", 0), "R26": ("J6", 0),
        "R9": ("F11", 0), "R10": ("H11", 0), "R11": ("J11", 0),
        "R33": ("E16", 0), "R28": ("F16", 0), "R29": ("G16", 0), "R34": ("H16", 0), "R30": ("I16", 0), "R31": ("J16", 0),
        "U4": ("O2", 0), "C4": ("N7", 90), "U5": ("O9", 0), "C5": ("N13", 90), "C1": ("N15", 0), "C2": ("N18", 0), "Q5": ("N20", 0),
        "C8": ("L21", 90), "RV1": ("R21", 0), "R32": ("R26", 0), "C14": ("S24", 0), "D3": ("G24", 0), "D4": ("M25", 0),
        "C9": ("Q8", 0), "C15": ("S8", 0), "R37": ("U7", 0), "D6": ("W7", 0),
        "U2": ("Z15", 0), "U3": ("Y27", 0), "J2": ("X4", 90), "J8": ("J30", 0), "J9": ("J26", 0), "J11": ("O30", 0), "J12": ("O24", 0)},
    "optode": {
        "R35": ("F12", 90), "C10": ("F13", 90), "C12": ("G11", 180), "R36": ("F18", 90), "C11": ("F19", 90), "C13": ("G17", 180)}}


def seat(grid, part, hole, turn):
    """Position of the part on the board. Pins that miss the 2.54 mm grid by a little are centred on their holes."""
    m = csg.rotation(0, 0, turn)
    pins = [csg.apply(m, p) for p in part.pins.values()]
    x, y = grid.xy(hole)
    x, y = x - pins[0][0], y - pins[0][1]
    off = []
    for p in pins:
        name, _ = grid.nearest(x + p[0], y + p[1])
        if name is None:
            raise ValueError("%s at %s hangs over the edge of the %s" % (part.name, hole, grid.title))
        u, v = grid.xy(name)
        off.append((u - x - p[0], v - y - p[1]))
    return x + sum(o[0] for o in off) / len(off), y + sum(o[1] for o in off) / len(off)


def routes(key):
    """Solder side wires of one board: a list of (net, first pin, last pin, [(x, y, layer), ...])."""
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "board_routes.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [(w["net"], w["from"], w["to"], w["path"]) for w in json.load(f)[key]]
