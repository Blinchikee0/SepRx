"""Analysis template for YOUR bench experiment (docs/07_build_guide.md, step 6).

Input CSV (one row per valid VOT test):
    date,session,condition,tau_rec_s
    2026-12-01,1,rest,15.2
    2026-12-01,1,rest,14.8
    2026-12-01,1,after_squats,11.9
    ...
`session` groups tests taken the same day/sitting; `condition` = rest | after_squats | cold_hand | breath_hold ...

Pre-declared success criteria (write them down BEFORE collecting data):
    1. within-session CV of tau_rec at rest < 15 %
    2. each intervention shifts tau_rec by more than 2 x within-subject SD (paired permutation p < 0.05)

Run:  python experiments/protocol_step2_analysis.py my_tests.csv
      python experiments/protocol_step2_analysis.py --demo        (synthetic example)
"""
from __future__ import annotations

import csv
import pathlib
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.stats.agreement import n_bland_altman, n_kappa, paired_permutation, repeatability  # noqa: E402


def demo_rows(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    effects = {"rest": 1.0, "after_squats": 0.8, "cold_hand": 1.35, "breath_hold": 1.05}
    for s in range(1, 7):
        base = 16 * np.exp(0.08 * rng.standard_normal())
        for cond, eff in effects.items():
            for _ in range(3 if cond == "rest" else 1):
                rows.append({"date": f"2026-12-{s:02d}", "session": str(s), "condition": cond,
                             "tau_rec_s": base * eff * np.exp(0.07 * rng.standard_normal())})
    return rows


def analyze(rows):
    by_sess_cond = defaultdict(list)
    for r in rows:
        by_sess_cond[(r["session"], r["condition"])].append(float(r["tau_rec_s"]))
    rest = [v for (s, c), v in by_sess_cond.items() if c == "rest"]
    rep = repeatability(rest, log=True)
    print("== Repeatability at rest ==")
    print(f"sessions {rep['n_sessions']}, tests {rep['n_tests']}:  within-session CV = {100 * rep['CV_within']:.1f} %, "
          f"ICC = {rep['ICC']:.2f}, 95 % of retest ratios within x or / {rep['RC_ratio']:.2f}")
    print(f"criterion 1 (CV < 15 %): {'MET' if rep['CV_within'] < 0.15 else 'NOT MET'}")
    sessions = sorted({s for s, _ in by_sess_cond})
    conds = sorted({c for _, c in by_sess_cond if c != "rest"})
    print("\n== Interventions vs rest (paired by session, log scale) ==")
    for c in conds:
        pairs = [(np.exp(np.mean(np.log(by_sess_cond[(s, "rest")]))), np.exp(np.mean(np.log(by_sess_cond[(s, c)]))))
                 for s in sessions if (s, "rest") in by_sess_cond and (s, c) in by_sess_cond]
        if len(pairs) < 3:
            print(f"{c}: need >= 3 paired sessions")
            continue
        b, a = zip(*pairs)
        r = paired_permutation(b, a)
        detectable = abs(r["mean_diff"]) > 2 * rep["s_w"]
        print(f"{c:14s} n={r['n']}  tau ratio {r['ratio']:.2f} (95 % CI {r['ratio_ci95'][0]:.2f}-{r['ratio_ci95'][1]:.2f}), "
              f"p = {r['p_value']:.3f}  -> {'DETECTABLE' if detectable and r['p_value'] < 0.05 else 'not shown'}")
    print("\n== Planning numbers ==")
    print(f"Phase 1 Bland-Altman: n = {n_bland_altman(0.3)} pairs for LoA CI half-width <= 0.3 SD")
    print(f"Phase 2 kappa (IP vs not, H0 kappa <= 0.6, true 0.8, 80 % power): n = {n_kappa()} patients")


def main(argv):
    if not argv or argv[0] == "--demo":
        print("(synthetic demo data)\n")
        analyze(demo_rows())
    else:
        with open(argv[0], encoding="utf-8") as f:
            analyze(list(csv.DictReader(f)))


if __name__ == "__main__":
    main(sys.argv[1:])
