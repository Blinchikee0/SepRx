"""Data file for the jury: matched sets of test P, published values of test A, all results. The scores are Excel formulas.

    python docs/infomatrix/build_dataset.py          (needs exp25 and exp26 to have run, and openpyxl)
Output: data/infomatrix/SepRx_Infomatrix2027_dataset.xlsx. The folder is not in git because the file has one row per patient.
"""
from __future__ import annotations

import json
import pathlib

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

ROOT = pathlib.Path(__file__).resolve().parents[2]
RES = ROOT / "docs" / "results"
P = json.load(open(RES / "exp25_passive_matched.json"))
A = json.load(open(RES / "exp26_vot_literature.json"))
OUT = ROOT / "data" / "infomatrix"
IND = [f"{v}_{k}" for v in ("HR", "MAP", "Resp", "O2Sat") for k in ("var", "ar1")]
LABEL = {"HR": "heart rate", "MAP": "mean arterial pressure", "Resp": "breathing rate", "O2Sat": "SpO2",
         "var": "variance", "ar1": "autocorrelation"}
F, B = Font(name="Times New Roman", size=11), Font(name="Times New Roman", size=11, bold=True)
HEAD = PatternFill("solid", fgColor="E8EAED")
LINE = Border(bottom=Side(style="thin"))


def name(k):
    v, i = k.split("_")
    return f"{LABEL[v]}, {LABEL[i]}"


def put(ws, row, values, font=F, fmt=None):
    for j, v in enumerate(values, 1):
        c = ws.cell(row, j, v)
        c.font = font
        if fmt and j > 1 and not isinstance(v, int):
            c.number_format = fmt


def head(ws, row, values):
    put(ws, row, values, B)
    for j in range(1, len(values) + 1):
        c = ws.cell(row, j)
        c.fill, c.border, c.alignment = HEAD, LINE, Alignment(wrap_text=True, vertical="top")


def widths(ws, ws_widths):
    for j, w in enumerate(ws_widths, 1):
        ws.column_dimensions[L(j)].width = w


def readme(ws):
    rows = [
        ("SepRx, INFOMATRIX-ASIA 2027, section Science and Data: data file", B),
        ("", F),
        ("Sheets", B),
        ("P_matched_sets: one row per patient. 654 sepsis cases, each followed by its 20 controls (same hospital, same hour).", F),
        ("P_scores: for every case the share of its own controls with a smaller trend, calculated here by formulas.", F),
        ("P_results: AUROC of each indicator = mean of P_scores (formula), next to the value and interval from our Python program.", F),
        ("P_checks: positive and negative controls, other settings, early and late cases.", F),
        ("A_published: slopes copied from published studies with PubMed numbers; Hedges g calculated by formulas.", F),
        ("A_pooled: combined results, also with each study left out.", F),
        ("Figure_data: numbers behind the curves in Figures 1 and 2.", F),
        ("", F),
        ("Where the data come from", B),
        ("Test P: PhysioNet/Computing in Cardiology Challenge 2019, Reyna et al., Crit Care Med 2020;48(2):210-217, data "
         "doi:10.13026/v64v-d857, licence CC BY 4.0. We did not measure these patients. The records have no names. Changes made by us: "
         "patients selected and matched, trends calculated.", F),
        ("Test A: the published papers listed in sheet A_published.", F),
        ("No value in this file is invented or estimated by us. Results of our computer model are not included.", F),
        ("", F),
        ("Units", B),
        ("trend_...: Kendall's tau from -1 to 1 over the 24 h that end 6 h before the onset. ..._level: mean of the last 6 h before that "
         "point (heart rate in beats/min, MAP in mmHg, breathing rate in breaths/min, SpO2 in %). hour: hour of the record at sepsis onset. "
         "Empty cell: not enough measured hours.", F),
        ("", F),
        ("Example of the score", B),
        ("If a case has the trend 0.30 and 13 of its 20 controls have a smaller trend, its score is 13/20 = 0.65. Equal trends count one half.", F)]
    for i, (t, f) in enumerate(rows, 1):
        c = ws.cell(i, 1, t)
        c.font, c.alignment = f, Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 120


def matched(wb):
    d = pd.read_csv(ROOT / "data" / "physionet2019" / "exp25_matched_sets.csv")
    size = P["controls_per_case"] + 1
    assert (d["set"].to_numpy() == [i // size for i in range(len(d))]).all() and d["sepsis"].iloc[::size].eq(1).all()
    ws = wb.create_sheet("P_matched_sets")
    head(ws, 1, list(d.columns))
    for i, row in enumerate(d.astype(object).where(d.notna(), None).itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            if v is not None:
                ws.cell(i, j, v)
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = f"A1:{L(d.shape[1])}{len(d) + 1}"
    widths(ws, [7, 8, 9, 7] + [13] * 12)

    sc = wb.create_sheet("P_scores")
    head(sc, 1, ["set", "hospital", "hour"] + IND)
    n = P["n_cases"]
    for s in range(n):
        r, top = s + 2, s * size + 2
        for j, src in enumerate("ACD", 1):
            sc.cell(r, j, f"=P_matched_sets!{src}{top}").font = F
        for j, k in enumerate(IND):
            col = L(list(d.columns).index(f"trend_{k}") + 1)
            case, ctrl = f"P_matched_sets!{col}{top}", f"P_matched_sets!{col}{top + 1}:{col}{top + size - 1}"
            c = sc.cell(r, 4 + j, f'=IF(OR({case}="",COUNT({ctrl})=0),"",(COUNTIF({ctrl},"<"&{case})+0.5*COUNTIF({ctrl},{case}))/COUNT({ctrl}))')
            c.number_format, c.font = "0.000", F
    sc.freeze_panes = "D2"
    widths(sc, [7, 9, 7] + [12] * 8)

    ws = wb.create_sheet("P_results")
    put(ws, 1, ["Trends that end 6 h before sepsis. Decision rule: every 90% interval inside 0.45-0.55."], B)
    head(ws, 3, ["indicator", "cases used (formula)", "AUROC (formula)", "AUROC (Python)", "standard error", "90% low", "90% high",
                 "p against 0.5", "p, Holm corrected", "inside 0.45-0.55 (formula)", "AUROC hospital A", "AUROC hospital B"])
    for i, k in enumerate(IND, 4):
        r, c = P["trend"]["6"][k], L(4 + i - 4)
        put(ws, i, [name(k), f"=COUNT(P_scores!{c}2:{c}{n + 1})", f"=AVERAGE(P_scores!{c}2:{c}{n + 1})", r["auroc"], r["se"], *r["ci90"], r["p"],
                    r["p_holm"], f'=IF(AND(F{i}>0.45,G{i}<0.55),"yes","no")', P["by_hospital"]["A"][k]["auroc"],
                    P["by_hospital"]["B"][k]["auroc"]], fmt="0.000")
        ws.cell(i, 2).number_format = "0"
    put(ws, 13, ["The standard error counts controls that serve several cases (clustering by case and by control), so it cannot be "
                 "calculated from P_scores alone. Hospital A has 183 cases, hospital B 471."])
    widths(ws, [36] + [13] * 11)


def checks(ws):
    r = 1

    def block(title, header, rows):
        nonlocal r
        put(ws, r, [title], B)
        head(ws, r + 1, header)
        for i, x in enumerate(rows, r + 2):
            put(ws, i, x, fmt="0.000")
        r += len(rows) + 3
    block("Mean level of the vital sign in the same patients (does the data contain any sign of sepsis?)",
          ["signal", "hours before onset", "AUROC", "95% low", "95% high"],
          [[LABEL[k.split("_")[0]], int(h), v["auroc"], *v["ci95"]] for h in ("0", "6", "12") for k, v in P["level"][h].items()])
    block("Trends at other times before onset (secondary)", ["indicator", "hours before onset", "AUROC", "95% low", "95% high", "p, not corrected"],
          [[name(k), int(h), P["trend"][h][k]["auroc"], *P["trend"][h][k]["ci95"], P["trend"][h][k]["p"]] for h in ("0", "12") for k in IND])
    block("Artificial slowing added to real control records, 20 repeats",
          ["indicator", "strength (SD of the patient's own signal)", "mean AUROC", "SD of AUROC", "share of repeats that find it"],
          [[name(x["indicator"]), float(x["strength"]), x["auroc"], x["sd"], x["power_holm8"]] for x in P["injected_slowing"]])
    s = P["shuffled_labels"]
    block("Labels shuffled inside every set, 200 repeats", ["", "mean AUROC", "SD"], [["all 8 indicators", s["mean"], s["sd"]]])
    block("Onset up to hour 58 and later", ["indicator", "AUROC up to 58 h", "90% low", "90% high", "AUROC after 58 h", "90% low", "90% high"],
          [[name(k), *(y for b in ("up to 58", "after 58") for y in (P["by_onset_hour"][b][k]["auroc"], *P["by_onset_hour"][b][k]["ci90"]))]
           for k in IND])
    w = P["within_patient"]
    block(f"Late cases against their own trend 36 h earlier, {w['n_cases']} cases", ["indicator", "AUROC", "95% low", "95% high", "p, not corrected"],
          [[name(k), w[k]["auroc"], *w[k]["ci95"], w[k]["p"]] for k in IND])
    block("Other settings, AUROC", ["window / trend / detrending, hours"] + IND,
          [[f"{x['window_h']} / {x['trend_h']} / {x['detrend_h']}"] + [x[k] for k in IND] for x in P["variants"]])
    widths(ws, [40] + [16] * 8)


def published(wb):
    ws = wb.create_sheet("A_published")
    put(ws, 1, ["Recovery slope of muscle oxygen saturation after an arm occlusion, % per second"], B)
    head(ws, 3, ["comparison", "study and patient group", "PubMed ID", "patients: mean", "SD", "n", "comparison group: mean", "SD", "n",
                 "Hedges g (formula)", "95% low (formula)", "95% high (formula)"])
    i = 4
    for comp, c in A["comparisons"].items():
        for x in c["groups"]:
            pool = f"SQRT(((F{i}-1)*E{i}^2+(I{i}-1)*H{i}^2)/(F{i}+I{i}-2))"
            var = f"SQRT((F{i}+I{i})/(F{i}*I{i})+J{i}^2/(2*(F{i}+I{i})))"
            put(ws, i, [comp, x["study"].replace("Marin", "Marín"), x["pmid"], *x["patients"], *x["comparison"],
                        f"=(D{i}-G{i})/{pool}*(1-3/(4*(F{i}+I{i}-2)-1))", f"=J{i}-1.96*{var}", f"=J{i}+1.96*{var}"], fmt="0.00")
            i += 1
    notes = ["Creteur 2007 gives medians with quartiles; mean and SD were calculated with the formula of Wan et al. 2014.",
             "Nanas 2009 gives % per minute; divided by 60.",
             "Means and SDs are rounded to two decimals here, so g can differ from our program in the last digit.", "",
             "Studies found but not used:"] + [f"{k}: {v}" for k, v in A["not_pooled"].items()]
    for t in notes:
        i += 1
        ws.cell(i, 1, t).font = F
    ws.freeze_panes = "C4"
    widths(ws, [38, 34, 11, 11, 8, 6, 13, 8, 6, 11, 11, 11])

    ws = wb.create_sheet("A_pooled")
    head(ws, 1, ["comparison", "studies used", "number of studies", "Hedges g", "95% low", "95% high", "I2"])
    i = 2
    for comp, c in A["comparisons"].items():
        for lab, r in [("all", c["pooled"])] + [(f"without {k}", v) for k, v in c["without_one_study"].items()]:
            put(ws, i, [comp, lab.replace("Marin", "Marín"), int(r["k"]), r["g"], *r["ci95"], r["I2"]], fmt="0.00")
            i += 1
    put(ws, i + 1, ["Random-effects model with the Hartung-Knapp interval. Two patient groups of one paper are merged before pooling, because "
                    "they share the same comparison group."])
    widths(ws, [40, 28, 11, 11, 11, 11, 9])


def figures(ws):
    t = P["trajectories"]
    keys = [k for k in t if k != "hours_before_onset"]
    head(ws, 1, ["hours before onset"] + [f"{k.replace('_', ' ')}, {s}" for k in keys for s in ("mean", "standard error")])
    for i, h in enumerate(t["hours_before_onset"]):
        put(ws, i + 2, [h] + [y for k in keys for y in t[k][i]], fmt="0.000")
    r = P["record_length"]
    i = len(t["hours_before_onset"]) + 4
    head(ws, i, ["hour of the record, from", "to", "never septic: records that end here", "sepsis: onsets here"])
    for j, (a, b) in enumerate(zip(r["never_septic_stays"], r["onset_of_sepsis"])):
        put(ws, i + 1 + j, [r["edges_h"][j], r["edges_h"][j + 1], a, b])
    put(ws, i + 2 + j, ["The last row also holds everything after hour 144."])
    widths(ws, [20] + [16] * 12)


def main():
    wb = Workbook()
    wb.active.title = "ReadMe"
    readme(wb.active)
    matched(wb)
    checks(wb.create_sheet("P_checks"))
    published(wb)
    figures(wb.create_sheet("Figure_data"))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "SepRx_Infomatrix2027_dataset.xlsx"
    wb.save(path)
    print(path, f"{path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
