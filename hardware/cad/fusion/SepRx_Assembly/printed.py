"""Custom parts of SepRx (printed, moulded or cut). Lengths in millimetres.

Every function returns a Solid in the part's own coordinates. The purchased components are in
components.py and the positions are in assemblies.py.
"""
import math

from csg import box, cyl, cyl_x, cyl_y, rbox, union

# Optode head. The two LEDs sit at y = -3.5 and +3.5, so the detectors are moved in x until the
# source to detector distances are exactly 15 and 30 mm for both wavelengths.
LED_Y = 3.5
OPT = dict(L=76.0, W=30.0, H=10.0, xc=18.0, r_arm=45.0, sag=1.6, led_y=LED_Y,
           pd1_x=math.sqrt(15.0 ** 2 - LED_Y ** 2), pd2_x=math.sqrt(30.0 ** 2 - LED_Y ** 2),
           led_d=5.2, aperture=3.0, opt101=(10.2, 8.6), pocket_z=3.0,
           carrier=(56.0, 20.0, 1.6), carrier_z=7.8, cover_h=13.0)
OPT_SCREWS = [(OPT["xc"] + sx * 34.5, sy * 11.5) for sx in (-1, 1) for sy in (-1, 1)]


def arm_cut(length, sag, xc=0.0, r=45.0):
    """Forearm-shaped groove along x that removes `sag` mm at the centre line."""
    return cyl_x(r, length + 10, xc - length / 2 - 5, 0, sag - r)


def strap_ears(xs, y_wall, z=2.0):
    """Side ears with a slot for a 20 mm strap that runs around the arm."""
    parts, slots = [], []
    for x in xs:
        for s in (-1, 1):
            parts.append(rbox(26, 12, 3.5, 2.0, x, s * (y_wall + 4), z))
            slots.append(box(20.5, 3.2, 10, x, s * (y_wall + 5.5), z - 3))
    return union(*parts), union(*slots)


def optode_holder():
    p = OPT
    xc = p["xc"]
    ears, slots = strap_ears((xc - 16, xc + 16), p["W"] / 2)
    body = rbox(p["L"], p["W"], p["H"], 3.0, xc) + ears
    cut = [arm_cut(p["L"], p["sag"], xc, p["r_arm"]), slots]
    cx, cy, _ = p["carrier"]
    cut.append(box(cx + 0.6, cy + 0.6, 10, xc, 0, p["carrier_z"]))
    cut.append(box(cx - 3.4, cy - 3.4, 10, xc, 0, p["carrier_z"] - 1.6))      # room for the solder side
    for s in (-1, 1):
        cut.append(cyl(p["led_d"] / 2, 20, 0, s * p["led_y"], -5))
    for x in (p["pd1_x"], p["pd2_x"]):
        cut.append(box(*p["opt101"], 10, x, 0, p["pocket_z"]))
        cut.append(cyl(p["aperture"] / 2, 20, x, 0, -5))
    for x, y in OPT_SCREWS:
        cut.append(cyl(0.85, 8, x, y, 4))
    return body - union(*cut)


def optode_cover():
    p = OPT
    xc, h, t = p["xc"], p["cover_h"], 1.8
    shell = rbox(p["L"], p["W"], h, 3.0, xc) - rbox(p["L"] - 2 * t, p["W"] - 2 * t, h - t, 1.4, xc)
    posts = union(*[cyl(2.9, h - 0.5, x, y) for x, y in OPT_SCREWS])
    holes = union(*[cyl(1.1, 30, x, y, -5) + cyl(2.2, 10, x, y, 8) for x, y in OPT_SCREWS])
    cable = cyl_y(3.4, 8, 8, p["W"] / 2 - 4, 6.5) + cyl_x(2.0, 6, xc - p["L"] / 2 - 2, 0, 6.5)
    return shell + posts - holes - cable


# Temperature pod: two TMP117 boards with a foam layer between them (dual heat flux method).
POD = dict(L=31.0, W=23.0, H=17.0, sag=1.5, floor=2.7, board=(25.4, 17.8), board_t=1.57, lower_z=6.0, foam=4.0)


def temp_pod():
    p = POD
    ears, slots = strap_ears((0,), p["W"] / 2)
    bx, by = p["board"]
    body = rbox(p["L"], p["W"], p["H"], 2.5) + ears
    ledge = box(bx + 0.6, by - 3.0, 20, z=p["floor"]) + box(bx + 0.6, by + 0.6, 20, z=p["lower_z"])
    window = box(8.4, 8.4, 20, z=-5)
    slot = box(6, 7.0, 20, -p["L"] / 2, 0, 3.2)
    return body - union(arm_cut(p["L"], p["sag"]), slots, ledge, window, slot)


def temp_pod_cap():
    p = POD
    bx, by = p["board"]
    lip = rbox(bx + 0.2, by + 0.2, 0.7, 1.0, z=-0.7) - rbox(bx - 2.2, by - 2.2, 0.7, 0.6, z=-0.7)
    return rbox(p["L"], p["W"], 1.5, 2.5) + lip


# Bench controller box. Inside 200 x 150 x 66 mm, fits a 220 mm printer bed.
BOX = dict(L=206.0, W=156.0, H=69.0, wall=3.0, floor=3.0, lid=3.0)
BOARD = dict(L=90.0, W=70.0, T=1.6, hole=(41.0, 31.0))
MAIN_AT = (-52.0, 30.0)
SAFE_AT = (48.0, 30.0)
ADC_AT = (-60.0, -48.0)
ADC_HOLE = (27.0, 14.5)
DECK = 9.0                         # underside of all boards on posts
ECG_AT = (0.0, -58.5)
ECG_HOLE = (15.24, 11.43)
ECG_JACK = (7.24, 13.1)            # x from the middle of the ECG board and height of the lead socket
STOP_AT = (0.0, -38.0)
PUMP_AT = (26.0, -50.0, 20.5)      # tip of the pump port, axis along +x
LINE = (-24.0, 15.0)               # y, z of the row of T connectors
VALVE_X = 38.0
T1_X, T2_X = 55.0, 77.0
USB_Y, USB_Z = 45.24, 24.5
INLET = (50.0, 50.0)               # y, z of the USB-C socket in the right wall
SHELF_Z = INLET[1] - 3.2           # the inlet board lies on a printed shelf
SWITCH = (22.0, 50.0)              # y, z of the power switch
GLAND = (-40.0, 45.0)              # y, z of the optode cable gland in the left wall
LAMPS = [(-78.0, -58.0), (-64.0, -58.0), (-50.0, -58.0)]
BUZZER_LOCAL = (34.29, -8.89)        # on the main board
CORNER = (95.5, 70.5)


def _corners(x, y):
    return [(sx * x, sy * y) for sx in (-1, 1) for sy in (-1, 1)]


def bench_box_base():
    b = BOX
    L, W, H, t, fl = b["L"], b["W"], b["H"], b["wall"], b["floor"]
    solid = rbox(L, W, H, 5.0) - rbox(L - 2 * t, W - 2 * t, H, 2.0, z=fl)
    posts, holes = [], []
    boards = [(MAIN_AT, BOARD["hole"]), (SAFE_AT, BOARD["hole"]), (ADC_AT, ADC_HOLE), (ECG_AT, ECG_HOLE)]
    for (cx, cy), (hx, hy) in boards:
        for dx, dy in _corners(hx, hy):
            posts.append(cyl(3.6, DECK - fl + 0.5, cx + dx, cy + dy, fl - 0.5))
            holes.append(cyl(2.1, 10, cx + dx, cy + dy, DECK - 6.2))
    for x, y in _corners(*CORNER):
        posts.append(cyl(4.6, H - fl + 0.5, x, y, fl - 0.5))
        holes.append(cyl(2.1, 10, x, y, H - 7))
    # shelf for the USB-C board with two 45 degree supports, so that it prints without support material
    side = L / 2 - t + 0.5
    shelf = box(16.5, 25, 4.0, side - 8.25, INLET[0], SHELF_Z - 4.0)
    brace = box(16.5, 3, 16.5, side - 8.25, 0, SHELF_Z - 20.5) - box(40, 5, 40).rotate((0, 45, 0)).translate((side - 16.5 - 14.14, 0, SHELF_Z - 4.0 - 14.14 - 28.28))
    posts += [shelf] + [brace.translate((0, INLET[0] + s * 11.0, 0)) for s in (-1, 1)]
    holes += [cyl(1.05, 10, L / 2 - t - 0.2 - 2.54, INLET[0] + s * 7.62, SHELF_Z - 5) for s in (-1, 1)]
    # two saddles for the pump, with a tunnel for a cable tie under each
    px, py, pz = PUMP_AT
    for x, r in ((px + 20, 13.7), (px + 48, 12.4)):
        block = box(14, 35, pz - 2 - fl + 0.5, x, py, fl - 0.5)
        posts.append(block - cyl_x(r, 30, x - 15, py, pz) - box(4.4, 60, 2.0, x, py, fl))
    # clip for the valve and a rest for the row of T connectors
    ly, lz = LINE
    posts.append(box(24, 16.4, 10.5, VALVE_X - 10, ly, fl - 0.5) - box(20.4, 12.4, 20, VALVE_X - 10, ly, lz - 5))
    mid = (T1_X + T2_X) / 2
    posts.append(box(6, 12, 9.9, mid, ly, fl - 0.5) - cyl_x(2.6, 10, mid - 5, ly, lz) - box(10, 60, 2.0, mid, ly, fl))
    solid = solid + union(*posts)
    # openings: programming ports, gland, ECG plug, power inlet, switch, cuff port, vents
    holes.append(box(12, 27, 9, -L / 2, USB_Y, USB_Z - 4.5))
    holes.append(cyl_x(6.4, 10, -L / 2 - 3, GLAND[0], GLAND[1]))
    holes.append(cyl_y(5.5, 10, ECG_AT[0] + ECG_JACK[0], -W / 2 - 3, ECG_JACK[1]))
    holes.append(box(6, 13.4, 7.6, L / 2, INLET[0], INLET[1] - 3.8))         # the body of a USB-C plug goes through
    holes.append(box(12, 13.4, 8.8, L / 2, SWITCH[0], SWITCH[1] - 4.4))
    holes.append(cyl_x(4.1, 10, L / 2 - 6, ly, lz))
    holes += [box(3.0, 12, 24, -58 + 13 * i, W / 2, 34) for i in range(10)]
    return solid - union(*holes)


def bench_box_lid():
    b = BOX
    L, W, t = b["L"], b["W"], b["wall"]
    lip = rbox(L - 2 * t - 0.6, W - 2 * t - 0.6, 3.0, 1.7, z=-3.0) - rbox(L - 2 * t - 4.6, W - 2 * t - 4.6, 3.0, 1.0, z=-3.0)
    lip = lip - union(*[cyl(5.4, 3.0, x, y, -3.0) for x, y in _corners(*CORNER)])
    lid = rbox(L, W, b["lid"], 5.0) + lip
    holes = [cyl(1.7, 20, x, y, -5) for x, y in _corners(*CORNER)]
    holes.append(cyl(11.25, 20, *STOP_AT, -5))
    holes += [cyl(2.6, 20, x, y, -5) for x, y in LAMPS]
    bx, by = MAIN_AT[0] + BUZZER_LOCAL[0], MAIN_AT[1] + BUZZER_LOCAL[1]
    holes += [cyl(1.0, 20, bx + 3.5 * math.cos(k * math.pi / 3), by + 3.5 * math.sin(k * math.pi / 3), -5) for k in range(6)]
    holes.append(box(60, 24, 0.6, 50, 40, b["lid"] - 0.6))
    return lid - union(*holes)


# Wearable patch housing. 62 x 35 x 14 mm: the smallest box that holds the 503035 battery next to the pump.
PATCH = dict(L=62.0, W=35.0, H=14.0, wall=1.6, floor=1.6, base_h=12.0, led_x=-15.0, pd1_x=0.0, pd2_x=15.0,
             ap=3.0, window=6.2, window_depth=0.8, pcb_z=4.6, pcb=(58.0, 31.0, 0.8), port=(-8.0, 9.0))
PATCH_LUGS = [(sx * (PATCH["L"] / 2 + 1.0), sy * 14.5) for sx in (-1, 1) for sy in (-1, 1)]


def patch_base():
    p = PATCH
    L, W, t, fl, h = p["L"], p["W"], p["wall"], p["floor"], p["base_h"]
    base = rbox(L, W, h, 4.0)
    base = base + union(*[rbox(12, 34, 2.4, 1.5, s * (L / 2 + 3)) for s in (-1, 1)])
    base = base + union(*[cyl(2.5, h, x, y) for x, y in PATCH_LUGS])
    base = base + cyl_x(2.2, 5.0, L / 2 - 0.5, p["port"][0], p["port"][1])
    cut = [rbox(L - 2 * t, W - 2 * t, h, 2.6, z=fl)]
    cut += [box(3.0, 24, 10, s * (L / 2 + 5.8), 0, -5) for s in (-1, 1)]
    cut += [cyl(0.8, 9, x, y, h - 8) for x, y in PATCH_LUGS]
    for x in (p["led_x"], p["pd1_x"], p["pd2_x"]):
        cut += [cyl(p["ap"] / 2, 8, x, 0, -4), cyl(p["window"] / 2, p["window_depth"] + 4, x, 0, -4)]
    cut.append(cyl_x(0.8, 12, L / 2 - 4, p["port"][0], p["port"][1]))
    base = base - union(*cut)
    ribs = [box(1.0, W - 2 * t + 0.4, p["pcb_z"] - fl + 0.3, x, 0, fl - 0.3) for x in (p["led_x"] + 6, p["pd1_x"] + 7.5)]
    ledge = rbox(L - 2 * t + 0.4, W - 2 * t + 0.4, 1.0, 2.8, z=p["pcb_z"] - 1.0) - rbox(L - 2 * t - 2.4, W - 2 * t - 2.4, 1.0, 1.6, z=p["pcb_z"] - 1.0)
    return base + union(*ribs) + ledge


def patch_lid():
    p = PATCH
    L, W, t = p["L"], p["W"], p["wall"]
    h = p["H"] - p["base_h"]
    lid = rbox(L, W, h, 4.0) + union(*[cyl(2.5, h, x, y) for x, y in PATCH_LUGS])
    cut = [rbox(L - 1.0, W - 1.0, 0.7, 3.5) - rbox(L - 2.4, W - 2.4, 0.7, 2.8)]
    cut += [cyl(1.1, 8, x, y, -3) for x, y in PATCH_LUGS]
    cut += [cyl(1.6, 8, 24, 11, -3), cyl(3.0, 4, 24, -11, h - 0.6)]
    lip = rbox(L - 2 * t - 0.3, W - 2 * t - 0.3, 1.2, 2.4, z=-1.2) - rbox(L - 2 * t - 1.5, W - 2 * t - 1.5, 1.2, 1.8, z=-1.2)
    return lid - union(*cut) + lip


def cuff_bladder():
    w, length, seam = 60.0, 200.0, 5.0
    y = w / 2 - seam - 4
    sheet = rbox(length, w, 1.2, 6.0) - rbox(length - 2 * seam, w - 2 * seam, 0.6, 3.0, z=0.3)
    return sheet + (cyl(3.0, 4.0, 0, y, 1.0) - cyl(0.8, 6, 0, y, 0))


# ImmunoChip cartridge, ID-1 card size
CARD = dict(L=85.6, W=54.0, T=3.0)


def cartridge():
    L, W, T = CARD["L"], CARD["W"], CARD["T"]
    depth = 0.20

    def ch(x0, y0, x1, y1, w=0.5):
        length = math.hypot(x1 - x0, y1 - y0)
        angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
        return box(length + w, w, depth + 1).rotate((0, 0, angle)).translate(((x0 + x1) / 2, (y0 + y1) / 2, -1))

    cut = [box(8, 8, T + 2, z=-1).rotate((0, 0, 45)).translate((L / 2, W / 2, 0)),
           cyl(4.0, 5.0, -30, 12, T - 2.0), cyl(6.0, 3.0, -30, 12, T - 0.15), cyl(0.6, T + 2, -30, 12, -1),
           ch(-30, 12, -12, 12), ch(-12, 12, -12, -2), ch(-12, -2, 8, -2), ch(-12, 12, 8, 12), ch(8, 12, 22, 12),
           ch(8, -2, 22, -2), ch(30, 12, 30, -14), ch(22, -2, 30, -14), ch(30, -14, 34, -14),
           box(6, 3, 1.3, -12, 5, -1), cyl(4.0, 1.8, 8, 12, -1), cyl(2.5, 1.5, 22, 12, -1),
           cyl(3.0, 1.6, 8, -2, -1), cyl(2.0, 1.4, 22, -2, -1), box(10, 22, 2.5, 34, -6, -1), cyl(0.5, T + 2, 34, 6, -1),
           box(16, 9, 1.0, 33, 20, T - 0.1), cyl(1.05, T + 2, -38, 0, -1), box(4.2, 2.1, T + 2, 36, -22, -1)]
    cut += [cyl(0.6, T + 2, -38, y, -1) for y in (-20.0, -14.0, 20.0)]
    return rbox(L, W, T, 3.18) - union(*cut)


DOCK = dict(L=112.0, W=72.0, H=18.0, slot_z=12.0, card_x=-7.2)


def reader_dock():
    L, W, H, slot_z, ox = DOCK["L"], DOCK["W"], DOCK["H"], DOCK["slot_z"], DOCK["card_x"]
    cl, cw, ct = CARD["L"], CARD["W"], CARD["T"]
    cut = [box(cl + 0.6, cw + 0.6, ct + 0.4, ox, 0, slot_z), box(20, cw + 0.6, ct + 0.4, -L / 2, 0, slot_z),
           box(20.4, 20.4, 4.6, ox + 8, 12, slot_z - 4.2), box(15.4, 16.4, 12, 3.0, 12, -1),
           # cone for the objective: a 20x lens is 24 mm wide and focuses 1.5 mm below the card
           cyl(12.8, 6.5, ox - 12, 5, -1), cyl(12.8, 6.6, ox - 12, 5, 5.5, r2=7.2), box(10, 6, H + 2, ox - 12, 5, -1),
           cyl(1.05, slot_z + 2, ox - 38, 0, 2), cyl(1.05, slot_z + 2, ox + 36, -22, 2)]
    cut += [cyl(0.78, slot_z + 1.5, ox + 27 + 2.0 * i, 20, -1) for i in range(8)]
    for y in (-20.0, -14.0, 20.0):
        cut += [cyl(0.8, slot_z + 1.5, ox - 38, y, -1), cyl(1.75, 1.4, ox - 38, y, slot_z - 1.0)]
    cut += [cyl(1.7, H + 2, x, y, -1) for x, y in _corners(L / 2 - 6, W / 2 - 6)]
    return rbox(L, W, H, 4.0) - union(*cut)
