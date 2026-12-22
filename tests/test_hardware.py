"""The circuit, the 3D assembly, the parts lists and the firmware must describe the same device."""
import copy
import csv
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
sys.path[:0] = [str(HW / "electronics"), str(HW / "cad"), str(HW / "cad" / "fusion" / "SepRx_Assembly")]
import assemblies  # noqa: E402
import circuit as ct  # noqa: E402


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
    main = (ROOT / "firmware/bench_esp32/src/main.cpp").read_text(encoding="utf-8")
    assert "lis.begin(%s)" % found["U8"] in main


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
