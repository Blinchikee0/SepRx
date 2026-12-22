"""Fusion script: builds the complete SepRx assembly as native solid bodies.

How to run: Utilities > Add-Ins > Scripts and Add-Ins (Shift+S), press +, choose the folder that holds this
file, select SepRx_Assembly and press Run. It opens a new design, builds three assemblies (bench rig, wearable
patch, ImmunoChip reader) and saves SepRx.f3d, SepRx.step and a picture in the folder "out" next to this file.

The geometry is described in csg.py, components.py, printed.py, boards.py, harness.py and assemblies.py. Change the
numbers there and run the script again. Values of parts and the ends of the wires are read from hardware/electronics,
the models of bought parts from hardware/cad/vendor, so keep this folder inside the repository. Nothing outside this
folder is changed.
"""
import importlib
import os
import sys
import time
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.realpath(__file__))
OUT = os.path.join(HERE, "out")
VENDOR = [os.path.join(HERE, "..", "..", "vendor", d) for d in ("step", "derived")]
CM = 0.1                                   # Fusion works in centimetres


def load_model():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    for n in ("circuit", "cables", "csg", "components", "printed", "boards", "harness", "assemblies"):
        sys.modules.pop(n, None)            # Fusion keeps old modules between two runs
    return [importlib.import_module(n) for n in ("csg", "components", "printed", "assemblies")]


class BRepBackend:
    """Turns the shared solid description into temporary B-Rep bodies.

    Every result is a list of bodies. Normally it has one entry; if Fusion refuses to join two bodies they stay
    separate and the problem is written to the log.
    """

    def __init__(self, csg, log):
        self.csg, self.log, self.name = csg, log, ""
        self.tmp = adsk.fusion.TemporaryBRepManager.get()
        kinds = adsk.fusion.BooleanTypes
        self.kind = {"union": kinds.UnionBooleanType, "cut": kinds.DifferenceBooleanType, "common": kinds.IntersectionBooleanType}

    def _point(self, m, p):
        q = self.csg.apply(m, p)
        return adsk.core.Point3D.create(q[0] * CM, q[1] * CM, q[2] * CM)

    def _dir(self, m, v):
        return adsk.core.Vector3D.create(*self.csg.turn(m, v))

    def _box(self, m, sx, sy, sz, x=0.0, y=0.0):
        frame = adsk.core.OrientedBoundingBox3D.create(self._point(m, (x, y, sz / 2)), self._dir(m, (1, 0, 0)), self._dir(m, (0, 1, 0)),
                                                       sx * CM, sy * CM, sz * CM)
        return self.tmp.createBox(frame)

    def _bar(self, m, p, q, r1, r2):
        return self.tmp.createCylinderOrCone(self._point(m, p), r1 * CM, self._point(m, q), r2 * CM)

    def leaf(self, kind, d, m):
        if kind == "box":
            return [self._box(m, *d)]
        if kind == "cone":
            return [self._bar(m, (0, 0, 0), (0, 0, d[2]), d[0], d[1])]
        if kind == "bar":
            return [self._bar(m, d[0], d[1], d[2], d[2])]
        if kind == "path":
            points, r = d
            parts = [[self._bar(m, p, q, r, r)] for p, q in zip(points, points[1:])]
            # the balls are a hair larger than the bar, so that the joints cut cleanly instead of only touching
            return self.union(parts + [self.leaf("ball", (r * 1.003,), self.csg.matmul(m, self.csg.shift(*p))) for p in points[1:-1]])
        if kind == "ball":
            return [self.tmp.createSphere(self._point(m, (0, 0, 0)), d[0] * CM)]
        if kind == "ring":
            return [self.tmp.createTorus(self._point(m, (0, 0, 0)), self._dir(m, (0, 0, 1)), d[0] * CM, d[1] * CM)]
        if kind == "rbox":
            sx, sy, sz, r = d
            ax, ay = sx / 2 - r, sy / 2 - r
            parts = [[self._box(m, 2 * ax, sy, sz)], [self._box(m, sx, 2 * ay, sz)]] if ax > 0.01 and ay > 0.01 else []
            parts += [[self._bar(m, (x, y, 0), (x, y, sz), r, r)] for x in (-ax, ax) for y in (-ay, ay)]
            count = len(self.log)
            joined = self.union(parts)
            if len(joined) == 1:
                return joined
            del self.log[count:]
            self.log.append("%s: square corners used instead of a %.1f mm radius" % (self.name, r))
            return [self._box(m, sx, sy, sz)]
        raise ValueError(kind)

    def _boolean(self, target, tool, op):
        try:
            return bool(self.tmp.booleanOperation(target, tool, self.kind[op]))
        except RuntimeError:
            return False

    def union(self, parts):
        flat = [b for p in parts for b in p]
        out = [flat[0]]
        for b in flat[1:]:
            if not self._boolean(out[0], b, "union"):
                out.append(b)
        if len(out) > 1:
            self.log.append("%s: %d bodies could not be joined" % (self.name, len(out) - 1))
        return out

    def cut(self, parts):
        for tool in [b for p in parts[1:] for b in p]:
            for body in parts[0]:
                if not self._boolean(body, self.tmp.copy(tool) if len(parts[0]) > 1 else tool, "cut"):
                    self.log.append("%s: one cut was skipped" % self.name)
        return parts[0]

    def common(self, parts):
        for other in parts[1:]:
            if not self._boolean(parts[0][0], other[0], "common"):
                self.log.append("%s: one intersection was skipped" % self.name)
        return parts[0]


class Paint:
    """Plain colours made from a plastic appearance of the Fusion library."""

    def __init__(self, app, design, colors):
        self.design, self.colors, self.done = design, colors, {}
        self.base = None
        for i in range(app.materialLibraries.count):
            lib = app.materialLibraries.item(i)
            for name in ("Plastic - Matte (Yellow)", "Plastic - Matte (White)", "Paint - Enamel Glossy (Yellow)"):
                try:
                    found = lib.appearances.itemByName(name)
                except RuntimeError:
                    found = None
                if found:
                    self.base = found
                    return

    def get(self, key):
        if key not in self.done:
            self.done[key] = self._make(key)
        return self.done[key]

    def _make(self, key):
        if not self.base:
            return None
        look = self.design.appearances.addByCopy(self.base, "SepRx " + key)
        value = adsk.core.Color.create(*self.colors[key], 255)
        props = look.appearanceProperties
        for i in range(props.count):
            p = adsk.core.ColorProperty.cast(props.item(i))
            if p and not p.isReadOnly:
                p.value = value
        return look


def to_matrix(m):
    out = adsk.core.Matrix3D.create()
    for r in range(3):
        for k in range(4):
            out.setCell(r, k, m[r][k] * (CM if k == 3 else 1.0))
    return out


class Builder:
    def __init__(self, app, design, model, progress):
        self.csg, components, _, self.assemblies = model
        self.log, self.progress, self.known, self.count = [], progress, {}, 0
        self.backend = BRepBackend(self.csg, self.log)
        self.paint = Paint(app, design, components.COLOR)
        self.root = design.rootComponent
        self.importer, self.models = app.importManager, {}

    def folder(self, parent, name, number, x=0.0):
        occ = parent.occurrences.addNewComponent(to_matrix(self.csg.shift(x, 0, 0)))
        occ.component.name = name
        occ.component.partNumber = number
        return occ.component

    def ready_model(self, comp, name, m):
        """Put a ready STEP model into a component. The file is imported once and then reused."""
        if name in self.models:
            comp.occurrences.addExistingComponent(self.models[name], to_matrix(m))
            return
        path = next((p for p in (os.path.join(d, name + ".step") for d in VENDOR) if os.path.exists(p)), None)
        if not path:
            self.log.append("%s: the model %s.step is missing in hardware/cad/vendor" % (comp.name, name))
            return
        holder = comp.occurrences.addNewComponent(to_matrix(m)).component
        holder.name = name
        options = self.importer.createSTEPImportOptions(os.path.normpath(path))
        options.isViewFit = False
        if self.importer.importToTarget2(options, holder) is None:
            self.log.append("%s: Fusion did not read %s.step" % (comp.name, name))
        self.models[name] = holder

    def place(self, group, item):
        m = to_matrix(self.csg.pose(item.at, item.rot))
        part = item.part
        if id(part) in self.known:
            group.occurrences.addExistingComponent(self.known[id(part)], m)
            return
        comp = group.occurrences.addNewComponent(m).component
        comp.name = part.name
        comp.partNumber = part.number
        comp.description = part.description() + ("; BOM: " + part.ref if part.ref else "")
        self.known[id(part)] = comp
        for label, color, solid in part.bodies:
            if color is None:
                for name, place in self.csg.stock_models(solid):
                    self.ready_model(comp, name, place)
                continue
            self.backend.name = "%s / %s" % (part.name, label)
            for body in self.csg.evaluate(solid, self.backend):
                made = comp.bRepBodies.add(body)
                if not made:
                    self.log.append(self.backend.name + ": body was not created")
                    continue
                made.name = label
                look = self.paint.get(color)
                if look:
                    made.appearance = look

    def run(self):
        plan = self.assemblies.build()
        total = sum(len(items) for _, _, groups in plan for _, items in groups)
        self.progress.show("SepRx", "Building %v of %m parts", 0, total)
        for name, x, groups in plan:
            top = self.folder(self.root, "SepRx " + name, "SPX-%s-000" % name[0], x)
            for k, (label, items) in enumerate(groups):
                group = self.folder(top, label, "SPX-%s-0%d0" % (name[0], k + 1))
                for item in items:
                    if self.progress.wasCancelled:
                        return False
                    try:
                        self.place(group, item)
                    except Exception as err:
                        self.log.append("%s %s: %s" % (item.des, item.part.name, str(err).strip().splitlines()[-1]))
                    self.count += 1
                    self.progress.progressValue = self.count
        return True


def export(app, design, log):
    os.makedirs(OUT, exist_ok=True)
    saved = []
    manager = design.exportManager
    for name, make in (("SepRx.f3d", manager.createFusionArchiveExportOptions), ("SepRx.step", manager.createSTEPExportOptions)):
        path = os.path.join(OUT, name)
        try:
            if manager.execute(make(path)):
                saved.append(name)
            else:
                log.append(name + " was not exported, use File > Export")
        except Exception as err:
            log.append("%s was not exported (%s), use File > Export" % (name, str(err).strip().splitlines()[-1]))
    view = app.activeViewport
    camera = view.camera
    camera.viewOrientation = adsk.core.ViewOrientations.IsoTopRightViewOrientation
    camera.isFitView = True
    view.camera = camera
    view.fit()
    if view.saveAsImageFile(os.path.join(OUT, "SepRx.png"), 1920, 1080):
        saved.append("SepRx.png")
    return saved


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    progress = None
    try:
        started = time.time()
        model = load_model()
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        try:                                # newer versions separate part, assembly and hybrid designs
            design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
        except Exception:
            pass
        design.designType = adsk.fusion.DesignTypes.DirectDesignType
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        progress = ui.createProgressDialog()
        builder = Builder(app, design, model, progress)
        finished = builder.run()
        progress.hide()
        if not finished:
            ui.messageBox("Stopped. The unfinished design stays open.", "SepRx")
            return
        saved = export(app, design, builder.log)
        with open(os.path.join(OUT, "build_log.txt"), "w", encoding="utf-8") as f:
            f.write("%d parts placed, %d different components, %.0f s\n" % (builder.count, len(builder.known), time.time() - started))
            f.write("\n".join(builder.log) + "\n")
        ui.messageBox("%d parts placed, %d different components.\nSaved in %s: %s\nMessages in build_log.txt: %d"
                      % (builder.count, len(builder.known), OUT, ", ".join(saved), len(builder.log)), "SepRx")
    except Exception:
        if progress:
            progress.hide()
        ui.messageBox("The script stopped:\n" + traceback.format_exc(), "SepRx")
