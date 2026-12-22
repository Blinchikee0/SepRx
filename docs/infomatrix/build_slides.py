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

    s = d.slide("", "Good morning. My name is .... My project is SepRx. I asked a question about sepsis: does the body show that it is "
                    "losing its strength before the crisis, and can it be seen without touching the patient?")
    s.shapes.title._element.getparent().remove(s.shapes.title._element)
    d.text(s, ["SepRx"], M, 4.6, W - 2 * M, 2.4, 54, bold=True, align=PP_ALIGN.CENTER)
    d.text(s, ["Can the loss of resilience before sepsis be seen", "without disturbing the body?"], M, 7.3, W - 2 * M, 3, 30, align=PP_ALIGN.CENTER)
    d.text(s, [NAMES, f"Supervisor: {SUPERVISOR}",
               "Nazarbayev Intellectual School, Aktobe", "INFOMATRIX-ASIA 2027, Science and Data"], M, 12.2, W - 2 * M, 4, 20, align=PP_ALIGN.CENTER)

    s = d.slide("Close to collapse, recovery becomes slow",
                "Sepsis is a dangerous reaction of the body to infection. In 2017 it was involved in about 11 million deaths, one in five in the "
                "world. Treatment works best early. Physics gives an idea: a system near collapse recovers slowly. You can look for this in two ways. "
                "Passive: watch the normal ups and downs of the pulse. Active: disturb the body a little and time the recovery, for example close a "
                "cuff on the arm and measure how fast oxygen returns to the muscle. These curves are a drawing, not data.")
    d.pic(s, FIG / "concept.png", M, 3.2, W - 2 * M, 10.6, "Drawing: passive and active ways to see slow recovery")
    d.text(s, ["Sepsis was involved in about 11 million deaths in 2017, one in five in the world [Rudd 2020].",
               "Drawing of the idea, not data."], M, 14.6, W - 2 * M, 2.6, 20)

    s = d.slide("Our hypothesis can be disproved by data",
                "Our hypothesis has two parts. Part P: hourly vital signs do not show the slowing. Part A: the occlusion test does. For each part we wrote "
                "down in advance what would confirm and what would disprove it. The idea is from our report of 27 November. The exact rules are from "
                "22 December, after a first look at the passive data. We say this openly, because it is not a blind study.")
    d.text(s, ["The loss of resilience before sepsis **cannot be seen reliably in routine hourly vital signs**, but it **shows as slower recovery "
               "after a short occlusion of the arm**."], M, 3.4, W - 2 * M, 3, 24)
    d.table(s, [["", "Confirmed if", "Disproved or open if"],
                ["P: passive", "8 of 8 indicators at chance: 90% interval inside 0.45-0.55, and artificial slowing is found",
                 "AUROC 0.55 or more with corrected p < 0.05"],
                ["A: active", "slower recovery in sepsis than in volunteers, 95% interval without 0", "the interval includes 0"]],
            M, 7.4, [5, 14.6, 11], 20, 2.2)
    d.text(s, ["Hypothesis: 27 November 2026. Rules: 22 December 2026, before the two tests, after a first simple look at the passive data."],
           M, 15.4, W - 2 * M, 1.6, 18, color=MUTED)

    s = d.slide("Every sepsis case is compared with 20 matched patients",
                "We used open data: 40,336 intensive care stays from two hospital systems in the USA. We did not collect them. The left graph shows a trap. "
                "Records of patients without sepsis stop at about hour 58, but sepsis can start later. In November we read some controls at the "
                "end of their stay, which was our mistake. Now every case has 20 controls from the same hospital, read at the same hour. On "
                "the right you see that the groups do differ: heart rate is higher before sepsis.")
    d.pic(s, FIG / "data_overview.png", M, 3.1, 19.6, 9.6, "Record length and heart rate before sepsis")
    d.text(s, ["**Data:** PhysioNet Challenge 2019, open, 40,336 stays, two hospital systems", f"**Cases:** {P['n_cases']}, **controls:** {P['n_control_stays']:,} "
               "different patients", "**Matching:** same hospital, same hour", "**Indicators:** variance and autocorrelation of 4 vital signs",
               "**Score:** AUROC, 0.5 is a coin flip"], 22.2, 3.6, W - M - 22.2, 10, 20, gap=12)
    d.text(s, ["Shaded: 95% interval. Dashed line: 6 hours before onset."], M, 13.4, 19.6, 1, 16, color=MUTED)

    s = d.slide("Six hours before sepsis the indicators show nothing",
                "This is the first result. Eight indicators, eight values close to one half. The grey band is the range that we fixed in advance as no useful "
                f"signal, and all intervals are inside. Is our method blind? No. In the same patients the mean heart rate gives {hr:.2f}. And when we add "
                "artificial slowing to real records, the method finds it: always at strength one and a half, in 60 percent of the runs at strength one. "
                "So we can exclude moderate slowing, not weak slowing.")
    d.pic(s, FIG / "passive_test.png", M, 3.1, W - 2 * M, 11.4, "AUROC of eight indicators and detection of artificial slowing")
    d.text(s, ["**Statement P is confirmed.** All 8 indicators: 0.48-0.52. Moderate slowing would have been found; weak slowing would not."],
           M, 15, W - 2 * M, 2, 22)

    s = d.slide("After an occlusion, recovery is slower in sepsis",
                f"For the active test we used five published studies. Each compares the recovery slope between groups. Against healthy volunteers recovery "
                f"in sepsis is slower in all four studies. The combined effect is {v['g']:.2f} standard deviations. By our rule statement A is confirmed. "
                "But we must be careful. With the first three studies the rule was not met. If you leave out any one study, the interval includes zero. "
                "And in the largest study patients without shock recovered normally.")
    d.pic(s, FIG / "vot_literature.png", M, 3, 19.4, 14.2, "Forest plot of published occlusion tests")
    d.text(s, ["**Statement A is confirmed by our rule, but the evidence is weak:**", "four small studies; without any one of them the interval includes 0",
               "largest study: slow recovery in septic shock, normal in sepsis without shock", "different people, not the same patient over time"],
           21.8, 3.8, W - M - 21.8, 12, 20, gap=14)

    s = d.slide("The hypothesis is supported, not proven",
                "Our conclusion. Hourly charts are not enough: this part is confirmed. The active test: confirmed by the rule, with weak evidence. What we do "
                "not claim: we do not say that an occlusion test warns in time. Nobody can say this without repeated tests in the same patient.")
    d.table(s, [["What the data say", "What the data do not say"],
                ["Variance and autocorrelation of hourly vital signs give no warning 6 hours before sepsis", "Signals measured every second may still contain a warning"],
                ["Recovery after an occlusion is slower in patients with sepsis than in healthy people", "We do not know if it slows down hours before shock"],
                ["Controls must be matched by hour in this data set, or the comparison is unfair", "Weak slowing, below about 1 standard deviation, could be missed"]],
            M, 3.6, [15.3, 15.3], 20, 2.6)
    d.text(s, ["For whom: teams that build early warning systems should not expect these two indicators to work on hourly charts."],
           M, 15, W - 2 * M, 2, 20)

    s = d.slide("Next step: SepRx repeats the test in the same person",
                "This is why we designed SepRx: a forearm cuff with a light sensor that repeats the test every hour. This slide shows drawings and "
                "simulations. The device is not built yet. In our computer model the alarm comes 9.5 to 11 hours before shock, but the model assumes that "
                "our idea is right, so it is not evidence. First we will build the bench rig and test it without people.")
    for i, (f, lab) in enumerate((("cuff_bladder.png", "cuff"), ("optode_holder.png", "light sensor holder"), ("bench_box_base.png", "control box"))):
        x = M + i * 10.4
        d.pic(s, CAD / f, x, 3.2, 9.8, 7, f"CAD drawing: {lab}")
        d.text(s, [lab], x, 10.3, 9.8, 1, 18, align=PP_ALIGN.CENTER)
    d.text(s, ["**Designed, not built.** Control program: 10 of 10 simulated safety scenarios passed.",
               "**Simulation, not evidence:** alarm a median of 9.5-11 hours before shock, 1 false alarm in 90 stable patients.",
               "**Order of work:** bench rig, test object with known recovery, then patients with ethics approval and a medical partner."],
           M, 12.2, W - 2 * M, 5, 20, gap=10)

    s = d.slide("Thank you. Questions are welcome",
                "Thank you. The code, the plan and all numbers are open. An AI assistant was used for code, statistics, literature search and the first draft of the texts. This is declared "
                "in the documentation.")
    d.pic(s, qr("https://github.com/Blinchikee0/SepRx"), M, 4.2, 9, 9, "QR code: project repository")
    d.text(s, ["Code, analysis plan, results", "github.com/Blinchikee0/SepRx"], M, 13.6, 9, 2, 16, align=PP_ALIGN.CENTER)
    d.text(s, ["**Data:** Reyna et al., Crit Care Med 2020, PhysioNet, CC BY 4.0",
               "**Occlusion studies:** Creteur 2007, Nanas 2009, Doerschug 2010, Shapiro 2011, Marín-Corral 2016",
               "**Theory:** Scheffer et al., Nature 2009; Olde Rikkert et al., Crit Care Med 2016",
               "**AI use:** see the AI Use Declaration in the documentation"],
           12.6, 4.4, W - M - 12.6, 10, 20, gap=14)

    s = d.slide("What we changed after writing the rules", "Use this slide if the jury asks whether we adjusted the analysis.", True)
    d.table(s, [["Change", "Why", "Effect"],
                ["Controls may serve several cases", "first run matched only 417 cases: undecided", "654 cases, narrower intervals, errors corrected for sharing"],
                ["Late cases compared with themselves", "many have no controls", "0.46-0.53, nothing significant"],
                ["Artificial slowing: new patient in each repeat", "one patient left a fixed offset", "fair estimate of sensitivity"],
                ["Broader literature search", "first pooling: -4.44 to 0.16", "one more study: -3.27 to -0.52"],
                ["Early and late cases shown apart", "late controls come from 221 long stays", "early cases alone: 0.48-0.52, inside the range"]],
            M, 3.4, [10.6, 10, 10], 18, 1.9)
    d.text(s, ["The limits (0.45-0.55), the indicators and the decision rules were not changed."], M, 15.4, W - 2 * M, 1.4, 20)

    s = d.slide("All numbers of the passive test", "Use this slide for questions about single indicators or the two hospitals.", True)
    lab = {"HR": "Heart rate", "MAP": "Mean arterial pressure", "Resp": "Breathing rate", "O2Sat": "SpO2"}
    rows = [["Indicator", "AUROC", "90% interval", "p, corrected", "Hospital A", "Hospital B", "Onset up to 58 h"]]
    for k, n in lab.items():
        for i, m in (("var", "variance"), ("ar1", "autocorrelation")):
            r = P["trend"]["6"][f"{k}_{i}"]
            rows.append([f"{n}, {m}", f"{r['auroc']:.3f}", f"{r['ci90'][0]:.3f}-{r['ci90'][1]:.3f}", f"{r['p_holm']:.2f}",
                         *(f"{P['by_hospital'][h][f'{k}_{i}']['auroc']:.3f}" for h in "AB"), f"{P['by_onset_hour']['up to 58'][f'{k}_{i}']['auroc']:.3f}"])
    d.table(s, rows, M, 3.3, [10.6, 3, 4.6, 3.4, 3, 3, 3], 17, 1.15)
    d.text(s, ["At the hour of onset itself heart rate variance reaches 0.54 (0.52-0.56): weak, and too late for a warning."],
           M, 14.8, W - 2 * M, 1.4, 20)

    s = d.slide("Heart rate, hour by hour", "Use this slide to explain what variance and autocorrelation look like in the data.", True)
    d.pic(s, FIG / "no_slowing.png", M, 3.2, W - 2 * M, 12, "Variance and autocorrelation of heart rate before sepsis")
    d.text(s, ["Heart rate, 12-hour window. Shaded: 95% interval. Dashed line: 6 hours before onset."], M, 15.8, W - 2 * M, 1.2, 18, color=MUTED)

    out = HERE / "out" / "SepRx_Infomatrix2027_slides.pptx"
    d.p.core_properties.title, d.p.core_properties.author = "SepRx, INFOMATRIX-ASIA 2027", NAMES
    d.p.core_properties.comments, d.p.core_properties.last_modified_by = "", NAMES
    d.p.save(out)
    print(out.name, d.n, "slides")


if __name__ == "__main__":
    main()
