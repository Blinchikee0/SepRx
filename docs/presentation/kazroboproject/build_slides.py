"""KazRoboProject-2026 defence slides (16:9) in Russian and Kazakh, rendered to PDF with Microsoft Edge.

Uses the poster pictures, so run docs/poster/kazroboproject/make_assets.py first. From the repository root:
    python docs/presentation/kazroboproject/build_slides.py
Output: docs/presentation/kazroboproject/out/SepRx_slides_{ru,kk}.pdf and one PNG per slide in out/png/.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
POSTER = HERE.parents[1] / "poster" / "kazroboproject"
sys.path.insert(0, str(POSTER))
from build_poster import EDGE, ICONS, T as P, TONES, VIDEO, make_qr  # noqa: E402

OUT = HERE / "out"
GITHUB = "https://github.com/Blinchikee0/SepRx"
A = "../../poster/kazroboproject/assets"
W, H = 1600, 900

S = {
    "ru": {
        "nom": "Номинация: Дебют &nbsp;|&nbsp; Возрастная группа: 15-18 лет",
        "who": [("Авторы", "Меңдіхан Абылайхан, 10 класс<br>Сырлыбай Алиби, 11 класс"),
                ("Руководитель", "Ұзақбаев Нұрлыбай, учитель информатики"),
                ("Школа", "НИШ г. Актобе")],
        "prob_more": ["Сепсис: организм в ответ на инфекцию повреждает собственные органы.",
                      "Самая опасная форма, септический шок, развивается за несколько часов.",
                      "Давление, пульс и лактат заметно меняются уже тогда, когда органы отказывают."],
        "an_h": "Аналоги и наше отличие",
        "an": [("qSOFA, NEWS2", "баллы по давлению, дыханию, сознанию", "срабатывают, когда ухудшение уже началось"),
               ("Epic Sepsis Model, TREWS", "машинное обучение по записям в карте",
                "у Epic при внешней проверке AUROC около 0,63"),
               ("Sepsis ImmunoScore (Prenosis)", "анализ крови, одобрен FDA в 2024 году",
                "нужна лаборатория, нет непрерывного наблюдения"),
               ("IntelliSep (Cytovale)", "деформируемость лейкоцитов", "один анализ, без прогноза"),
               ("InSpectra StO₂", "ручной разовый тест с пережатием", "у нас тест автоматический, раз в час")],
        "an_cols": ("Аналог", "Как работает", "Ограничение"),
        "an_note": "<b>SepRx:</b> автоматический повторяющийся тест, прогноз по тренду и анализ иммунного ответа "
                   "в одном приборе.",
        "res2_h": "Виртуальный пациент",
        "res2": ["Время восстановления после пережатия начинает расти задолго до шока.",
                 "Тревога сработала на 19-м часу, шок наступил на 28-м.",
                 "Запас 9 часов, чтобы врачи начали лечение."],
        "next_h": "Выводы и дальнейшие шаги",
        "next_l": "Выводы", "next_r": "Дальше",
        "end_h": "Спасибо за внимание!",
        "end_video": "Видео о проекте", "end_code": "Код проекта на GitHub",
        "end_q": "Готовы ответить на вопросы",
    },
    "kk": {
        "nom": "Номинация: Дебют &nbsp;|&nbsp; Жас тобы: 15-18 жас",
        "who": [("Авторлары", "Меңдіхан Абылайхан, 10-сынып<br>Сырлыбай Алиби, 11-сынып"),
                ("Жетекші", "Ұзақбаев Нұрлыбай, информатика пәнінің мұғалімі"),
                ("Мектеп", "Ақтөбе қ. НЗМ")],
        "prob_more": ["Сепсис: инфекцияға жауап ретінде ағза өз мүшелерін зақымдайды.",
                      "Ең қауіпті түрі, септикалық шок, бірнеше сағатта дамиды.",
                      "Қысым, пульс және лактат ағзалар істен шыға бастағанда ғана айқын өзгереді."],
        "an_h": "Аналогтар және біздің айырмашылық",
        "an": [("qSOFA, NEWS2", "қысым, тыныс, сана бойынша ұпайлар", "нашарлау басталғанда ғана әрекет етеді"),
               ("Epic Sepsis Model, TREWS", "картадағы жазбалар бойынша машиналық оқыту",
                "Epic сыртқы тексеруде AUROC шамамен 0,63"),
               ("Sepsis ImmunoScore (Prenosis)", "қан талдауы, 2024 жылы FDA мақұлдаған",
                "зертхана керек, үздіксіз бақылау жоқ"),
               ("IntelliSep (Cytovale)", "лейкоциттердің деформациялануы", "бір талдау, болжамсыз"),
               ("InSpectra StO₂", "қолмен жасалатын бір реттік қысу сынағы", "бізде сынақ автоматты, сағатына бір рет")],
        "an_cols": ("Аналог", "Қалай жұмыс істейді", "Шектеуі"),
        "an_note": "<b>SepRx:</b> автоматты қайталанатын сынақ, тренд бойынша болжам және иммундық жауапты талдау "
                   "бір құрылғыда.",
        "res2_h": "Виртуалды пациент",
        "res2": ["Қысудан кейін қалпына келу уақыты шоктан көп бұрын өсе бастайды.",
                 "Дабыл 19-сағатта іске қосылды, шок 28-сағатта басталды.",
                 "Дәрігерлер емдеуді бастауы үшін 9 сағат қор бар."],
        "next_h": "Қорытынды және келесі қадамдар",
        "next_l": "Қорытынды", "next_r": "Келесі қадамдар",
        "end_h": "Назарларыңызға рахмет!",
        "end_video": "Жоба туралы видео", "end_code": "Жоба коды GitHub-та",
        "end_q": "Сұрақтарға жауап беруге дайынбыз",
    },
}

CSS = f"""
@page {{ size: {W}px {H}px; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'Segoe UI', sans-serif; color: #1F2937; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.slide {{ width: {W}px; height: {H}px; position: relative; overflow: hidden; background: #F6F8FB;
          page-break-after: always; padding: 56px 72px 64px; display: flex; flex-direction: column; }}
.slide:last-child {{ page-break-after: auto; }}
.top {{ display: flex; align-items: center; gap: 20px; margin-bottom: 34px; }}
.ic {{ width: 64px; height: 64px; border-radius: 50%; background: var(--c); display: flex; align-items: center;
       justify-content: center; flex: none; }}
.ic svg {{ width: 36px; height: 36px; fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round;
           stroke-linejoin: round; }}
h2 {{ font-size: 46px; font-weight: 800; color: var(--c); line-height: 1.1; }}
.logo {{ position: absolute; right: 56px; top: 44px; height: 70px; }}
.foot {{ position: absolute; left: 72px; right: 72px; bottom: 22px; display: flex; justify-content: space-between;
         font-size: 18px; color: #64748B; }}
.body {{ flex: 1; display: flex; gap: 40px; min-height: 0; }}
.col {{ flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 26px; min-width: 0; }}
.card {{ background: #fff; border-radius: 18px; padding: 26px 30px; box-shadow: 0 2px 10px rgba(15,23,42,.07); }}
p, li {{ font-size: 33px; line-height: 1.35; }}
ul.dots {{ list-style: none; display: flex; flex-direction: column; gap: 22px; }}
ul.dots li {{ padding-left: 30px; position: relative; }}
ul.dots li::before {{ content: ""; position: absolute; left: 4px; top: 18px; width: 11px; height: 11px;
                      border-radius: 50%; background: var(--c); }}
.stat {{ display: flex; align-items: center; gap: 26px; }}
.stat b {{ font-size: 88px; font-weight: 800; color: var(--c); line-height: 1; white-space: nowrap; min-width: 210px; }}
.stat span {{ font-size: 30px; line-height: 1.3; }}
ol.steps {{ list-style: none; counter-reset: s; display: flex; flex-direction: column; gap: 24px; font-size: 33px; }}
ol.steps li {{ counter-increment: s; display: flex; gap: 18px; align-items: flex-start; }}
ol.steps li::before {{ content: counter(s); flex: none; width: 46px; height: 46px; border-radius: 50%;
                       background: var(--c); color: #fff; font-weight: 700; font-size: 24px; display: flex;
                       align-items: center; justify-content: center; margin-top: -2px; }}
.fig {{ background: #fff; border-radius: 18px; padding: 18px; display: flex; flex-direction: column;
        align-items: center; justify-content: center; box-shadow: 0 2px 10px rgba(15,23,42,.07); min-height: 0; }}
.fig img {{ max-width: 100%; min-height: 0; flex: 1; object-fit: contain; }}
.cap {{ font-size: 24px; color: #475569; text-align: center; margin-top: 8px; }}
.note {{ background: var(--t); border-radius: 14px; padding: 22px 28px; font-size: 30px; line-height: 1.35; }}
table {{ width: 100%; border-collapse: separate; border-spacing: 0 8px; }}
th {{ text-align: left; font-size: 25px; color: #64748B; font-weight: 600; padding: 0 18px; }}
td {{ background: #fff; font-size: 25px; padding: 12px 18px; line-height: 1.3; }}
td:first-child {{ border-radius: 12px 0 0 12px; font-weight: 700; color: var(--c); width: 31%; }}
td:last-child {{ border-radius: 0 12px 12px 0; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; margin-bottom: 26px; }}
.kpi {{ background: #fff; border-radius: 16px; padding: 20px 24px; box-shadow: 0 2px 10px rgba(15,23,42,.07); }}
.kpi b {{ display: block; font-size: 56px; font-weight: 800; color: var(--c); white-space: nowrap; }}
.kpi span {{ font-size: 25px; line-height: 1.3; color: #334155; }}
.parts {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; }}
.parts .fig img {{ height: 150px; flex: none; }}
.title {{ background: #1F3A63; color: #fff; padding: 56px 80px; }}
.title .logos {{ display: flex; justify-content: space-between; }}
.title .logos div {{ background: #fff; border-radius: 16px; padding: 12px 22px; height: 116px; display: flex;
                     align-items: center; }}
.title .logos img {{ height: 92px; }}
.title h1 {{ font-size: 60px; font-weight: 800; line-height: 1.2; margin: 60px 0 30px; max-width: 1000px; }}
.title .hero {{ position: absolute; right: 60px; top: 230px; width: 440px; }}
.pill {{ display: inline-block; background: #0E8C96; color: #fff; border-radius: 40px; padding: 4px 26px;
         font-weight: 800; font-size: 34px; margin-right: 18px; }}
.title .nom {{ font-size: 28px; color: #CBD5E1; display: flex; align-items: center; }}
.title .who {{ margin-top: auto; display: grid; grid-template-columns: 1.1fr 1.2fr .8fr; gap: 30px;
               border-top: 1px solid rgba(255,255,255,.25); padding-top: 28px; }}
.title .who b {{ display: block; font-size: 20px; color: #94A3B8; font-weight: 600; text-transform: uppercase;
                 letter-spacing: 1px; margin-bottom: 6px; }}
.title .who span {{ font-size: 30px; line-height: 1.35; }}
.end {{ background: #1F3A63; color: #fff; align-items: center; text-align: center; }}
.end h2 {{ color: #fff; font-size: 64px; margin: 30px 0 44px; }}
.links {{ display: flex; gap: 60px; justify-content: center; }}
.links > div {{ background: #fff; color: #1F2937; border-radius: 20px; padding: 26px 34px; display: flex;
                flex-direction: column; align-items: center; gap: 12px; width: 420px; }}
.links img {{ width: 230px; height: 230px; }}
.links b {{ font-size: 28px; }}
.links span {{ font-size: 25px; color: #1F3A63; font-weight: 600; }}
.end .q {{ font-size: 28px; color: #CBD5E1; margin-top: 40px; }}
"""


def icon(name):
    return f'<div class="ic"><svg viewBox="0 0 24 24">{ICONS[name]}</svg></div>'


def slide(tone, ico, title, body, n, foot):
    tint, col = TONES[tone]
    return (f'<section class="slide" style="--c:{col};--t:{tint}">'
            f'<img class="logo" src="{A}/logo_kazrobotics.png">'
            f'<div class="top">{icon(ico)}<h2>{title}</h2></div><div class="body">{body}</div>'
            f'<div class="foot"><span>{foot}</span><span>{n}</span></div></section>')


def dots(items):
    return '<ul class="dots">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def deck(lang, qr_video, qr_git):
    t, s = P[lang], S[lang]
    g = lambda f: f"{A}/gen/{f}"  # noqa: E731
    foot = "KazRoboProject-2026 &nbsp;|&nbsp; SepRx"
    out = []
    who = "".join(f"<div><b>{k}</b><span>{v}</span></div>" for k, v in s["who"])
    out.append(f'<section class="slide title"><div class="logos"><div><img src="{A}/logo_kazrobotics.png"></div>'
               f'<div><img src="{A}/logo_kazroboproject.png"></div></div><h1>{t["title"]}</h1>'
               f'<img class="hero" src="{g("r_patch_base.png")}">'
               f'<div class="nom"><span class="pill">SepRx</span>{s["nom"]}</div><div class="who">{who}</div>'
               f'</section>')
    stats = "".join(f'<div class="card stat"><b>{v}</b><span>{x}</span></div>' for v, x in (t["stat1"], t["stat2"]))
    pages = [
        ("rose", "alert", t["problem_h"],
         f'<div class="col"><div class="card">{dots(s["prob_more"])}</div></div>'
         f'<div class="col" style="justify-content:center">{stats}</div>'),
        ("rose", "list", s["an_h"],
         '<div class="col"><table><tr>' + "".join(f"<th>{c}</th>" for c in s["an_cols"]) + "</tr>"
         + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in s["an"])
         + f'</table><div class="note">{s["an_note"]}</div></div>'),
        ("amber", "target", t["goal_h"],
         f'<div class="col"><div class="card"><p>{t["goal"]}</p></div>'
         f'<div class="card"><ol class="steps">' + "".join(f"<li>{x}</li>" for x in t["tasks"]) + "</ol></div></div>"
         f'<div class="col" style="flex:.8"><div class="card"><p style="font-weight:700;margin-bottom:14px">'
         f'{t["nov_h"]}</p>{dots(t["nov"])}</div></div>'),
        ("violet", "flow", t["prin_h"],
         '<div class="col" style="flex:.9"><ol class="steps">' + "".join(f"<li><p>{x}</p></li>" for x in t["steps"])
         + f'</ol></div><div class="col"><div class="fig" style="flex:1"><img src="{g(f"cycle_{lang}.svg")}">'
         f'<div class="cap">{t["cycle_cap"]}</div></div></div>'),
        ("blue", "box", t["proto_h"],
         f'<div class="col" style="flex:1.1"><div class="fig" style="flex:1"><img src="{g("r_bench_box_base.png")}">'
         f'<div class="cap">{t["proto_main"]}</div></div></div><div class="col"><div class="parts">'
         + "".join(f'<div class="fig"><img src="{g(f)}"><div class="cap">{n}</div></div>'
                   for f, n in zip(("r_optode_holder.png", "r_patch_base.png", "r_cartridge.png"), t["proto_parts"]))
         + f'</div><div class="note">{t["proto_note"]}</div></div>'),
        ("teal", "cpu", t["tech_h"],
         f'<div class="col"><div class="card">{dots(t["tech"])}</div></div>'
         f'<div class="col" style="flex:.8;justify-content:center"><div class="note">{t["safety"]}</div>'
         f'<div class="card"><p>{t["tech_cost"]}</p></div></div>'),
        ("blue", "chart", t["res_h"],
         '<div class="col"><div class="kpis" style="margin:0">'
         + "".join(f'<div class="kpi"><b>{v}</b><span>{x}</span></div>' for v, x in t["kpi"])
         + f'</div><div class="fig" style="flex:1"><img src="{g(f"sbp_{lang}.svg")}">'
         f'<div class="cap">{t["sbp_cap"]}</div></div></div>'),
        ("blue", "heart", s["res2_h"],
         f'<div class="col" style="flex:1.4"><div class="fig" style="flex:1"><img src="{g(f"vp_{lang}.svg")}">'
         f'<div class="cap">{t["vp_cap"]}</div></div></div>'
         f'<div class="col" style="justify-content:center"><div class="card">{dots(s["res2"])}</div></div>'),
        ("green", "trend", s["next_h"],
         f'<div class="col" style="flex:1.4"><div class="card"><p style="font-weight:700;margin-bottom:14px">'
         f'{s["next_l"]}</p>{dots(t["con"])}</div></div><div class="col"><div class="card">'
         f'<p style="font-weight:700;margin-bottom:14px">{s["next_r"]}</p>{dots(t["pers"])}</div></div>'),
    ]
    for i, (tone, ico, title, body) in enumerate(pages, start=2):
        out.append(slide(tone, ico, title, body, i, foot))
    out.append(f'<section class="slide end"><img src="{A}/logo_kazrobotics.png" style="height:90px;background:#fff;'
               f'border-radius:14px;padding:8px 18px"><h2>{s["end_h"]}</h2><div class="links">'
               f'<div><img src="{qr_video}"><b>{s["end_video"]}</b><span>{VIDEO.replace("https://", "")}</span></div>'
               f'<div><img src="{qr_git}"><b>{s["end_code"]}</b><span>{GITHUB.replace("https://", "")}</span></div>'
               f'</div><div class="q">{s["end_q"]}</div></section>')
    return out


def qr(url, name):
    import qrcode
    import qrcode.image.svg

    path = POSTER / "assets" / "gen" / name
    qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=1).save(str(path))
    return f"{A}/gen/{name}"


def html_doc(lang, sections):
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>SepRx</title>'
            f"<style>{CSS}</style></head><body>{''.join(sections)}</body></html>")


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "png").mkdir(exist_ok=True)
    make_qr(VIDEO)
    qv, qg = f"{A}/gen/qr_video.svg", qr(GITHUB, "qr_github.svg")
    common = [str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files",
              "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000"]
    for lang in P:
        sections = deck(lang, qv, qg)
        src = HERE / f"slides_{lang}.html"
        src.write_text(html_doc(lang, sections), encoding="utf-8")
        pdf = OUT / f"SepRx_slides_{lang}.pdf"
        subprocess.run(common + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()], check=True,
                       capture_output=True)
        for i, sec in enumerate(sections, start=1):
            one = HERE / f"_one_{lang}.html"
            one.write_text(html_doc(lang, [sec]), encoding="utf-8")
            png = OUT / "png" / f"{lang}_{i:02d}.png"
            subprocess.run(common + ["--hide-scrollbars", f"--window-size={W},{H}", f"--screenshot={png}",
                                     one.as_uri()], check=True, capture_output=True)
            one.unlink()
        print(pdf.name, pdf.stat().st_size, len(sections))


if __name__ == "__main__":
    main()
