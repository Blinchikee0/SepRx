"""Experiment 20: a GRU sequence model on PhysioNet 2019 and its ensemble with gradient boosting.

The boosting model sees fixed windows of the past (exp16-19 show it is at a plateau around 0.45 out-of-fold
utility). A GRU reads the whole stay hour by hour, so its errors should only partly overlap. Both models are
cross-fitted on the training patients (GroupKFold by patient); the ensemble weight and the alert threshold are
chosen on out-of-fold predictions only, then applied once to the test patients.

    python experiments/exp20_physionet_gru_ensemble.py [scenario]    scenario: within (default), A->B, B->A
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import torch
from torch import nn

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp16_physionet_transfer import best_threshold, fit_grouped  # noqa: E402
from seprx.data.sepsis_features import normalized_utility  # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

CACHE = ROOT / "benchmarks" / ".cache"
OUT = ROOT / "docs" / "results"


class GRUNet(nn.Module):
    def __init__(self, d_in, hidden=64):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(d_in, hidden), nn.ReLU(), nn.Dropout(0.1))
        self.gru = nn.GRU(hidden, hidden, batch_first=True)
        self.out = nn.Linear(hidden, 1)

    def forward(self, x):
        h, _ = self.gru(self.inp(x))
        return self.out(h).squeeze(-1)


def stays(pid):
    start = np.r_[True, pid[1:] != pid[:-1]]
    b = np.flatnonzero(start)
    return np.c_[b, np.r_[b[1:], pid.size]]


def batches(seg, batch, rng=None, max_len=None):
    order = np.argsort(seg[:, 1] - seg[:, 0])                  # bucket by length
    chunks = [order[i:i + batch] for i in range(0, len(order), batch)]
    if rng is not None:
        rng.shuffle(chunks)
    for c in chunks:
        yield seg[c]


def pack(Z, y, seg, max_len=None):
    L = int((seg[:, 1] - seg[:, 0]).max())
    if max_len:
        L = min(L, max_len)
    xb = np.zeros((len(seg), L, Z.shape[1]), np.float32)
    yb = np.zeros((len(seg), L), np.float32)
    mb = np.zeros((len(seg), L), np.float32)
    for i, (a, b) in enumerate(seg):
        n = min(b - a, L)
        xb[i, :n], yb[i, :n], mb[i, :n] = Z[a:a + n], y[a:a + n], 1.0
    return torch.from_numpy(xb), torch.from_numpy(yb), torch.from_numpy(mb)


def train_gru(Z, y, pid, seed=0, epochs=10, batch=128, lr=3e-3, val_frac=0.1):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    seg = stays(pid)
    is_val = rng.random(len(seg)) < val_frac
    tr, va = seg[~is_val], seg[is_val]
    net = GRUNet(Z.shape[1])
    pos = max(float(y.mean()), 1e-3)
    lossf = nn.BCEWithLogitsLoss(reduction="none", pos_weight=torch.tensor((1 - pos) / pos) ** 0.5)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    best, best_state, bad = np.inf, None, 0
    for _ in range(epochs):
        net.train()
        for s in batches(tr, batch, rng):
            xb, yb, mb = pack(Z, y, s, max_len=336)
            loss = (lossf(net(xb), yb) * mb).sum() / mb.sum()
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        net.eval()
        with torch.no_grad():
            tot = n = 0.0
            for s in batches(va, 256):
                xb, yb, mb = pack(Z, y, s)
                tot += float((lossf(net(xb), yb) * mb).sum())
                n += float(mb.sum())
        if tot / n < best - 1e-4:
            best, best_state, bad = tot / n, {k: v.clone() for k, v in net.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= 3:
                break
    net.load_state_dict(best_state)
    return net


@torch.no_grad()
def predict_gru(net, Z, pid):
    net.eval()
    out = np.empty(Z.shape[0], np.float32)
    for s in batches(stays(pid), 256):
        xb, _, mb = pack(Z, np.zeros(Z.shape[0], np.float32), s)
        p = torch.sigmoid(net(xb)).numpy()
        for i, (a, b) in enumerate(s):
            out[a:b] = p[i, : b - a]
    return out


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def crossfit_both(X, Z, y, pid, folds=3):
    oof_h, oof_g = np.empty(len(y)), np.empty(len(y))
    hgb, gru = [], []
    for a, b in GroupKFold(folds).split(X, y, groups=pid):
        m = fit_grouped(X[a], y[a], pid[a], 0)
        oof_h[b] = m.predict_proba(X[b])[:, 1]
        hgb.append(m)
        g = train_gru(Z[a], y[a], pid[a])
        oof_g[b] = predict_gru(g, Z[b], pid[b])
        gru.append(g)
    return oof_h, oof_g, hgb, gru


def main(scenario="within"):
    torch.set_num_threads(8)
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    F = np.load(CACHE / "physionet2019_extra.npz")["F"]
    X = np.hstack([z["X"], F]).astype(np.float32)
    y, pid, site = z["y"].astype(np.int8), z["pid"], z["site"]
    del z, F
    if scenario == "within":
        rng = np.random.default_rng(0)
        up = np.unique(pid)
        test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
        te = np.array([p in test_p for p in pid])
        rtr, rte = np.flatnonzero(~te), np.flatnonzero(te)
    else:
        s_tr, s_te = scenario.split("->")
        rtr, rte = np.flatnonzero(site == s_tr), np.flatnonzero(site == s_te)
    mu = np.nanmean(X[rtr], 0)
    sd = np.nanstd(X[rtr], 0) + 1e-6
    Z = np.nan_to_num((X - mu) / sd, nan=0.0).clip(-8, 8).astype(np.float32)
    Z = np.hstack([Z, np.isnan(X[:, :59]).astype(np.float32)])     # missingness of the raw vitals and labs

    t0 = time.time()
    oof_h, oof_g, hgb, gru = crossfit_both(X[rtr], Z[rtr], y[rtr], pid[rtr])
    print(f"crossfit {time.time() - t0:.0f}s", flush=True)
    ph = np.mean([m.predict_proba(X[rte])[:, 1] for m in hgb], axis=0)
    pg = np.mean([predict_gru(g, Z[rte], pid[rte]) for g in gru], axis=0)

    res = {"scenario": scenario, "oof": {}, "test": {}}
    ytr, ptr, yte, pte = y[rtr], pid[rtr], y[rte], pid[rte]
    weights = (0.0, 0.25, 0.5, 0.75, 1.0)
    for w in weights:
        o = w * logit(oof_g) + (1 - w) * logit(oof_h)
        res["oof"][str(w)] = best_threshold(ytr, o, ptr)[1]
    w_best = float(max(weights, key=lambda w: res["oof"][str(w)]))
    res["chosen_weight_gru"] = w_best
    for w in sorted({0.0, 1.0, w_best}):
        o = w * logit(oof_g) + (1 - w) * logit(oof_h)
        p = w * logit(pg) + (1 - w) * logit(ph)
        thr, _ = best_threshold(ytr, o, ptr)
        res["test"][str(w)] = {"auroc": float(roc_auc_score(yte, p)), "auprc": float(average_precision_score(yte, p)),
                               "utility": float(normalized_utility(yte, p >= thr, pte)),
                               "utility_oracle": best_threshold(yte, p, pte)[1]}
    tag = scenario.replace("->", "to")
    json.dump(res, open(OUT / f"exp20_gru_ensemble_{tag}.json", "w"), indent=1)
    print(json.dumps(res, indent=1), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "within")
