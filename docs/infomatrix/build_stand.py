"""Stand poster (A0 portrait, 84.1 x 118.9 cm, also fine as A1) and A4 handout, printed to PDF with Microsoft Edge.

    python docs/infomatrix/build_stand.py [--video https://youtu.be/...]
Output: docs/infomatrix/out/SepRx_Infomatrix2027_{poster,handout}.pdf
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import tempfile

import qrcode
import qrcode.image.svg
from team import NAMES, SUPERVISOR

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
FIG = (ROOT / "docs" / "figures" / "infomatrix").as_uri()
CAD = (ROOT / "hardware" / "cad" / "renders").as_uri()
P = json.load(open(ROOT / "docs" / "results" / "exp25_passive_matched.json"))
A = json.load(open(ROOT / "docs" / "results" / "exp26_vot_literature.json"))
D = json.load(open(ROOT / "docs" / "results" / "exp27_device_in_the_loop.json"))["summary"]
EDGE = next((p for p in (pathlib.Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
                         pathlib.Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe")) if p.exists()), "msedge")
REPO = "https://github.com/Blinchikee0/SepRx"
TITLE = "SepRx: a one-minute cuff test for earlier warning of septic shock"
WHO = f"{NAMES}. Supervisor: {SUPERVISOR}. Nazarbayev Intellectual School, Aktobe, Kazakhstan"
POOL = A["comparisons"]["sepsis vs healthy volunteers"]["pooled"]
G = f"{POOL['g']:.2f} (95% interval {POOL['ci95'][0]:.2f} to {POOL['ci95'][1]:.2f})"
N, C = P["n_cases"], f"{P['n_control_stays']:,}"
c, r = D["clean"], D["rough"]
CSS = """*{box-sizing:border-box} body{margin:0;font-family:'Times New Roman',serif;color:#000;background:#fff}
h1,h2,p,ul{margin:0} ul{padding-left:1.1em} li{margin:.25em 0} table{border-collapse:collapse;width:100%} td,th{border:1px solid #000;
padding:.3em .5em;text-align:left;vertical-align:top} img{width:100%;display:block} .c{font-size:.84em;margin-top:.3em} .qr svg{width:100%;height:auto;display:block}"""


def qr(url):
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=0)
    return "<div class='qr'>" + img.to_string(encoding="unicode") + "</div>"


def codes(video):
    items = [(REPO, "Code, plan, results")] + ([(video, "Video")] if video else [])
    return "".join(f"<div class='code'>{qr(u)}<p class='c'>{t}<br>{u.replace('https://', '')}</p></div>" for u, t in items)


def poster(video):
    left = f"""
<h2>The solution</h2>
<div class="row"><div style="flex:1.35"><p>Septic shock should be treated before blood pressure falls. SepRx is a forearm cuff with a light sensor. It closes for one minute, opens,
and times how fast oxygen returns to the muscle. The patient's own first tests are the reference. If recovery stays slower, the screen says: call the doctor.</p>
<p><b>Designed, programs tested on simulated patients, not built yet.</b></p></div>
<div style="flex:1"><img src="{CAD}/assembly_bench_full.png"><p class="c">Figure 1. CAD model of the bench rig.</p></div></div>
<h2>1. Hypothesis</h2>
<p>A system close to collapse needs longer to settle after a push. We claim: <b>the loss of resilience before sepsis cannot be
seen reliably in routine hourly vital signs, but it shows as slower recovery after a short occlusion of the arm.</b></p>
<h2>2. Research method</h2>
<table><tr><th></th><th>What we do</th><th>Confirmed if</th></tr>
<tr><td><b>P</b> watch</td><td>follow variance and autocorrelation of 4 vital signs for 24 hours; compare each sepsis case with 20 patients of its hospital at the same
hour</td><td>all 8 indicators have an AUROC with a 90% interval inside 0.45-0.55, and slowing that we hide in the data is found</td></tr>
<tr><td><b>A</b> push</td><td>combine published measurements of how fast oxygen returns to a muscle after a cuff opens</td><td>slower in sepsis than in healthy
volunteers, 95% interval without 0</td></tr></table>
<p>The limits were written before the two tests, but after a first simple look at the passive data.</p>
<h2>3. Data</h2>
<ul><li>PhysioNet Challenge 2019, open, CC BY 4.0: 40,336 stays in intensive care in 2 hospital systems. We use {N} sepsis cases and {C} different
controls.</li><li>Five published studies with the occlusion test.</li></ul>
<img src="{FIG}/data_overview.png"><p class="c">Figure 2. (A) A trap: records without sepsis end at about hour 58, sepsis can start later. Controls must be read at the
same hour as their case. (B) The heart beats faster before sepsis. Shaded: 95% interval, dashed line: 6 h before onset.</p>
<h2>4. Analysis</h2>
<p><b>P. Six hours before sepsis the indicators show nothing.</b> All eight AUROC values are 0.48-0.52, where 0.5 is a coin. The method is not blind. The mean
heart rate of the same patients gives 0.57, and hidden slowing of moderate strength is found every time.</p>
<img src="{FIG}/passive_test.png"><p class="c">Figure 3. (A) Trends that end 6 h before onset. Grey: the range called "no useful signal" in advance. Orange:
mean heart rate. (B) Share of 20 runs in which hidden slowing is found.</p>"""
    right = f"""
<p><b>A. After an occlusion, recovery is slower in sepsis.</b> Against healthy volunteers Hedges g = {G}. The evidence is weak. Take away any one of the
four studies, and the interval includes 0. In the largest study only septic shock was slower.</p>
<img src="{FIG}/vot_literature.png" style="width:80%;margin:1mm auto 0"><p class="c">Figure 4. Published occlusion tests. Squares: groups; diamonds: combined result.</p>
<p><b>The programs of SepRx work on simulated patients.</b> Alarm before shock in {c['alarms_before_shock']} of {c['septic']} septic patients, a median of
{c['median_lead_h']} hours earlier; {c['false_alarms']} false alarms in {c['stable']} stable ones. Under rough conditions: {r['alarms_before_shock']} of {r['septic']} and
{r['false_alarms']} of {r['stable']}. We built the slowing into the model, so this is a test of the programs, not of the hypothesis.</p>
<div style="aspect-ratio:1920/1092;overflow:hidden"><img src="{FIG}/../bedside_screen.png"></div><p class="c">Figure 5. Bedside screen, simulated patient, after the alarm.</p>
<h2>5. Conclusion</h2>
<ul><li><b>P is confirmed.</b> Watching hourly charts is not enough.</li><li><b>A is confirmed by our rule, with weak evidence.</b> An active test is the right
choice.</li><li><b>The hypothesis is supported, not proven.</b> SepRx must repeat the test in the same patients.</li></ul>
<h2>Limitations</h2>
<ul><li>One value per hour. Faster signals were not tested, and slowing below about 1 standard deviation would be missed.</li>
<li>Test A rests on measurements by other teams, in different people and with different devices.</li><li>The device has not touched a real arm.</li></ul>
<h2>Next step</h2>
<p>Build the bench rig (parts: 200-300 USD) and time an object whose recovery we know. Pass mark: median error below 5%. Patients come later, with ethics
approval and a medical partner.</p>
<h2>6. Sources</h2>
<div class="row"><p class="c" style="flex:1">Reyna 2020, Crit Care Med 48:210. Rudd 2020, Lancet 395:200. Scheffer 2009, Nature 461:53. Creteur 2007, Intensive Care Med 33:1549. Nanas 2009, Anaesth
Intensive Care 37:733. Doerschug 2010, Crit Care 14:R24. Shapiro 2011, Crit Care 15:R223. Marín-Corral 2016, Med Intensiva 40:208. The full list and the
AI Use Declaration are in the documentation.</p><div class="codes" style="margin-top:0">{codes(video)}</div></div>"""
    return f"""<!doctype html><meta charset="utf-8"><title>{TITLE}</title><style>@page{{size:841mm 1189mm;margin:0}}{CSS}
.page{{width:841mm;height:1188mm;padding:26mm 30mm;overflow:hidden;font-size:34.5pt;line-height:1.24}}
h1{{font-size:62pt;text-align:center;line-height:1.1}} .who{{text-align:center;font-size:30pt;margin:7mm 0 10mm}}
.cols{{display:flex;gap:24mm}} .cols>div{{width:50%}} h2{{font-size:45pt;margin:11mm 0 4mm}} .cols>div>h2:first-child{{margin-top:0}}
p,ul,table{{margin-bottom:3.5mm}} img{{margin-top:2mm}} .row{{display:flex;gap:10mm}} .codes{{display:flex;gap:9mm;margin-top:5mm}} .code{{width:84mm;overflow-wrap:anywhere}} .code .qr{{width:70mm}}
</style><div class="page"><h1>{TITLE}</h1><p class="who">{WHO}<br>INFOMATRIX-ASIA 2027, Science and Data</p>
<div class="cols"><div>{left}</div><div>{right}</div></div></div>"""


def handout(video):
    return f"""<!doctype html><meta charset="utf-8"><title>{TITLE}</title><style>@page{{size:A4;margin:0}}{CSS}
.page{{width:210mm;height:296mm;padding:13mm 16mm;overflow:hidden;font-size:11pt;line-height:1.24}} h1{{font-size:17pt;text-align:center}}
.who{{text-align:center;font-size:10.5pt;margin:2mm 0 3mm}} h2{{font-size:12.5pt;margin:3mm 0 1mm}} .row{{display:flex;gap:8mm;align-items:flex-start}}
.codes{{display:flex;gap:6mm}} .code{{width:33mm;font-size:8.5pt}}</style><div class="page"><h1>{TITLE}</h1><p class="who">{WHO}<br>
INFOMATRIX-ASIA 2027, Science and Data</p>
<div class="row"><div style="flex:1.7"><h2>The solution</h2><p>SepRx is a forearm cuff with a light sensor. It closes for one minute, opens, and times how fast oxygen returns to the
muscle. If a patient recovers more slowly than in the first tests, the screen says: call the doctor. The device is designed and its programs run on simulated
patients. It is not built yet.</p><h2>Hypothesis</h2><p>Before sepsis the body recovers more slowly from small disturbances. Hourly vital signs do not show this
reliably, a short occlusion of the arm does.</p></div><div style="flex:1"><img src="{CAD}/assembly_bench_full.png"></div></div>
<h2>Test 1. Watching: hourly vital signs, open data (PhysioNet 2019)</h2><p>{N} patients who got sepsis, each compared with 20 others of the same hospital at the same
hour. Six hours before sepsis eight indicators do no better than a coin (AUROC 0.48-0.52). Slowing of moderate strength that we hid in the data was found, so
the method can see it. <b>Confirmed.</b></p><img src="{FIG}/passive_test.png" style="width:68%;margin:1mm auto">
<h2>Test 2. Pushing: arm occlusion, five published studies</h2><p>In sepsis, oxygen returns to the muscle more slowly than in healthy volunteers: Hedges g = {G}.
<b>Confirmed by our rule, but the evidence is weak.</b> The answer depends on each of four small studies, and in the largest study only septic shock was
slower.</p><img src="{FIG}/vot_literature.png" style="width:51%;margin:1mm auto">
<div class="row"><div style="flex:1"><h2>Conclusion</h2><p>An active test is the right choice: hourly charts are not enough. The hypothesis is supported, not proven. In
simulated patients the alarm of SepRx came a median of {c['median_lead_h']} hours before shock, but we built the slowing into that model. Next we build the rig and measure.</p></div><div class="codes" style="margin-top:3mm">{codes(video)}</div></div></div>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", help="YouTube link of the project video, adds a second QR code")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name, html in (("poster", poster(a.video)), ("handout", handout(a.video))):
            src, pdf = pathlib.Path(tmp) / f"{name}.html", OUT / f"SepRx_Infomatrix2027_{name}.pdf"
            src.write_text(html, encoding="utf-8")
            subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files", f"--user-data-dir={tmp}/edge",
                            "--virtual-time-budget=4000", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()], check=True, capture_output=True)
            print(pdf.name, f"{pdf.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
