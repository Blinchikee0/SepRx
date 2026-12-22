"""Turn the STEP models of bought parts into meshes for the renders, the collision check and the tests.

    pip install cadquery-ocp-novtk==8.0.1.1.0
    python hardware/cad/vendor/prepare.py

Writes derived/*.step (two models that needed a change) and meshes.npz. Everything else in the repository works from
meshes.npz, so this package is needed only after a change of models.csv.
"""
import pathlib

import manifold3d
import numpy as np
from manifold3d import Manifold, Mesh
from OCP.BRep import BRep_Tool
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepTools import BRepTools
from OCP.collections import Sequence_TDF_Label
from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_Orientation, TopAbs_ShapeEnum
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_ColorTool, XCAFDoc_ColorType, XCAFDoc_DocumentTool, XCAFDoc_ShapeTool

HERE = pathlib.Path(__file__).resolve().parent
STEP, DERIVED = HERE / "step", HERE / "derived"
FACE, SOLID = TopAbs_ShapeEnum.TopAbs_FACE, TopAbs_ShapeEnum.TopAbs_SOLID


def new_doc():
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    return doc, XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()), XCAFDoc_DocumentTool.ColorTool_s(doc.Main())


def read(path, doc):
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    if reader.ReadFile(str(path)) != IFSelect_RetDone or not reader.Transfer(doc):
        raise ValueError("cannot read " + str(path))


def explore(shape, kind):
    e = TopExp_Explorer(shape, kind)
    while e.More():
        yield e.Current()
        e.Next()


def label_color(label):
    c = Quantity_Color()
    for kind in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if XCAFDoc_ColorTool.GetColor_s(label, kind, c):
            return tuple(min(255, int(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)))) for v in (c.Red(), c.Green(), c.Blue()))
    return None


def leaves(label, place=None, color=None):
    """Every simple shape under a label as (shape, colour, {face hash: [(face, colour)]})."""
    place = place or TopLoc_Location()
    color = label_color(label) or color
    if XCAFDoc_ShapeTool.IsReference_s(label):
        target = TDF_Label()
        XCAFDoc_ShapeTool.GetReferredShape_s(label, target)
        yield from leaves(target, place.Multiplied(XCAFDoc_ShapeTool.GetLocation_s(label)), color)
        return
    parts = Sequence_TDF_Label()
    if XCAFDoc_ShapeTool.IsAssembly_s(label):
        XCAFDoc_ShapeTool.GetComponents_s(label, parts, False)
        for i in range(parts.Length()):
            yield from leaves(parts.Value(i + 1), place, color)
        return
    faces = []
    XCAFDoc_ShapeTool.GetSubShapes_s(label, parts)
    for i in range(parts.Length()):
        c = label_color(parts.Value(i + 1))
        if c:
            faces.append((XCAFDoc_ShapeTool.GetShape_s(parts.Value(i + 1)), c))
    yield XCAFDoc_ShapeTool.GetShape_s(label), place, color, faces


def painted(path):
    """Every solid of a STEP file as (solid, placement, [(face, colour)])."""
    doc, shapes, _ = new_doc()
    read(path, doc)
    free = Sequence_TDF_Label()
    shapes.GetFreeShapes(free)
    out = []
    for i in range(free.Length()):
        for shape, place, color, marked in leaves(free.Value(i + 1)):
            table = {}
            for sub, c in sorted(marked, key=lambda m: m[0].ShapeType() == FACE):       # faces win over solids
                for f in explore(sub, FACE):
                    table[hash(f)] = c
            for solid in explore(shape, SOLID):
                out.append((solid, place, [(f, table.get(hash(f), color or (160, 160, 165))) for f in explore(solid, FACE)]))
    return out


def triangles(solid, place, faces, fine):
    BRepMesh_IncrementalMesh(solid, fine, False, 0.6, False)
    V, F, C, n = [], [], [], 0
    move = place.Transformation()
    for face, color in faces:
        where = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(TopoDS.Face(face), where)
        if t is None:
            continue
        m = move.Multiplied(where.Transformation())
        pts = [t.Node(k + 1).Transformed(m) for k in range(t.NbNodes())]
        tri = np.array([t.Triangle(k + 1).Get() for k in range(t.NbTriangles())]).reshape(-1, 3) - 1
        if face.Orientation() == TopAbs_Orientation.TopAbs_REVERSED:
            tri = tri[:, ::-1]
        V.append(np.array([(p.X(), p.Y(), p.Z()) for p in pts]))
        F.append(tri + n)
        C += [color] * len(tri)
        n += len(pts)
    V, F, C = np.vstack(V), np.vstack(F), np.array(C, np.uint8)
    V, back = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    F = back.reshape(-1)[F]
    good = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return V, F[good], C[good]


def write(path, colored):
    """Save [(shape, [(face, colour)])] as a STEP file with colours."""
    doc, shapes, colors = new_doc()
    for shape, faces in colored:
        label = shapes.AddShape(shape, False)
        for face, c in faces:
            sub = shapes.AddSubShape(label, face)
            if not sub.IsNull():
                colors.SetColor(sub, to_color(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    writer.Write(str(path))


def to_color(rgb):
    return Quantity_Color(*[(v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in rgb], Quantity_TypeOfColor.Quantity_TOC_RGB)


def cut_leads(name, below):
    """The library model has uncut leads. On a finished board they are trimmed under the solder joint."""
    out = []
    for solid, _, faces in painted(STEP / (name + ".step")):
        keep = BRepPrimAPI_MakeBox(gp_Pnt(-50, -50, -below), gp_Pnt(50, 50, 50)).Shape()
        op = BRepAlgoAPI_Common(solid, keep)
        table = []
        for face, c in faces:
            if not op.IsDeleted(face):
                table += [(f, c) for f in (list(op.Modified(face)) or [face])]
        out.append((op.Shape(), table))
    write(DERIVED / (name + "_cut.step"), out)


def take_connector():
    """The STEMMA QT socket (JST SH, 4 pins) of the Adafruit SHT40 board as a model of its own, opening towards +x."""
    solid, place, faces = painted(STEP / "adafruit_sht40.step")[8]
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(-22.73, -8.89, -1.57))
    where = TopLoc_Location(move).Multiplied(place)
    write(DERIVED / "jst_sh4.step", [(solid.Moved(where), [(f.Moved(where), c) for f, c in faces])])


def closed(V, F):
    try:
        m = Manifold(Mesh(V.astype(np.float32), F.astype(np.uint32)))
    except getattr(manifold3d, "ManifoldError", ValueError):       # raised since version 4 of the library
        return False
    return not m.is_empty() and m.volume() > 0


def main():
    DERIVED.mkdir(exist_ok=True)
    cut_leads("to220", 3.0)
    take_connector()
    data = {}
    for path in sorted([*STEP.glob("*.step"), *DERIVED.glob("*.step")]):
        V, F, C, S, n = [], [], [], [], 0
        for k, (solid, place, faces) in enumerate(painted(path)):
            for fine in (0.08, 0.03, 0.15):
                BRepTools.Clean_s(solid)
                v, f, c = triangles(solid, place, faces, fine)
                if closed(v, f):
                    break
            else:
                print(path.stem, "solid", k, "is not closed, its outer shape is used for the collision check")
            V.append(v)
            F.append(f + n)
            C.append(c)
            S.append(np.full(len(f), k, np.uint8))
            n += len(v)
        palette, index = np.unique(np.vstack(C), axis=0, return_inverse=True)
        data[path.stem + ".v"] = np.vstack(V).astype(np.float32)
        data[path.stem + ".f"] = np.vstack(F).astype(np.uint16 if n < 65536 else np.uint32)
        data[path.stem + ".c"] = index.reshape(-1).astype(np.uint8)
        data[path.stem + ".p"] = palette
        data[path.stem + ".s"] = np.concatenate(S)
    np.savez_compressed(HERE / "meshes.npz", **data)
    print(len(data) // 5, "models,", (HERE / "meshes.npz").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
