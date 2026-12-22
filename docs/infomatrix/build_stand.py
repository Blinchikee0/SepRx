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
EDGE = next((p for p in (pathlib.Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
                         pathlib.Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe")) if p.exists()), "msedge")
REPO = "https://github.com/Blinchikee0/SepRx"
TITLE = "SepRx: can the loss of resilience before sepsis be seen without disturbing the body?"
WHO = f"{NAMES}. Supervisor: {SUPERVISOR}. Nazarbayev Intellectual School, Aktobe, Kazakhstan"
POOL = A["comparisons"]["sepsis vs healthy volunteers"]["pooled"]
G = f"{POOL['g']:.2f} (95% interval {POOL['ci95'][0]:.2f} to {POOL['ci95'][1]:.2f})"
N, C = P["n_cases"], f"{P['n_control_stays']:,}"
CSS = """*{box-sizing:border-box} body{margin:0;font-family:'Times New Roman',serif;color:#000;background:#fff}
h1,h2,p,ul{margin:0} ul{padding-left:1.1em} li{margin:.25em 0} table{border-collapse:collapse;width:100%} td,th{border:1px solid #000;
padding:.3em .5em;text-align:left;vertical-align:top} img{width:100%;display:block} .c{font-size:.84em;margin-top:.3em} .qr svg{width:100%;height:auto;display:block}"""


def qr(url):
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=0)
    return "<div class='qr'>" + img.to_string(encoding="unicode") + "</div>"


def codes(video):
    items = [(REPO, "Code, analysis plan, results")] + ([(video, "Video")] if video else [])
    return "".join(f"<div class='code'>{qr(u)}<p class='c'>{t}<br>{u.replace('https://', '')}</p></div>" for u, t in items)


def poster(video):
    left = f"""
<h2>1. Hypothesis</h2>
<p>A system close to collapse recovers slowly from a small push. Our hypothesis: <b>the loss of resilience before sepsis cannot be seen reliably in
routine hourly vital signs, but it shows as slower recovery after a short occlusion of the arm.</b></p>
<img src="{FIG}/concept.png"><p class="c">Figure 1. Drawing of the idea, not data.</p>
<h2>2. Research method</h2>
<table><tr><th></th><th>Test</th><th>Confirmed if</th></tr>
<tr><td><b>P</b> passive</td><td>trends of variance and autocorrelation of 4 vital signs, sepsis cases against 20 patients of the same hospital at the same
hour</td><td>all 8 indicators at chance: AUROC with 90% interval inside 0.45-0.55, and artificial slowing is found</td></tr>
<tr><td><b>A</b> active</td><td>published recovery slopes of muscle oxygen after an arm occlusion, combined over studies</td><td>slower in sepsis than in healthy
volunteers, 95% interval without 0</td></tr></table>
<p>The rules were written before the two tests, after a first simple look at the passive data. All later changes are listed in the documentation.</p>
<h2>3. Data</h2>
<ul><li>PhysioNet Challenge 2019 (open, CC BY 4.0): 40,336 intensive care stays, 2 hospital systems. Used: {N} sepsis cases, {C} different
controls.</li><li>Five published occlusion studies.</li></ul>
<img src="{FIG}/data_overview.png"><p class="c">Figure 2. (A) Records without sepsis end at about hour 58, sepsis can start later, so controls must be read at the
same hour. (B) Heart rate before sepsis; shaded: 95% interval, dashed line: 6 h before onset.</p>
<h2>4. Analysis</h2>
<p><b>P. Six hours before sepsis the indicators show nothing.</b> All eight AUROC values are 0.48-0.52. The method is not blind: mean heart rate gives 0.57
in the same patients, and artificial slowing is found.</p>
<img src="{FIG}/passive_test.png"><p class="c">Figure 3. (A) Trends that end 6 h before onset. Grey band: range fixed in advance as "no useful signal".
Orange: mean heart rate, for comparison. (B) Share of 20 runs that find artificial slowing.</p>"""
    right = f"""
<p><b>A. After an occlusion, recovery is slower in sepsis.</b> Against healthy volunteers Hedges g = {G}. The evidence is weak: without any one of
the four studies the interval includes 0, and in the largest study only septic shock was slower.</p>
<img src="{FIG}/vot_literature.png"><p class="c">Figure 4. Published occlusion tests. Squares: groups; diamonds: combined result.</p>
<h2>5. Conclusion</h2>
<ul><li><b>P is confirmed:</b> hourly charts do not show the loss of resilience 6 hours before sepsis.</li><li><b>A is confirmed by our rule, with weak
evidence.</b></li><li><b>The hypothesis is supported, not proven.</b> Repeated tests in the same patient are needed.</li></ul>
<h2>Limitations</h2>
<ul><li>One value per hour; faster signals were not tested.</li><li>Weak slowing (below about 1 standard deviation) would be missed.</li>
<li>The end point is sepsis, not septic shock.</li><li>Test A compares different people, measured by other teams with different devices.</li></ul>
<h2>Next step</h2>
<div class="row"><div style="flex:1.5"><p>SepRx is our design of a forearm cuff with a light sensor that repeats the test every hour. It is designed and simulated,
not built. First the bench rig and a test object, then patients with ethics approval and a medical partner.</p></div>
<div style="flex:1"><img src="{CAD}/optode_holder.png"><p class="c">CAD drawing of the light sensor holder.</p></div></div>
<h2>6. Sources</h2>
<p class="c">Reyna 2020, Crit Care Med 48:210. Rudd 2020, Lancet 395:200. Scheffer 2009, Nature 461:53. Creteur 2007, Intensive Care Med 33:1549. Nanas 2009, Anaesth
Intensive Care 37:733. Doerschug 2010, Crit Care 14:R24. Shapiro 2011, Crit Care 15:R223. Marín-Corral 2016, Med Intensiva 40:208. Full list in the
documentation. AI use: see the AI Use Declaration in the documentation.</p>
<div class="codes">{codes(video)}</div>"""
    return f"""<!doctype html><meta charset="utf-8"><title>{TITLE}</title><style>@page{{size:841mm 1189mm;margin:0}}{CSS}
.page{{width:841mm;height:1188mm;padding:26mm 30mm;overflow:hidden;font-size:34.5pt;line-height:1.24}}
h1{{font-size:62pt;text-align:center;line-height:1.1}} .who{{text-align:center;font-size:30pt;margin:7mm 0 10mm}}
.cols{{display:flex;gap:24mm}} .cols>div{{width:50%}} h2{{font-size:45pt;margin:11mm 0 4mm}} .cols>div>h2:first-child{{margin-top:0}}
p,ul,table{{margin-bottom:3.5mm}} img{{margin-top:2mm}} .row{{display:flex;gap:10mm}} .codes{{display:flex;gap:18mm;margin-top:5mm}} .code{{width:92mm}}
</style><div class="page"><h1>{TITLE}</h1><p class="who">{WHO}<br>INFOMATRIX-ASIA 2027, Science and Data</p>
<div class="cols"><div>{left}</div><div>{right}</div></div></div>"""


def handout(video):
    return f"""<!doctype html><meta charset="utf-8"><title>{TITLE}</title><style>@page{{size:A4;margin:0}}{CSS}
.page{{width:210mm;height:296mm;padding:13mm 16mm;overflow:hidden;font-size:11pt;line-height:1.24}} h1{{font-size:17pt;text-align:center}}
.who{{text-align:center;font-size:10.5pt;margin:2mm 0 3mm}} h2{{font-size:12.5pt;margin:3mm 0 1mm}} .row{{display:flex;gap:8mm;align-items:flex-start}}
.codes{{display:flex;gap:6mm}} .code{{width:33mm;font-size:8.5pt}}</style><div class="page"><h1>{TITLE}</h1><p class="who">{WHO}<br>
INFOMATRIX-ASIA 2027, Science and Data</p>
<h2>Hypothesis</h2><p>The loss of resilience before sepsis cannot be seen reliably in routine hourly vital signs, but it shows as slower recovery after a short
occlusion of the arm.</p>
<h2>Test 1. Hourly vital signs, open data (PhysioNet 2019)</h2><p>{N} sepsis cases, each with 20 patients of the same hospital read at the same hour. Six hours
before sepsis, all eight indicators are at chance level (AUROC 0.48-0.52). Artificial slowing of moderate strength is found, so the method works.
<b>Confirmed.</b></p><img src="{FIG}/passive_test.png" style="width:86%;margin:1.5mm auto">
<h2>Test 2. Arm occlusion, five published studies</h2><p>Muscle oxygen returns more slowly in sepsis than in healthy volunteers: Hedges g = {G}.
<b>Confirmed by our rule, but the evidence is weak:</b> the result depends on each of four small studies, and in the largest study only septic shock was
slower.</p><img src="{FIG}/vot_literature.png" style="width:66%;margin:1.5mm auto">
<div class="row"><div style="flex:1"><h2>Conclusion</h2><p>The hypothesis is supported, not proven. Hourly charts are not enough. Whether an occlusion test can warn
in time must be tested by repeated measurements in the same patient. SepRx, our forearm cuff with a light sensor, is designed for this; it is not built
yet.</p></div><div class="codes" style="margin-top:3mm">{codes(video)}</div></div></div>"""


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
