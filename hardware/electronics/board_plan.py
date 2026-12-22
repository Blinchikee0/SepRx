"""How to wire the solder side of the three boards by hand.

    python hardware/electronics/board_plan.py route     # find a way for every wire, writes board_routes.json
    python hardware/electronics/board_plan.py           # drawings and lists from the stored ways

The position of every part comes from the 3D model (boards.py), the connections come from circuit.py. A wire goes from
pin to pin, never joins another wire in mid-air and never shares a place with one. Two layers are used: next to the
board mostly left to right, above it mostly up and down.
"""
from __future__ import annotations

import collections
import csv
import heapq
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
MODEL = HERE.parent / "cad" / "fusion" / "SepRx_Assembly"
sys.path[:0] = [str(HERE), str(MODEL)]
import assemblies  # noqa: E402
import boards  # noqa: E402
import circuit as ct  # noqa: E402

STORE = MODEL / "board_routes.json"
HALF = boards.PITCH / 2
GROUPS = {"main": "Main board", "safety": "Safety board", "optode": "Optode head"}


def pins(key):
    """(designator, pin) -> (net or None, hole, x, y) for all pins that stand in the holes of a board."""
    grid = boards.GRIDS[key]
    items = next(items for title, items in assemblies.build()[0][2] if title == GROUPS[key])
    base = next(i for i in items if i.des == {"main": "Main board", "safety": "Safety board", "optode": "Optode board"}[key])
    refs = set(boards.PLACE[key]) | ({"U7A", "U7B"} if key == "optode" else set())
    out = {}
    for it in items:
        if it.des not in refs:
            continue
        for num in it.part.pins:
            x, y, _ = it.pin(num)
            x, y = x - base.at[0], y - base.at[1]
            hole, off = grid.nearest(x, y)
            if hole is None or off > 0.3:
                raise ValueError("%s.%s misses the holes by %.2f mm" % (it.des, num, off))
            out[it.des, num] = (ct.PARTS[it.des].nets.get(num), hole, x, y)
    return out


def tree(points):
    """Shortest set of straight links between the pins of one net."""
    names = sorted(points)
    done, links = {names[0]}, []
    while len(done) < len(names):
        d, a, b = min((abs(points[a][0] - points[b][0]) + abs(points[a][1] - points[b][1]), a, b) for a in done for b in names if b not in done)
        done.add(b)
        links.append((d, a, b))
    return links


class Router:
    """Negotiated routing: wires may share a place at first, and the price of such places grows until none is shared."""

    def __init__(self, key):
        self.key, self.grid = key, boards.GRIDS[key]
        self.nx, self.ny = 2 * self.grid.columns - 1, 2 * self.grid.rows - 1
        self.pins = pins(key)
        self.taken = {self.node(h): (ref, num) for (ref, num), (_, h, _, _) in self.pins.items()}
        self.closed = self.obstacles()

    def node(self, hole):
        return 2 * (int(hole[1:]) - 1), 2 * boards.ROWS.index(hole[0])

    def xy(self, i, j):
        return (i - (self.nx - 1) / 2) * HALF + self.grid.shift, ((self.ny - 1) / 2 - j) * HALF

    def obstacles(self):
        """Places under the mounting posts, and on the sensor board the bodies of the parts, which stand on the wired side."""
        shut = set()
        if self.key != "optode":
            for i in range(self.nx):
                for j in range(self.ny):
                    x, y = self.xy(i, j)
                    if (abs(x) - 41) ** 2 + (abs(y) - 31) ** 2 < 4.4 ** 2:
                        shut |= {(i, j, 0), (i, j, 1)}
            return shut
        for ref in boards.PLACE["optode"]:
            (_, _, x1, y1), (_, _, x2, y2) = self.pins[ref, "1"], self.pins[ref, "2"]
            long, wide = (3.6, 1.7) if ref[0] == "R" else (3.0, 1.7)
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            for i in range(self.nx):
                for j in range(self.ny):
                    x, y = self.xy(i, j)
                    u, v = (abs(y - cy), abs(x - cx)) if abs(y1 - y2) > 1 else (abs(x - cx), abs(y - cy))
                    if u < long and v < wide:
                        shut |= {(i, j, 0), (i, j, 1)}
        for i in range(self.nx):
            for j in range(self.ny):
                x, y = self.xy(i, j)
                if any((x + 18) ** 2 + (y - s * 3.5) ** 2 < 3.7 ** 2 for s in (-1, 1)):
                    shut |= {(i, j, 0), (i, j, 1)}
        return shut

    def path(self, a, b, price):
        start, goal = self.node(self.pins[a][1]), self.node(self.pins[b][1])
        best, queue, back = {}, [], {}
        for layer in (0, 1):
            heapq.heappush(queue, (0.0, 0.0, (*start, layer), None))
        while queue:
            _, cost, n, came = heapq.heappop(queue)
            if n in back:
                continue
            back[n] = came
            i, j, layer = n
            if (i, j) == goal:
                out = [n]
                while back[out[-1]] is not None:
                    out.append(back[out[-1]])
                return out[::-1]
            for di, dj, up in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)):
                m = (i + di, j + dj, 1 - layer) if up else (i + di, j + dj, layer)
                if m in back or not (0 <= m[0] < self.nx and 0 <= m[1] < self.ny):
                    continue
                if (m in self.closed and m[:2] != goal) or (m[:2] in self.taken and m[:2] != goal and m[:2] != start):
                    continue
                step = 2.5 if up else 1.0 if (di != 0) == (layer == 0) else 1.7
                new = cost + step * (1.0 if m[:2] in (goal, start) else price(m))
                if new < best.get(m, 1e9):
                    best[m] = new
                    heapq.heappush(queue, (new + abs(m[0] - goal[0]) + abs(m[1] - goal[1]), new, m, n))
        raise ValueError("no way from %s to %s" % (a, b))

    def run(self, rounds=60):
        nets = collections.defaultdict(dict)
        for name, (net, _, x, y) in self.pins.items():
            if net:
                nets[net][name] = (x, y)
        links = sorted((d, net, a, b) for net, points in nets.items() for d, a, b in tree(points))
        history, ways, used = collections.Counter(), {}, collections.Counter()
        ends = {self.node(h) for _, h, _, _ in self.pins.values()}
        for turn in range(rounds):
            price = 0.6 + 0.6 * turn

            def cost(n, price=price):
                return (1 + history[n]) * (1 + used[n] * price)

            for link in links:
                if link in ways:
                    used.subtract(n for n in ways[link] if n[:2] not in ends)
                ways[link] = self.path(link[2], link[3], cost)
                used.update(n for n in ways[link] if n[:2] not in ends)
            clash = [n for n, k in used.items() if k > 1]
            if not clash:
                return [(net, a, b, ways[d, net, a, b]) for d, net, a, b in links]
            for n in clash:
                history[n] += 1
        raise ValueError("%s: %d places are still shared" % (self.key, len(clash)))

    def corners(self, way):
        """Way as a short list of points; the ends sit on the pins."""
        out = [way[0]]
        for a, b, c in zip(way, way[1:], way[2:]):
            if tuple(q - p for p, q in zip(a, b)) != tuple(q - p for p, q in zip(b, c)):
                out.append(b)
        out.append(way[-1])
        return [[*(round(v, 3) for v in self.xy(i, j)), layer] for i, j, layer in out]


def route():
    data = {}
    for key in GROUPS:
        r = Router(key)
        found = sorted(r.run(), key=lambda w: (w[0], w[1], w[2]))
        data[key] = [{"net": net, "from": a, "to": b, "path": r.corners(way)} for net, a, b, way in found]
        print("%s: %d pins, %d wires, %.1f m" % (key, len(r.pins), len(found), sum(length(w["path"]) for w in data[key]) / 1000))
    lines = ",\n".join(' "%s": [\n%s\n ]' % (k, ",\n".join("  " + json.dumps(w) for w in v)) for k, v in data.items())
    STORE.write_text("{\n%s\n}\n" % lines, encoding="utf-8", newline="\n")


def length(path):
    return sum(math.dist(p[:2], q[:2]) for p, q in zip(path, path[1:]))


def wire_list():
    """One row per wire of the solder side, in the order in which it is easiest to solder: supply first."""
    first = ["GND", "+5V", "5V_SW", "5V_MCU", "+3V3"]
    rows = []
    for key in GROUPS:
        where = pins(key)
        todo = sorted(boards.routes(key), key=lambda w: (first.index(w[0]) if w[0] in first else 9, w[0]))
        for n, (net, a, b, path) in enumerate(todo, 1):
            thick = net in assemblies.POWER_NETS
            rows.append([boards.GRIDS[key].title, n, net, "%s.%s" % tuple(a), where[tuple(a)][1], "%s.%s" % tuple(b), where[tuple(b)][1],
                         "0.8 mm" if thick else "0.5 mm", 5 * math.ceil((length(path) + 6) / 5)])
    return rows


def write_list(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["board", "wire", "net", "from", "hole", "to", "hole", "wire diameter with insulation", "cut to, mm"])
        w.writerows(wire_list())


RAIL = {"+5V": "#c62828", "5V_SW": "#c62828", "5V_MCU": "#c62828", "+3V3": "#e07b00", "GND": "#000000"}


def draw(key, path):
    """Parts on top, wires below. The two large boards are wired from behind, so their lower view is turned over left
    to right, as you see it with the board in your hand. On the sensor board parts and wires are on the same side.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    sys.path.insert(0, str(HERE.parent / "cad"))
    from assembly import Scene

    plt.rcParams["font.family"] = "Arial"
    grid, where, scene = boards.GRIDS[key], pins(key), Scene(12)
    w, h = (56, 20) if key == "optode" else (90, 70)
    items = next(items for title, items in assemblies.build()[0][2] if title == GROUPS[key])
    base = next(i for i in items if i.des in ("Main board", "Safety board", "Optode board"))
    scale = 0.17 if key == "optode" else 0.115
    turned = 1 if key == "optode" else -1
    wide, high, foot = (w + 8) * scale, (h + 4.5) * scale + 0.35, 0.45
    fig = plt.figure(figsize=(wide, 2 * high + foot))
    axes = [fig.add_axes([0, (foot + k * high) / (2 * high + foot), 1, (high - 0.35) / (2 * high + foot)]) for k in (1, 0)]
    for ax, flip in zip(axes, (1, turned)):
        ax.set_xlim(-w / 2 - 4, w / 2 + 4)
        ax.set_ylim(-h / 2 - 1, h / 2 + 3.5)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(Rectangle((-w / 2, -h / 2), w, h, fc="white", ec="black", lw=1.2))
        ax.set_title("%s, %s" % (grid.title, "parts" if ax is axes[0] else "wires, seen from behind" if flip < 0 else "wires, seen from the same side"), fontsize=11, pad=3)
        for c in range(1, grid.columns + 1):
            x, _ = grid.xy("A%d" % c)
            ax.text(flip * x, h / 2 + 1.2, str(c), ha="center", va="bottom", fontsize=6)
        for r in boards.ROWS[:grid.rows]:
            _, y = grid.xy(r + "1")
            ax.text(-w / 2 - 1.5, y, r, ha="center", va="center", fontsize=6)
        xs, ys = zip(*grid.holes())
        ax.scatter([flip * x for x in xs], ys, s=3, c="#c8c8c8", linewidths=0, zorder=1)
        if key != "optode":
            for sx in (-1, 1):
                for sy in (-1, 1):
                    ax.add_patch(plt.Circle((sx * 41, sy * 31), 1.6, fc="white", ec="black", lw=0.8))
    front, back = axes
    for it in items:
        if it.des not in ct.PARTS or (key == "optode" and it.des == "U8"):
            continue
        whole = None
        for _, _, b in scene.placed(it):
            whole = b if whole is None else whole + b
        if it.part.tag == "soft" or whole is None:
            continue
        x1, y1, _, x2, y2, _ = whole.bounding_box()
        x1, x2, y1, y2 = x1 - base.at[0], x2 - base.at[0], y1 - base.at[1], y2 - base.at[1]
        behind = key == "optode" and it.des[0] in "UD"
        front.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc="none" if behind else "#f4f4f4", ec="black", lw=0.7, ls="--" if behind else "-", zorder=2))
        tall = y2 - y1 > 1.5 * (x2 - x1)
        level = y1 + 1.0 if it.des[0] == "J" and not tall else y2 - 0.9 if it.des[0] == "Q" else (y1 + y2) / 2
        front.text((x1 + x2) / 2, level, it.des, ha="center", va="center", fontsize=6.5, rotation=90 if tall else 0, zorder=6,
                   bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))
    for (_, num), (net, _, x, y) in where.items():
        one = num in ("1", "K", "L1")
        front.scatter([x], [y], s=11, marker="s" if one else "o", c="black" if net else "white", edgecolors="black", linewidths=0.5, zorder=5)
        back.scatter([turned * x], [y], s=11, marker="s" if one else "o", c="black" if net else "white", edgecolors="black", linewidths=0.5, zorder=9)
    for net, _, _, way in boards.routes(key):
        for p, q in zip(way, way[1:]):
            if p[:2] != q[:2]:
                back.plot([turned * p[0], turned * q[0]], [p[1], q[1]], color=RAIL.get(net, "#5f6f80"), lw=1.7 if net in assemblies.POWER_NETS else 0.9,
                          ls="-" if p[2] == 0 else (0, (3.2, 0.9)), solid_capstyle="round", zorder=4 + p[2])
    fig.text(0.5, 0.06 / (2 * high + foot), "Square: pin 1, plus of an electrolytic capacitor, cathode of a diode. Open circle: pin without a connection.\n"
             "Solid line: wire that lies on the board, dashed: wire above it. Red 5 V, orange 3.3 V, black ground, grey signals.", ha="center", va="bottom", fontsize=7)
    fig.savefig(path, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    if sys.argv[1:] == ["route"]:
        route()
    write_list(HERE / "board_wires.csv")
    for board_key in GROUPS:
        draw(board_key, HERE / ("board_%s.png" % board_key))
