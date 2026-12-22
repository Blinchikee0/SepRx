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
         ("lead plug", "ad8232"), ("luer", "luer")]


LEADS = {"Leads", "Pins", "Tails", "Legs"}       # they pass through the holes of the perfboard
BOARDS = ("Perfboard 90 x 70 mm", "Optode carrier board")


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

    def placed(self, it, dx=0.0, lift=(0, 0, 0)):
        m = csg.pose((it.at[0] + dx + lift[0], it.at[1] + lift[1], it.at[2] + lift[2]), it.rot)
        return [(label, color, body.transform(np.array(m))) for label, color, body in self.bodies(it.part)]


def is_mate(a, b):
    a, b = a.lower(), b.lower()
    return any((x in a and y in b) or (x in b and y in a) for x, y in MATES)


def check(limit=0.6):
    """Volume shared by every pair of rigid parts, in mm3."""
    scene, found = Scene(48), []
    for name in dict.fromkeys(i[0] for i in scene.items):
        solids = []
        for n, _, _, it in scene.items:
            if n != name or it.part.tag == "soft" or it.part.kind == "reference":
                continue
            whole, body = None, None
            for label, _, b in scene.placed(it):
                whole = b if whole is None else whole + b
                if label not in LEADS:
                    body = b if body is None else body + b
            if whole.is_empty() or whole.volume() <= 0:
                found.append((0.0, name, it.des, it.part.name, "empty body", ""))
                continue
            solids.append((it, whole, body, np.array(whole.bounding_box())))
        for (a, ma, na, ba), (b, mb, nb, bb) in itertools.combinations(solids, 2):
            if np.any(ba[:3] >= bb[3:]) or np.any(bb[:3] >= ba[3:]):
                continue
            if a.part.name in BOARDS or b.part.name in BOARDS:
                ma, mb = na, nb
            v = (ma ^ mb).volume()
            if v > limit and not is_mate(a.part.name + " " + a.des, b.part.name + " " + b.des):
                found.append((v, name, a.des, a.part.name, b.des, b.part.name))
    return sorted(found, reverse=True)


def picture(scene, path, keep, size=1500, elev=30, azim=-60, lift=None, pad=20):
    V, F, C, n = [], [], [], 0
    for name, dx, group, it in scene.items:
        if not keep(name, group, it):
            continue
        up = lift(name, group, it) if lift else (0, 0, 0)
        for _, color, body in scene.placed(it, dx, up):
            mesh = body.to_mesh()
            v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
            if len(f) == 0:
                continue
            V.append(v)
            F.append(f + n)
            C.append(np.tile(np.array(components.COLOR[color]) / 255.0, (len(f), 1)))
            n += len(v)
    img = crop(render_mesh(np.vstack(V), np.vstack(F), size=size, elev=elev, azim=azim, color=np.vstack(C)), pad)
    flat = Image.new("RGB", (img.shape[1], img.shape[0]), "white")
    im = Image.fromarray(img, "RGBA")
    flat.paste(im, mask=im.split()[3])
    flat.save(path)
    return path


def parts_list():
    rows = collections.OrderedDict()
    for name, _, _, it in Scene().items:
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


BOX_GROUPS = ("Enclosure", "Main board", "Safety board", "ADC and ECG", "Pneumatics", "Internal wiring")


def exploded(name, group, it):
    if group == "Enclosure" and (it.des in ("Lid", "S1", "LED1", "LED2", "LED3") or (it.des == "Screw" and it.at[2] > 60)):
        return (0, 0, 95)
    if group in ("Main board", "Safety board"):
        return (0, 0, 38)
    return (0, 0, 0)


VIEWS = {
    "bench_full": dict(keep=lambda n, g, i: n[0] == "A", size=1800, elev=34, azim=-62),
    "bench_open": dict(keep=lambda n, g, i: n[0] == "A" and g in BOX_GROUPS and not (g == "Enclosure" and (i.des in ("Lid", "S1", "LED1", "LED2", "LED3") or i.at[2] > 60)),
                       size=1700, elev=52, azim=-68),
    "bench_exploded": dict(keep=lambda n, g, i: n[0] == "A" and g in BOX_GROUPS and g != "Internal wiring", size=1700, elev=24, azim=-58, lift=exploded),
    "optode_exploded": dict(keep=lambda n, g, i: n[0] == "A" and g == "Optode head" and i.des != "Strap", size=1300, elev=22, azim=-60,
                            lift=lambda n, g, i: (0, 0, {"Holder": 0, "Window": 10, "U7A": 20, "U7B": 20, "Optode board": 34, "R35": 42, "R36": 42, "C10": 42, "C11": 42, "C12": 42, "C13": 42, "D1": 52, "D2": 52, "U8": 62, "Cover": 92, "Screw": 108}.get(i.des, 0))),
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
        bad = check()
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
