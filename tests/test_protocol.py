import numpy as np

from seprx.io.cycle import SATURATED, CycleReader, LightCalibration
from seprx.io.protocol import LineDecoder, crc16, encode


def test_crc_is_the_standard_one():
    assert crc16("123456789") == 0x29B1           # check value of CRC-16/CCITT-FALSE


def test_a_good_line_comes_back_and_a_damaged_one_does_not():
    d = LineDecoder()
    assert d.feed(encode("P,10,87.41,3,2048,87.1", 7) + "\r\n") == ["P", "10", "87.41", "3", "2048", "87.1"]
    line = encode("P,20,87.45,3,2050,87.2", 8)
    rng = np.random.default_rng(0)
    for _ in range(300):
        i = int(rng.integers(len(line)))
        wrong = line[:i] + chr(33 + int(rng.integers(90))) + line[i + 1:]
        if wrong != line:
            assert LineDecoder(strict=True).feed(wrong) is None
    assert d.feed("P,20,87.45,3,2050,87.2") is None     # no checksum although this rig sends them
    assert d.damaged == 1


def test_missing_lines_are_counted_over_the_roll_over_but_not_over_a_restart():
    d = LineDecoder()
    for n in (0xFFFD, 0xFFFE, 1, 2):
        d.feed(encode("P,1,0,0,0,0", n))
    assert d.missing == 2 and 0.3 < d.loss < 0.35
    d.feed(encode("E,0,BOOT,fw=1.0.0", 0))
    d.feed(encode("P,1,0,0,0,0", 1))
    assert d.missing == 2


def test_old_recordings_without_checksum_still_open():
    assert LineDecoder().feed("N,5000,1,2,3,4,5,6,0") is not None


def test_a_saturated_or_failed_frame_is_a_gap():
    good = [0, 52000, 9000 * 10, 61000, 12000 * 10, 300, 310, 0, 0]
    s = LightCalibration().sto2(np.array([good, good[:8] + [SATURATED], [0] * 9], float))
    assert np.isfinite(s[0]) and np.isnan(s[1:]).all()


def test_calibration_file_round_trip(tmp_path):
    c = LightCalibration(9.7, 10.4, 0.1, 0.9)
    c.save(tmp_path / "c.json")
    assert LightCalibration.load(tmp_path / "c.json") == c


def test_a_restart_in_the_middle_ends_the_test():
    r = CycleReader()
    assert r.feed("E,1000,PHASE,BASELINE,,target=0,sbp=0,map=0".split(",")) is None
    assert r.running
    c = r.feed("E,0,BOOT,fw=1.0.0,cycles=1,reason=watchdog".split(","))
    assert c.record is None and c.stopped == "the rig restarted" and not r.running
