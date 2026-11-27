"""Experiment 5: deep endotyping: SimCLR cell encoder + Set Transformer + kinetics, vs classical.

Run:  python experiments/exp05_deep_endotype.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import time

import numpy as np
import torch
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.conformal.calibration import apply_temperature, ece, fit_temperature  # noqa: E402
from seprx.conformal.classification import SplitConformalClassifier, class_coverage, coverage, mean_set_size  # noqa
from seprx.endotype.classical import ClassicalEndotyper  # noqa: E402
from seprx.endotype.synth import AssayConfig, sample_cohort, to_matrix  # noqa: E402
from seprx.ml.contrastive import CellEncoder, pretrain_simclr  # noqa: E402
from seprx.ml.endotype_net import EndotypeNet, predict_proba, train_endotype_net  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


def metrics(p, y, cp=None):
    r = {"bal_acc": float(balanced_accuracy_score(y, p.argmax(1))), "auroc": float(roc_auc_score(y, p, multi_class="ovr"))}
    if cp is not None:
        s = cp.predict_set(p)
        r.update({"coverage": coverage(s, y), "class_cov": class_coverage(s, y), "set_size": mean_set_size(s),
                  "discordant": float(np.mean(s[:, 0] & s[:, 1]))})
    return r


def main(n=700, n_img=96, seed=0):
    torch.set_num_threads(max(1, torch.get_num_threads()))
    torch.manual_seed(seed)                     # the SimCLR pool and SimCLR itself draw from torch's generator
    rng = np.random.default_rng(seed)
    t0 = time.time()
    coh = sample_cohort(n, rng, AssayConfig(n_cells=500, n_images=n_img, incubation_min=60))
    X, y, keys = to_matrix(coh)
    imgs = np.stack([s.images for s in coh])                     # (n, n_img, 1, 24, 24)
    print(f"cohort {time.time() - t0:.1f}s, prevalence {np.bincount(y) / n}")
    a, b = int(0.57 * n), int(0.78 * n)
    extra_keys = ["log_ferritin", "tnf_log_end", "tnf_cubic_coef"]
    E = np.array([[s.features[k] for k in extra_keys] for s in coh])
    mu, sd = E[:a].mean(0), E[:a].std(0) + 1e-9
    E = (E - mu) / sd

    res = {}
    # classical baselines
    cl = ClassicalEndotyper().fit(X[:a], y[:a], X[a:b], y[a:b])
    res["classical_all_features"] = metrics(cl.predict_proba(X[b:]), y[b:], cl.cp)
    idx = [keys.index(k) for k in extra_keys]
    cl2 = ClassicalEndotyper().fit(X[:a, idx], y[:a], X[a:b, idx], y[a:b])
    res["classical_no_cells"] = metrics(cl2.predict_proba(X[b:, idx]), y[b:], cl2.cp)

    # SimCLR pretraining on unlabeled cells from training patients
    enc = CellEncoder(64)
    pool = torch.as_tensor(imgs[:a].reshape(-1, 1, 24, 24))
    pool = pool[torch.randperm(pool.shape[0])[:20000]]
    t0 = time.time()
    h = pretrain_simclr(enc, pool, epochs=4, batch=256, verbose=True)
    print(f"simclr {time.time() - t0:.1f}s")
    enc_state = copy.deepcopy(enc.state_dict())
    net = EndotypeNet(enc, extra_dim=E.shape[1])
    t0 = time.time()
    train_endotype_net(net, imgs[:a], E[:a], y[:a], epochs=25, batch=16, verbose=True)
    print(f"endotype net {time.time() - t0:.1f}s")
    p_cal, p_te = predict_proba(net, imgs[a:b], E[a:b]), predict_proba(net, imgs[b:], E[b:])
    cp = SplitConformalClassifier(alpha=0.1, score="aps", mondrian="class").fit(p_cal, y[a:b])
    res["deep_raw_aps"] = metrics(p_te, y[b:], cp) | {"ece": ece(p_te, y[b:])}

    # temperature scaling on the calibration split, then class-conditional LAC
    T = fit_temperature(p_cal, y[a:b])
    pc, pt = apply_temperature(p_cal, T), apply_temperature(p_te, T)
    cp = SplitConformalClassifier(alpha=0.1, score="lac", mondrian="class").fit(pc, y[a:b])
    res["deep_temperature_lac"] = metrics(pt, y[b:], cp) | {"ece": ece(pt, y[b:]), "temperature": T}

    # ensemble: mean of the calibrated deep model and the classical model
    qc = 0.5 * (pc + cl.predict_proba(X[a:b]))
    qt = 0.5 * (pt + cl.predict_proba(X[b:]))
    cp = SplitConformalClassifier(alpha=0.1, score="lac", mondrian="class").fit(qc, y[a:b])
    res["ensemble_deep_classical_lac"] = metrics(qt, y[b:], cp) | {"ece": ece(qt, y[b:])}
    res["classical_all_features"]["ece"] = ece(cl.predict_proba(X[b:]), y[b:])

    # wide & deep: linear head on the extras started from logistic regression, deep branch as a correction
    from sklearn.linear_model import LogisticRegression
    lr = LogisticRegression(max_iter=2000).fit(E[:a], y[:a])
    enc2 = CellEncoder(64)
    enc2.load_state_dict(enc_state)
    torch.manual_seed(seed)
    wd = EndotypeNet(enc2, extra_dim=E.shape[1], wide=True)
    wd.init_wide(lr.coef_, lr.intercept_)
    t0 = time.time()
    train_endotype_net(wd, imgs[:a], E[:a], y[:a], epochs=25, batch=16, lr=5e-4, class_weight=False)
    print(f"wide and deep {time.time() - t0:.1f}s")
    wc, wt = predict_proba(wd, imgs[a:b], E[a:b]), predict_proba(wd, imgs[b:], E[b:])
    Tw = fit_temperature(wc, y[a:b])
    wc, wt = apply_temperature(wc, Tw), apply_temperature(wt, Tw)
    cp = SplitConformalClassifier(alpha=0.1, score="lac", mondrian="class").fit(wc, y[a:b])
    res["wide_deep_temperature_lac"] = metrics(wt, y[b:], cp) | {"ece": ece(wt, y[b:]), "temperature": Tw}
    res["simclr_loss_curve"] = h
    name = "exp05.json" if seed == 0 else f"exp05_seed{seed}.json"
    json.dump(res, open(OUT / "results" / name, "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(seed=int(sys.argv[1]) if len(sys.argv) > 1 else 0)
