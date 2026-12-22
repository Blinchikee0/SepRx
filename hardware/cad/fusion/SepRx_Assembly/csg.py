"""Small solid-modelling layer shared by the Fusion script and the local checks.

A Solid is only a description (a tree of boxes, cylinders and boolean operations). A backend turns it
into real geometry: SepRx_Assembly.py builds B-Rep bodies inside Fusion, hardware/cad/seprx_cad.py
builds manifold3d meshes for the STL files, drawings, renders and the interference check.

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
    pts = rounded(points, bend, steps) if len(points) > 2 else [tuple(map(float, p)) for p in points]
    keep = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, keep[-1]) > 0.05:
            keep.append(p)
    parts = [segment(a, b, r) for a, b in zip(keep, keep[1:])]
    # a hair larger than the bar, so that the joints cut cleanly instead of only touching
    parts += [ball(r * 1.003, *p) for p in keep[1:-1]]
    return union(*parts)
