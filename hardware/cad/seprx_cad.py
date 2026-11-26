"""Parametric CAD for SepRx (manifold3d CSG).  All dimensions in millimetres.

Parts
-----
Bench prototype (Step 2, print it now):
    optode_holder        NIRS optode holder: LED + 2 detectors at 15 / 30 mm, forearm curvature
    bench_box_base/lid   controller enclosure: ESP32, pump, NO valve, safety board, STOP button
Wearable patch v1 (Step 3, concept prototype):
    patch_base/lid       55 x 35 x 12 mm housing, 3 optical apertures, ribs, pneumatic port, strap tabs
    cuff_bladder         60 x 200 mm TPU bladder template (welded seam 5 mm)
ImmunoChip (Step 4):
    cartridge            ID-1 card 85.6 x 54 x 3 mm, inlet well (100 µL), zones A/B/C, waste, vents
    reader_dock          cartridge receiver: pogo pins, pneumatic O-ring ports, Peltier pocket, optical window
    reader_layout        300 x 250 x 200 mm reader, module envelopes (assembly visualisation)

Every part returns (Manifold, meta) where meta holds material, notes, key dimensions
and section planes used by the drawing generator.
"""
from __future__ import annotations

import struct
from typing import Dict, Tuple

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

SEG = 64


# ----------------------------------------------------------------- primitives
def box(sx, sy, sz, x=0.0, y=0.0, z=0.0, center_xy=True) -> Manifold:
    m = Manifold.cube((sx, sy, sz), False)
    if center_xy:
        m = m.translate((-sx / 2, -sy / 2, 0))
    return m.translate((x, y, z))


def cyl(r, h, x=0.0, y=0.0, z=0.0, r2=None) -> Manifold:
    return Manifold.cylinder(h, r, r if r2 is None else r2, SEG).translate((x, y, z))


def rbox(sx, sy, sz, r, x=0.0, y=0.0, z=0.0) -> Manifold:
    """Box with rounded vertical edges."""
    cs = CrossSection.square((sx - 2 * r, sy - 2 * r), True).offset(r, JoinType.Round, 2.0, SEG)
    return Manifold.extrude(cs, sz).translate((x, y, z))


def union(*ms) -> Manifold:
    out = ms[0]
    for m in ms[1:]:
        out = out + m
    return out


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


# ======================================================== BENCH: optode holder
OPT = dict(L=66.0, W=24.0, H=8.0, R_arm=45.0, led_x=0.0, pd1_x=15.0, pd2_x=30.0, x0=-14.0,
           led_d=5.2, aperture=3.0, opt101=(10.2, 7.2), pocket_depth=5.0, slot=(3.2, 19.0))


def optode_holder() -> Tuple[Manifold, Dict]:
    p = OPT
    L, W, H = p["L"], p["W"], p["H"]
    xc = p["x0"] + L / 2
    body = rbox(L, W, H, 3.0, x=xc)
    # concave underside following the forearm (cylinder axis along X)
    R = p["R_arm"]
    arm = Manifold.cylinder(L + 10, R, R, 128).rotate((0, 90, 0)).translate((p["x0"] - 5, 0, -R + 1.6))
    body = body - arm
    # LED: Ø5.2 counterbore from top, Ø3 aperture to skin
    body = body - cyl(p["led_d"] / 2, H, p["led_x"], 0, H - p["pocket_depth"]) - cyl(p["aperture"] / 2, H + 2, p["led_x"], 0, -1)
    # detectors: OPT101 DIP-8 pocket from top + Ø3 aperture
    for x in (p["pd1_x"], p["pd2_x"]):
        body = body - box(*p["opt101"], p["pocket_depth"] + 1, x=x, z=H - p["pocket_depth"])
        body = body - cyl(p["aperture"] / 2, H + 2, x, 0, -1)
    # wire channel on top
    body = body - box(L - 8, 3.0, 1.5, x=xc, z=H - 1.5)
    # strap slots
    for x in (p["x0"] + 5.0, p["x0"] + L - 5.0):
        body = body - box(p["slot"][0], p["slot"][1], H + 2, x=x, z=-1)
    meta = {
        "title": "Optode holder (bench NIRS, Step 2)",
        "material": "PETG or TPU 95A, BLACK (opaque), 0.2 mm layers, 100% infill around apertures",
        "notes": ["LED (760/850 nm, 5 mm or dual-wavelength) in the Ø5.2 counterbore",
                  "2x OPT101 (DIP-8) face-down in the pockets; photodiode window over the Ø3 aperture",
                  "source-detector distances 15 mm and 30 mm (SRS geometry)",
                  "seal apertures with 0.5 mm clear PMMA/PET discs; black silicone between parts",
                  "underside radius 45 mm follows the forearm; 19 mm strap through end slots"],
        "dims": [("top", (p["led_x"], 0), (p["pd1_x"], 0), -9, "15"), ("top", (p["led_x"], 0), (p["pd2_x"], 0), -13, "30")],
        "sections": {"front": 0.0},
    }
    return body, meta


# ====================================================== BENCH: controller box
BOX = dict(L=130.0, W=90.0, H=50.0, wall=2.4, lid=3.0)


def bench_box_base() -> Tuple[Manifold, Dict]:
    b = BOX
    L, W, H, t = b["L"], b["W"], b["H"], b["wall"]
    shell = rbox(L, W, H, 4.0) - rbox(L - 2 * t, W - 2 * t, H, 2.0, z=t)
    # board posts (ESP32-S3-DevKitC on 70x50 perfboard), M3 heat-set inserts Ø4.2
    for x in (-50.0, 20.0):
        for y in (-25.0, 25.0):
            shell = shell + (cyl(3.5, 8, x, y, t) - cyl(2.1, 9, x, y, t))
    # pump cradle (Ø27 mm BP pump) and valve clip
    groove = Manifold.cylinder(40, 13.8, 13.8, SEG).rotate((0, 90, 0)).translate((22, 18, t + 12 + 13.8 - 6))
    shell = shell + (box(32, 30, 12, x=42, y=18, z=t) - groove)
    shell = shell + (box(16, 14, 10, x=42, y=-22, z=t) - box(12, 16, 9, x=42, y=-22, z=t + 2))
    # wall openings: USB-C, tube port Ø6, cable gland M12 for optode cable, vents
    shell = shell - box(t * 3, 12, 7, x=-L / 2, y=-25, z=t + 9)
    shell = shell - cyl(3.0, t * 3, 0, 0, 0).rotate((0, 90, 0)).translate((L / 2 - t, 18, 25))
    shell = shell - cyl(6.1, t * 3, 0, 0, 0).rotate((0, 90, 0)).translate((-L / 2 - t, 20, 25))
    for i in range(6):
        shell = shell - box(2.0, t * 3, 18, x=-30 + 8 * i, y=W / 2, z=12)
    meta = {"title": "Bench controller box — base", "material": "PETG, 3 walls, 25% infill",
            "notes": ["posts for M3 heat-set inserts (Ø4.2 x 5.7)", "pump cradle Ø27.6, valve clip 12 x 16 mm",
                      "USB-C slot 12 x 7, Ø6 tube port (to cuff), M12 gland for optode cable, side vents"],
            "dims": [], "sections": {"top": 10.0}}
    return shell, meta


def bench_box_lid() -> Tuple[Manifold, Dict]:
    b = BOX
    L, W, t = b["L"], b["W"], b["lid"]
    lid = rbox(L, W, t, 4.0) + (rbox(L - 2 * b["wall"] - 0.4, W - 2 * b["wall"] - 0.4, 3.0, 2.0, z=-3.0)
                                - rbox(L - 2 * b["wall"] - 4.4, W - 2 * b["wall"] - 4.4, 3.0, 1.0, z=-3.0))
    lid = lid - cyl(11.25, 10, 40, -15, -5)          # Ø22.5 emergency STOP (mushroom, NC contact)
    for i, x in enumerate((-45.0, -35.0, -25.0)):    # 3 status LEDs Ø5
        lid = lid - cyl(2.55, 10, x, 25, -5)
    lid = lid - box(30, 20, 0.6, x=-20, y=-15, z=t - 0.6)   # label recess
    meta = {"title": "Bench controller box — lid", "material": "PETG",
            "notes": ["Ø22.5 hole: latching mushroom STOP switch (wired in series with SAFE_OK chain)",
                      "status LEDs: POWER / ARMED / OCCLUSION; label recess 30 x 20"],
            "dims": [], "sections": {}}
    return lid, meta


# ================================================= WEARABLE: patch housing v1
PATCH = dict(L=55.0, W=35.0, H=12.0, wall=1.6, floor=1.6, base_h=9.0, tab=7.0,
             led_x=-15.0, pd1_x=0.0, pd2_x=15.0, ap=3.0, window=6.2, window_depth=0.8)


def patch_base() -> Tuple[Manifold, Dict]:
    p = PATCH
    L, W, t = p["L"], p["W"], p["wall"]
    outer = rbox(L, W, p["base_h"], 4.0)
    inner = rbox(L - 2 * t, W - 2 * t, p["base_h"], 2.6, z=p["floor"])
    base = outer - inner
    # strap tabs with slots on the short ends
    for s in (-1, 1):
        tab = rbox(p["tab"] + 4, W - 6, 2.4, 1.5, x=s * (L / 2 + p["tab"] / 2 - 1))
        tab = tab - box(3.0, W - 12, 4, x=s * (L / 2 + p["tab"] / 2), z=-1)
        base = base + tab
    # optical apertures + external PMMA window recesses
    for x in (p["led_x"], p["pd1_x"], p["pd2_x"]):
        base = base - cyl(p["ap"] / 2, p["floor"] + 2, x, 0, -1)
        base = base - cyl(p["window"] / 2, p["window_depth"], x, 0, -0.01)
    # internal light-isolation ribs between source and detectors
    for x in (p["led_x"] + 6.0, p["pd1_x"] + 7.5):
        base = base + box(1.0, W - 2 * t, 3.0, x=x, z=p["floor"])
    # PCB ledge (flex/rigid-flex sits at z = 4.6)
    ledge = rbox(L - 2 * t, W - 2 * t, 1.0, 2.6, z=4.6) - rbox(L - 2 * t - 2.4, W - 2 * t - 2.4, 1.0, 1.6, z=4.6)
    base = base + ledge
    # M2 screw bosses
    for x in (-L / 2 + 4.2, L / 2 - 4.2):
        for y in (-W / 2 + 4.2, W / 2 - 4.2):
            base = base + (cyl(2.3, p["base_h"] - p["floor"], x, y, p["floor"]) - cyl(0.8, p["base_h"], x, y, p["floor"]))
    # pneumatic port boss + Ø1.6 channel (barb for 1.5 mm ID tube)
    boss = cyl(2.2, 4.0, 0, 0, 0).rotate((0, 90, 0)).translate((L / 2 - 0.5, -8, 5.5))
    base = base + boss - cyl(0.8, 12, 0, 0, 0).rotate((0, 90, 0)).translate((L / 2 - 6, -8, 5.5))
    meta = {"title": "Wearable patch v1 — base (55 x 35 x 12 mm)",
            "material": "prototype: SLA tough resin or PETG; product: rigid TPU + silicone overmould",
            "notes": ["optical axis: LED x=-15, PD1 x=0 (15 mm), PD2 x=+15 (30 mm)",
                      "Ø6.2 x 0.8 recesses for PMMA windows glued with optical epoxy",
                      "1 mm ribs isolate source from detectors inside the housing",
                      "PCB ledge at z=4.6; 4x M2 bosses; Ø1.6 pneumatic channel to bladder",
                      "battery 603040 LiPo (~700 mAh) sits above the PCB — see power budget"],
            "dims": [("top", (p["led_x"], 0), (p["pd1_x"], 0), -12, "15"), ("top", (p["led_x"], 0), (p["pd2_x"], 0), -15.5, "30")],
            "sections": {"front": 0.0}}
    return base, meta


def patch_lid() -> Tuple[Manifold, Dict]:
    p = PATCH
    L, W = p["L"], p["W"]
    h = p["H"] - p["base_h"]
    lid = rbox(L, W, h, 4.0)
    lip = rbox(L - 2 * p["wall"] - 0.3, W - 2 * p["wall"] - 0.3, 1.5, 2.4, z=-1.5) - \
        rbox(L - 2 * p["wall"] - 2.7, W - 2 * p["wall"] - 2.7, 1.5, 1.4, z=-1.5)
    lid = lid + lip
    groove = rbox(L - 1.6, W - 1.6, 0.8, 3.4, z=-0.01) - rbox(L - 3.2, W - 3.2, 0.8, 2.6, z=-0.01)
    lid = lid - groove                                  # Ø1 mm silicone O-ring cord -> IP67
    for x in (-L / 2 + 4.2, L / 2 - 4.2):
        for y in (-W / 2 + 4.2, W / 2 - 4.2):
            lid = lid - cyl(1.1, h + 2, x, y, -1) - cyl(1.1, 1.21, x, y, h - 1.2, r2=2.1)
    lid = lid - cyl(1.6, h + 2, 18, 10, -1)            # light pipe Ø3.2
    lid = lid - cyl(3.0, 0.6, 18, -10, h - 0.6)        # button membrane recess
    meta = {"title": "Wearable patch v1 — lid", "material": "as base",
            "notes": ["0.8 mm groove for Ø1 mm silicone cord (IP67 target)", "Ø3.2 light pipe, Ø6 button recess",
                      "4x M2 countersunk"], "dims": [], "sections": {}}
    return lid, meta


def cuff_bladder() -> Tuple[Manifold, Dict]:
    w, l, seam = 60.0, 200.0, 5.0
    sheet = rbox(l, w, 1.2, 6.0) - rbox(l - 2 * seam, w - 2 * seam, 0.6, 3.0, z=0.3)
    sheet = sheet + (cyl(3.0, 4.0, 0, w / 2 - seam - 4, 1.0) - cyl(0.8, 6, 0, w / 2 - seam - 4, 0))
    meta = {"title": "Forearm cuff bladder (TPU, welded) — template",
            "material": "2x TPU film 0.15 mm, RF/ultrasonic weld 5 mm; port: TPU flange + Ø1.5 tube",
            "notes": ["inner chamber 190 x 50 mm; width ~40% of forearm circumference (AHA cuff rule)",
                      "place DISTAL edge of bladder 20 mm proximal to the optical head",
                      "narrow cuffs need higher pressure to occlude: verify full occlusion by linear desaturation QC",
                      "prototype alternative: paediatric BP cuff (bladder ~ 50 x 150 mm)"],
            "dims": [], "sections": {}}
    return sheet, meta


# ========================================================= IMMUNOCHIP cartridge
CARD = dict(L=85.6, W=54.0, T=3.0)


def cartridge() -> Tuple[Manifold, Dict]:
    c = CARD
    L, W, T = c["L"], c["W"], c["T"]
    card = rbox(L, W, T, 3.18)
    # orientation notch (insertion corner)
    card = card - box(8, 8, T + 2, z=-1).rotate((0, 0, 45)).translate((L / 2, W / 2, 0))
    ch_d = 0.20                                          # channel depth (bottom face, film-sealed)
    # inlet well Ø8 x 2.0 (100 µL) from top + foil-seal recess
    card = card - cyl(4.0, 2.0, -30, 12, T - 2.0) - cyl(6.0, 0.15, -30, 12, T - 0.15)
    card = card - cyl(0.6, T, -30, 12, 0)               # inlet drop to bottom network
    # channels (0.5 wide) on the bottom
    def ch(x0, y0, x1, y1, w=0.5):
        ln = float(np.hypot(x1 - x0, y1 - y0))
        ang = float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
        return box(ln + w, w, ch_d, z=0).rotate((0, 0, ang)).translate(((x0 + x1) / 2, (y0 + y1) / 2, -0.01))
    net = union(ch(-30, 12, -12, 12), ch(-12, 12, -12, -2), ch(-12, -2, 8, -2), ch(-12, 12, 8, 12),
                ch(8, 12, 22, 12), ch(8, -2, 22, -2), ch(30, 12, 30, -14), ch(22, -2, 30, -14), ch(30, -14, 34, -14))
    card = card - net
    # Zone A: constriction chiplet pocket 6 x 3 x 0.3 (15 µm features live in a bonded PDMS/COC insert)
    card = card - box(6, 3, 0.3, x=-12, y=5, z=-0.01)
    # Zone B: LPS incubation + TNF electrode chamber Ø8 x 0.8 (40 µL)
    card = card - cyl(4.0, 0.8, 8, 12, -0.01) - cyl(2.5, 0.5, 22, 12, -0.01)   # B + calibration (scrambled) chamber
    # Zone C: ferritin chamber Ø6 x 0.6
    card = card - cyl(3.0, 0.6, 8, -2, -0.01) - cyl(2.0, 0.4, 22, -2, -0.01)
    # waste 22 x 10 x 1.5 + vent Ø1
    card = card - box(10, 22, 1.5, x=34, y=-6, z=-0.01) - cyl(0.5, T + 2, 34, 6, -1)
    # pneumatic ports (reader manifold) Ø1.2
    for y in (-20.0, -14.0, 20.0):
        card = card - cyl(0.6, T + 2, -38, y, -1)
    # electrode contact pads area (printed on lid film) — locating recess on top
    card = card - box(16, 9, 0.1, x=33, y=20, z=T - 0.1)
    # alignment: hole + slot for Ø2 dowels
    card = card - cyl(1.05, T + 2, -38, 0, -1) - box(4.2, 2.1, T + 2, x=36, y=-22, z=-1)
    meta = {"title": "ImmunoChip cartridge (ID-1 card 85.6 x 54 x 3 mm)",
            "material": "injection-moulded COC (TOPAS 5013); prototype: micromilled PMMA or SLA + PDMS chiplet",
            "notes": ["inlet well Ø8 x 2.0 = 100 µL, sealed by pierceable foil (Ø12 recess)",
                      "channels 0.5 x 0.2 mm on the bottom face, sealed by a 0.1 mm COC/PSA film carrying electrodes",
                      "Zone A: 6 x 3 mm pocket for the 15 µm constriction chiplet (photolithography, not printable)",
                      "Zone B: Ø8 x 0.8 chamber (40 µL) with dried LPS + gold WE with thiol-aptamer; Ø5 calibration chamber",
                      "Zone C: Ø6 x 0.6 chamber with dried anti-ferritin; Ø4 reference",
                      "waste 330 µL + vent; 3 pneumatic ports Ø1.2; dowel hole + slot; orientation notch"],
            "dims": [], "sections": {"top": 0.1}}
    return card, meta


def reader_dock() -> Tuple[Manifold, Dict]:
    L, W, H = 112.0, 72.0, 18.0
    c = CARD
    dock = rbox(L, W, H, 4.0)
    slot_z = H - 6.0
    dock = dock - box(c["L"] + 0.6, c["W"] + 0.6, c["T"] + 0.4, x=-(L - c["L"]) / 2 + 6, z=slot_z)
    dock = dock - box(20, c["W"] + 0.6, c["T"] + 0.4, x=-L / 2, z=slot_z)          # open front
    ox = -(L - c["L"]) / 2 + 6                                                    # card centre x in dock
    for i in range(8):                                                            # pogo pins Ø1.5
        dock = dock - cyl(0.78, slot_z + 1, ox + 27 + 2.0 * i, 20, -1)
    for y in (-20.0, -14.0, 20.0):                                                # pneumatic O-ring ports
        dock = dock - cyl(0.8, slot_z + 1, ox - 38, y, -1) - cyl(1.75, 1.0, ox - 38, y, slot_z - 1.0)
    dock = dock - box(20.4, 20.4, 4.2, x=ox + 8, y=12, z=slot_z - 4.2)            # Peltier 20x20 pocket under zone B
    dock = dock - box(10, 6, H + 2, x=ox - 12, y=5, z=-1)                         # optical window under zone A
    dock = dock - cyl(1.05, slot_z + 2, ox - 38, 0, 2) - cyl(1.05, slot_z + 2, ox + 36, -22, 2)   # dowel pins Ø2
    for x in (-L / 2 + 6, L / 2 - 6):
        for y in (-W / 2 + 6, W / 2 - 6):
            dock = dock - cyl(1.7, H + 2, x, y, -1)
    meta = {"title": "ImmunoChip reader dock", "material": "PETG prototype / anodised Al product",
            "notes": ["slot 86.2 x 54.6 x 3.4 mm, card inserted notch-first", "8 pogo pins Ø1.5 (Mill-Max 0906 type)",
                      "3 pneumatic ports with Ø3.5 x 1.0 O-ring seats", "20 x 20 Peltier pocket under zone B (37.0 ± 0.2 °C)",
                      "10 x 6 optical window under zone A for the microscope objective"],
            "dims": [], "sections": {"top": 13.5, "front": 5.0}}
    return dock, meta


def reader_layout() -> Tuple[Manifold, Dict]:
    L, W, H = 300.0, 250.0, 200.0
    frame = rbox(L, W, H, 8.0) - rbox(L - 6, W - 6, H, 6.0, z=3.0)
    parts = union(
        box(112, 72, 18, x=-60, y=-40, z=60),          # dock (on optical tower)
        cyl(15, 50, -60 - 18, -35, 10),                 # objective + tube
        box(40, 40, 30, x=-78, y=-35, z=10 - 30 + 30),  # camera
        cyl(12, 20, -78, -35, 120),                     # strobe LED head above zone A
        box(100, 70, 25, x=70, y=60, z=5),              # compute (Pi 5 / Jetson)
        box(60, 40, 20, x=80, y=-10, z=5),              # potentiostat
        box(60, 40, 35, x=80, y=-70, z=5),              # pneumatics: pump + valves + regulator
        box(90, 50, 40, x=-60, y=80, z=5),              # PSU 24 V
    )
    screen = box(170, 4, 110, x=0, y=-W / 2 + 2, z=60)
    m = frame + parts + screen
    meta = {"title": "ImmunoChip reader — layout envelope (300 x 250 x 200 mm)",
            "material": "2020 aluminium extrusion frame + 3 mm Al panels",
            "notes": ["optical tower: strobe LED (top) -> card zone A -> 20x objective -> global-shutter / high-speed camera",
                      "dock at bench height, slot facing the user", "compute + potentiostat + pneumatics on the right",
                      "7-inch touch display in the front panel", "video never leaves the device (edge processing)"],
            "dims": [], "sections": {}}
    return m, meta


PARTS = {
    "optode_holder": optode_holder,
    "bench_box_base": bench_box_base,
    "bench_box_lid": bench_box_lid,
    "patch_base": patch_base,
    "patch_lid": patch_lid,
    "cuff_bladder": cuff_bladder,
    "cartridge": cartridge,
    "reader_dock": reader_dock,
    "reader_layout": reader_layout,
}
