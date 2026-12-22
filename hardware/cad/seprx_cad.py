"""Printed and custom parts of SepRx as manifold3d meshes. All dimensions in millimetres.

The geometry itself is described once, in hardware/cad/fusion/SepRx_Assembly/printed.py, and is used by the
Fusion script as well. This module turns it into meshes for the STL files, the drawings and the renders.

Every function returns (Manifold, meta); meta holds the title, material, notes, key dimensions and the
section planes used by the drawing generator.
"""
from __future__ import annotations

import functools
import math
import pathlib
import struct
import sys
from typing import Dict, Tuple

import manifold3d
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh

MODEL = pathlib.Path(__file__).resolve().parent / "fusion" / "SepRx_Assembly"
sys.path.insert(0, str(MODEL))
import csg  # noqa: E402
import printed  # noqa: E402


# since version 4 the library raises this for a mesh with a gap, before that it returned an empty body
OpenMesh = getattr(manifold3d, "ManifoldError", ValueError)
MESHES = np.load(pathlib.Path(__file__).resolve().parent / "vendor" / "meshes.npz")


@functools.lru_cache(None)
def stock_mesh(name):
    """Vertices, triangles, colours (0 to 1) and the solid number of every triangle of a ready model."""
    v, f, c, p, s = (MESHES[name + "." + k] for k in "vfcps")
    return v.astype(float), f.astype(np.int64), p[c] / 255.0, s


def closed_body(v, f):
    """The mesh as a body, an empty one if the mesh has a gap."""
    try:
        return Manifold(Mesh(v.astype(np.float32), f.astype(np.uint32)))
    except OpenMesh:
        return Manifold()


@functools.lru_cache(None)
def stock_solid(name):
    """The same model as one closed body. A solid whose mesh has a gap is replaced by its convex hull."""
    v, f, _, s = stock_mesh(name)
    out = Manifold()
    for k in range(int(s.max()) + 1):
        used, index = np.unique(f[s == k], return_inverse=True)
        m = closed_body(v[used], index.reshape(-1, 3))
        out = out + (m if m.volume() > 0 else Manifold.hull_points(v[used]))
    return out


class MeshBackend:
    """Builds manifold3d meshes from the shared solid description."""

    def __init__(self, seg=64):
        self.seg = seg

    def _segments(self, r):
        return int(min(max(12, round(self.seg * min(1.0, 0.35 + r / 12) / 4) * 4), 2 * self.seg))

    def leaf(self, kind, d, m):
        if kind == "box":
            s = Manifold.cube((d[0], d[1], d[2])).translate((-d[0] / 2, -d[1] / 2, 0))
        elif kind == "rbox":
            sx, sy, sz, r = d
            cs = CrossSection.square((sx - 2 * r, sy - 2 * r), True).offset(r, JoinType.Round, 2.0, self._segments(r))
            s = Manifold.extrude(cs, sz)
        elif kind == "cone":
            s = Manifold.cylinder(d[2], d[0], d[1], self._segments(max(d[0], d[1])))
        elif kind == "ball":
            s = Manifold.sphere(d[0], self._segments(d[0]))
        elif kind == "ring":
            cs = CrossSection.circle(d[1], 16).translate((d[0], 0))
            s = Manifold.revolve(cs, self._segments(d[0]))
        elif kind == "stock":
            s = stock_solid(d)
        elif kind == "bar":
            p, q, r = d
            v = [q[i] - p[i] for i in range(3)]
            n = math.sqrt(sum(t * t for t in v))
            tilt, yaw = math.degrees(math.acos(v[2] / n)), math.degrees(math.atan2(v[1], v[0]))
            s = Manifold.cylinder(n, r, r, self._segments(r)).rotate((0, tilt, yaw)).translate(p)
        elif kind == "path":
            s = self._path(*d)
        else:
            raise ValueError(kind)
        return s.transform(np.array(m))

    def _path(self, points, r):
        """Bar with mitred corners: one ring of vertices per corner, all in the plane that halves the angle."""
        n = self._segments(r)
        angles = 2 * np.pi * np.arange(n) / n
        rings, side = [], None
        for p, a, b, _ in csg.path_rings(points, r):
            a, b = np.array(a), np.array(b)
            if side is None:
                side = np.cross(a, (0, 0, 1) if abs(a[2]) < 0.9 else (1, 0, 0))
                side /= np.linalg.norm(side)
            offset = r * (np.outer(np.cos(angles), side) + np.outer(np.sin(angles), np.cross(a, side)))
            normal = a + b
            rings.append(np.array(p) + offset - np.outer(offset @ normal / (a @ normal), a))
            side = side - (side @ normal) * 2 * normal / (normal @ normal)      # mirrored twice: carried over the corner
            side = side - 2 * (side @ b) * b
        v = np.vstack([*rings, points[0], points[-1]])
        i, j, last = np.arange(n), (np.arange(n) + 1) % n, len(rings) - 1
        f = [np.stack([i + n * k, j + n * k, j + n * (k + 1)], 1) for k in range(last)] + [np.stack([i + n * k, j + n * (k + 1), i + n * (k + 1)], 1) for k in range(last)]
        f += [np.stack([j, i, np.full(n, len(v) - 2)], 1), np.stack([i + n * last, j + n * last, np.full(n, len(v) - 1)], 1)]
        return Manifold(Mesh(vert_properties=v.astype(np.float32), tri_verts=np.vstack(f).astype(np.uint32)))

    def union(self, parts):
        out = parts[0]
        for p in parts[1:]:
            out = out + p
        return out

    def cut(self, parts):
        out = parts[0]
        for p in parts[1:]:
            out = out - p
        return out

    def common(self, parts):
        out = parts[0]
        for p in parts[1:]:
            out = out ^ p
        return out


def to_mesh(solid, seg=64) -> Manifold:
    return csg.evaluate(solid, MeshBackend(seg))


def write_stl(m: Manifold, path) -> None:
    mesh = m.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    F = np.asarray(mesh.tri_verts)
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as f:
        f.write(b"SepRx STL".ljust(80, b" "))
        f.write(struct.pack("<I", F.shape[0]))
        rec = np.zeros(F.shape[0], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"] = n
        rec["v"] = tri
        f.write(rec.tobytes())


_O, _P = printed.OPT, printed.PATCH
META = {
    "optode_holder": {
        "title": "Optode holder (bench NIRS)", "material": "PETG or TPU 95A, black (opaque), 0.2 mm layers, 100% infill",
        "notes": ["two 5 mm LEDs (760 and 850 nm) in the Ø5.2 holes, 7 mm apart",
                  "2x OPT101 (DIP-8), windows towards the skin, behind Ø3 apertures and 0.5 mm clear PET",
                  "source to detector distances 15.0 and 30.0 mm for both LEDs", "a 56 x 20 mm board lies on the ledge and holds LEDs and detectors",
                  "underside radius 45 mm follows the forearm; two 20 mm straps through the side ears"],
        "dims": [("top", (0, _O["led_y"]), (_O["pd1_x"], 0), -24, "15"), ("top", (0, _O["led_y"]), (_O["pd2_x"], 0), -28, "30")],
        "sections": {"front": 0.0}},
    "optode_cover": {
        "title": "Optode cover", "material": "PETG, black",
        "notes": ["holds the LIS3DH on foam tape under the roof", "Ø6.8 cable hole on the side, Ø4 hole for the temperature cable", "4x M2 x 12"], "dims": [], "sections": {}},
    "temp_pod": {
        "title": "Temperature pod", "material": "PETG",
        "notes": ["two TMP117 boards with 4 mm foam between them (dual heat flux)", "8.4 mm window with a thermal pad to the skin", "one 20 mm strap"], "dims": [], "sections": {"front": 0.0}},
    "temp_pod_cap": {"title": "Temperature pod cap", "material": "PETG", "notes": ["press fit lip"], "dims": [], "sections": {}},
    "bench_box_base": {
        "title": "Bench controller box, base (206 x 156 x 69 mm)", "material": "PETG, 3 walls, 25% infill",
        "notes": ["posts for M3 heat-set inserts (Ø4.2 x 5.7)", "on posts: two perfboards 90 x 70 mm, ADS1256 module, SparkFun AD8232", "shelf with Ø2.1 holes for the USB-C inlet board",
                  "saddles for the 27 mm pump, clip for the valve", "openings: USB, PG7 gland, ECG plug, USB-C power, switch, Ø8.2 cuff port, vents"],
        "dims": [], "sections": {"top": 8.0}},
    "bench_box_lid": {
        "title": "Bench controller box, lid", "material": "PETG",
        "notes": ["Ø22.5 hole for the latching STOP button with two NC contacts", "3 status LEDs, buzzer holes, label recess 60 x 24", "4x M3 x 8"], "dims": [], "sections": {}},
    "patch_base": {
        "title": "Wearable patch v1, base (62 x 35 x 14 mm)", "material": "prototype: SLA resin; product: rigid TPU with silicone",
        "notes": ["optical axis: LEDs x=-15, PD1 x=0 (15 mm), PD2 x=+15 (30 mm)", "Ø6.2 x 0.8 recesses for PMMA windows",
                  "1 mm ribs isolate the source from the detectors", "PCB on the ledge at z=4.6, battery 503035 above it", "Ø1.6 air channel to the bladder"],
        "dims": [("top", (_P["led_x"], 0), (_P["pd1_x"], 0), -12, "15"), ("top", (_P["led_x"], 0), (_P["pd2_x"], 0), -15.5, "30")], "sections": {"front": 0.0}},
    "patch_lid": {"title": "Wearable patch v1, lid", "material": "as the base", "notes": ["groove for a 1 mm silicone cord (IP67 target)", "Ø3.2 light pipe, Ø6 button recess", "4x M2 x 8"], "dims": [], "sections": {}},
    "cuff_bladder": {
        "title": "Forearm cuff bladder (TPU, welded), template", "material": "2x TPU film 0.15 mm, 5 mm weld; TPU port flange",
        "notes": ["inner chamber 190 x 50 mm, the widest that fits a 100 mm band together with the optics", "distal edge of the bladder 20 mm proximal to the optical head",
                  "narrower than the cuff rule (40% of the limb circumference): needs more pressure, check full occlusion", "the bench rig uses a small adult cuff, bladder about 100 x 220 mm"],
        "dims": [], "sections": {}},
    "cartridge": {
        "title": "ImmunoChip cartridge (ID-1 card 85.6 x 54 x 3 mm)", "material": "COC (TOPAS 5013); prototype: micromilled PMMA or SLA with a PDMS chiplet",
        "notes": ["inlet well Ø8 x 2.0 = 100 µL under foil (Ø12 recess)", "channels 0.5 x 0.2 mm on the bottom face, sealed by a 0.1 mm film with electrodes",
                  "zone A: 6 x 3 mm pocket for the 15 µm constriction chiplet (photolithography, not printable)", "zone B: Ø8 x 0.8 chamber (40 µL) with dried LPS; Ø5 calibration chamber",
                  "zone C: Ø6 x 0.6 chamber with dried anti-ferritin; Ø4 reference", "waste 330 µL with vent; 3 pneumatic ports Ø1.2; dowel hole and slot"],
        "dims": [], "sections": {"top": 0.1}},
    "reader_dock": {
        "title": "ImmunoChip reader dock", "material": "PETG prototype, anodised aluminium product",
        "notes": ["slot 86.2 x 54.6 x 3.4 mm", "8 pogo pins at 2 mm pitch (Mill-Max 0906 class)", "3 pneumatic ports with Ø3.5 x 1.0 O-ring seats",
                  "20 x 20 Peltier pocket under zone B with an opening for the heat sink (37.0 ± 0.2 °C)", "cone under zone A for a 24 mm wide 20x objective"],
        "dims": [], "sections": {"top": 13.5, "front": 5.0}},
}


def _maker(name):
    def make() -> Tuple[Manifold, Dict]:
        return to_mesh(getattr(printed, name)()), META[name]
    make.__name__ = name
    return make


def reader_layout() -> Tuple[Manifold, Dict]:
    """The whole ImmunoChip reader without its front and back panels, merged into one body for the drawing."""
    import assemblies
    solids = []
    for name, _, groups in assemblies.build():
        if name.startswith("C "):
            for it in (it for _, items in groups for it in items if it.part.name not in ("Front panel", "Back panel") and it.des != "DISP"):
                m = np.array(csg.pose(it.at, it.rot))
                solids += [to_mesh(s, 32).transform(m) for _, _, s in it.part.bodies]
    out = MeshBackend().union(solids)
    return out, {"title": "ImmunoChip reader, layout (300 x 250 x 200 mm)", "material": "2020 aluminium profile, 3 mm panels, printed dock and optical tower",
                 "notes": ["drawn without the front panel, the back panel and the 7 inch display",
                           "optical tower with a 20x objective and a global shutter camera under zone A of the cartridge, strobe above it",
                           "Raspberry Pi 5, EmStat Pico potentiostat, 1 ml syringe pump, Peltier driver and 24 V supply on the floor",
                           "the full model with separate parts: hardware/cad/fusion"], "dims": [], "sections": {"front": -15.0}}


PARTS = {name: _maker(name) for name in META}
PARTS["reader_layout"] = reader_layout
