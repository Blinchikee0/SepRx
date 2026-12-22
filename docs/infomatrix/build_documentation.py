"""Infomatrix 2027 documentation (Word, A4, Times New Roman 12 pt), section Science and Data.

Tables are filled from docs/results, so rerun exp25, exp26, exp27 and fig_infomatrix.py first if the analysis changes.
    python docs/infomatrix/build_documentation.py
Output: docs/infomatrix/out/SepRx_Infomatrix2027_documentation.docx and abstract.txt
"""
from __future__ import annotations

import io
import json
import pathlib
import re
import textwrap

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageChops
from team import LABEL, NAMES, PARTICIPANTS, SUPERVISOR

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIG = ROOT / "docs" / "figures"
CAD = ROOT / "hardware" / "cad" / "renders"
WIRING = ROOT / "hardware" / "electronics"
P = json.load(open(ROOT / "docs" / "results" / "exp25_passive_matched.json"))
A = json.load(open(ROOT / "docs" / "results" / "exp26_vot_literature.json"))
D = json.load(open(ROOT / "docs" / "results" / "exp27_device_in_the_loop.json"))["summary"]
OUT = HERE / "out"
FONT = "Times New Roman"

TITLE = "SepRx: a one-minute cuff test for earlier warning of septic shock"
ABSTRACT = (
    "Septic shock should be treated before blood pressure falls, but the usual signs come late. Our solution, SepRx, is a forearm cuff "
    "with a light sensor. Again and again it stops the blood for one minute and times how fast oxygen returns to the muscle. It "
    "rests on one hypothesis: before collapse this recovery slows down, while routine hourly records do not show it. We tested both halves. "
    "In open records of 40,336 intensive care stays, eight indicators of slowing did no better than a coin six hours before sepsis (654 cases, "
    "AUROC 0.48-0.52). In published studies, patients with sepsis recovered more slowly than healthy volunteers (Hedges g -1.89, 95% interval "
    "-3.27 to -0.52), but these studies are few and small. The hypothesis is supported, not proven. The device is designed, and its "
    "programs work on simulated patients. Next we build it and measure.")

SOURCES = {
    "singer": "Singer M, Deutschman CS, Seymour CW, et al. The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). JAMA. 2016;315(8):801-810. doi:10.1001/jama.2016.0287",
    "rudd": "Rudd KE, Johnson SC, Agesa KM, et al. Global, regional, and national sepsis incidence and mortality, 1990-2017. Lancet. 2020;395(10219):200-211. doi:10.1016/S0140-6736(19)32989-7",
    "kumar": "Kumar A, Roberts D, Wood KE, et al. Duration of hypotension before initiation of effective antimicrobial therapy is the critical determinant of survival in human septic shock. Crit Care Med. 2006;34(6):1589-1596. doi:10.1097/01.CCM.0000217961.75225.E9",
    "scheffer": "Scheffer M, Bascompte J, Brock WA, et al. Early-warning signals for critical transitions. Nature. 2009;461(7260):53-59. doi:10.1038/nature08227",
    "rikkert": "Olde Rikkert MGM, Dakos V, Buchman TG, et al. Slowing down of recovery as generic risk marker for acute severity transitions in chronic diseases. Crit Care Med. 2016;44(3):601-606. doi:10.1097/CCM.0000000000001564",
    "reyna": "Reyna MA, Josef CS, Jeter R, et al. Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. Crit Care Med. 2020;48(2):210-217. doi:10.1097/CCM.0000000000004145. Data: PhysioNet, doi:10.13026/v64v-d857, licence CC BY 4.0",
    "creteur": "Creteur J, Carollo T, Soldati G, et al. The prognostic value of muscle StO2 in septic patients. Intensive Care Med. 2007;33(9):1549-1556. doi:10.1007/s00134-007-0739-3",
    "nanas": "Nanas S, Gerovasili V, Renieris P, et al. Non-invasive assessment of the microcirculation in critically ill patients. Anaesth Intensive Care. 2009;37(5):733-739. doi:10.1177/0310057X0903700516",
    "doerschug": "Doerschug KC, Delsing AS, Schmidt GA, et al. Renin-angiotensin system activation correlates with microvascular dysfunction in a prospective cohort study of clinical sepsis. Crit Care. 2010;14(1):R24. doi:10.1186/cc8887",
    "shapiro": "Shapiro NI, Arnold R, Sherwin R, et al. The association of near-infrared spectroscopy-derived tissue oxygenation measurements with sepsis syndromes, organ dysfunction and mortality in emergency department patients with sepsis. Crit Care. 2011;15(5):R223. doi:10.1186/cc10463",
    "marin": "Marín-Corral J, Claverias L, Bodí M, et al. Prognostic value of brachioradialis muscle oxygen saturation index and vascular occlusion test in septic shock patients. Med Intensiva. 2016;40(4):208-215. doi:10.1016/j.medin.2015.07.002",
    "neto": "Neto AS, Pereira VG, Manetta JA, et al. Association between static and dynamic thenar near-infrared spectroscopy and mortality in patients with sepsis: a systematic review and meta-analysis. J Trauma Acute Care Surg. 2014;76(1):226-233. doi:10.1097/TA.0b013e3182a9221f",
    "ghalati": "Ghalati PF, Samal SS, Bhat JS, et al. Critical transitions in intensive care units: a sepsis case study. Sci Rep. 2019;9:12888. doi:10.1038/s41598-019-49006-2",
    "wan": "Wan X, Wang W, Liu J, Tong T. Estimating the sample mean and standard deviation from the sample size, median, range and/or interquartile range. BMC Med Res Methodol. 2014;14:135. doi:10.1186/1471-2288-14-135",
    "hartung": "Hartung J, Knapp G. A refined method for the meta-analysis of controlled clinical trials with binary outcome. Stat Med. 2001;20(24):3875-3889. doi:10.1002/sim.1009",
    "cameron": "Cameron AC, Gelbach JB, Miller DL. Robust inference with multiway clustering. J Bus Econ Stat. 2011;29(2):238-249. doi:10.1198/jbes.2010.07136",
}
CITED = []
VITALS = {"HR": "Heart rate", "MAP": "MAP", "Resp": "Breathing rate", "O2Sat": "SpO2"}


def cite(text):
    """[@key] becomes a number, in the order of first mention. A minus gets its own sign, so that no line breaks after it."""
    def number(m):
        for k in re.findall(r"@(\w+)", m[0]):
            if k not in CITED:
                CITED.append(k)
        return "[" + ", ".join(str(CITED.index(k) + 1) for k in re.findall(r"@(\w+)", m[0])) + "]"
    return re.sub(r"(?<![\w.)])-(?=\d)", "\u2212", re.sub(r"\[@[^\]]*\]", number, text))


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
        for i, part in enumerate(cite(text).split("**")):
            for j, bit in enumerate(part.replace("]]", "[[").split("[[")):
                if bit:
                    r = p.add_run(bit)
                    r.bold = True if i % 2 else None
                    if j % 2:
                        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return p

    def h1(self, t, new_page=False):
        self.d.add_heading(t, 1).paragraph_format.page_break_before = new_page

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
        p.add_run().add_picture(path if hasattr(path, "read") else str(FIG / path), width=Cm(width))
        pic = p._p.find(".//" + qn("wp:docPr"))
        pic.set("descr", caption.replace("**", ""))
        c = self.runs(self.d.add_paragraph(style="Caption"), caption)
        c.paragraph_format.space_after = Pt(8)

    def code(self, text):
        p = self.d.add_paragraph()
        p.paragraph_format.left_indent, p.paragraph_format.space_after = Cm(0.6), Pt(6)
        p.paragraph_format.line_spacing, p.paragraph_format.keep_together = 1, True
        r = p.add_run(text)
        r.font.name, r.font.size = "Courier New", Pt(9.5)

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
                r = p.add_run(cite(str(v)))
                r.font.size, r.bold = Pt(11), i == 0
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)


def trim(im):
    """Cut the white border off."""
    return im.crop(ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox())


def crop(path, box):
    """Part of a picture, box in fractions of its width and height."""
    with Image.open(path) as im:
        part = trim(im.convert("RGB").crop([int(f * n) for f, n in zip(box, im.size * 2)]))
    out = io.BytesIO()
    part.save(out, "PNG")
    out.seek(0)
    return out


def side_by_side(*paths):
    ims = []
    for path in paths:
        with Image.open(path) as im:
            rgb = Image.new("RGB", im.size, "white")
            rgb.paste(im, mask=im.getchannel("A") if im.mode == "RGBA" else None)
        ims.append(trim(rgb))
    h = max(i.height for i in ims)
    both = Image.new("RGB", (sum(i.width for i in ims) + 60, h), "white")
    x = 0
    for i in ims:
        both.paste(i, (x, (h - i.height) // 2))
        x += i.width + 60
    out = io.BytesIO()
    both.save(out, "PNG")
    out.seek(0)
    return out


def excerpt(path, first, stop):
    """Lines of a source file from the one that starts with `first` up to the one that starts with `stop`."""
    text = (ROOT / path).read_text(encoding="utf-8")
    a = text.index("\n" + first) + 1
    return textwrap.dedent(text[a:text.index("\n" + stop, a)])


def rng(ci, d=3):
    return f"{ci[0]:.{d}f}-{ci[1]:.{d}f}"


def percent(share):
    return f"{100 * share + 1e-9:.1f}%"


def hypothesis(d):
    d.h1("1. Hypothesis")
    d.h2("1.1 The problem")
    d.p("Sepsis starts with an infection and becomes dangerous when the body's response begins to harm its own organs [@singer]. In 2017 it was "
        "part of about 11 million deaths, one in five worldwide [@rudd]. Hours matter. In a study of septic shock, each hour without the right "
        "antibiotic during the first six hours lowered survival by 7.6% on average [@kumar]. Yet the signs that a ward watches, such as blood "
        "pressure, change late.")
    d.h2("1.2 Our solution")
    d.p("SepRx does not wait for a sign. It asks the body a question and times the answer. A cuff on the forearm closes for one minute and opens again. "
        "Blood rushes back, and a light sensor on the skin follows the oxygen in the muscle. The time constant of that rise is the recovery time. "
        "One test takes four minutes, without a needle and without a doctor.")
    d.fig(side_by_side(CAD / "assembly_bench_full.png", CAD / "assembly_bench_open.png"), "**Figure 1.** SepRx, CAD model of the bench rig. Left: cuff "
          "and light sensor on a dummy forearm, connected to the control box. Right: the box without its lid.")
    d.p("The first tests of a patient give this patient's own normal value, and all later ones are compared with it. The program decides when the next "
        "test is due, every four hours if all is calm and every hour if the risk grows. When the recovery gets slower and stays slower, the screen at "
        "the bed asks the nurse to call a doctor. SepRx never recommends a drug.")
    d.p("The occlusion test itself is known to hospitals as a research method [@creteur]. What we add is its use as an alarm: short, repeated "
        "around the clock, and judged against the same patient. **The state of the work:** the device is designed down to the last wire, its programs are written "
        "and run on simulated patients (section 4.5), and it is not built yet. Appendix B describes it.")
    d.h2("1.3 The claim behind the solution")
    d.p("The idea comes from physics. A system that approaches a sudden collapse takes longer and longer to settle after a small push. This "
        "is called critical slowing down. It has been described for lakes and for the climate [@scheffer], and doctors have proposed it for "
        "disease as well [@rikkert]. There are two ways to look for it:")
    d.items([
        "**Passive: watch.** Pulse and pressure go up and down all the time. If the body needs longer to correct each deviation, deviations pile up. "
        "Their variance grows, and so does the autocorrelation, which says how much a value resembles the one an hour before.",
        "**Active: push and time the answer.** This is what SepRx does."])
    d.p("Watching costs nothing, because hospitals write these numbers down anyway. If it were enough, nobody would need our cuff. If recovery after "
        "a cuff were as fast in sepsis as in health, the cuff would be useless. The solution stands only if both are false, so this is what we tested.")
    d.p("**Our hypothesis: the loss of resilience before sepsis cannot be seen reliably in routine hourly vital signs, but it "
        "shows as a slower recovery after a short occlusion of the arm.** We split it into two statements, so that data can prove each of them wrong:")
    d.items([
        "**Statement P (passive).** During the 24 hours before sepsis, variance and autocorrelation of hourly vital signs rise no more "
        "than in similar patients who do not get sepsis.",
        "**Statement A (active).** After the occlusion, oxygen returns to the muscle more slowly in patients with sepsis than in people "
        "without it."])
    d.p("**When this was written down.** The hypothesis stands in our concept report of 27 November 2026, from before we had looked at any data. The "
        "exact rules for \"confirmed\" and \"disproved\" are from 22 December 2026, before the two tests below were run. In between we had taken a "
        "first, simpler look at the passive data and had read the abstracts of the occlusion studies. This is therefore not a blind study. "
        "Section 2.4 lists everything that changed after 22 December.")


def method(d):
    d.h1("2. Research method")
    d.h2("2.1 Statement P: every patient has 20 partners")
    d.items([
        "**Cases** became septic at hour 42 or later. The number is a sum: 12 hours for the first window, 24 hours of trend, and 6 hours of "
        "distance to the onset.",
        "**Controls** never became septic. Each case gets 20 of them, drawn at random from the same hospital among all patients whose record "
        "reaches the same hour, and they are read at exactly that hour. Patients change during a stay with or without sepsis. "
        "Without this rule we would measure how long somebody has been in intensive care.",
        "**Signals:** heart rate, mean arterial pressure (MAP), breathing rate and oxygen in the blood (SpO2), one value per hour. Gaps of up to "
        "3 hours are filled with the last value. We then subtract an exponential average with a time constant of 6 hours. It looks only "
        "backwards, as a monitor at the bedside would have to.",
        "**Indicators:** variance and lag-1 autocorrelation of what is left, in a window of 12 hours that must hold at least 9 values. Four "
        "signals give 8 indicators.",
        "**Trend:** Kendall's tau of the indicator over the 24 hours that end 6 hours before the onset. Tau takes every pair of hours and counts "
        "how often the later value is the higher one. It is +1 for a value that always rises and -1 for one that always falls.",
        "**Score:** matched AUROC, the chance that a case has a stronger rise than one of its own controls. A coin reaches 0.5, a "
        "perfect indicator 1.0."], "List Number")
    d.p("**Example.** A case has tau = 0.30, and 13 of its 20 controls have less. It scores 13/20 = 0.65. If one more control had exactly 0.30, "
        "it would count one half, and the score would be 13.5/20. The AUROC is the mean score of all cases.")
    d.p("**Uncertainty.** One control may serve several cases, so the scores are not independent. The standard error is therefore clustered twice, by "
        "case and by control [@cameron]. With 8 indicators one may look good by luck, and the p values are corrected for that by the Holm "
        "method. To show that something is absent, a large p value is not enough, because a small study gives large p values as well. We fixed "
        "a range from 0.45 to 0.55 as \"no useful signal\" and ask if the whole 90% interval lies inside. That equals two one-sided "
        "tests at 5%, one for each end.")
    d.h2("2.2 Is the method able to find anything?")
    d.p("A method that never finds anything would also \"confirm\" statement P. Four checks guard against this:")
    d.items([
        "**Is there any sign of sepsis in these data?** We compare the mean level of the same signals in the same matched groups.",
        "**Would slowing be noticed?** A random control plays the patient. We add a disturbance to its heart rate whose autocorrelation climbs "
        "from 0.2 to 0.9 within 30 hours, keep all gaps of the record, and count how often the method finds it. This is done 20 times for each "
        "strength, with a new random patient in every group.",
        "**Does it keep quiet when there is nothing?** We shuffle the labels inside each matched group 200 times.",
        "**Does the result depend on our choices?** We analyse both hospitals separately and try 12 combinations of window (8, 12, 16 hours), "
        "trend (12, 24 hours) and averaging (6, 12 hours). The one from section 2.1 is among them."])
    d.h2("2.3 Statement A: published measurements")
    d.p("In PubMed we looked for occlusion tests with near-infrared light in sepsis and went through the studies in the review by Neto et al. "
        "[@neto]. A study was used if it gives the recovery slope of muscle oxygen (% per second) for each group, with its spread and the number "
        "of people. The values come from the abstract or the open full text. None was read off a graph. Medians were turned into means "
        "with a published formula [@wan].")
    d.p("Slopes from different devices cannot be compared directly, so each study is first reduced to Hedges g: the difference of the two means "
        "divided by their common standard deviation, with a small correction for the size of the groups. **Example:** Doerschug et al. [@doerschug] "
        "measured 3.0 ± 1.6 in 28 patients and 4.8 ± 1.1 in 10 volunteers. The common standard deviation is 1.49, so the difference of -1.8 "
        "becomes -1.21, and -1.18 after the correction. A random-effects model combines the studies. It allows the true effect to differ from study to "
        "study, and its interval by Hartung and Knapp [@hartung] is wide when there are few of them.")
    d.h2("2.4 Decision rules")
    d.table("**Table 1.** Rules written before the tests were run.", [
        ["", "Confirmed if", "Disproved or open if"],
        ["P (passive)", "all 8 indicators have a 90% interval inside 0.45-0.55, and the method can find artificial slowing of moderate strength",
         "disproved if any indicator reaches AUROC 0.55 with corrected p < 0.05; otherwise undecided"],
        ["A (active)", "combined g is below 0 with a 95% interval that excludes 0 for sepsis against volunteers, and the two other comparisons point the same way",
         "not confirmed in any other case"]], [2.6, 7.4, 6.4], left=3)
    d.p("**What we changed afterwards.** The limits and rules in Table 1 stayed as they were. Around them, four things changed:", after=3)
    d.items([
        "At first every control was used only once. Then only 417 cases found partners, some intervals were too wide, and the result was "
        "\"undecided\". Now controls can be shared, and the statistics take it into account.",
        "Many late cases have no controls. We added a comparison of late cases with themselves and show early and late cases separately.",
        "The test with artificial slowing draws a new patient in every repeat. Before, it used the same one each time.",
        "After the first combination of studies we searched again with broader words. Section 4.4 says what that did to the result."], "List Bullet")
    d.p("The analysis is written in Python (NumPy, SciPy, pandas). Appendix A shows how to repeat it.")
    d.h2("2.5 Test of the device program on simulated patients")
    d.p("The two tests above concern the principle. This one concerns our own engineering. The program of the control box is written so that it "
        "also runs on a PC, line by line the same, with a simulated arm in place of the sensors: cuff, pump and valve, an artery with a pulse, "
        "muscle that uses oxygen, and light that travels through tissue. The program for the bedside asks it for tests over the same data "
        "lines as later over the cable, calculates the recovery time and raises the alarm.")
    d.p(f"We let {D['clean']['septic']} septic patients drift towards shock and kept {D['clean']['stable']} stable for 30 hours. Each stay was run twice, once "
        "undisturbed and once under rough conditions: one line in a hundred lost or damaged, movement during every sixth test, the light sensor unplugged for an hour, "
        "and two restarts of the box. We compare the measured recovery time with the true one, which only the simulator knows. The limit is the "
        "one for the real rig, a median error below 5%. This test was added on 23 December. It is no part of the rules in Table 1 and changes nothing about them.")


def data(d):
    c = P["cases_by_hospital"]
    d.h1("3. Data")
    d.h2("3.1 Hourly records from intensive care")
    d.p("We used the open data of the PhysioNet/Computing in Cardiology Challenge 2019 [@reyna]: 40,336 stays in intensive care in "
        "two US hospital systems, together 1,552,210 hours, without names. They fit the question. There are vital signs for every "
        "hour, the hour of onset by the Sepsis-3 definition, thousands of patients without sepsis, and a second hospital that can contradict the "
        "first. We did not collect these data. They are published under the licence CC BY 4.0.")
    d.table("**Table 2.** The data set. Values are medians with quartiles, or percentages.", [
        ["", "Developed sepsis", "Never septic"],
        ["Stays (hospital A / B)", "2,932 (1,790 / 1,142)", "37,404 (18,546 / 18,858)"],
        ["Age, years", "64 (52-75)", "63 (51-74)"], ["Men", "59%", "56%"],
        ["Last hour of the record", "36.5 (14-80)", "38 (23-45)"],
        ["Hours with a heart rate / MAP value", "93% / 91%", "90% / 87%"],
        ["Hours with a breathing rate / SpO2 value", "87% / 91%", "84% / 87%"],
        ["Used in our test (hospital A / B)", f"{P['n_cases']} ({c['A']} / {c['B']})", f"{P['n_control_stays']:,}"]], [6.8, 4.8, 4.8])
    d.p("**A trap in the data.** Records without sepsis end at about hour 58, while sepsis can begin much later (Figure 2A). Whoever reads "
        "the controls at the end of their stay compares sick patients with people who are about to leave. We made this mistake in our first "
        f"analysis in November. Now a case counts only if at least 20 patients of its hospital reach its hour. That leaves {P['n_cases']} of "
        f"{P['n_eligible_cases']:,} possible cases. Of the {P['n_eligible_cases'] - P['n_cases']} lost ones, 610 are from hospital A, where no record "
        "without sepsis is longer than 58 hours. One more detail is easy to miss: the labels in this data set switch 6 hours before the onset, and we "
        "corrected for that.")
    d.fig("infomatrix/data_overview.png", f"**Figure 2.** (A) End of the record in patients without sepsis and hour of sepsis onset. (B) "
          f"Mean heart rate before the onset in {P['n_cases']} cases and their matched controls; shaded: 95% interval. The dashed line "
          "marks 6 hours before onset, where our main test ends.")
    d.h2("3.2 Published occlusion tests")
    n = A["comparisons"]
    v = n["sepsis vs healthy volunteers"]
    rows = [["Study", "Patients with sepsis", "Healthy volunteers", "Patients without infection"]]
    vol = {r["study"]: r["comparison"] for r in v["groups"]}
    ill = {r["study"]: r["comparison"] for r in n["sepsis vs patients without infection"]["groups"]}
    pat = {r["study"]: r["patients"] for c_ in ("sepsis vs healthy volunteers", "sepsis vs patients without infection") for r in n[c_]["groups"]}

    def cell(x):
        return f"{x[0]:.1f} ± {x[1]:.1f} (n = {x[2]})" if x else "-"
    for s in ("Creteur 2007", "Nanas 2009, severe sepsis", "Nanas 2009, septic shock", "Doerschug 2010",
              "Shapiro 2011, sepsis without shock", "Shapiro 2011, septic shock", "Marin-Corral 2016"):
        rows.append([f"{s.replace('Marin', 'Marín')} [@{re.split('[ -]', s)[0].lower()}]", cell(pat[s]), cell(vol.get(s)), cell(ill.get(s))])
    d.table("**Table 3.** Recovery slope of muscle oxygen after the occlusion, % per second, mean ± standard deviation. The values of "
            "Creteur are converted from medians; those of Nanas from % per minute.", rows, [5.6, 3.6, 3.6, 3.8])
    d.p("Healthy volunteers recover at 4.7 % per second in one study and at 11.9 in another. Each team had its own device, its own place on "
        "the arm and its own length of occlusion. This is why we compare groups only within one study. Four more studies "
        "measured the same groups without printing the numbers we need in the open text. The data file lists them; they were not used.")


def analysis(d):
    d.h1("4. Analysis")
    d.h2("4.1 Hourly vital signs show no slowing before sepsis")
    names = {f"{v}_{k}": f"{lab}, {kl}" for v, lab in VITALS.items() for k, kl in (("var", "variance"), ("ar1", "autocorrelation"))}
    rows = [["Indicator", "AUROC", "90% interval", "p, corrected", "Hospital A", "Hospital B"]]
    for key, name in names.items():
        r = P["trend"]["6"][key]
        h = [P["by_hospital"][s][key]["auroc"] for s in "AB"]
        rows.append([name, f"{r['auroc']:.3f}", rng(r["ci90"]), f"{r['p_holm']:.2f}", f"{h[0]:.3f}", f"{h[1]:.3f}"])
    d.table(f"**Table 4.** Trends that end 6 hours before sepsis: {P['n_cases']} cases, 20 controls each.", rows,
            [5.7, 2.1, 2.8, 2.2, 1.9, 1.9])
    d.p("All eight values are close to 0.5, and every interval stays inside 0.45-0.55. The widest reach is that of breathing rate, whose lower end "
        "is 0.457. No corrected p value is below 0.05. A doctor who used these trends might as well toss a coin. The hospitals do not even agree on "
        "the direction: autocorrelation of heart rate gives 0.539 in one and 0.465 in the other. A real effect of the illness should point the "
        "same way in both.")
    d.fig("infomatrix/no_slowing.png", "**Figure 3.** Mean variance and autocorrelation of heart rate in cases and matched controls; "
          "shaded: 95% interval. The dashed line marks 6 hours before the onset.")
    d.p("Figure 3 also shows why controls matter. In panel B, patients who will develop sepsis have a slightly higher autocorrelation than the "
        "others two days before the onset already. That is a difference between people. A warning needs a change over time, and none is visible "
        "up to the dashed line.")
    d.h2("4.2 The method is not blind")
    lv, inj = P["level"]["6"], {(r["strength"], r["indicator"]): r for r in P["injected_slowing"]}
    d.p(f"**Sepsis does leave a trace in these data.** In the same patients the plain mean of heart rate gives AUROC {lv['HR_level']['auroc']:.2f} "
        f"(95% interval {rng(lv['HR_level']['ci95'], 2)}), and the mean pressure, lower in sepsis, {lv['MAP_level']['auroc']:.2f} "
        f"({rng(lv['MAP_level']['ci95'], 2)}). So the level moves while the resilience indicators stay where they are. A faster pulse tells us that "
        "the body is already fighting. It says nothing about how well the body recovers.")
    d.p("**Hidden slowing is found** (Table 5 and Figure 4B). Its strength is given in standard deviations of the patient's own signal.", after=4)
    st = (0, 0.5, 1, 1.5, 2, 3)
    d.table("**Table 5.** Artificial slowing hidden in real records: mean AUROC, and in brackets the share of 20 runs in which it was detected.",
            [["Strength", *(f"{s:g}" for s in st)]] + [
                [name, *(f"{inj[s, k]['auroc']:.2f} ({100 * inj[s, k]['power_holm8']:.0f}%)" for s in st)]
                for name, k in (("Autocorrelation", "HR_ar1"), ("Variance", "HR_var"))], [2.9, 2.1, 2.1, 2.2, 2.45, 2.45, 2.45])
    d.p("From strength 1.5 on, the autocorrelation never missed it. At strength 1 it depends on luck, and at 0.5 nothing is seen. Slowing of moderate "
        "strength that is common to the patients would have shown up in our data; weak slowing would not. Variance is a much poorer tool. "
        f"**Shuffled labels** gave {P['shuffled_labels']['mean']:.3f}, as they should.")
    d.fig("infomatrix/passive_test.png", "**Figure 4.** (A) The result of Table 4. The grey band is the range that we fixed in advance "
          "as \"no useful signal\"; the orange point is the mean heart rate, for comparison. (B) How often the method finds artificial "
          "slowing added to real records.")
    d.h2("4.3 Other times, other patients, other settings")
    h0, w = P["trend"]["0"]["HR_var"], P["within_patient"]
    lo = min(r[k] for r in P["variants"] for k in names)
    hi = max(r[k] for r in P["variants"] for k in names)
    early, late = P["by_onset_hour"]["up to 58"], P["by_onset_hour"]["after 58"]
    assert all(0.45 < early[k]["ci90"][0] and early[k]["ci90"][1] < 0.55 for k in names)
    d.p("One result can be an accident of the choices behind it. Table 6 repeats the test with other end points and other patients.", after=4)
    d.table("**Table 6.** AUROC of the same indicators. The first two columns use all cases and move the end of the trend. The next two split the cases "
            "by the hour of onset. The last one compares late cases with their own trend 36 hours earlier.",
            [["Indicator", "At onset", "12 h before", f"Onset up to hour 58 ({early['n_cases']})", f"Onset after hour 58 ({late['n_cases']})",
              f"Against themselves ({w['n_cases']})"]] +
            [[name, *(f"{x[k]['auroc']:.2f}" for x in (P["trend"]["0"], P["trend"]["12"], early, late, w))] for k, name in names.items()],
            [5.7, 1.9, 2.1, 2.3, 2.3, 2.3])
    d.items([
        f"**At the onset itself** the variance of heart rate reaches {h0['auroc']:.2f} (95% interval {rng(h0['ci95'], 2)}). "
        "Figure 3A shows this rise at its right edge. It is weak, and it leaves no time for a warning.",
        "**Early and late cases.** After hour 58 all controls come from only 221 unusually long stays in hospital B, so the late cases are the weak "
        "part of our data. The early cases do not have this problem, and alone they give the same answer: all eight 90% intervals lie inside "
        "0.45-0.55. For the late cases some intervals reach beyond it.",
        "**Against themselves** no indicator differs significantly from 0.5. Here nobody can object that cases and controls are different people.",
        f"**Settings.** Over all 12 combinations of window, trend and averaging the AUROC lies between {lo:.2f} and {hi:.2f}."])
    d.p("**Another group saw something else.** Ghalati et al. [@ghalati] report critical transitions a median of 35 hours before septic shock in a "
        "different database. Their measure was different too: how badly a model predicts the next values. They also looked at shock instead of "
        "sepsis. In their paper variance and autocorrelation did worse than this measure, which agrees with our result. Taken "
        "together, the two studies speak against these two simple indicators. They leave open what a better one can do.")
    d.h2("4.4 Recovery after an occlusion is slower in sepsis")
    d.fig("infomatrix/vot_literature.png", "**Figure 5.** Published occlusion tests. Squares: single groups with 95% intervals, larger "
          "squares for more people. Diamonds: combined result. The right column gives the slopes in % per second.", 15.2)
    n = A["comparisons"]
    v, i, s = (n[k]["pooled"] for k in ("sepsis vs healthy volunteers", "sepsis vs patients without infection",
                                        "septic shock vs sepsis without shock"))
    first = n["sepsis vs healthy volunteers"]
    d.p(f"In all four studies with healthy volunteers, patients with sepsis recover more slowly: g = {v['g']:.2f}, 95% interval {v['ci95'][0]:.2f} to "
        f"{v['ci95'][1]:.2f}, {first['patients']} patients and {first['comparison_people']} "
        f"volunteers. In other words, the average patient is almost two standard deviations below the average volunteer. The other two comparisons "
        f"point the same way (g = {i['g']:.2f} and {s['g']:.2f}), with intervals that include zero. Our rule calls statement A confirmed. "
        "Three facts make this answer shaky.")
    d.p("**It depends on single studies.** With the first three studies we had g = -2.14 and an interval from -4.44 to 0.16, which means \"not confirmed\". "
        "The broader search found one more study that fits the same rule, Doerschug 2010, and the answer changed. Table 7 shows the reverse: "
        "without any one of the four, the interval includes zero again.", after=4)
    d.table("**Table 7.** Sepsis against healthy volunteers, with one study left out at a time.",
            [["Left out", "Combined g", "95% interval"], ["none", f"{v['g']:.2f}", f"{v['ci95'][0]:.2f} to {v['ci95'][1]:.2f}"]] +
            [[k.replace("Marin", "Marín"), f"{r['g']:.2f}", f"{r['ci95'][0]:.2f} to {r['ci95'][1]:.2f}"] for k, r in first["without_one_study"].items()],
            [5, 3, 4.4])
    d.p("**Healthy volunteers are the easiest opponent.** A hospital has to tell sepsis from other illness. In the largest study [@shapiro] sepsis "
        "without shock recovered as fast as patients without infection (3.9 and 3.8 % per second). Only septic shock was slower (2.4).")
    d.p("**The studies compare different people.** None of them followed one patient and saw recovery slow down in the hours before shock. A test that "
        "warns has to do exactly that.")
    d.h2("4.5 The SepRx programs on simulated patients")
    d.p("**These numbers come from our computer model of a patient. They are not measurements on people.** We built the slowing into the model ourselves. "
        "So Table 8 can show that the device program does its work, never that patients behave like this.", after=4)
    c, r = D["clean"], D["rough"]
    d.table("**Table 8.** The complete chain, from the simulated arm to the alarm.", [
        ["", "Undisturbed", "Rough conditions"],
        ["Septic patients with an alarm before shock", *(f"{x['alarms_before_shock']} of {x['septic']}" for x in (c, r))],
        ["Hours between alarm and shock, median (shortest)", *(f"{x['median_lead_h']} ({x['shortest_lead_h']})" for x in (c, r))],
        ["Stable patients with a false alarm", *(f"{x['false_alarms']} of {x['stable']}" for x in (c, r))],
        ["Tests a day in stable patients", *(f"{x['tests_per_day_stable']}" for x in (c, r))],
        ["Tests that gave a usable value", *(f"{100 * x['usable_share']:.0f}%" for x in (c, r))],
        ["Error of the recovery time, median (95% of tests below)", *(f"{percent(x['median_tau_error'])} ({percent(x['p95_tau_error'])})" for x in (c, r))]],
        [8.8, 3.8, 3.8])
    d.p("Disturbed tests are thrown away and repeated, they do not turn into wrong values. In a larger study with ready-made oxygen curves the alarm "
        "came a median of 9.5 to 11 hours before shock in 60 septic patients, with 1 false alarm in 90 stable ones.")
    d.fig("bedside_screen.png", "**Figure 6.** The bedside screen during a simulated stay, some hours after the alarm. Top left: recovery time of every test, with the patient's "
          "own normal value as a dashed line. Bottom: oxygen and cuff pressure during the last test.", 15)
    d.p("The model also shows why we push instead of watching. Noise in the body has a memory. With such noise, or with a recovery rate that "
        "drifts while one watches, both usual passive estimates of the rate were wrong by about 100% or more, the active one by at most 14%.")


def conclusion(d):
    d.h1("5. Conclusion")
    d.p("**Our solution is an active test, and the data support this choice.** Watching is not enough, a push gives an answer. Whether the answer "
        "comes early enough to save time for the doctor is still open, and only the built device can show it.")
    d.p("**Statement P is confirmed.** Before sepsis, variance and autocorrelation of hourly vital signs rise no more than in matched "
        "patients. For all eight indicators the AUROC equals 0.5 within ±0.05, and moderate slowing would not have escaped us.")
    d.p("**Statement A is confirmed by our rule, but the evidence is weak.** Patients with sepsis recover more slowly from an occlusion than "
        "healthy volunteers. Four small studies carry this result, and the slowing is clear in septic shock, not in sepsis without shock.")
    d.p("**So the hypothesis is supported, not proven.** We found no published study that repeated the occlusion test every hour in the same patients "
        "before shock. SepRx is made for exactly this measurement.")
    d.h2("Limitations")
    d.items([
        "We had one value per hour. Signals recorded every second, such as an ECG, may hold what hourly values do not.",
        "Slowing below about one standard deviation of the patient's signal would have escaped us, and so would strong slowing in only a few of them.",
        "The onset of sepsis in these data comes from a formula that uses orders and laboratory values, not from a doctor. It marks sepsis, not "
        "septic shock.",
        "Sepsis before hour 42 was left out because the history is too short. Half of the remaining cases had no suitable controls.",
        "Test A relies on other people's measurements with different devices. Studies that find no effect are published less often, and we "
        "could only find published ones.",
        "We fixed the rules after a first look at the passive data (section 1).",
        "The device is not built. Its programs have only met simulated arms, and a real arm will bring disturbances that we did not think of."])
    d.h2("Use and next step")
    d.p("**For a hospital:** if the principle holds in patients, SepRx would add a sign that charts do not contain. It is meant for wards where nurses look after "
        "many patients and blood pressure is taken a few times a day. The parts of the bench rig cost about 200 to 300 US dollars.")
    d.p("**For people who build warning systems:** these two popular indicators, computed from hourly charts, are not worth the effort. Many teams use "
        "the same data set, and the trap with the controls (section 3.1) concerns them as well.")
    d.p("**For us:** the next step is to build the bench rig. It will first time an object with a known recovery, without people. The pass mark is already "
        "written down: a median error below 5% at time constants from 5 to 40 seconds. After that, with ethics approval and a medical "
        "partner, the occlusion test can be repeated in the same patients over time.")


def closing(d):
    d.h1("6. Sources")
    for i, k in enumerate(CITED, 1):
        p = d.p(f"[{i}] {SOURCES[k]}", align=WD_ALIGN_PARAGRAPH.LEFT, after=3)
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.9), Cm(-0.9)
    assert set(CITED) == set(SOURCES), set(SOURCES) - set(CITED)
    d.h1("Appendix A. How to repeat this work")
    d.p("Code, analysis plan and results: https://github.com/Blinchikee0/SepRx. With Python 3.10 or newer:")
    d.items(["install: python -m pip install -e \".[data]\"",
             "download the open data and check it: python -m seprx.data.physionet2019 download",
             "test P, about one minute: python experiments/exp25_passive_matched.py",
             "test A: python experiments/exp26_vot_literature.py",
             "device program on simulated patients, about a quarter of an hour, needs a C++ compiler: python experiments/exp27_device_in_the_loop.py",
             "bedside screen with a simulated patient: python -m seprx live --sim",
             "figures: python experiments/fig_infomatrix.py"])
    d.p("Random choices use fixed seeds, so the numbers do not change from run to run. The attached data file has the matched sets of test P, all values of "
        "test A with their PubMed numbers, and every number behind the tables and figures.")
    p = d.p("The heart of test P is short. For every pair of a case (ref) and one of its controls (c) the program notes who has the stronger "
            "trend, and equal values count one half. The weight w makes every case count the same, whatever the number of its controls:", after=3)
    p.paragraph_format.keep_with_next = True
    d.code(excerpt("seprx/stats/matched.py", "    win = (c < ref) + 0.5 * (c == ref)", "    return _summary"))
    d.p("The last four lines are the two-way clustering of section 2.1: one sum over cases, one over controls, minus what was counted twice.")
    d.h1("Appendix B. The SepRx device")
    d.p("**Designed and simulated, not built.** The light sensor shines light of two wavelengths, 760 and 850 nm, into the muscle and collects it 15 and 30 mm "
        "away. Blood with and without oxygen absorbs them differently. A cycle has one minute of rest, one with the cuff closed and two of recovery. Before each occlusion the "
        "box finds the systolic pressure from the pulse in the cuff and closes only 30 mmHg above it.")
    d.p("The circuit is written down once, as a list of parts, pins and connections. Schematic, wiring table and CAD model are all "
        "made from this list. In the model every part sits in its own holes of the board, and all cables and the 199 wires on the three boards are drawn from "
        "pin to pin. A test then follows the wires and compares what they connect with the list. At present no connection is missing, none is "
        "too many, and no two parts overlap.")
    d.fig(ROOT / "docs" / "figures" / "sensor_placement.png", "**Figure 7.** Cuff and sensor head on the forearm, cut out of the CAD model, in mm. The cuff on the elbow "
          "side stops the blood, the sensor looks at the muscle behind it. Blue and orange: the way of the light to the near and to the far detector. Tissue is only sketched.", 16.2)
    d.p("Pressure on an arm needs protection that does not depend on software. Four parts of the circuit can open the valve without it "
        "(Table 9, Figure 8). They work because the valve is open when it gets no current.", after=4)
    d.table("**Table 9.** What opens the cuff, by design. None of it has been measured on a real device yet.", [
        ["What goes wrong", "What reacts", "Limit"],
        ["The control program hangs", "timer U5, separate from the processor", "about 120 s"],
        ["Pressure rises too high", "comparator U4 with its own pressure sensor", "252 mmHg"],
        ["Somebody wants to stop", "STOP button; a broken wire counts as pressed", "at once"],
        ["Power is lost", "the valve itself", "at once"],
        ["Valve closed too long", "control program", "92 s"],
        ["The two pressure sensors disagree", "control program", "25 mmHg for 0.5 s"],
        ["Tests too close together", "control program refuses to start", "10 min of rest, 24 tests in 24 h"]], [5.2, 6.8, 4.4], left=2)
    d.p("The control program never starts a test by itself. The bedside program asks for it, and the box refuses if a sensor is silent, the STOP button "
        "is pressed, the cuff is not empty or the arm has not rested. Every line on the cable carries a number and a checksum, so damaged data are recognised. The "
        "program was run on the simulated arm in 22 situations, among them a leak, a dead timer, a slipping cuff, unplugged sensors and a restart with a full cuff. "
        "All 22 end as they should, and it compiles for the real chip. This is a check of the program, not of the device.")
    d.fig(crop(WIRING / "schematic_2_safety.png", (0.36, 0.07, 0.985, 0.72)), "**Figure 8.** The core of the safety circuit: two comparators (U4) on the left, "
          "the timer (U5) on the right. Part of sheet 2 of 5 of the schematic.", 13.5)
    d.p("The decision to let go is a few lines at the top of every step, 100 times a second:", after=3).paragraph_format.keep_with_next = True
    d.code(excerpt("firmware/bench_esp32/src/vot_fsm.cpp", "  if (in.stop) return abort_(", "  if (fabsf(in.p_mmHg"))
    d.h1("Appendix C. Earlier presentations and what is new")
    d.p("KazRoboProject-2026 saw an earlier stage of SepRx, an engineering project with the design of the device and a computer model. A research "
        "proposal for ENGYRO 2027 and an entry for the NFTE World Series of Innovation describe the idea as well. New for Infomatrix are:", after=3)
    d.items(["the hypothesis with rules for disproving it;",
             "test P with matched controls, in place of a first analysis that had a mistake;",
             "test A on published measurements, and the checks of the method;",
             "a new control program, a bedside program with a screen, and the test of both on simulated patients;",
             "a corrected design: faults in the safety circuit and the light sensor were found and removed, and the CAD model now follows the circuit."])
    d.h1("Appendix D. AI Use Declaration", new_page=True)
    d.p("An AI assistant was used in this project. It wrote and checked program code: the analysis scripts, the simulator, the control program of the "
        "device, the bedside program, the CAD model and the description of the circuit. It proposed the statistical methods, the decision rules of Table 1 and the checks, searched for literature and "
        "drew figures from the results. It wrote the first draft of the English text of this document, including the analysis and the conclusion, "
        "and of the slides and the poster, and edited their language. No measured value was created by AI: all data come from the published "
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
