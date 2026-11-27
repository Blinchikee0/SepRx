"""Real-data pipeline tests that need no download (synthetic PhysioNet-shaped stays)."""
import numpy as np
import pytest

pd = pytest.importorskip("pandas")

from seprx.data.physionet2019 import onsets  # noqa: E402
from seprx.data.sepsis_features import (_ffill, _hours_since, build_feature_table, normalized_utility,  # noqa: E402
                                        patient_features, patient_utility)


def fake_stays(n=20, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        T = int(rng.integers(30, 70))
        sep = rng.random() < 0.3
        onset = int(rng.integers(20, T)) if sep else None
        for h in range(T):
            r = {"pid": f"p{i}", "site": "A" if i % 2 else "B", "hour": h}
            for v, m in (("HR", 85), ("O2Sat", 97), ("Temp", 37), ("SBP", 120), ("MAP", 80), ("DBP", 65), ("Resp", 18)):
                r[v] = m + rng.normal(0, 3) if rng.random() < 0.9 else np.nan
            r["Lactate"] = 1.5 if h % 12 == 0 else np.nan
            r.update({"Age": 60.0, "Gender": 1.0, "HospAdmTime": -5.0, "ICULOS": h + 1.0})
            r["SepsisLabel"] = int(sep and h >= onset - 6)
            rows.append(r)
    return pd.DataFrame(rows)


def test_ffill_and_hours_since():
    x = np.array([np.nan, 1.0, np.nan, np.nan, 3.0, np.nan])
    assert np.allclose(_ffill(x), [np.nan, 1, 1, 1, 3, 3], equal_nan=True)
    assert np.allclose(_hours_since(x), [np.nan, 0, 1, 2, 0, 1], equal_nan=True)


def test_features_are_causal():
    df = fake_stays(1, seed=3).sort_values("hour")
    df.loc[df.hour < 4, ["HR", "MAP", "Resp", "O2Sat", "Temp", "SBP"]] = np.nan   # leading gap
    X1, names = patient_features(df)
    df2 = df.copy()
    df2.loc[df2.hour >= 25, ["HR", "MAP", "Resp"]] += 40.0      # change the FUTURE only
    X2, _ = patient_features(df2)
    assert np.allclose(X1[:25], X2[:25], equal_nan=True)        # past features unchanged
    assert any(n.startswith("csd_") for n in names)


def test_feature_table_and_onsets():
    df = fake_stays(12)
    X, y, pid, site, hour, names = build_feature_table(df)
    assert X.shape[0] == len(df) == y.size and X.shape[1] == len(names)
    on = onsets(df)
    first = df[df.SepsisLabel == 1].groupby("pid").hour.min()
    assert np.allclose(on.values, first.values + 6)


def test_vectorised_utility_equals_official_loop():
    rng = np.random.default_rng(0)
    ys, ps, pids = [], [], []
    for i in range(200):
        n = int(rng.integers(10, 80))
        y = np.zeros(n, bool)
        if rng.random() < 0.3:
            y[int(rng.integers(0, n)):] = True
        ys.append(y)
        ps.append(rng.random(n) < 0.2)
        pids.append(np.full(n, i))
    obs = sum(patient_utility(a, b) for a, b in zip(ys, ps))
    ina = sum(patient_utility(a, np.zeros_like(a)) for a in ys)
    best = 0.0
    for a in ys:
        o = np.zeros(a.size, bool)
        if a.any():
            ts = int(np.argmax(a)) + 6
            o[max(0, ts - 12):min(a.size, ts + 4)] = True
        best += patient_utility(a, o)
    v = normalized_utility(np.concatenate(ys), np.concatenate(ps), np.concatenate(pids))
    assert v == pytest.approx((obs - ina) / (best - ina), rel=1e-12)
    assert normalized_utility(np.concatenate(ys), np.zeros(sum(map(len, ys)), bool), np.concatenate(pids)) == 0.0


def test_sparse_vital_does_not_break_features():
    df = fake_stays(1, seed=5).sort_values("hour")
    df["MAP"] = np.nan                       # a vital never measured
    df.loc[df.hour > 2, "HR"] = np.nan       # another measured only twice
    X, names = patient_features(df)
    assert X.shape == (len(df), len(names))
