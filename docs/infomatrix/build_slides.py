"""Slides for the 10 minute interview at the Infomatrix final (PowerPoint, 16:9), with speaker notes.

    python docs/infomatrix/build_slides.py          (needs python-pptx and qrcode)
Output: docs/infomatrix/out/SepRx_Infomatrix2027_slides.pptx
"""
from __future__ import annotations

import io
import json
import pathlib

import qrcode
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Pt
from team import NAMES, SUPERVISOR

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIG = ROOT / "docs" / "figures" / "infomatrix"
CAD = ROOT / "hardware" / "cad" / "renders"
P = json.load(open(ROOT / "docs" / "results" / "exp25_passive_matched.json"))
A = json.load(open(ROOT / "docs" / "results" / "exp26_vot_literature.json"))
D = json.load(open(ROOT / "docs" / "results" / "exp27_device_in_the_loop.json"))["summary"]
FONT, INK, MUTED = "Times New Roman", RGBColor(0, 0, 0), RGBColor(90, 90, 90)
W, H, M = 33.87, 19.05, 1.6


class Deck:
    def __init__(self):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = Cm(W), Cm(H)
        self.n = 0

    def slide(self, title, notes, backup=False):
        s = self.p.slides.add_slide(self.p.slide_layouts[5])
        self.n += 1
        t = s.shapes.title
        t.left, t.top, t.width, t.height = Cm(M), Cm(0.9), Cm(W - 2 * M), Cm(1.9)
        t.text_frame.word_wrap = True
        t.text_frame.margin_left = 0
        t.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        self.fill(t.text_frame, [title], 32, bold=True)
        self.text(s, [f"{'Backup, ' if backup else ''}{self.n}"], W - M - 6, H - 1.2, 6, 0.8, 12, align=PP_ALIGN.RIGHT, color=MUTED)
        s.notes_slide.notes_text_frame.text = notes
        return s

    def fill(self, tf, paras, size, bold=False, align=PP_ALIGN.LEFT, color=INK, gap=6):
        for i, t in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment, p.space_after = align, Pt(gap)
            for j, part in enumerate(t.split("**")):
                if part:
                    r = p.add_run()
                    r.text = part
                    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), bold or bool(j % 2), color

    def text(self, s, paras, x, y, w, h, size=20, **kw):
        b = s.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
        tf = b.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        self.fill(tf, paras, size, **kw)
        return b

    def pic(self, s, src, x, y, w, h, alt):
        """Largest size that fits in the box, centred."""
        with Image.open(src) as im:
            a = im.width / im.height
        if hasattr(src, "seek"):
            src.seek(0)
        ww, hh = (w, w / a) if w / a <= h else (h * a, h)
        q = s.shapes.add_picture(src if hasattr(src, "read") else str(src), Cm(x + (w - ww) / 2), Cm(y + (h - hh) / 2), Cm(ww), Cm(hh))
        q._element.nvPicPr.cNvPr.set("descr", alt)

    def table(self, s, rows, x, y, widths, size=16, row_h=0.95):
        g = s.shapes.add_table(len(rows), len(rows[0]), Cm(x), Cm(y), Cm(sum(widths)), Cm(row_h * len(rows)))
        tb = g.table
        style = g._element.graphic.graphicData.tbl.tblPr
        style.find("{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId").text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
        style.set("bandRow", "0")
        for j, w in enumerate(widths):
            tb.columns[j].width = Cm(w)
        for i, row in enumerate(rows):
            tb.rows[i].height = Cm(row_h)
            for j, v in enumerate(row):
                c = tb.cell(i, j)
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                c.margin_top = c.margin_bottom = Cm(0.08)
                self.fill(c.text_frame, [str(v)], size, bold=i == 0, gap=0, align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)


def qr(url):
    b = io.BytesIO()
    qrcode.make(url, border=1, box_size=12).save(b, "PNG")
    b.seek(0)
    return b


def main():
    d = Deck()
    v = A["comparisons"]["sepsis vs healthy volunteers"]["pooled"]
    hr = P["level"]["6"]["HR_level"]["auroc"]
    c, r = D["clean"], D["rough"]

    s = d.slide("", "Good morning, my name is ..., and my project is SepRx. It is a cuff for the forearm that tests every few hours how fast the body "
                    "recovers, so that a hospital can notice septic shock before blood pressure falls.")
    s.shapes.title._element.getparent().remove(s.shapes.title._element)
    d.text(s, ["SepRx"], M, 4.6, W - 2 * M, 2.4, 54, bold=True, align=PP_ALIGN.CENTER)
    d.text(s, ["A one-minute cuff test", "for earlier warning of septic shock"], M, 7.3, W - 2 * M, 3, 30, align=PP_ALIGN.CENTER)
    d.text(s, [NAMES, f"Supervisor: {SUPERVISOR}",
               "Nazarbayev Intellectual School, Aktobe", "INFOMATRIX-ASIA 2027, Science and Data"], M, 12.2, W - 2 * M, 4, 20, align=PP_ALIGN.CENTER)

    s = d.slide("SepRx pushes the body a little and times the answer",
                "Sepsis starts with an infection, and then the body's own response harms its organs. In 2017 it was part of about 11 million deaths. Early "
                "treatment helps most, but blood pressure falls late. SepRx does not wait for that. The cuff closes the arm for one minute and opens, and the light sensor times how "
                "fast oxygen comes back. The first tests give the patient's own normal value. If recovery gets slower and stays slower, the screen asks the nurse to "
                "call a doctor. What you see is a CAD model. The device is designed and its programs run, but it is not built yet.")
    d.pic(s, CAD / "assembly_bench_full.png", M, 3.1, 14.6, 9.4, "CAD model of the bench rig with cuff, light sensor and control box")
    d.text(s, ["**Problem:** about 11 million deaths with sepsis in 2017, one in five worldwide [Rudd 2020]. Blood pressure falls late.",
               "**Test:** the cuff closes for 1 minute, light measures how fast oxygen returns to the muscle. 4 minutes in all, no needle.",
               "**Reference:** the same patient, a few hours earlier", "**Alarm:** \"call the doctor\", never \"give this drug\""],
           17.4, 3.4, W - M - 17.4, 10, 20, gap=14)
    d.text(s, ["Designed, programs tested on simulated patients, not built yet."], M, 14.6, W - 2 * M, 1.4, 20, color=MUTED)

    s = d.slide("The solution stands on one claim: recovery slows down",
                "The idea comes from physics: the closer a system is to collapse, the longer it needs to settle after a push. On the left you only watch. The pulse goes "
                "up and down, and if every deviation lasts longer, the swings get bigger. If that were enough, nobody would need our cuff. On the right you push. That is "
                "what SepRx does. These curves are drawn, they are not data.")
    d.pic(s, FIG / "concept.png", M, 3.2, W - 2 * M, 10.6, "Drawing: passive and active ways to see slow recovery")
    d.text(s, ["Left: watching costs nothing, but does it show anything? Right: the push of SepRx.",
               "The curves are a drawing of the idea, not data."], M, 14.6, W - 2 * M, 2.6, 20)

    s = d.slide("We wrote down what would prove us wrong",
                "We split the hypothesis into two statements. P: watching hourly vital signs is not enough. A: the cuff test shows the slowing. For each one we "
                "wrote down what result would prove us wrong. The hypothesis is from 27 November, the exact limits are from 22 December. Before the "
                "limits were fixed we had already seen a first simple analysis of the passive data. So it is not a blind study, and the documentation says that.")
    d.text(s, ["The loss of resilience before sepsis **cannot be seen reliably in routine hourly vital signs**, but it **shows as slower recovery "
               "after a short occlusion of the arm**."], M, 3.4, W - 2 * M, 3, 24)
    d.table(s, [["Statement", "Confirmed if", "Otherwise"],
                ["P: watching is not enough", "all 8 indicators have a 90% interval inside 0.45-0.55, and hidden slowing is found",
                 "disproved if one reaches AUROC 0.55 with corrected p < 0.05"],
                ["A: the cuff test shows it", "recovery slower in sepsis than in volunteers, 95% interval without 0", "not confirmed"]],
            M, 7.4, [7, 13.4, 10.2], 20, 2.2)
    d.text(s, ["Hypothesis: 27 November 2026. Limits: 22 December 2026, before the two tests, after a first simple look at the passive data."],
           M, 15.4, W - 2 * M, 1.6, 18, color=MUTED)

    s = d.slide("Every sepsis case gets 20 partners",
                "We used open data, 40,336 stays in intensive care from two hospital systems in the USA. The left graph shows a trap. Patients without sepsis leave, "
                "and their records end at about hour 58. Sepsis can begin much later. In our first analysis some partners were read just before they went home. "
                "That was our mistake. Now every case has 20 partners from the same hospital, read at the same hour. The price is that half of the cases "
                "drop out. On the right you see that the groups differ: before sepsis the heart beats faster.")
    d.pic(s, FIG / "data_overview.png", M, 3.1, 19.6, 9.6, "Record length and heart rate before sepsis")
    d.text(s, ["**Source:** PhysioNet Challenge 2019, open, 40,336 stays, two hospital systems",
               f"**Used:** {P['n_cases']} of {P['n_eligible_cases']:,} possible cases, {P['n_control_stays']:,} different partners",
               "**Rule:** same hospital, same hour of the stay", "**Measured:** trend of variance and autocorrelation in 4 vital signs",
               "**Score:** AUROC. 0.5 is a coin, 1.0 is perfect"], 22.2, 3.6, W - M - 22.2, 10, 20, gap=12)
    d.text(s, ["Shaded: 95% interval. Dashed line: 6 hours before onset."], M, 13.4, 19.6, 1, 16, color=MUTED)

    s = d.slide("Six hours before sepsis the indicators show nothing",
                "Every blue point is one indicator, and all eight sit near one half. The grey band is the range that we had called useless before the test. All intervals "
                f"stay inside. Is the method blind? No. In the same patients the plain heart rate gives {hr:.2f}, so the data contain a sign of sepsis. Then we hid "
                "artificial slowing in real records. At a strength of one and a half standard deviations the method found it in all 20 runs, at one in 12 of 20, "
                "at one half never. So moderate slowing would have been seen, and weak slowing could still be there.")
    d.pic(s, FIG / "passive_test.png", M, 3.1, W - 2 * M, 11.4, "AUROC of eight indicators and detection of artificial slowing")
    d.text(s, ["**Statement P is confirmed.** All 8 values lie between 0.48 and 0.52. Moderate slowing would have been found, weak slowing not."],
           M, 15, W - 2 * M, 2, 22)

    s = d.slide("After an occlusion, recovery is slower in sepsis",
                "For the cuff test we combined five published studies. Look at the top group. In all four studies with healthy volunteers the patients recover more "
                f"slowly, on average by {abs(v['g']):.2f} standard deviations. By our rule that is a yes. I would not bet on it yet. With the first three studies the answer "
                "was no, and the fourth one changed it. Take away any of the four and zero is back inside the interval. In the largest study only patients in "
                "shock were slower.")
    d.pic(s, FIG / "vot_literature.png", M, 3, 19.4, 14.2, "Forest plot of published occlusion tests")
    d.text(s, ["**Statement A is confirmed by our rule, but the evidence is weak:**", "take away any one of the four studies, and the interval includes 0",
               "in the largest study only septic shock was slow; sepsis without shock was normal", "nobody was followed over time"],
           21.8, 3.8, W - M - 21.8, 12, 20, gap=14)

    s = d.slide("The programs work on simulated patients",
                "This is our own part, and I can show it live on the laptop. The program of the control box runs on a simulated arm, line by line the same code as for the chip. "
                f"The bedside program asks for tests and raises the alarm. In all {c['septic']} septic patients the alarm came before shock, a median of {c['median_lead_h']} hours "
                "earlier. Then we made it hard: lost lines, movement, an unplugged sensor, restarts. We put the slowing into these patients ourselves, so this shows "
                "that the programs work. It says nothing about real patients.")
    d.pic(s, FIG.parent / "bedside_screen.png", M, 3.1, 18.4, 13.6, "Bedside screen during a simulated stay, after the alarm")
    d.table(s, [["Simulated patients", "Calm", "Rough"],
                ["Alarm before shock", *(f"{x['alarms_before_shock']} of {x['septic']}" for x in (c, r))],
                ["Hours before shock, median", *(f"{x['median_lead_h']}" for x in (c, r))],
                ["False alarms", *(f"{x['false_alarms']} of {x['stable']}" for x in (c, r))],
                ["Error of recovery time", *(f"{100 * x['median_tau_error'] + 1e-9:.1f}%" for x in (c, r))]],
            20.4, 3.4, [6.4, 2.5, 2.5], 16, 1.5)
    d.text(s, ["**Simulation, not evidence.**", "Rough: 1% of the lines lost or damaged, movement, a sensor unplugged for an hour, two restarts.",
               "The box itself passes 22 of 22 fault scenarios."], 20.4, 11.6, W - M - 20.4, 5.4, 18, gap=8)

    s = d.slide("An active test is the right choice, but not yet proven",
                "The left column is what we can defend. The right column is what we cannot. Hourly charts are not enough, that part is solid. The cuff test looks "
                "promising. Whether it warns in time, nobody can say before it has been repeated in the same patient, hour after hour. SepRx is built for exactly that.")
    d.table(s, [["What the data say", "What the data do not say"],
                ["Trends of variance and autocorrelation in hourly charts give no warning 6 hours before sepsis", "Whether signals recorded every second would"],
                ["After an occlusion, patients with sepsis recover more slowly than healthy people", "Whether recovery slows down in the hours before shock"],
                ["The programs of SepRx find slowing in simulated patients", "Whether the built device does so on a real arm"]],
            M, 3.6, [15.3, 15.3], 20, 2.6)
    d.text(s, ["The hypothesis is supported, not proven."], M, 15, W - 2 * M, 2, 22)

    s = d.slide("Next step: build it and measure",
                "Every wire in the CAD model is compared with the circuit by a program. The parts cost 200 to 300 dollars. The first real test will be an object whose recovery time "
                "we know. The pass mark is written down: a median error below five percent. Patients come later, with an ethics committee and a medical partner.")
    for i, (name, lab) in enumerate((("assembly_bench_open.png", "bench rig, box open"), ("assembly_optode_exploded.png", "light sensor"), ("assembly_patch_on_arm.png", "later: wearable version"))):
        x = M + i * 10.4
        d.pic(s, CAD / name, x, 3.2, 9.8, 7, f"CAD model: {lab}")
        d.text(s, [lab], x, 10.3, 9.8, 1, 18, align=PP_ALIGN.CENTER)
    d.text(s, ["**1. Bench rig:** parts for about 200-300 USD, the model agrees with the circuit wire by wire",
               "**2. Object with a known recovery time:** median error below 5%, or the sensor has to change",
               "**3. Patients:** with ethics approval and a medical partner"],
           M, 12.2, W - 2 * M, 5, 20, gap=10)

    s = d.slide("Thank you. Questions are welcome",
                "Thank you. Code, plan and all numbers are open under this link. An AI assistant was used for code, the CAD model, statistics, literature search and the "
                "first draft of the texts. The declaration in the documentation lists it.")
    d.pic(s, qr("https://github.com/Blinchikee0/SepRx"), M, 4.2, 9, 9, "QR code: project repository")
    d.text(s, ["Code, analysis plan, results", "github.com/Blinchikee0/SepRx"], M, 13.6, 9, 2, 16, align=PP_ALIGN.CENTER)
    d.text(s, ["**Data:** Reyna et al., Crit Care Med 2020, PhysioNet, CC BY 4.0",
               "**Occlusion studies:** Creteur 2007, Nanas 2009, Doerschug 2010, Shapiro 2011, Marín-Corral 2016",
               "**Theory:** Scheffer et al., Nature 2009; Olde Rikkert et al., Crit Care Med 2016",
               "**AI use:** see the AI Use Declaration in the documentation"],
           12.6, 4.4, W - M - 12.6, 10, 20, gap=14)

    s = d.slide("Cuff and sensor head on the forearm", "For questions about how the measurement works. The cuff on the elbow side stops the blood. The two LEDs shine into "
                "the muscle behind it, and two detectors at 15 and 30 millimetres catch what comes back. The far one looks deeper. The drawing is cut out of the CAD model.", True)
    d.pic(s, FIG.parent / "sensor_placement.png", M, 3.0, W - 2 * M, 14.2, "Technical drawing: view from above, section along the arm, section across the arm")

    s = d.slide("What we changed after writing the rules", "For the question whether we adjusted the analysis until it fitted. Start with the last line of the slide.", True)
    d.table(s, [["Change", "Reason", "What it did"],
                ["One control may serve several cases", "only 417 cases found partners, result \"undecided\"", "654 cases; the errors count shared controls"],
                ["Late cases against their own past", "many late cases have no controls", "0.46-0.53, nothing significant"],
                ["Hidden slowing: new patient in each repeat", "one patient left a fixed offset", "sensitivity no longer depends on one record"],
                ["Broader literature search", "three studies: -4.44 to 0.16", "one more study: -3.27 to -0.52"],
                ["Early and late cases shown apart", "late controls are 221 long stays", "early cases alone: 0.48-0.52, inside the range"]],
            M, 3.4, [10.6, 10, 10], 18, 1.9)
    d.text(s, ["Not changed: the limits 0.45-0.55, the eight indicators and the decision rules."], M, 15.4, W - 2 * M, 1.4, 20)

    s = d.slide("All numbers of the passive test", "For questions about a single indicator or about the two hospitals.", True)
    lab = {"HR": "Heart rate", "MAP": "Mean arterial pressure", "Resp": "Breathing rate", "O2Sat": "SpO2"}
    rows = [["Indicator", "AUROC", "90% interval", "p, corrected", "Hospital A", "Hospital B", "Onset up to 58 h"]]
    for k, n in lab.items():
        for i, m in (("var", "variance"), ("ar1", "autocorrelation")):
            r = P["trend"]["6"][f"{k}_{i}"]
            rows.append([f"{n}, {m}", f"{r['auroc']:.3f}", f"{r['ci90'][0]:.3f}-{r['ci90'][1]:.3f}", f"{r['p_holm']:.2f}",
                         *(f"{P['by_hospital'][h][f'{k}_{i}']['auroc']:.3f}" for h in "AB"), f"{P['by_onset_hour']['up to 58'][f'{k}_{i}']['auroc']:.3f}"])
    d.table(s, rows, M, 3.3, [10.6, 3, 4.6, 3.4, 3, 3, 3], 17, 1.15)
    d.text(s, ["If the trend runs up to the onset itself, heart rate variance reaches 0.54 (0.52-0.56): weak, and too late for a warning."],
           M, 14.8, W - 2 * M, 1.4, 20)

    s = d.slide("Heart rate, hour by hour", "For the question what the two indicators look like in the data.", True)
    d.pic(s, FIG / "no_slowing.png", M, 3.2, W - 2 * M, 12, "Variance and autocorrelation of heart rate before sepsis")
    d.text(s, ["Heart rate in a 12-hour window. Shaded: 95% interval. Dashed line: 6 hours before onset."], M, 15.8, W - 2 * M, 1.2, 18, color=MUTED)

    out = HERE / "out" / "SepRx_Infomatrix2027_slides.pptx"
    d.p.core_properties.title, d.p.core_properties.author = "SepRx, INFOMATRIX-ASIA 2027", NAMES
    d.p.core_properties.comments, d.p.core_properties.last_modified_by = "", NAMES
    d.p.save(out)
    print(out.name, d.n, "slides")


if __name__ == "__main__":
    main()
