"""The circuit, the 3D assembly, the parts lists and the firmware must describe the same device."""
import copy
import csv
import hashlib
import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
sys.path[:0] = [str(HW / "electronics"), str(HW / "cad"), str(HW / "cad" / "fusion" / "SepRx_Assembly")]
import assemblies  # noqa: E402
import boards  # noqa: E402
import cables  # noqa: E402
import circuit as ct  # noqa: E402
import components  # noqa: E402
import csg  # noqa: E402

from seprx.io.cycle import GAIN_RATIO  # noqa: E402


def bom(name):
    with open(HW / "bom" / name, encoding="utf-8", newline="") as f:
        return {r["ref"]: r for r in csv.DictReader(f)}


def value(ref):
    m = re.match(r"([\d.]+) ?([kMu]?)", ct.PARTS[ref].value)
    return float(m[1]) * {"": 1, "k": 1e3, "M": 1e6, "u": 1e-6}[m[2]]


def test_drawing_agrees_with_nets():
    assert ct.check() == []


@pytest.mark.parametrize("ref, pin, net", [("U5", "4", "+5V"), ("R12", "2", "GND"), ("Q2", "2", "GND")])
def test_check_notices_a_wrong_net(ref, pin, net, monkeypatch):
    parts = copy.deepcopy(ct.PARTS)
    parts[ref].nets[pin] = net
    monkeypatch.setattr(ct, "PARTS", parts)
    assert ct.check()


def test_gpio_matches_firmware():
    text = (ROOT / "firmware/bench_esp32/src/config.h").read_text(encoding="utf-8")
    pins = {name: int(num) for name, num in re.findall(r"constexpr int (\w+) = (\d+);", text)}
    assert {net: gpio for gpio, net in ct.GPIO.items()} == pins


def test_i2c_addresses_are_unique_and_used_by_firmware():
    found = {ref: m[0] for ref, p in ct.PARTS.items() if (m := re.search(r"0x[0-9a-f]{2}", p.value))}
    assert len(found) == 4 and len(set(found.values())) == 4
    drivers = (ROOT / "firmware/bench_esp32/src/i2c_sensors.h").read_text(encoding="utf-8")
    main = (ROOT / "firmware/bench_esp32/src/main.cpp").read_text(encoding="utf-8")
    in_code = set(re.findall(r"kAddress = (0x[0-9a-f]{2})", drivers)) | set(re.findall(r"read_tmp117\(Wire, (0x[0-9a-f]{2})", main))
    assert in_code == set(found.values())


def test_gains_of_the_two_detectors_agree_everywhere():
    near, far = value("R35"), value("R36")
    assert GAIN_RATIO == pytest.approx(far / near)
    world = (ROOT / "firmware/bench_esp32/host_sim/world.h").read_text(encoding="utf-8")
    gains = [float(x) for x in re.search(r"feedback_ohm\[2\] = \{(\w+), (\w+)\}", world).groups()]
    assert gains == [near, far]


def test_safety_numbers():
    window = 1.1 * value("R12") * (value("C1") + value("C2"))
    assert 100 < window < 140 and window > 92
    k = value("R2") / (value("R1") + value("R2"))
    assert 4.5 * k <= 5 - 2.0 + 1e-9                        # LM393 input range over temperature
    high = 5 * value("R8") / (value("R7") + value("R8"))
    source = value("R5") + value("RV1") * 0.25
    share = source / (source + value("R6"))
    wiper = (2.58 - high * share) / (1 - share)
    low = wiper * (1 - share) + 0.2 * share
    trip, release = (((v / k) - 0.5) / 4.0 * 300 for v in (2.58, low))
    assert 249 < trip < 255 and 240 < release < trip - 3
    assert high / 5 > 0.8                                   # well above the reset threshold of the TLC555
    for r in ("R14", "R18"):
        top, sense = {"R14": ("R13", "R16"), "R18": ("R17", "R20")}[r]
        assert 0.045 < 3.3 * value(r) / (value(r) + value(top)) / value(sense) < 0.055


def test_signals_that_reach_the_processor_stay_at_3v3():
    ribbon = {net for net in ct.RIBBON.values() if net not in ("+5V", "GND")}
    assert not ribbon & {"WIN_RESET", "SAFE_OK", "P_SAFE_RAW", "STOP_1"}
    assert ct.PARTS["R27"].nets["1"] == "+3V3" and ct.PARTS["S1"].nets["21"] == "+3V3"
    assert 5 * value("R26") / (value("R25") + value("R26")) < 3.4
    assert 4.5 * value("R4") / (value("R3") + value("R4")) <= 3.3


def test_parts_lists_cover_circuit_and_model():
    bench = bom("bench_v0.csv")
    assert {p.bom for p in ct.PARTS.values()} <= set(bench)
    for (name, _, groups), table in zip(assemblies.build(), (bench, bom("wearable_v1.csv"), bom("immunochip_proto.csv"))):
        used = {i.part.ref for _, items in groups for i in items if i.part.kind != "reference"}
        assert used <= set(table), name


def test_every_circuit_part_is_in_the_model():
    placed = [i.des for _, items in assemblies.build()[0][2] for i in items]
    assert set(ct.PARTS) <= set(placed)
    electronic = {d for d in placed if re.fullmatch(r"(R|C|Q|D|J|U|LED|BZ|F|SW|RV)\d+[AB]?", d)}
    assert electronic - set(ct.PARTS) == {"J20", "J21"}     # the two air fittings
    assert all(placed.count(d) == 1 for d in ct.PARTS)


def bench_items():
    return [i for _, items in assemblies.build()[0][2] for i in items]


def on_board(key):
    """Pins of the parts in the holes of one board: (designator, pin, x, y) seen from the middle of the board."""
    items = dict(assemblies.build()[0][2])[{"main": "Main board", "safety": "Safety board", "optode": "Optode head"}[key]]
    base = next(i for i in items if i.des in ("Main board", "Safety board", "Optode board")).at
    refs = {*boards.PLACE[key], *(("U7A", "U7B") if key == "optode" else ())}
    return [(i.des, n, i.pin(n)[0] - base[0], i.pin(n)[1] - base[1]) for i in items if i.des in refs for n in i.part.pins]


def test_model_parts_have_the_pins_of_the_circuit():
    placed = {i.des: i.part for i in bench_items() if i.des in ct.PARTS}
    for ref, part in ct.PARTS.items():
        assert set(part.nets) <= set(placed[ref].pins), ref


def test_model_parts_have_the_values_of_the_circuit():
    placed = {i.des: i.part for i in bench_items() if i.des in ct.PARTS}
    for ref, part in ct.PARTS.items():
        if ref[0] == "R" and ref != "RV1":
            assert placed[ref] is components.resistor(part.value), ref
        if ref[0] == "C":
            assert part.value in placed[ref].name, ref
    assert components.color_code("10k") == ["brown", "black", "black", "red", "brown"]
    assert components.color_code("27 0.5 W")[:4] == ["red", "violet", "black", "gold"]


@pytest.mark.parametrize("key", ["main", "safety", "optode"])
def test_every_pin_has_its_own_hole(key):
    holes = {}
    for ref, num, x, y in on_board(key):
        hole, off = boards.GRIDS[key].nearest(x, y)
        assert off < 0.3, (ref, num, off)
        assert hole not in holes, (ref, num, holes.get(hole))
        holes[hole] = (ref, num)
    refs = {ref for ref, _ in holes.values()}
    assert all(set(ct.PARTS[ref].nets) <= {n for r, n in holes.values() if r == ref} for ref in refs)


def test_wires_of_the_model_join_exactly_the_nets_of_the_circuit():
    """Follow every wire, board wire and ribbon conductor and compare the groups of joined pins with the circuit."""
    root = {}

    def find(p):
        while root.setdefault(p, p) != p:
            p = root[p]
        return p

    for item in bench_items():
        for group in item.links:
            for pin in group[1:]:
                root[find(tuple(group[0]))] = find(tuple(pin))
    nets = {}
    for ref, part in ct.PARTS.items():
        for num, net in part.nets.items():
            nets.setdefault(net, set()).add((ref, num))
    for net, pins in nets.items():
        assert len({find(p) for p in pins}) == 1, "open: " + net
    owners = [find(next(iter(pins))) for pins in nets.values()]
    assert len(owners) == len(set(owners)), "two nets are joined"


def test_wires_end_on_the_pins_they_name():
    items = bench_items()
    placed = {i.des: i for i in items if i.des in ct.PARTS}
    wires = [i for i in items if hasattr(i.part, "points")]
    assert len(wires) > 40
    for w in wires:
        (a, b), points = w.links[0], w.part.points
        net = ct.PARTS[a[0]].nets[a[1]]
        assert w.part.bodies[0][1] == ("white" if b[0] == "shield" else cables.WIRE_COLOR[net]), w.part.name
        for (ref, num), end in ((a, points[0]), (b, points[-1])):
            if ref != "shield":
                assert ct.PARTS[ref].nets[num] == net, w.part.name
                assert max(abs(u - v) for u, v in zip(end, placed[ref].pin(num))) < 0.01, w.part.name


def test_wires_are_not_longer_than_the_wiring_table_says():
    import harness
    listed = {c[0]: c[3] for c in cables.CABLES}
    for i in bench_items():
        if hasattr(i.part, "points") and i.links[0][0][0] in listed:
            assert harness.length(i.part.points) + 10 <= listed[i.links[0][0][0]], i.part.name


@pytest.mark.parametrize("key", ["main", "safety", "optode"])
def test_board_wires_do_not_touch_each_other(key):
    used, pins = {}, {(round(x, 1), round(y, 1)): ct.PARTS[ref].nets.get(num) for ref, num, x, y in on_board(key)}
    for net, _, _, path in boards.routes(key):
        for (x1, y1, a), (x2, y2, b) in zip(path, path[1:]):
            n = max(1, round(max(abs(x2 - x1), abs(y2 - y1)) / (boards.PITCH / 2)))
            for k in range(n + 1):
                spot = (round(x1 + (x2 - x1) * k / n, 1), round(y1 + (y2 - y1) * k / n, 1))
                for layer in {a, b}:
                    assert used.setdefault((*spot, layer), net) == net, (net, spot)
                near = [other for (x, y), other in pins.items() if abs(x - spot[0]) < 0.6 and abs(y - spot[1]) < 0.6]
                assert all(other == net for other in near), (net, spot)


def test_resistors_and_capacitors_are_in_the_parts_list():
    table = bom("bench_v0.csv")
    for kind in "RC":
        values = [p.value.replace("10 1%", "10 Ohm").replace("27 0.5 W", "27 Ohm 0.5 W") for p in ct.PARTS.values() if p.bom == kind]
        for value in set(values):
            n = values.count(value)
            word = value.replace("uF low leak", "uF") if "low leak" in value else value
            assert ("%d x %s" % (n, word) if n > 1 else word) in table[kind]["part / spec"], value


def test_board_wire_list_is_current(tmp_path):
    import board_plan
    board_plan.write_list(tmp_path / "w.csv")
    assert (tmp_path / "w.csv").read_text(encoding="utf-8") == (HW / "electronics/board_wires.csv").read_text(encoding="utf-8")


def test_generated_files_are_current(tmp_path):
    pytest.importorskip("matplotlib")
    import schematics
    schematics.write_eagle(tmp_path / "a.sch")
    schematics.write_table(tmp_path / "a.csv")
    assert (tmp_path / "a.sch").read_text(encoding="utf-8") == (HW / "electronics/seprx_bench.sch").read_text(encoding="utf-8")
    assert (tmp_path / "a.csv").read_text(encoding="utf-8") == (HW / "electronics/wiring_table.csv").read_text(encoding="utf-8")


def test_no_collisions_in_the_assembly():
    pytest.importorskip("manifold3d")
    pytest.importorskip("PIL")
    import assembly
    assert assembly.check() == []


def test_no_wire_runs_through_a_part():
    pytest.importorskip("manifold3d")
    pytest.importorskip("PIL")
    import assembly
    assert assembly.check_wires() == []


def ready_models():
    parts = {id(i.part): i.part for _, _, groups in assemblies.build() for _, items in groups for i in items}
    return {name for p in parts.values() for _, color, solid in p.bodies if color is None for name, _ in csg.stock_models(solid)}


def test_vendor_models_are_the_listed_ones():
    folder = HW / "cad" / "vendor"
    with open(folder / "models.csv", encoding="utf-8", newline="") as f:
        table = {r["model"]: r for r in csv.DictReader(f)}
    assert {p.stem for p in (folder / "step").glob("*.step")} == set(table)
    for name, row in table.items():
        assert row["licence"] and hashlib.sha256((folder / "step" / (name + ".step")).read_bytes()).hexdigest() == row["sha256"], name
    derived = {p.stem for p in (folder / "derived").glob("*.step")}
    assert ready_models() <= set(table) | derived
    assert set(table) - ready_models() == {"to220", "adafruit_sht40"}          # the sources of the two derived models


def test_step_files_match_the_model():
    folder = HW / "cad" / "fusion"
    marks = json.loads((folder / "step_files.json").read_text(encoding="utf-8"))
    now = {"SepRx_%s.step" % k: assemblies.fingerprint(g) for k, (_, _, g) in zip(("bench", "patch", "reader"), assemblies.build())}
    assert marks == now
    assert all((folder / name).stat().st_size > 1e6 for name in now)


def test_ready_models_have_closed_meshes():
    pytest.importorskip("manifold3d")
    import seprx_cad
    for name in ready_models():
        v, f, c, _ = seprx_cad.stock_mesh(name)
        body = seprx_cad.stock_solid(name)
        assert body.volume() > 0 and len(c) == len(f)
        box = body.bounding_box()
        assert max(abs(a - b) for a, b in zip(box, [*v.min(0), *v.max(0)])) < 0.01, name


def test_hole_patterns_of_the_box_fit_the_boards():
    import printed
    assert printed.ECG_HOLE == (30.48 / 2, 22.86 / 2)       # SparkFun board file: holes at 2.54 and 33.02, 2.54 and 25.4 mm
    placed = {i.des: i for _, items in assemblies.build()[0][2] for i in items}
    assert placed["U9"].at[2] == printed.DECK
    jack = (placed["U9"].at[0] + printed.ECG_JACK[0], printed.ECG_JACK[1])
    assert (placed["ECG plug"].at[0], placed["ECG plug"].at[2]) == jack
