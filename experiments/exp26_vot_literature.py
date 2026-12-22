"""Experiment 26: is the recovery after an arm occlusion slower in sepsis? Pooled published measurements.

Follows docs/infomatrix/analysis_plan.md. Every number in STUDIES is copied from the abstract or the open full text of
the paper with that PubMed ID. Nothing is read off a figure.

    python experiments/exp26_vot_literature.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.stats.matched import hedges_g, random_effects, wan_mean_sd  # noqa: E402

OUT = ROOT / "docs" / "results"


def iqr(q1, med, q3, n):
    m, s = wan_mean_sd(q1, med, q3, n)
    return (float(m), float(s), n)


# (mean, SD, n) of the StO2 recovery slope in %/s. Nanas et al. report %/min, divided by 60 here.
STUDIES = {
    "sepsis vs healthy volunteers": [
        ("Creteur 2007", 17572876, iqr(1.3, 2.3, 3.6, 72), iqr(3.2, 4.7, 6.3, 18)),
        ("Nanas 2009, severe sepsis", 19775036, (257 / 60, 150 / 60, 8), (713 / 60, 223 / 60, 15)),
        ("Nanas 2009, septic shock", 19775036, (146 / 60, 101 / 60, 12), (713 / 60, 223 / 60, 15)),
        ("Doerschug 2010", 20175923, (3.0, 1.6, 28), (4.8, 1.1, 10)),
        ("Marin-Corral 2016", 26394682, (2.67, 2.17, 35), (9.46, 3.5, 20)),
    ],
    "sepsis vs patients without infection": [
        ("Creteur 2007", 17572876, iqr(1.3, 2.3, 3.6, 72), iqr(3.5, 4.8, 6.0, 18)),
        ("Shapiro 2011, sepsis without shock", 21939529, (3.9, 1.7, 60), (3.8, 1.7, 50)),
        ("Shapiro 2011, septic shock", 21939529, (2.4, 1.6, 58), (3.8, 1.7, 50)),
        ("Nanas 2009, severe sepsis", 19775036, (257 / 60, 150 / 60, 8), (336 / 60, 141 / 60, 21)),
        ("Nanas 2009, septic shock", 19775036, (146 / 60, 101 / 60, 12), (336 / 60, 141 / 60, 21)),
    ],
    "septic shock vs sepsis without shock": [
        ("Shapiro 2011", 21939529, (2.4, 1.6, 58), (3.9, 1.7, 60)),
        ("Nanas 2009", 19775036, (146 / 60, 101 / 60, 12), (257 / 60, 150 / 60, 8)),
    ],
}
NOT_POOLED = {
    "Payen 2009 (19951390)": "median 2.79 vs 9.35 %/s in 43 patients with septic shock and healthy volunteers; the number of "
                             "volunteers is not given",
    "Doerschug 2007 (17483235)": "slower in 24 patients than in 15 controls; values not in the abstract",
    "Skarda 2007 (17414414)": "slower in 10 patients than in 9 volunteers; values not in the abstract",
    "Mayeur 2011 (21220999)": "20 patients and 20 volunteers; slopes not in the abstract",
    "Neto 2014 (24368385), systematic review": "2.75 (0.63) vs 5.19 (2.86) %/s over 20 articles; overlaps with the studies above",
}


def combine(groups):
    """Mean and SD of merged groups given as (mean, SD, n)."""
    m, s, n = (np.array(x, float) for x in zip(*groups))
    N = n.sum()
    mu = (n * m).sum() / N
    return float(mu), float(np.sqrt((((n - 1) * s**2).sum() + (n * (m - mu) ** 2).sum()) / (N - 1))), int(N)


def one_row_per_study(rows):
    """Two patient groups of one paper share the same controls, so they are merged before pooling."""
    out = {}
    for name, pmid, a, b in rows:
        out.setdefault((name.split(",")[0], pmid), []).append((a, b))
    return [(name, pmid, combine([a for a, _ in g]) if len(g) > 1 else g[0][0], g[0][1])
            for (name, pmid), g in out.items()]


def auroc(a, b):
    """P(value of group a < value of group b) for two normal distributions."""
    return float(norm.cdf((b[0] - a[0]) / np.hypot(a[1], b[1])))


def main():
    res = {"unit": "%/s", "comparisons": {}, "not_pooled": NOT_POOLED}
    for comp, rows in STUDIES.items():
        listed = []
        for name, pmid, a, b in rows:
            g, v = hedges_g(*a, *b)
            listed.append({"study": name, "pmid": pmid, "patients": [round(a[0], 2), round(a[1], 2), a[2]],
                           "comparison": [round(b[0], 2), round(b[1], 2), b[2]], "g": g,
                           "ci95": [g - 1.96 * v**0.5, g + 1.96 * v**0.5], "auroc": auroc(a, b)})
        merged = one_row_per_study(rows)
        gv = [hedges_g(*a, *b) for _, _, a, b in merged]
        pooled = random_effects([g for g, _ in gv], [v for _, v in gv])
        res["comparisons"][comp] = {
            "groups": listed, "pooled": pooled, "patients": int(sum(a[2] for _, _, a, _ in merged)),
            "comparison_people": int(sum(b[2] for _, _, _, b in merged)),
            "without_one_study": {} if len(gv) < 3 else {
                merged[i][0]: random_effects([g for j, (g, _) in enumerate(gv) if j != i],
                                             [v for j, (_, v) in enumerate(gv) if j != i]) for i in range(len(gv))},
            "study_auroc_range": [min(auroc(a, b) for _, _, a, b in merged), max(auroc(a, b) for _, _, a, b in merged)]}
        print(f"\n{comp}: pooled g {pooled['g']:.2f} [{pooled['ci95'][0]:.2f}, {pooled['ci95'][1]:.2f}], "
              f"k={pooled['k']}, I2={pooled['I2']:.2f}")
        for r in listed:
            print(f"  {r['study']:38s} {r['patients']} vs {r['comparison']}  g {r['g']:+.2f} "
                  f"[{r['ci95'][0]:+.2f}, {r['ci95'][1]:+.2f}]  AUROC {r['auroc']:.2f}")
        for name, r in res["comparisons"][comp]["without_one_study"].items():
            print(f"  without {name:30s} g {r['g']:+.2f} [{r['ci95'][0]:+.2f}, {r['ci95'][1]:+.2f}]")
    c = res["comparisons"]
    first = c["sepsis vs healthy volunteers"]["pooled"]
    others = [c[k]["pooled"]["g"] < 0 for k in list(STUDIES)[1:]]
    res["verdict"] = "confirmed" if first["ci95"][1] < 0 and all(others) else "not confirmed"
    print("\nverdict:", res["verdict"])
    json.dump(res, open(OUT / "exp26_vot_literature.json", "w"), indent=1)


if __name__ == "__main__":
    main()
