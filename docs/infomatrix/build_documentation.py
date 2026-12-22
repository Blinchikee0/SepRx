"""Infomatrix 2027 documentation (Word, A4, Times New Roman 12 pt), section Science and Data.

Tables are filled from docs/results, so rerun exp25, exp26 and fig_infomatrix.py first if the analysis changes.
    python docs/infomatrix/build_documentation.py
Output: docs/infomatrix/out/SepRx_Infomatrix2027_documentation.docx and abstract.txt
"""
from __future__ import annotations

import json
import pathlib

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from team import LABEL, NAMES, PARTICIPANTS, SUPERVISOR

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIG = ROOT / "docs" / "figures"
P = json.load(open(ROOT / "docs" / "results" / "exp25_passive_matched.json"))
A = json.load(open(ROOT / "docs" / "results" / "exp26_vot_literature.json"))
OUT = HERE / "out"
FONT = "Times New Roman"

TITLE = "SepRx: can the loss of resilience before sepsis be seen without disturbing the body?"
ABSTRACT = (
    "Sepsis is easier to treat before blood pressure falls. Theory predicts that a system close to collapse recovers more "
    "slowly from small disturbances. Our hypothesis: this loss of resilience cannot be seen in routine hourly vital signs, "
    "but it shows as slower recovery of muscle oxygen after a short arm occlusion. We tested the first part on open data "
    "from 40,336 intensive care stays: 654 sepsis cases, each with 20 patients matched by hospital and hour. Six hours "
    "before sepsis, trends of eight indicators were at chance level (AUROC 0.48-0.52, all 90% intervals inside 0.45-0.55). "
    "We tested the second part on five published studies. Recovery was slower in sepsis than in healthy volunteers "
    "(Hedges g -1.89, 95% interval -3.27 to -0.52), but this result depends on few small studies. The hypothesis is "
    "supported; repeated tests in the same patient are still needed.")

SOURCES = [
    "Singer M, Deutschman CS, Seymour CW, et al. The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). JAMA. 2016;315(8):801-810. doi:10.1001/jama.2016.0287",
    "Rudd KE, Johnson SC, Agesa KM, et al. Global, regional, and national sepsis incidence and mortality, 1990-2017. Lancet. 2020;395(10219):200-211. doi:10.1016/S0140-6736(19)32989-7",
    "Kumar A, Roberts D, Wood KE, et al. Duration of hypotension before initiation of effective antimicrobial therapy is the critical determinant of survival in human septic shock. Crit Care Med. 2006;34(6):1589-1596. doi:10.1097/01.CCM.0000217961.75225.E9",
    "Scheffer M, Bascompte J, Brock WA, et al. Early-warning signals for critical transitions. Nature. 2009;461(7260):53-59. doi:10.1038/nature08227",
    "Olde Rikkert MGM, Dakos V, Buchman TG, et al. Slowing down of recovery as generic risk marker for acute severity transitions in chronic diseases. Crit Care Med. 2016;44(3):601-606. doi:10.1097/CCM.0000000000001564",
    "Reyna MA, Josef CS, Jeter R, et al. Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. Crit Care Med. 2020;48(2):210-217. doi:10.1097/CCM.0000000000004145. Data: PhysioNet, doi:10.13026/v64v-d857, licence CC BY 4.0",
    "Creteur J, Carollo T, Soldati G, et al. The prognostic value of muscle StO2 in septic patients. Intensive Care Med. 2007;33(9):1549-1556. doi:10.1007/s00134-007-0739-3",
    "Nanas S, Gerovasili V, Renieris P, et al. Non-invasive assessment of the microcirculation in critically ill patients. Anaesth Intensive Care. 2009;37(5):733-739. doi:10.1177/0310057X0903700516",
    "Doerschug KC, Delsing AS, Schmidt GA, et al. Renin-angiotensin system activation correlates with microvascular dysfunction in a prospective cohort study of clinical sepsis. Crit Care. 2010;14(1):R24. doi:10.1186/cc8887",
    "Shapiro NI, Arnold R, Sherwin R, et al. The association of near-infrared spectroscopy-derived tissue oxygenation measurements with sepsis syndromes, organ dysfunction and mortality in emergency department patients with sepsis. Crit Care. 2011;15(5):R223. doi:10.1186/cc10463",
    "Marín-Corral J, Claverias L, Bodí M, et al. Prognostic value of brachioradialis muscle oxygen saturation index and vascular occlusion test in septic shock patients. Med Intensiva. 2016;40(4):208-215. doi:10.1016/j.medin.2015.07.002",
    "Neto AS, Pereira VG, Manetta JA, et al. Association between static and dynamic thenar near-infrared spectroscopy and mortality in patients with sepsis: a systematic review and meta-analysis. J Trauma Acute Care Surg. 2014;76(1):226-233. doi:10.1097/TA.0b013e3182a9221f",
    "Ghalati PF, Samal SS, Bhat JS, et al. Critical transitions in intensive care units: a sepsis case study. Sci Rep. 2019;9:12888. doi:10.1038/s41598-019-49006-2",
    "Wan X, Wang W, Liu J, Tong T. Estimating the sample mean and standard deviation from the sample size, median, range and/or interquartile range. BMC Med Res Methodol. 2014;14:135. doi:10.1186/1471-2288-14-135",
    "Hartung J, Knapp G. A refined method for the meta-analysis of controlled clinical trials with binary outcome. Stat Med. 2001;20(24):3875-3889. doi:10.1002/sim.1009",
    "Cameron AC, Gelbach JB, Miller DL. Robust inference with multiway clustering. J Bus Econ Stat. 2011;29(2):238-249. doi:10.1198/jbes.2010.07136",
]
VITALS = {"HR": "Heart rate", "MAP": "Mean arterial pressure", "Resp": "Breathing rate", "O2Sat": "SpO2"}


class Doc:
    def __init__(self):
        self.d = Document()
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin = s.bottom_margin = Cm(2)
        for name, size, bold in (("Normal", 12, False), ("Title", 16, True), ("Heading 1", 14, True), ("Heading 2", 12, True),
                                 ("Caption", 11, False), ("List Bullet", 12, False), ("List Number", 12, False)):
            st = self.d.styles[name]
            st.font.name, st.font.size, st.font.bold, st.font.italic = FONT, Pt(size), bold, False
            st.font.color.rgb = RGBColor(0, 0, 0)
            fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                fonts.set(qn(a), FONT)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                fonts.attrib.pop(qn(a), None)
            f = st.paragraph_format
            f.space_before, f.space_after, f.line_spacing = Pt(0), Pt(6), 1.08
        for name, before in (("Heading 1", 14), ("Heading 2", 8)):
            f = self.d.styles[name].paragraph_format
            f.space_before, f.space_after, f.keep_with_next = Pt(before), Pt(4), True
        t = self.d.styles["Title"]
        t.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for b in t.element.findall(".//" + qn("w:pBdr")):
            b.getparent().remove(b)
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            e = OxmlElement("w:fldChar" if kind else "w:instrText")
            if kind:
                e.set(qn("w:fldCharType"), kind)
            else:
                e.text = text
            r._r.append(e)

    def runs(self, p, text):
        """**bold**, [[field for the team to fill in]]"""
        for i, part in enumerate(text.split("**")):
            for j, bit in enumerate(part.replace("]]", "[[").split("[[")):
                if bit:
                    r = p.add_run(bit)
                    r.bold = True if i % 2 else None
                    if j % 2:
                        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return p

    def h1(self, t):
        self.d.add_heading(t, 1)

    def h2(self, t):
        self.d.add_heading(t, 2)

    def p(self, t, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=None):
        p = self.runs(self.d.add_paragraph(), t)
        p.alignment = align
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        return p

    def items(self, rows, style="List Bullet"):
        for t in rows:
            p = self.runs(self.d.add_paragraph(style=style), t)
            p.paragraph_format.space_after = Pt(3)

    def fig(self, path, caption, width=16.4):
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(FIG / path), width=Cm(width))
        pic = p._p.find(".//" + qn("wp:docPr"))
        pic.set("descr", caption.replace("**", ""))
        c = self.runs(self.d.add_paragraph(style="Caption"), caption)
        c.paragraph_format.space_after = Pt(8)

    def table(self, caption, rows, widths, left=1):
        c = self.runs(self.d.add_paragraph(style="Caption"), caption)
        c.paragraph_format.keep_with_next = True
        c.paragraph_format.space_after = Pt(3)
        t = self.d.add_table(rows=len(rows), cols=len(rows[0]))
        t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
        for col, w in zip(t.columns, widths):
            col.width = Cm(w)
        for i, row in enumerate(rows):
            tr = t.rows[i]._tr.get_or_add_trPr()
            tr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                tr.append(OxmlElement("w:tblHeader"))
            for j, v in enumerate(row):
                cell = t.cell(i, j)
                cell.width = Cm(widths[j])
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.line_spacing = 1
                p.paragraph_format.keep_with_next = i < len(rows) - 1
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j < left else WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(str(v))
                r.font.size, r.bold = Pt(11), i == 0
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)


def rng(ci, d=3):
    return f"{ci[0]:.{d}f}-{ci[1]:.{d}f}"


def hypothesis(d):
    d.h1("1. Hypothesis")
    d.p("Sepsis is a life-threatening failure of organs caused by the body's own response to an infection [1]. In 2017 it was "
        "involved in about 11 million deaths, one in five deaths in the world [2]. Time matters: in septic shock, survival "
        "falls with every hour before the right antibiotic is given [3]. Doctors usually see sepsis when blood pressure and "
        "breathing are already abnormal. We asked whether the danger can be seen earlier.")
    d.p("The idea comes from physics. A system that is close to a sudden collapse returns to balance more slowly after a small "
        "push. This is called critical slowing down and it is known from lakes, climate and other systems [4]; doctors have "
        "proposed it for disease as well [5]. There are two ways to look for it. **Passive:** watch the normal ups and downs of "
        "pulse or pressure; when recovery slows down, their variance and their autocorrelation (how similar a value is to the "
        "one an hour before) should rise. **Active:** disturb the body gently and time the recovery. A known test does this: a "
        "cuff stops the blood flow in the arm for a few minutes, then a light sensor on the muscle measures how fast oxygen "
        "returns.")
    d.p("**Our hypothesis: the loss of resilience before sepsis cannot be seen reliably in routine hourly vital signs, but it "
        "shows as a slower recovery after a short occlusion of the arm.** We split it into two statements that data can disprove:")
    d.items([
        "**Statement P (passive).** In the 24 hours before sepsis the variance and autocorrelation of hourly vital signs do not "
        "rise more than in similar patients without sepsis.",
        "**Statement A (active).** After the occlusion, muscle oxygen returns more slowly in patients with sepsis than in people "
        "without it."])
    d.p("**When the hypothesis was fixed.** It was written down in our concept report of 27 November 2026, before our first look at "
        "the data. The exact rules for confirming or disproving it were written on 22 December 2026, before the two tests below "
        "were run. By then we had already taken this first, simpler look at the passive data (in November) and had read the "
        "abstracts of the occlusion studies, so this is not a blind study. All changes made after 22 December are listed in "
        "section 2.4.")


def method(d):
    d.h1("2. Research method")
    d.h2("2.1 Test of statement P: patients compared with their matches")
    d.items([
        "**Cases:** patients who became septic at hour 42 or later, so that enough history exists before the onset.",
        "**Controls:** for every case, 20 patients from the same hospital who never became septic and whose record reaches the same "
        "hour. They are read at exactly the same hour since admission as the case. This matters because patients change during "
        "a stay in intensive care whether or not they get sepsis.",
        "**Signals:** heart rate, mean arterial pressure (MAP), breathing rate and blood oxygen (SpO2), one value per hour. Gaps "
        "of up to 3 hours are filled with the last value. A slow trend (6-hour moving average that looks only backwards) is "
        "removed.",
        "**Indicators:** variance and lag-1 autocorrelation in a sliding 12-hour window, for four signals: 8 indicators.",
        "**Trend:** Kendall's tau of the indicator over 24 hours, ending 6 hours before the onset. Tau is +1 if the indicator "
        "rises all the time, -1 if it falls all the time, and 0 if there is no direction.",
        "**Comparison:** matched AUROC, the probability that the case has a stronger rise than one of its own controls. 0.5 "
        "means a coin flip, 1.0 means perfect separation."])
    d.p("**Example.** If a case has tau = 0.30 and 13 of its 20 controls have a smaller tau, this case scores 13/20 = 0.65. The "
        "AUROC is the mean score of all cases.")
    d.p("One control can serve several cases, so scores are not independent. The confidence intervals take this into account "
        "(clustering by case and by control [16]). P values are corrected for testing 8 indicators (Holm method).")
    d.h2("2.2 How we checked the method itself")
    d.items([
        "**Do the data contain any sign of sepsis?** The mean level of the same signals was compared in the same patients.",
        "**Would we see slowing if it were there?** We added artificial slowing of known strength to real control records and "
        "counted how often the method finds it (20 repeats for each strength).",
        "**Does it stay silent when there is nothing?** Labels were shuffled inside every matched group.",
        "**Is it stable?** Both hospitals were analysed separately, and 12 other settings of the time windows were tried."])
    d.h2("2.3 Test of statement A: published measurements")
    d.p("We searched PubMed for occlusion tests with near-infrared spectroscopy in sepsis and used every study that reports the "
        "recovery slope of muscle oxygen (in % per second) for each group with its spread and number of people. All values were "
        "copied from the abstract or the open full text; none was read off a graph. For each study we computed Hedges g, the "
        "difference between two groups in units of standard deviation, and combined the studies with a random-effects model "
        "[15]. Medians were converted to means with a published formula [14].")
    d.h2("2.4 Decision rules")
    d.table("**Table 1.** Rules written before the tests were run.", [
        ["", "Confirmed if", "Disproved or open if"],
        ["P (passive)", "all 8 indicators have a 90% interval inside 0.45-0.55, and the method can find artificial slowing of moderate strength",
         "disproved if any indicator reaches AUROC 0.55 with corrected p < 0.05; otherwise undecided"],
        ["A (active)", "combined g is below 0 with a 95% interval that excludes 0 for sepsis against volunteers, and the two other comparisons point the same way",
         "not confirmed in any other case"]], [2.6, 7.4, 6.4], left=3)
    d.p("**Changes after the rules were written.** (1) In the first run each control was used only once. Only 417 cases found "
        "partners, and the result was \"undecided\" because some intervals were too wide. We then allowed controls to be shared and "
        "corrected the statistics for it. (2) Many late cases have no controls, so we added a comparison of late cases with "
        "themselves and a separate result for early and late cases. (3) The test with artificial slowing now draws a new patient in every repeat. (4) After a first "
        "combination of studies we repeated the literature search with broader words; what this changed is stated in section 4.4. "
        "The limits and decision rules in Table 1 were never changed.")
    d.p("The analysis was done in Python (NumPy, SciPy, pandas). Appendix A explains how to repeat it.")


def data(d):
    c = P["cases_by_hospital"]
    d.h1("3. Data")
    d.h2("3.1 Hourly records from intensive care")
    d.p("We used the open data set of the PhysioNet/Computing in Cardiology Challenge 2019 [6]: 40,336 stays in intensive care in "
        "two US hospital systems, 1,552,210 hours of records without names. It suits our question because it has hourly vital signs, "
        "the hour of sepsis onset by the Sepsis-3 definition, thousands of patients without sepsis, and two hospitals that can "
        "check each other. We did not collect these data; they are published under the licence CC BY 4.0.")
    d.table("**Table 2.** The data set. Values are medians with quartiles, or percentages.", [
        ["", "Developed sepsis", "Never septic"],
        ["Stays (hospital A / B)", "2,932 (1,790 / 1,142)", "37,404 (18,546 / 18,858)"],
        ["Age, years", "64 (52-75)", "63 (51-74)"], ["Men", "59%", "56%"],
        ["Last hour of the record", "36.5 (14-80)", "38 (23-45)"],
        ["Hours with a heart rate / MAP value", "93% / 91%", "90% / 87%"],
        ["Hours with a breathing rate / SpO2 value", "87% / 91%", "84% / 87%"],
        ["Used in our test (hospital A / B)", f"{P['n_cases']} ({c['A']} / {c['B']})", f"{P['n_control_stays']:,}"]], [6.8, 4.8, 4.8])
    d.p("**A trap in the data.** Records of patients who never become septic stop at about hour 58, but sepsis can start much later "
        "(Figure 1A). If controls are simply read at the end of their stay, sick patients are compared with patients who are about "
        "to leave. Our own first analysis in November had this mistake. Now a case is used only if at least 20 patients of the same "
        f"hospital reach its hour. This leaves {P['n_cases']} of {P['n_eligible_cases']:,} possible cases; most of the lost ones are late cases "
        "of hospital A, where no record without sepsis is longer than 58 hours. Labels in this data set are "
        "set 6 hours before the onset, and we corrected for that.")
    d.fig("infomatrix/data_overview.png", f"**Figure 1.** (A) End of the record in patients without sepsis and hour of sepsis onset. (B) "
          f"Mean heart rate before the onset in {P['n_cases']} cases and their matched controls; shaded: 95% interval. The dashed line "
          "marks 6 hours before onset, where our main test ends.")
    d.h2("3.2 Published occlusion tests")
    n = A["comparisons"]
    v = n["sepsis vs healthy volunteers"]
    rows = [["Study", "Patients with sepsis", "Healthy volunteers", "Patients without infection"]]
    vol = {r["study"]: r["comparison"] for r in v["groups"]}
    ill = {r["study"]: r["comparison"] for r in n["sepsis vs patients without infection"]["groups"]}
    pat = {r["study"]: r["patients"] for c_ in ("sepsis vs healthy volunteers", "sepsis vs patients without infection") for r in n[c_]["groups"]}
    ref = {"Creteur": 7, "Nanas": 8, "Doerschug": 9, "Shapiro": 10, "Marin-Corral": 11}

    def cell(x):
        return f"{x[0]:.1f} ± {x[1]:.1f} (n = {x[2]})" if x else "-"
    for s in ("Creteur 2007", "Nanas 2009, severe sepsis", "Nanas 2009, septic shock", "Doerschug 2010",
              "Shapiro 2011, sepsis without shock", "Shapiro 2011, septic shock", "Marin-Corral 2016"):
        rows.append([f"{s.replace('Marin', 'Marín')} [{ref[s.split(' ')[0]]}]", cell(pat[s]), cell(vol.get(s)), cell(ill.get(s))])
    d.table("**Table 3.** Recovery slope of muscle oxygen after the occlusion, % per second, mean ± standard deviation. The values of "
            "Creteur are converted from medians; those of Nanas from % per minute.", rows, [5.6, 3.6, 3.6, 3.8])
    d.p("Healthy volunteers differ a lot between studies (4.7 to 11.9 % per second), because the devices, the place on the arm and "
        "the length of the occlusion differ. Therefore we compare groups only inside one study and never mix raw values. Four more "
        "studies tested the same groups but do not give the numbers we need in the open text; they are listed in the data file and were not used.")


def analysis(d):
    d.h1("4. Analysis")
    d.h2("4.1 Hourly vital signs show no slowing before sepsis")
    rows = [["Indicator", "AUROC", "90% interval", "p, corrected", "Hospital A", "Hospital B"]]
    for v, lab in VITALS.items():
        for k, kl in (("var", "variance"), ("ar1", "autocorrelation")):
            r = P["trend"]["6"][f"{v}_{k}"]
            h = [P["by_hospital"][s][f"{v}_{k}"]["auroc"] for s in "AB"]
            rows.append([f"{lab}, {kl}", f"{r['auroc']:.3f}", rng(r["ci90"]), f"{r['p_holm']:.2f}", f"{h[0]:.3f}", f"{h[1]:.3f}"])
    d.table(f"**Table 4.** Trends that end 6 hours before sepsis: {P['n_cases']} cases, 20 controls each.", rows,
            [5.7, 2.1, 2.8, 2.2, 1.9, 1.9])
    d.p("All eight values are close to 0.5, all eight intervals lie inside the range 0.45-0.55, and no p value is below 0.05. A doctor "
        "who used these trends would do no better than by tossing a coin. The two hospitals do not agree on a direction either: for "
        "example, heart rate autocorrelation is 0.539 in one and 0.465 in the other, which is what chance looks like.")
    d.fig("infomatrix/no_slowing.png", "**Figure 2.** Mean variance and autocorrelation of heart rate in cases and matched controls; "
          "shaded: 95% interval. The dashed line marks 6 hours before the onset.")
    d.h2("4.2 The method is not blind")
    lv, inj = P["level"]["6"], {(r["strength"], r["indicator"]): r for r in P["injected_slowing"]}
    d.p(f"**The data contain a sign of sepsis.** In the same patients the plain mean heart rate gives AUROC {lv['HR_level']['auroc']:.2f} "
        f"(95% interval {rng(lv['HR_level']['ci95'], 2)}) and the mean pressure {lv['MAP_level']['auroc']:.2f} "
        f"({rng(lv['MAP_level']['ci95'], 2)}, lower in sepsis). So the level changes, but the resilience indicators do not.")
    d.p("**Artificial slowing is found** (Figure 3B). Slowing as strong as 1.5 standard deviations of the patient's own signal was "
        f"found by autocorrelation in all 20 runs, slowing of 1 standard deviation in {100 * inj[(1, 'HR_ar1')]['power_holm8']:.0f}% of the "
        "runs, and slowing of 0.5 in none. So we can exclude moderate and strong slowing, not weak slowing. Variance is a much weaker "
        "tool: even at strength 3 it found the slowing in only 65% of the runs. **Shuffled labels** gave "
        f"{P['shuffled_labels']['mean']:.3f}, as they should.")
    d.fig("infomatrix/passive_test.png", "**Figure 3.** (A) The result of Table 4. The grey band is the range that we fixed in advance "
          "as \"no useful signal\"; the orange point is the mean heart rate, for comparison. (B) How often the method finds artificial "
          "slowing added to real records.")
    d.h2("4.3 Other times, other settings, late cases")
    h0, w = P["trend"]["0"]["HR_var"], P["within_patient"]
    lo = min(min(v for k, v in r.items() if "_" in k and k.split("_")[1] in ("var", "ar1")) for r in P["variants"])
    hi = max(max(v for k, v in r.items() if "_" in k and k.split("_")[1] in ("var", "ar1")) for r in P["variants"])
    ws = [w[k]["auroc"] for k in w if k != "n_cases"]
    early = P["by_onset_hour"]["up to 58"]
    es = [early[k]["auroc"] for k in early if k != "n_cases"]
    assert all(0.45 < early[k]["ci90"][0] and early[k]["ci90"][1] < 0.55 for k in early if k != "n_cases")
    d.items([
        f"In the 12 other settings the AUROC stays between {lo:.2f} and {hi:.2f}.",
        f"If the trend runs up to the onset itself, heart rate variance reaches {h0['auroc']:.2f} (95% interval {rng(h0['ci95'], 2)}). The "
        "rise is visible at the right edge of Figure 2A. This is a weak signal and it comes with no warning time.",
        f"After hour 58 the controls come from only 221 unusually long stays in hospital B. We therefore looked at the "
        f"{early['n_cases']} cases with onset up to hour 58 alone: AUROC {min(es):.2f}-{max(es):.2f}, all eight intervals still inside "
        "0.45-0.55.",
        f"All {w['n_cases']} cases with onset at hour 78 or later were compared with their own trend 36 hours earlier: "
        f"{min(ws):.2f}-{max(ws):.2f}, with no significant difference."])
    d.p("**A result that disagrees with ours.** Ghalati et al. [13] found critical transitions a median of 35 hours before septic shock "
        "in another database. They used a different measure (how badly a model predicts the next values) and looked at shock, not "
        "sepsis. They also report that variance and autocorrelation worked worse than their measure, which fits our result.")
    d.h2("4.4 Recovery after an occlusion is slower in sepsis")
    d.fig("infomatrix/vot_literature.png", "**Figure 4.** Published occlusion tests. Squares: single groups with 95% intervals, larger "
          "squares for more people. Diamonds: combined result. The right column gives the slopes in % per second.", 15.2)
    n = A["comparisons"]
    v, i, s = (n[k]["pooled"] for k in ("sepsis vs healthy volunteers", "sepsis vs patients without infection",
                                        "septic shock vs sepsis without shock"))
    d.p(f"Against healthy volunteers, recovery in sepsis is slower in all four studies: g = {v['g']:.2f}, 95% interval {v['ci95'][0]:.2f} to "
        f"{v['ci95'][1]:.2f}, {n['sepsis vs healthy volunteers']['patients']} patients and {n['sepsis vs healthy volunteers']['comparison_people']} "
        f"volunteers. The two other comparisons point the same way (g = {i['g']:.2f} and {s['g']:.2f}), but their intervals include zero. By our "
        "rule statement A is confirmed. Three facts weaken it, and we want to state them clearly:")
    d.items([
        "The first combination, with three studies, gave g = -2.14 with an interval of -4.44 to 0.16, which is \"not confirmed\". The "
        "broader search found one more study that fits our unchanged rule (Doerschug 2010), and this changed the outcome. If any one "
        "of the four studies is left out, the interval includes zero again.",
        "In the largest study (Shapiro 2011) patients with sepsis but without shock recovered as fast as patients without infection "
        "(3.9 and 3.8 % per second). Only septic shock was slower (2.4).",
        "The studies compare different people. None of them shows that recovery slows down hours before shock in the same patient."])
    d.h2("4.5 Model study (simulated, not measured)")
    d.p("The following numbers come from our computer model of a patient and **are not experimental results**. We used the model to ask "
        "whether hourly occlusion tests could give a useful warning if the hypothesis is true. When noise in the body is not perfectly "
        "random, the passive estimate of the recovery rate is wrong by about 100%, while the active test stays within 14%. In 60 "
        "simulated septic patients the alarm came a median of 9.5 to 11 hours before shock, with false alarms in 1 of 90 simulated stable "
        "patients. The model was built on our own assumption that recovery slows down before shock, so it shows that the method can work, "
        "not that it does work in people. For this test we designed SepRx, a forearm cuff with a light sensor. Its control program passes "
        "10 of 10 simulated safety scenarios. The device has not been built or used on people.")


def conclusion(d):
    d.h1("5. Conclusion")
    d.p("**Statement P is confirmed.** In hourly vital signs, variance and autocorrelation do not rise before sepsis more than in "
        "matched patients. The AUROC of all eight indicators is equal to 0.5 within ±0.05.")
    d.p("**Statement A is confirmed by our rule, but the evidence is weak.** Recovery after an occlusion is slower in patients with sepsis "
        "than in healthy volunteers. The result rests on four small studies, and the slowing is clear in septic shock, not in sepsis "
        "without shock.")
    d.p("**The hypothesis as a whole is therefore supported, not proven.** Our data say that hourly charts are not enough. They do not say "
        "that an occlusion test would warn in time. That needs repeated tests in the same patients.")
    d.h2("Limitations")
    d.items([
        "One value per hour. Signals recorded every second, such as an ECG, may contain what hourly values do not.",
        "Weak slowing (below about one standard deviation of the patient's signal) would have been missed.",
        "The onset of sepsis in the data set is defined by a formula from orders and laboratory values, not by a doctor. The end point is "
        "sepsis, not septic shock.",
        "Sepsis before hour 42 was not studied, because the history is too short, and half of the possible cases had no suitable "
        "controls.",
        "Test A uses results of other people, with different devices. Only published studies could be found, and studies without an "
        "effect are published less often.",
        "The rules were fixed after a first look at the passive data (section 1)."])
    d.h2("Use and next step")
    d.p("Researchers who build early warning systems can save time: these two popular indicators, computed from hourly charts, should not be "
        "expected to work. Our matching method also shows a trap in a data set that many teams use. The next step is to build the SepRx "
        "bench rig, check it without people on a test object with known recovery, and then, with ethics approval and a medical partner, "
        "repeat the occlusion test in the same patients over time.")


def closing(d):
    d.h1("6. Sources")
    for i, s in enumerate(SOURCES, 1):
        p = d.p(f"[{i}] {s}", align=WD_ALIGN_PARAGRAPH.LEFT, after=3)
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.9), Cm(-0.9)
    d.h1("Appendix A. How to repeat this work")
    d.p("Code, analysis plan and results: https://github.com/Blinchikee0/SepRx. With Python 3.10 or newer:")
    d.items(["install: python -m pip install -e \".[data]\"",
             "download the open data and check it: python -m seprx.data.physionet2019 download",
             "test P, about one minute: python experiments/exp25_passive_matched.py",
             "test A: python experiments/exp26_vot_literature.py",
             "figures: python experiments/fig_infomatrix.py"], "List Number")
    d.p("Random choices use fixed seeds, so the same numbers come out. The attached data file has the matched sets of test P, all values of "
        "test A with their PubMed numbers, and every number behind the tables and figures.")
    d.h1("Appendix B. Earlier presentations and what is new")
    d.p("An earlier stage of SepRx was shown at KazRoboProject-2026 as an engineering project: the design of the device and a computer model. "
        "The idea was also described in a research proposal for ENGYRO 2027 and in an entry for the NFTE World Series of Innovation. New for "
        "Infomatrix: the question is now a hypothesis with rules for disproving it; test P with matched controls, which replaces a first "
        "analysis that had a mistake; test A on published measurements; checks of the method; and two safety faults found and corrected in the "
        "control program.")
    d.h1("Appendix C. AI Use Declaration")
    d.p("An AI assistant was used in this project. It was used to write and check program code, including the analysis "
        "scripts; to propose the statistical methods, the decision rules of Table 1 and the checks; to search for literature; to draw figures "
        "from the results; and to write the first draft of the English text of this document, including the analysis and the conclusion, and of "
        "the slides and the poster. No measured value was created by AI: all data come from the published "
        "sources above, and simulated values are marked as simulated.")
    d.p(f"{LABEL}, own work: [[to be completed in your own words: idea and hypothesis, choice of data, "
        "decisions, how the results were checked, what was changed in the analysis and the conclusion, design]]")
    d.p("[[To be confirmed before signing:]] I have checked the results, I understand the methods, and I can explain every part "
        "of the work.")
    d.p(f"{LABEL}: " + ", ".join(f"{n} [[signature, date]]" for n in PARTICIPANTS), align=WD_ALIGN_PARAGRAPH.LEFT)
    d.p(f"Supervisor: {SUPERVISOR} [[signature, date]]", align=WD_ALIGN_PARAGRAPH.LEFT)


def main():
    assert P["verdict"] == "confirmed" and A["verdict"] == "confirmed", "the text describes other verdicts"
    words = len(ABSTRACT.split())
    assert words <= 150, words
    OUT.mkdir(exist_ok=True)
    d = Doc()
    d.d.core_properties.title, d.d.core_properties.author = TITLE, NAMES
    d.d.core_properties.comments = ""
    d.d.add_paragraph(TITLE, style="Title")
    for t in ("INFOMATRIX-ASIA 2027, section Science and Data",
              f"{LABEL}: {NAMES}. Supervisor: {SUPERVISOR}",
              "Nazarbayev Intellectual School, Aktobe, Kazakhstan"):
        d.p(t, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    d.h2("Abstract")
    d.p(ABSTRACT)
    for part in (hypothesis, method, data, analysis, conclusion, closing):
        part(d)
    d.d.save(OUT / "SepRx_Infomatrix2027_documentation.docx")
    (OUT / "abstract.txt").write_text(ABSTRACT + "\n", encoding="utf-8")
    print("abstract:", words, "words")


if __name__ == "__main__":
    main()
