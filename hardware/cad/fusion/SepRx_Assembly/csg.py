"""Small solid-modelling layer shared by the Fusion script and the local checks.

A Solid is only a description (a tree of boxes, cylinders and boolean operations). A backend turns it
into real geometry: SepRx_Assembly.py builds B-Rep bodies inside Fusion, hardware/cad/seprx_cad.py
builds manifold3d meshes for the STL files, drawings, renders and the interference check.

Bought parts with a published 3D model are a leaf called "stock": only the name of the model and its position are
kept here, the shape comes from hardware/cad/vendor.

Standard library only, because Fusion runs its own Python. All lengths are in millimetres.
"""
import math

IDENTITY = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0))


def matmul(a, b):
    """Product of two rigid transforms stored as three rows of four numbers."""
    out = []
    for i in range(3):
        row = [sum(a[i][k] * b[k][j] for k in range(3)) for j in range(4)]
        row[3] += a[i][3]
        out.append(tuple(row))
    return tuple(out)


def apply(m, p):
    return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3))


def turn(m, v):
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


def shift(x=0.0, y=0.0, z=0.0):
    return ((1.0, 0.0, 0.0, float(x)), (0.0, 1.0, 0.0, float(y)), (0.0, 0.0, 1.0, float(z)))


def _cs(deg):
    """Cosine and sine, exact for the multiples of 90 degrees used almost everywhere here."""
    exact = {0: (1.0, 0.0), 90: (0.0, 1.0), 180: (-1.0, 0.0), 270: (0.0, -1.0)}
    d = deg % 360
    return exact.get(d) or (math.cos(math.radians(d)), math.sin(math.radians(d)))


def rotation(rx=0.0, ry=0.0, rz=0.0):
    """Rotation about X, then Y, then Z, in degrees (the same order as manifold3d)."""
    (cx, sx), (cy, sy), (cz, sz) = _cs(rx), _cs(ry), _cs(rz)
    mx = ((1, 0, 0, 0), (0, cx, -sx, 0), (0, sx, cx, 0))
    my = ((cy, 0, sy, 0), (0, 1, 0, 0), (-sy, 0, cy, 0))
    mz = ((cz, -sz, 0, 0), (sz, cz, 0, 0), (0, 0, 1, 0))
    return matmul(mz, matmul(my, mx))


def pose(at=(0, 0, 0), rot=(0, 0, 0)):
    return matmul(shift(*at), rotation(*rot))


class Solid:
    __slots__ = ("op", "data", "kids")

    def __init__(self, op, data=None, kids=()):
        self.op, self.data, self.kids = op, data, tuple(kids)

    def __add__(self, other):
        left = self.kids if self.op == "union" else (self,)
        right = other.kids if other.op == "union" else (other,)
        return Solid("union", kids=left + right)

    def __sub__(self, other):
        tools = other.kids if other.op == "union" else (other,)
        if self.op == "cut":
            return Solid("cut", kids=self.kids + tools)
        return Solid("cut", kids=(self,) + tools)

    def __and__(self, other):
        return Solid("common", kids=(self, other))

    def moved(self, m):
        return Solid("move", m, (self,))

    def translate(self, v):
        return self.moved(shift(*v))

    def rotate(self, v):
        return self.moved(rotation(*v))


def evaluate(solid, backend, m=IDENTITY):
    if solid.op == "move":
        return evaluate(solid.kids[0], backend, matmul(m, solid.data))
    if solid.op in ("union", "cut", "common"):
        return getattr(backend, solid.op)([evaluate(k, backend, m) for k in solid.kids])
    return backend.leaf(solid.op, solid.data, m)


# Primitives. Boxes and cylinders stand on z and are centred on x, y.
def box(sx, sy, sz, x=0.0, y=0.0, z=0.0):
    return Solid("box", (sx, sy, sz)).translate((x, y, z))


def rbox(sx, sy, sz, r, x=0.0, y=0.0, z=0.0):
    """Box with rounded vertical edges."""
    return Solid("rbox", (sx, sy, sz, r)).translate((x, y, z))


def cyl(r, h, x=0.0, y=0.0, z=0.0, r2=None):
    return Solid("cone", (r, r if r2 is None else r2, h)).translate((x, y, z))


def cyl_x(r, h, x=0.0, y=0.0, z=0.0, r2=None):
    """Cylinder along +X that starts at (x, y, z)."""
    return Solid("cone", (r, r if r2 is None else r2, h)).rotate((0, 90, 0)).translate((x, y, z))


def cyl_y(r, h, x=0.0, y=0.0, z=0.0, r2=None):
    """Cylinder along +Y that starts at (x, y, z)."""
    return Solid("cone", (r, r if r2 is None else r2, h)).rotate((-90, 0, 0)).translate((x, y, z))


def ball(r, x=0.0, y=0.0, z=0.0):
    return Solid("ball", (r,)).translate((x, y, z))


def ring(r_big, r_small, x=0.0, y=0.0, z=0.0):
    return Solid("ring", (r_big, r_small)).translate((x, y, z))


def hexa(af, h, x=0.0, y=0.0, z=0.0):
    """Hexagonal prism, af = size across flats."""
    a = box(af, 2 * af, h)
    return (a & a.rotate((0, 0, 60)) & a.rotate((0, 0, 120))).translate((x, y, z))


def stock(model, at=(0, 0, 0), rot=(0, 0, 0)):
    """A ready model of a bought part from hardware/cad/vendor, turned first and then moved."""
    return Solid("stock", model).moved(pose(at, rot))


def stock_models(solid, m=IDENTITY):
    """Yields (model name, placement) for a solid that is made of ready models only."""
    if solid.op == "stock":
        yield solid.data, m
    elif solid.op == "move":
        yield from stock_models(solid.kids[0], matmul(m, solid.data))
    elif solid.op == "union":
        for k in solid.kids:
            yield from stock_models(k, m)
    else:
        raise ValueError("a ready model can only be moved or joined, not " + solid.op)


def text(solid):
    """The whole description as one line of text, used to notice that an exported file is out of date."""
    data = "" if solid.data is None else repr(solid.data if isinstance(solid.data, str) else [round(v, 4) + 0.0 for v in _flat(solid.data)])
    return solid.op + data + "(" + ",".join(text(k) for k in solid.kids) + ")"


def _flat(data):
    for v in data:
        if isinstance(v, (tuple, list)):
            yield from _flat(v)
        else:
            yield float(v)


def union(*solids):
    out = solids[0]
    for s in solids[1:]:
        out = out + s
    return out


def segment(p, q, r):
    """Round bar from p to q."""
    return Solid("bar", (tuple(map(float, p)), tuple(map(float, q)), float(r)))


def rounded(points, bend, steps=5):
    """Replace the corners of a polyline by arcs of about the given bend radius."""
    pts = [tuple(map(float, p)) for p in points]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = [a[i] - b[i] for i in range(3)]
        v = [c[i] - b[i] for i in range(3)]
        lu, lv = math.sqrt(sum(t * t for t in u)), math.sqrt(sum(t * t for t in v))
        cut = min(bend, 0.49 * lu, 0.49 * lv)
        s = [b[i] + u[i] / lu * cut for i in range(3)]
        e = [b[i] + v[i] / lv * cut for i in range(3)]
        for k in range(steps + 1):
            t = k / steps
            out.append(tuple((1 - t) ** 2 * s[i] + 2 * t * (1 - t) * b[i] + t * t * e[i] for i in range(3)))
    out.append(pts[-1])
    return out


def tube(points, r, bend=8.0, steps=5):
    """Flexible tube or cable that follows a polyline with rounded corners."""
    return chain(rounded(points, bend, steps) if len(points) > 2 else points, r)


def chain(points, r):
    """Round bar along a polyline that is already smooth. The corners are mitred like in a picture frame."""
    pts = [tuple(map(float, p)) for p in points]
    keep = [pts[0]]
    for p in pts[1:-1]:
        if math.dist(p, keep[-1]) > 0.25 and math.dist(p, pts[-1]) > 0.25:
            keep.append(p)
    keep.append(pts[-1])
    k = 1
    while k < len(keep) - 1:                    # a turn of less than one degree is no corner, and CAD kernels stumble over it
        if path_rings(keep, r)[k][3] < 0.0087 * r:
            del keep[k]
        else:
            k += 1
    while len(keep) > 2:                        # where two mitres would meet, one of the two corners is left out
        reach = [c[3] for c in path_rings(keep, r)]
        reach[0] = reach[-1] = 0.0
        tight = [k for k in range(len(keep) - 1) if reach[k] + reach[k + 1] > 0.98 * math.dist(keep[k], keep[k + 1])]
        if not tight:
            break
        del keep[tight[0] + 1 if reach[tight[0] + 1] > reach[tight[0]] else tight[0]]
    return Solid("path", (tuple(keep), float(r)))


def path_rings(points, r):
    """For every corner of a path: the point, the direction before and after it, and how far the mitre reaches back."""
    ways = [tuple((q[i] - p[i]) / math.dist(p, q) for i in range(3)) for p, q in zip(points, points[1:])]
    out = []
    for k, p in enumerate(points):
        a, b = ways[max(k - 1, 0)], ways[min(k, len(ways) - 1)]
        dot = max(-1.0, min(1.0, sum(u * v for u, v in zip(a, b))))
        out.append((p, a, b, r * math.sqrt((1 - dot) / (1 + dot)) if dot > -0.99 else math.inf))
    return out
