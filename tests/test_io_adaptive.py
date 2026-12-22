import numpy as np

from seprx.ews.adaptive import ProbeScheduler, expected_information_gain
from seprx.ews.tipping import TippingForecaster
from seprx.io.bench import cycles, heart_rate, parse
from seprx.physio.nirs import TissueOptics, detector_intensities
from seprx.physio.microvascular import MicrovascularParams, VOTProtocol, vot_curve


def _write_fake_log(path):
    """Synthesise a firmware log of one complete VOT cycle (10 Hz NIRS frames)."""
    pr = VOTProtocol()
    p = MicrovascularParams()
    t = pr.time()
    s = vot_curve(t, p, pr.t_occ, pr.t_rel)
    t0 = 5000
    lines = [f"E,{t0},PHASE,BASELINE,,target=0,sbp=0,map=0"]
    lines.append(f"E,{t0 + int(1000 * pr.t_occ)},PHASE,HOLD,,target=150,sbp=120,map=93")
    lines.append(f"E,{t0 + int(1000 * pr.t_rel)},PHASE,DEFLATE,,target=150,sbp=120,map=93")
    for ti, si in zip(t, s):
        I = detector_intensities(TissueOptics(sto2=float(si))) * 1000
        lines.append(f"N,{t0 + int(1000 * ti)},{I[0, 0]:.0f},{10 * I[0, 1]:.0f},{I[1, 0]:.0f},{10 * I[1, 1]:.0f},10,10,0")
        lines.append(f"P,{t0 + int(1000 * ti)},0.0,{2 if ti < pr.t_occ else 6},2000,0.0")
    lines.append(f"E,{t0 + int(1000 * pr.duration) + 10},PHASE,DONE,,target=150,sbp=120,map=93")
    lines += [f"T,{t0},33.125,30.5", "T,broken"]
    path.write_text("\n".join(lines), encoding="utf-8")


def test_bench_log_roundtrip(tmp_path):
    f = tmp_path / "s.csv"
    _write_fake_log(f)
    log = parse(str(f))
    recs = cycles(log)
    assert log.T.tolist() == [[5000.0, 33.125, 30.5]]
    assert len(recs) == 1
    r = recs[0]
    assert abs(r.t_occ - 60.0) < 0.2 and abs(r.t_rel - 120.0) < 0.2
    assert np.nanmax(np.abs(np.diff(r.sto2))) < 0.05


def test_heart_rate_from_ecg_samples():
    rng = np.random.default_rng(0)
    t = np.arange(0, 60, 0.01)
    for hr in (52, 75, 118):
        beat = (t % (60 / hr)) - 0.3 * 60 / hr
        ecg = 2000 + 600 * np.exp(-(beat / 0.012) ** 2) + 120 * np.exp(-((beat - 0.22) / 0.05) ** 2) + rng.normal(0, 25, t.size)
        assert abs(heart_rate(t, np.round(ecg)) - hr) < 1.5
    assert np.isnan(heart_rate(t, 2000 + rng.normal(0, 25, t.size)))      # electrodes off
    assert np.isnan(heart_rate(t, np.full(t.size, 4095.0)))


def test_eig_positive_and_scheduler_decisions():
    fc = TippingForecaster()
    rng = np.random.default_rng(0)
    t = np.arange(10.0)
    k = 0.07 * np.exp(0.05 * rng.standard_normal(10))
    r = expected_information_gain(fc, t, k, np.full(10, 0.03), t_now=10.0)
    assert 0 <= r["EIG"] < 0.7 and 0 <= r["P"] <= 1
    sch = ProbeScheduler()
    assert sch.should_probe(fc, [], [], [], 0.0, None)["probe"]          # baseline phase
    assert not sch.should_probe(fc, list(t), list(k), [0.03] * 10, 10.5, 10.0)["probe"]   # min gap
    assert sch.should_probe(fc, list(t), list(k), [0.03] * 10, 14.0, 10.0)["probe"]       # max gap


def test_mimic_pipeline_on_synthetic_tables():
    import pytest
    pytest.importorskip("pandas")
    from seprx.data.mimic import evaluate, hourly_vitals, run_study, shock_onsets, synthetic_mimic
    stays, long, s3, vaso, lac = synthetic_mimic(40, seed=1)
    onset = shock_onsets(s3, vaso, lac, stays)
    assert len(onset) > 5
    vit = hourly_vitals(long, stays)
    study = run_study(vit, onset, leads=(0, 12))
    assert {"shock", "lead_h"} <= set(study.columns) and study["shock"].nunique() == 2
    res = evaluate(study)
    assert ((res["auroc"] >= 0) & (res["auroc"] <= 1)).all()


def test_failed_nirs_frame_becomes_a_gap():
    import numpy as np
    from seprx.io.bench import sto2_from_frames
    good = [0, 52000, 90000, 61000, 120000, 300, 310, 0, 0]
    failed = [100, 0, 0, 0, 0, 0, 0, 0, 0]   # what the firmware sends when ADC conversions time out
    s = sto2_from_frames(np.array([good, failed], float))
    assert np.isfinite(s[0]) and np.isnan(s[1])


def test_bench_analyze_uses_a_personal_prior_for_a_multi_cycle_session(tmp_path, capsys):
    from seprx.io.bench import analyze
    pr, p = VOTProtocol(), MicrovascularParams()
    t = pr.time()
    rng = np.random.default_rng(0)
    lines = []
    for c in range(4):
        t0 = 5000 + c * 700_000
        s = vot_curve(t, p.with_(h=p.h * (1 + 0.1 * c)), pr.t_occ, pr.t_rel) + 0.002 * rng.standard_normal(t.size)
        lines.append(f"E,{t0},PHASE,BASELINE,,target=0,sbp=0,map=0")
        lines.append(f"E,{t0 + int(1000 * pr.t_occ)},PHASE,HOLD,,target=150,sbp=120,map=93")
        lines.append(f"E,{t0 + int(1000 * pr.t_rel)},PHASE,DEFLATE,,target=150,sbp=120,map=93")
        for ti, si in zip(t, s):
            I = detector_intensities(TissueOptics(sto2=float(np.clip(si, 0, 1)))) * 1000
            lines.append(f"N,{t0 + int(1000 * ti)},{I[0, 0]:.0f},{10 * I[0, 1]:.0f},{I[1, 0]:.0f},{10 * I[1, 1]:.0f},10,10,0,0")
        lines.append(f"E,{t0 + int(1000 * pr.duration) + 10},PHASE,DONE,,target=150,sbp=120,map=93")
    f = tmp_path / "session.csv"
    f.write_text("\n".join(lines), encoding="utf-8")
    analyze(str(f))
    out = capsys.readouterr().out
    assert "personal prior from this session" in out
    assert out.count("cycle ") == 4
