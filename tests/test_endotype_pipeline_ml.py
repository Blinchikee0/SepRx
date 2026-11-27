import numpy as np
import pytest

from seprx.endotype.synth import AssayConfig, provide_rule, sample_cohort, to_matrix
from seprx.endotype.tnf import EABSensor, TNFKinetics, measure_tnf_curve
from seprx.pipeline.closed_loop import ImmunoChipAnalyzer, SepRxMonitor


def test_provide_rule():
    assert provide_rule(5000, 20000) == 0
    assert provide_rule(1000, 3000) == 1
    assert provide_rule(1000, 8000) == 2


def test_cohort_prevalence_close_to_provide():
    X, y, _ = to_matrix(sample_cohort(1500, np.random.default_rng(0), AssayConfig(n_cells=200)))
    prev = np.bincount(y, minlength=3) / y.size
    assert np.allclose(prev, [0.200, 0.429, 0.371], atol=0.04)


def test_kdm_cancels_drift():
    s = EABSensor(kd_molar=1e-11, noise_rel=0.0)
    m = measure_tnf_curve(TNFKinetics(), s, 60, np.random.default_rng(0))
    assert np.allclose(m["est"][-1], m["true"][-1], rtol=0.05)


def test_classical_endotyper_beats_chance_and_covers():
    chip = ImmunoChipAnalyzer(cfg=AssayConfig(n_cells=300)).train_synthetic(n=900, seed=1)
    from seprx.endotype.synth import sample_patient
    rng = np.random.default_rng(2)
    hits, cov = 0, 0
    for _ in range(80):
        s = sample_patient(rng, AssayConfig(n_cells=300))
        rep = chip.analyze(s)
        hits += int(np.argmax(rep.probs) == s.label)
        cov += int(["MALS", "IMMUNOPARALYSIS", "INTERMEDIATE"][s.label] in rep.conformal_set)
    assert hits / 80 > 0.7
    assert cov / 80 >= 0.85


def test_monitor_alarms_before_shock_and_not_in_stable():
    from seprx.physio.patient import VirtualPatient
    pt = VirtualPatient(mu0=0.0, drift_per_h=0.02, onset_h=6, seed=3)
    mon = SepRxMonitor(check_consistency=False)
    for th in range(0, int(pt.shock_time)):
        mon.ingest(float(th), pt.vot_record(float(th)))
    assert mon.alarm_time is not None and mon.alarm_time < pt.shock_time
    st = VirtualPatient(seed=1)
    mon2 = SepRxMonitor(check_consistency=False)
    for th in range(0, 48):
        mon2.ingest(float(th), st.vot_record(float(th)))
    assert mon2.alarm_time is None


# torch parts
torch = pytest.importorskip("torch")


@pytest.mark.torch
def test_set_transformer_permutation_invariance():
    from seprx.ml.set_transformer import SetEncoder
    torch.manual_seed(0)
    se = SetEncoder(8, 32, 4, 8).eval()
    X = torch.randn(2, 40, 8)
    assert torch.allclose(se(X), se(X[:, torch.randperm(40)]), atol=1e-5)


@pytest.mark.torch
def test_latent_sde_trains_and_reports_eigenvalue():
    from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig, train_latent_sde
    rng = np.random.default_rng(0)
    T = 40
    t = np.arange(T) * 0.1
    Y = np.stack([np.exp(-rng.uniform(0.5, 2.0) * t)[:, None] + 0.02 * rng.standard_normal((T, 1)) for _ in range(16)])
    U = np.zeros_like(Y)
    m = LatentSDE(LatentSDEConfig(hidden=16, ctx_dim=8))
    hist = train_latent_sde(m, Y, U, epochs=25, batch=8, kl_anneal=5)
    assert np.isfinite(hist[-1]) and hist[-1] < hist[0]
    lam = m.leading_eigenvalue(torch.zeros(2))
    assert np.isfinite(lam)
    zp, wm = m.posterior_path(torch.as_tensor(Y, dtype=torch.float32), torch.as_tensor(U, dtype=torch.float32))
    rates = [m.simulated_rate(zp[i, 0], wm[i]) for i in range(4)]
    assert all(np.isfinite(r) and r > 0 for r in rates)


@pytest.mark.torch
def test_endotype_net_forward_and_simclr_loss():
    from seprx.ml.contrastive import CellEncoder, SimCLR
    from seprx.ml.endotype_net import EndotypeNet
    enc = CellEncoder(16)
    x = torch.rand(32, 1, 24, 24)
    assert torch.isfinite(SimCLR(enc).loss(x))
    net = EndotypeNet(enc, extra_dim=3, dim=16, heads=2, num_inds=4)
    out = net(torch.rand(2, 10, 1, 24, 24), torch.randn(2, 3))
    assert out.shape == (2, 3)


def test_report_flags_mals_plus_immunoparalysis_as_discordant():
    from seprx.endotype.classical import make_report
    p = np.array([0.5, 0.45, 0.05])
    r = make_report(p, np.array([True, True, False]))
    assert r.discordant and r.message.startswith("DISCORDANT")
    r = make_report(p, np.array([True, False, True]))
    assert not r.discordant and "ambiguous" in r.message
    r = make_report(p, np.array([True, False, False]))
    assert not r.discordant and r.conformal_set == ["MALS"]
