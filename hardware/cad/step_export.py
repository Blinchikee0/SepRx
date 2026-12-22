"""Write the three assemblies as STEP files that Fusion, FreeCAD and other CAD programs open directly.

    pip install cadquery-ocp-novtk==8.0.1.1.0
    python hardware/cad/step_export.py                # all three
    python hardware/cad/step_export.py bench reader

The files hold exact solids, not meshes: own parts are built here from the same description that the Fusion script
uses, bought parts are copied from vendor/. The tree is assembly > group > part, with names and colours. Every own
body is compared with the mesh used for the collision check, and the finished file is read back and counted.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "vendor")]
import seprx_cad as cad  # noqa: E402
import assemblies  # noqa: E402
import components  # noqa: E402
import csg  # noqa: E402
import prepare as occ  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeWire, BRepBuilderAPI_TransitionMode  # noqa: E402
from OCP.BRepCheck import BRepCheck_Analyzer  # noqa: E402
from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell  # noqa: E402
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere, BRepPrimAPI_MakeTorus  # noqa: E402
from OCP.collections import List_TopoDS_Shape, Sequence_TDF_Label  # noqa: E402
from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402
from OCP.Interface import Interface_Static  # noqa: E402
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain  # noqa: E402
from OCP.STEPCAFControl import STEPCAFControl_Writer  # noqa: E402
from OCP.STEPControl import STEPControl_StepModelType  # noqa: E402
from OCP.TCollection import TCollection_ExtendedString  # noqa: E402
from OCP.TDataStd import TDataStd_Name  # noqa: E402
from OCP.TopLoc import TopLoc_Location  # noqa: E402
from OCP.TopoDS import TopoDS_Compound  # noqa: E402
from OCP.XCAFDoc import XCAFDoc_ColorType  # noqa: E402

FILES = {"bench": "A", "patch": "B", "reader": "C"}


def location(m):
    t = gp_Trsf()
    t.SetValues(*[float(v) for row in m for v in row])
    return TopLoc_Location(t)


def shape_list(shapes):
    out = List_TopoDS_Shape()
    for s in shapes:
        out.Append(s)
    return out


def compound(shapes):
    out, b = TopoDS_Compound(), BRep_Builder()
    b.MakeCompound(out)
    for s in shapes:
        b.Add(out, s)
    return out


def volume(shape):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p)
    return p.Mass()


class SolidBackend:
    """The same tree of primitives and booleans as in csg.py, built as exact B-Rep solids."""

    def _bar(self, p, q, r1, r2):
        d = np.subtract(q, p)
        axis = gp_Ax2(gp_Pnt(*map(float, p)), gp_Dir(*map(float, d)))
        h = float(np.linalg.norm(d))
        return (BRepPrimAPI_MakeCylinder(axis, r1, h) if abs(r1 - r2) < 1e-9 else BRepPrimAPI_MakeCone(axis, r1, r2, h)).Shape()

    def _box(self, sx, sy, sz):
        return BRepPrimAPI_MakeBox(gp_Pnt(-sx / 2, -sy / 2, 0.0), gp_Pnt(sx / 2, sy / 2, sz)).Shape()

    def leaf(self, kind, d, m):
        if kind == "box":
            s = self._box(*d)
        elif kind == "cone":
            s = self._bar((0, 0, 0), (0, 0, d[2]), d[0], d[1])
        elif kind == "bar":
            s = self._bar(d[0], d[1], d[2], d[2])
        elif kind == "path":
            s = self._path(*d)
        elif kind == "ball":
            s = BRepPrimAPI_MakeSphere(d[0]).Shape()
        elif kind == "ring":
            s = BRepPrimAPI_MakeTorus(d[0], d[1]).Shape()
        elif kind == "rbox":
            sx, sy, sz, r = d
            ax, ay = sx / 2 - r, sy / 2 - r
            parts = [self._bar((x, y, 0), (x, y, sz), r, r) for x in {-ax, ax} for y in {-ay, ay}]
            parts += [self._box(*b) for b in ((2 * ax, sy, sz), (sx, 2 * ay, sz)) if min(b) > 0.01]
            s = self.union(parts)
        else:
            raise ValueError(kind)
        return s.Moved(location(m))

    def _path(self, points, r):
        """Bar with mitred corners, swept along the polyline."""
        line = BRepBuilderAPI_MakePolygon()
        for p in points:
            line.Add(gp_Pnt(*p))
        way = np.subtract(points[1], points[0])
        ring = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*points[0]), gp_Dir(*map(float, way))), r)).Edge()
        pipe = BRepOffsetAPI_MakePipeShell(line.Wire())
        pipe.SetMode(False)
        pipe.SetTransitionMode(BRepBuilderAPI_TransitionMode.BRepBuilderAPI_RightCorner)
        pipe.Add(BRepBuilderAPI_MakeWire(ring).Wire(), False, False)
        pipe.Build()
        if not pipe.IsDone() or not pipe.MakeSolid():
            raise ValueError("a wire could not be swept")
        return pipe.Shape()

    def _run(self, op, first, rest):
        op.SetArguments(shape_list([first]))
        op.SetTools(shape_list(rest))
        op.Build()
        if not op.IsDone():
            raise ValueError("a boolean operation failed")
        clean = ShapeUpgrade_UnifySameDomain(op.Shape(), True, True, False)
        clean.Build()
        return clean.Shape()

    def union(self, parts):
        return self._run(BRepAlgoAPI_Fuse(), parts[0], parts[1:]) if len(parts) > 1 else parts[0]

    def cut(self, parts):
        return self._run(BRepAlgoAPI_Cut(), parts[0], parts[1:])

    def common(self, parts):
        out = parts[0]
        for p in parts[1:]:
            out = self._run(BRepAlgoAPI_Common(), out, [p])
        return out


class Writer:
    def __init__(self):
        self.doc, self.shapes, self.colors = occ.new_doc()
        self.models, self.parts, self.off, self.solids = {}, {}, [], 0

    def name(self, label, text):
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(text))
        return label

    def model(self, key):
        """A ready model of a bought part, stored once and used many times."""
        if key not in self.models:
            path = next(p for p in (occ.STEP / (key + ".step"), occ.DERIVED / (key + ".step")) if p.exists())
            solids = occ.painted(path)
            body = compound([s.Moved(place) for s, place, _ in solids])
            label = self.name(self.shapes.AddShape(body, False), key)
            colors = [c for _, _, faces in solids for _, c in faces]
            main = max(set(colors), key=colors.count)
            self.colors.SetColor(label, occ.to_color(main), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
            for _, place, faces in solids:
                for f, c in faces:
                    if c != main:
                        sub = self.shapes.AddSubShape(label, f.Moved(place))
                        if not sub.IsNull():
                            self.colors.SetColor(sub, occ.to_color(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
            self.models[key] = (label, len(solids))
        return self.models[key]

    def part(self, part):
        if id(part) not in self.parts:
            top, count = self.name(self.shapes.NewShape(), part.name), 0
            for label, color, solid in part.bodies:
                if color is None:
                    for key, m in csg.stock_models(solid):
                        ready, n = self.model(key)
                        self.shapes.AddComponent(top, ready, location(m))
                        count += n
                    continue
                shape = csg.evaluate(solid, SolidBackend())
                if not BRepCheck_Analyzer(shape).IsValid():
                    self.off.append("%s / %s is not a valid solid" % (part.name, label))
                want, got = cad.to_mesh(solid, 160).volume(), volume(shape)
                if abs(got - want) > 0.01 * want + 0.3:
                    self.off.append("%s / %s: %.1f mm3 here, %.1f mm3 in the mesh" % (part.name, label, got, want))
                body = self.name(self.shapes.AddShape(shape, False), label)
                self.colors.SetColor(body, occ.to_color(components.COLOR[color]), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
                self.shapes.AddComponent(top, body, TopLoc_Location())
                count += sum(1 for _ in occ.explore(shape, occ.SOLID))
            self.parts[id(part)] = (top, count)
        return self.parts[id(part)]

    def assembly(self, name, groups):
        root = self.name(self.shapes.NewShape(), "SepRx " + name)
        for title, items in groups:
            group = self.name(self.shapes.NewShape(), title)
            for it in items:
                label, n = self.part(it.part)
                self.name(self.shapes.AddComponent(group, label, location(csg.pose(it.at, it.rot))), it.des)
                self.solids += n
            self.name(self.shapes.AddComponent(root, group, TopLoc_Location()), title)
        self.shapes.UpdateAssemblies()

    def save(self, path):
        w = STEPCAFControl_Writer()
        Interface_Static.SetIVal_s("write.surfacecurve.mode", 0)      # leaves out data every reader can recompute, half the size
        w.SetColorMode(True)
        w.SetNameMode(True)
        if not w.Transfer(self.doc, STEPControl_StepModelType.STEPControl_AsIs):
            raise ValueError("the assembly could not be translated")
        w.Write(str(path))


def count_solids(path):
    doc, shapes, _ = occ.new_doc()
    occ.read(path, doc)
    free = Sequence_TDF_Label()
    shapes.GetFreeShapes(free)
    return sum(1 for i in range(free.Length()) for _ in occ.explore(shapes.GetShape_s(free.Value(i + 1)), occ.SOLID))


def main():
    ok, table, marks = True, HERE / "fusion" / "step_files.json", {}
    for key in sys.argv[1:] or FILES:
        out = HERE / "fusion" / ("SepRx_%s.step" % key)
        for name, _, groups in assemblies.build():
            if name[0] == FILES[key]:
                w = Writer()
                w.assembly(name, groups)
                w.save(out)
                found = count_solids(out)
                print("%s: %d parts, %d solids written, %d read back, %.1f MB" % (out.name, sum(len(i) for _, i in groups), w.solids, found, out.stat().st_size / 1e6))
                print("\n".join(w.off) or "all own bodies have the same volume as the mesh model")
                good = found == w.solids and not w.off
                ok = ok and good
                if good:
                    marks[out.name] = assemblies.fingerprint(groups)
    marks = {**(json.loads(table.read_text(encoding="utf-8")) if table.exists() else {}), **marks}
    table.write_text(json.dumps(marks, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
