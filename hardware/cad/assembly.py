"""Local check of the full assembly: collisions between parts, renders and the parts list.

    python hardware/cad/assembly.py check      # which parts overlap
    python hardware/cad/assembly.py render     # pictures in renders/
    python hardware/cad/assembly.py list       # parts list in fusion/parts_list.csv

The same model is built as native Fusion geometry by fusion/SepRx_Assembly/SepRx_Assembly.py.
"""
from __future__ import annotations

import collections
import csv
import itertools
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seprx_cad as cad  # noqa: E402
import assemblies  # noqa: E402
import components  # noqa: E402
import csg  # noqa: E402
from raster import crop, render_mesh  # noqa: E402

RND = HERE / "renders"
# Contacts that are meant to overlap: a thread in its hole, pins in a socket, a plug in its jack
MATES = [("screw", "insert"), ("screw", "housing"), ("screw", "holder"), ("screw", "dock"), ("insert", "base"), ("esp32", "female header"),
         ("lead plug", "ad8232"), ("luer", "luer"), ("usb-c plug", "usb-c 5 v"), ("dupont", "ads1256"), ("ecg lead plug", "ecg lead cable")]


class Scene:
    def __init__(self, seg=32):
        self.seg, self._cache, self.items = seg, {}, []
        for name, dx, groups in assemblies.build():
            for group, items in groups:
                for it in items:
                    self.items.append((name, dx, group, it))

    def bodies(self, part):
        if id(part) not in self._cache:
            self._cache[id(part)] = [(label, color, cad.to_mesh(s, self.seg)) for label, color, s in part.bodies]
        return self._cache[id(part)]

    def triangles(self, it, dx=0.0, lift=(0, 0, 0)):
        """Vertices, faces and face colours of one part for the renderer."""
        m = np.array(csg.pose((it.at[0] + dx + lift[0], it.at[1] + lift[1], it.at[2] + lift[2]), it.rot))
        for (_, color, solid), (_, _, body) in zip(it.part.bodies, self.bodies(it.part)):
            if color is None:
                for name, place in csg.stock_models(solid):
                    v, f, c, _ = cad.stock_mesh(name)
                    p = np.array(csg.matmul(tuple(map(tuple, m)), place))
                    yield v @ p[:, :3].T + p[:, 3], f, c
                continue
            mesh = body.transform(m).to_mesh()
            f = np.asarray(mesh.tri_verts).astype(np.int64)
            if len(f):
                yield np.asarray(mesh.vert_properties)[:, :3], f, np.tile(np.array(components.COLOR[color]) / 255.0, (len(f), 1))

    def placed(self, it, dx=0.0, lift=(0, 0, 0)):
        m = csg.pose((it.at[0] + dx + lift[0], it.at[1] + lift[1], it.at[2] + lift[2]), it.rot)
        return [(label, color, body.transform(np.array(m))) for label, color, body in self.bodies(it.part)]


def is_mate(a, b):
    a, b = a.lower(), b.lower()
    return any((x in a and y in b) or (x in b and y in a) for x, y in MATES)


def solids(scene, name, keep):
    """The parts of one assembly as single bodies: (item, body, bounding box)."""
    out = []
    for n, _, _, it in scene.items:
        if n == name and keep(it):
            whole = None
            for _, _, b in scene.placed(it):
                whole = b if whole is None else whole + b
            out.append((it, whole, np.array(whole.bounding_box())))
    return out


def label(it):
    return it.part.name + " " + it.des


def apart(ba, bb):
    return np.any(ba[:3] >= bb[3:]) or np.any(bb[:3] >= ba[3:])


def rigid(it):
    return it.part.tag != "soft" and it.part.kind != "reference"


def check(limit=0.6):
    """Volume shared by every pair of rigid parts, in mm3."""
    scene, found = Scene(48), []
    for name in dict.fromkeys(i[0] for i in scene.items):
        parts = solids(scene, name, rigid)
        found += [(0.0, name, it.des, it.part.name, "empty body", "") for it, m, _ in parts if m.is_empty() or m.volume() <= 0]
        for (a, ma, ba), (b, mb, bb) in itertools.combinations(parts, 2):
            if apart(ba, bb) or is_mate(label(a), label(b)):
                continue
            v = (ma ^ mb).volume()
            if v > limit:
                found.append((v, name, a.des, a.part.name, b.des, b.part.name))
    return sorted(found, reverse=True)


def check_wires(limit=0.8):
    """Wires and hoses that run through a rigid part or through each other. The parts at their own ends do not count."""
    scene, found = Scene(16), []
    name = scene.items[0][0]
    stiff = solids(scene, name, rigid)
    loose = solids(scene, name, lambda it: it.part.kind == "wire" or it.part.number.startswith(("SPX-H-7", "SPX-P-310")))
    for k, (a, ma, ba) in enumerate(loose):
        ends = {ref for group in a.links for ref, _ in group}
        for b, mb, bb in stiff + loose[k + 1:]:
            if b.des in ends or apart(ba, bb) or is_mate(label(a), label(b)) or (ends and ends & {ref for group in b.links for ref, _ in group}) or "Sheath" in (a.part.bodies[0][0], b.part.bodies[0][0]):
                continue
            if a.part.number.startswith("SPX-P") and any(w in b.part.name for w in ("T connector", "valve", "pump", "Luer", "gauge", "sensor", "XGZP", "Hose")):
                continue
            v = (ma ^ mb).volume()
            if v > limit:
                found.append((v, name, a.des, a.part.name, b.des, b.part.name))
    return sorted(found, reverse=True)


def picture(scene, path, keep, size=1500, elev=30, azim=-60, lift=None, pad=20, corner=None):
    """Everything left of or in front of `corner` (x, y) is cut off, for cables that would lead out of the picture."""
    V, F, C, n = [], [], [], 0
    for name, dx, group, it in scene.items:
        if not keep(name, group, it):
            continue
        up = lift(name, group, it) if lift else (0, 0, 0)
        for v, f, c in scene.triangles(it, dx, up):
            if corner is not None:
                inside = (v[f][:, :, :2].min(1) > corner).all(1)
                f, c = f[inside], c[inside]
            V.append(v)
            F.append(f + n)
            C.append(c)
            n += len(v)
    img = crop(render_mesh(np.vstack(V), np.vstack(F), size=size, elev=elev, azim=azim, color=np.vstack(C)), pad)
    flat = Image.new("RGB", (img.shape[1], img.shape[0]), "white")
    im = Image.fromarray(img, "RGBA")
    flat.paste(im, mask=im.split()[3])
    flat.save(path)
    return path


def parts_list():
    """One row per different part. Wires are listed by board and by cable here and one by one in hardware/electronics."""
    rows = collections.OrderedDict()
    for name, _, group, it in Scene().items:
        if it.part.kind == "wire":
            solder = it.part.number.startswith("SPX-H-72")
            title = "Wires on the solder side, " + group.lower() if solder else "Cable wires, " + group.lower()
            r = rows.setdefault((name[0], title), dict(assembly=name, number=it.part.number[:8], name=title, qty=0, des=[], bom_ref="MISC", kind="wire", size="",
                                                       source="hardware/electronics/" + ("board_wires.csv" if solder else "wiring_table.csv")))
            r["qty"] += 1
            continue
        key = (name[0], it.part.number)
        r = rows.setdefault(key, dict(assembly=name, number=it.part.number, name=it.part.name, qty=0, des=[], bom_ref=it.part.ref,
                                      kind=it.part.kind, size=it.part.size if it.part.kind == "bought" else "", source=it.part.source))
        r["qty"] += 1
        if it.des not in r["des"]:
            r["des"].append(it.des)
    out = HERE / "fusion" / "parts_list.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["assembly", "part number", "name", "qty", "designators", "BOM ref", "kind", "size from", "notes"])
        for r in rows.values():
            w.writerow([r["assembly"], r["number"], r["name"], r["qty"], " ".join(r["des"]), r["bom_ref"], r["kind"], r["size"], r["source"]])
    return out, len(rows)


BOX_GROUPS = ("Enclosure", "Main board", "Safety board", "ADC and ECG", "Pneumatics", "Box wiring")


def exploded(name, group, it):
    if group == "Enclosure" and (it.des in ("Lid", "S1", "LED1", "LED2", "LED3") or (it.des == "Screw" and it.at[2] > 60)):
        return (0, 0, 95)
    if group in ("Main board", "Safety board"):
        return (0, 0, 38)
    return (0, 0, 0)


VIEWS = {
    "bench_full": dict(keep=lambda n, g, i: n[0] == "A", size=1800, elev=34, azim=-62),
    "bench_open": dict(keep=lambda n, g, i: n[0] == "A" and g in (*BOX_GROUPS, "Sensor cables") and not (g == "Enclosure" and (i.des in ("Lid", "S1", "LED1", "LED2", "LED3") or i.at[2] > 60)),
                       size=1700, elev=52, azim=-68, corner=(-122, -80)),
    "bench_exploded": dict(keep=lambda n, g, i: n[0] == "A" and g in BOX_GROUPS and g != "Box wiring", size=1700, elev=24, azim=-58, lift=exploded),
    "optode_exploded": dict(keep=lambda n, g, i: n[0] == "A" and g == "Optode head" and i.des != "Strap", size=1300, elev=22, azim=-60,
                            lift=lambda n, g, i: (0, 0, {"Holder": 0, "Window": 10, "U7A": 20, "U7B": 20, "Optode board": 34, "D1": 52, "D2": 52, "U8": 62, "Cover": 92, "Screw": 108}.get(i.des, 42 if i.des[0] in "RC" else 34))),
    "patch_exploded": dict(keep=lambda n, g, i: n[0] == "B" and g != "Band and arm", size=1300, elev=24, azim=-58,
                           lift=lambda n, g, i: (0, 0, {"Base": 0, "Window": -10, "Lid": 62, "Screw": 78, "Seal": 52, "BAT": 40, "M1": 30, "V1": 30}.get(i.des, 0 if "Tube" in i.part.name else 18))),
    "patch_on_arm": dict(keep=lambda n, g, i: n[0] == "B", size=1300, elev=38, azim=-60),
    "reader_open": dict(keep=lambda n, g, i: n[0] == "C" and i.part.name not in ("Back panel", "Front panel") and i.des != "DISP" and not (i.des.startswith("Rail") and i.at[2] > 100)
                        and not (i.des == "Post" and i.at[0] < 0), size=1600, elev=34, azim=-150),
    "reader_front": dict(keep=lambda n, g, i: n[0] == "C", size=1500, elev=24, azim=-125),
}

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "check"
    if what == "check":
        bad = check() + check_wires()
        for v, asm, d1, n1, d2, n2 in bad:
            print(f"{v:9.1f} mm3  {asm[0]}  {d1} ({n1})  x  {d2} ({n2})")
        print(f"{len(bad)} collisions")
        sys.exit(1 if bad else 0)
    if what == "list":
        path, n = parts_list()
        print(path, n, "different parts")
    if what == "render":
        RND.mkdir(exist_ok=True)
        names = sys.argv[2:] or list(VIEWS)
        scene = Scene(28)
        for k in names:
            print(picture(scene, RND / f"assembly_{k}.png", **VIEWS[k]))
