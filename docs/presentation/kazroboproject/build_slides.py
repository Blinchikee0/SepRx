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
from build_poster import EDGE, T as P, VIDEO, make_qr  # noqa: E402

OUT = HERE / "out"
GITHUB = "https://github.com/Blinchikee0/SepRx"
A = "../../poster/kazroboproject/assets"
W, H = 1600, 900

S = {
    "ru": {
        "sub": "Инженерный проект команды НИШ г. Актобе",
        "nom": "Номинация «Дебют», 15-18 лет",
        "who": [("Авторы", "Меңдіхан Абылайхан, 10 класс<br>Сырлыбай Алиби, 11 класс"),
                ("Руководитель", "Ұзақбаев Нұрлыбай,<br>учитель информатики")],
        "prob": "Сепсис: организм в ответ на инфекцию повреждает собственные органы. Септический шок развивается "
                "за несколько часов, а давление, пульс и лактат заметно меняются, когда органы уже отказывают.",
        "an_h": "Аналоги и чем мы отличаемся",
        "an": [("qSOFA, NEWS2", "баллы по давлению, дыханию, сознанию", "срабатывают, когда ухудшение уже началось"),
               ("Epic Sepsis Model, TREWS", "машинное обучение по записям в карте",
                "у Epic при внешней проверке AUROC около 0,63"),
               ("Sepsis ImmunoScore", "анализ крови, одобрен FDA в 2024 году",
                "нужна лаборатория, нет непрерывного наблюдения"),
               ("IntelliSep", "деформируемость лейкоцитов", "один анализ, без прогноза"),
               ("InSpectra StO₂", "ручной разовый тест с пережатием", "тест делают вручную и один раз")],
        "an_cols": ("Аналог", "Как работает", "Ограничение"),
        "an_us": ("SepRx", "автоматический тест раз в час, прогноз по тренду, анализ иммунного ответа"),
        "parts_h": "Детали прибора",
        "parts": ["корпус стенда", "крышка корпуса", "держатель оптики", "камера манжеты",
                  "основание пластыря", "крышка пластыря", "картридж ImmunoChip", "считыватель картриджа"],
        "parts_note": "Все детали спроектированы нами в коде и готовы к печати на 3D-принтере.",
        "res2_h": "Виртуальный пациент",
        "res2": ["Время восстановления после пережатия растёт задолго до шока.",
                 "Тревога сработала на 19-м часу, шок наступил на 28-м.",
                 "У врачей есть 9 часов, чтобы начать лечение."],
        "next_h": "Выводы и дальнейшие шаги",
        "next_l": "Выводы", "next_r": "Дальше",
        "end_h": "Спасибо за внимание!",
        "end_video": "Видео о проекте", "end_code": "Код и документация",
        "end_q": "Готовы ответить на вопросы",
        "comp_h": ("Компонент", "Зачем"),
        "comp": [("ESP32-S3", "управление, цикл 100 Гц"), ("ADS1256 + 2 × OPT101", "оптика, 24 бит"),
                 ("светодиоды 760 и 850 нм", "кислород в мышце"), ("MPRLS, XGZP6847A", "давление в манжете"),
                 ("насос и клапан", "накачка и сброс"), ("TLC555 + LM393", "защита без программы")],
    },
    "kk": {
        "sub": "Ақтөбе қ. НЗМ командасының инженерлік жобасы",
        "nom": "«Дебют» номинациясы, 15-18 жас",
        "who": [("Авторлары", "Меңдіхан Абылайхан, 10&#8209;сынып<br>Сырлыбай Алиби, 11&#8209;сынып"),
                ("Жетекші", "Ұзақбаев Нұрлыбай,<br>информатика пәнінің мұғалімі")],
        "prob": "Сепсис: инфекцияға жауап ретінде ағза өз мүшелерін зақымдайды. Септикалық шок бірнеше сағатта "
                "дамиды, ал қысым, пульс және лактат ағзалар істен шыға бастағанда ғана айқын өзгереді.",
        "an_h": "Аналогтар және біздің айырмашылық",
        "an": [("qSOFA, NEWS2", "қысым, тыныс, сана бойынша ұпайлар", "нашарлау басталғанда ғана әрекет етеді"),
               ("Epic Sepsis Model, TREWS", "картадағы жазбалар бойынша машиналық оқыту",
                "Epic сыртқы тексеруде AUROC шамамен 0,63"),
               ("Sepsis ImmunoScore", "қан талдауы, 2024 жылы FDA мақұлдаған",
                "зертхана керек, үздіксіз бақылау жоқ"),
               ("IntelliSep", "лейкоциттердің деформациялануы", "бір талдау, болжамсыз"),
               ("InSpectra StO₂", "қолмен жасалатын қысу сынағы", "сынақ қолмен және бір рет жасалады")],
        "an_cols": ("Аналог", "Қалай жұмыс істейді", "Шектеуі"),
        "an_us": ("SepRx", "сағатына бір рет автоматты сынақ, тренд бойынша болжам, иммундық жауапты талдау"),
        "parts_h": "Құрылғы бөлшектері",
        "parts": ["стенд корпусы", "корпус қақпағы", "оптика ұстағышы", "манжета камерасы",
                  "пластырь негізі", "пластырь қақпағы", "ImmunoChip картриджі", "картридж оқу құрылғысы"],
        "parts_note": "Барлық бөлшекті өзіміз кодпен жобаладық, олар 3D-принтерде басуға дайын.",
        "res2_h": "Виртуалды пациент",
        "res2": ["Қысудан кейін қалпына келу уақыты шоктан көп бұрын өседі.",
                 "Дабыл 19-сағатта іске қосылды, шок 28-сағатта басталды.",
                 "Дәрігерлерде емдеуді бастауға 9 сағат бар."],
        "next_h": "Қорытынды және келесі қадамдар",
        "next_l": "Қорытынды", "next_r": "Келесі қадамдар",
        "end_h": "Назарларыңызға рахмет!",
        "end_video": "Жоба туралы видео", "end_code": "Код және құжаттама",
        "end_q": "Сұрақтарға жауап беруге дайынбыз",
        "comp_h": ("Компонент", "Не үшін"),
        "comp": [("ESP32-S3", "басқару, 100 Гц цикл"), ("ADS1256 + 2 × OPT101", "оптика, 24 бит"),
                 ("760 және 850 нм диодтар", "бұлшықеттегі оттегі"), ("MPRLS, XGZP6847A", "манжетадағы қысым"),
                 ("сорғы және клапан", "үрлеу және босату"), ("TLC555 + LM393", "бағдарламасыз қорғаныс")],
    },
}

NAVY, TEAL, ROSE = "#14213D", "#0E8C96", "#C2415D"
PW = 540
CSS = f"""
@page {{ size: {W}px {H}px; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'Segoe UI', sans-serif; color: #1F2937; -webkit-print-color-adjust: exact;
        print-color-adjust: exact; }}
.slide {{ width: {W}px; height: {H}px; position: relative; overflow: hidden; background: #fff;
          page-break-after: always; padding: 70px 90px 90px; display: flex; flex-direction: column; }}
.slide:last-child {{ page-break-after: auto; }}
h2 {{ font-size: 50px; font-weight: 700; color: {NAVY}; line-height: 1.1; margin-bottom: 44px;
      letter-spacing: -.5px; }}
.foot {{ position: absolute; left: var(--fl, 90px); right: var(--fr, 90px); bottom: 30px; display: flex; align-items: center;
         gap: 16px; font-size: 18px; color: #94A3B8; }}
.foot img {{ height: 36px; }}
.foot .n {{ margin-left: auto; font-weight: 600; color: #64748B; }}
.row {{ flex: 1; display: flex; gap: 70px; min-height: 0; }}
.col {{ flex: 1; display: flex; flex-direction: column; justify-content: center; min-width: 0; }}
p, li {{ font-size: 31px; line-height: 1.4; }}
.lead {{ font-size: 36px; line-height: 1.4; color: #111827; }}
.muted {{ color: #64748B; }}
.lines {{ list-style: none; }}
.lines li {{ padding: 18px 0; border-top: 1px solid #E5E7EB; }}
.lines li:last-child {{ border-bottom: 1px solid #E5E7EB; }}
.lines b {{ color: {NAVY}; }}
.num {{ list-style: none; counter-reset: n; }}
.num li {{ counter-increment: n; display: flex; gap: 26px; padding: 15px 0; border-top: 1px solid #E5E7EB; }}
.num li:last-child {{ border-bottom: 1px solid #E5E7EB; }}
.num li::before {{ content: counter(n, decimal-leading-zero); color: {TEAL}; font-weight: 700; width: 46px;
                   flex: none; }}
.big {{ font-size: 150px; font-weight: 700; color: {ROSE}; line-height: 1; letter-spacing: -3px; }}
.bigcap {{ font-size: 28px; line-height: 1.35; color: #374151; margin-top: 14px; max-width: 520px; }}
.fig {{ display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 0; }}
.fig img {{ max-width: 100%; min-height: 0; flex: 1; object-fit: contain; }}
.cap {{ font-size: 22px; color: #64748B; margin-top: 10px; text-align: center; }}
.panel {{ background: #F1F4F7; }}
.photo {{ position: absolute; top: 0; width: {PW}px; height: {H}px; }}
.photo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.photo span {{ position: absolute; left: 14px; bottom: 12px; font-size: 13px; color: #fff;
               background: rgba(15,23,42,.55); padding: 3px 8px; border-radius: 4px; }}
.pair {{ display: flex; gap: 60px; margin-top: 70px; }}
.pair .big {{ font-size: 130px; }}
.grid2 {{ display: grid; grid-template-columns: 1fr 1fr; column-gap: 40px; }}
.grid2 li:nth-last-child(2) {{ border-bottom: 1px solid #E5E7EB; }}
.tight li {{ padding: 8px 0; font-size: 26px; line-height: 1.32; }}
table {{ width: 100%; border-collapse: collapse; }}
th {{ text-align: left; font-size: 22px; color: #64748B; font-weight: 600; padding: 0 20px 12px 0;
      border-bottom: 2px solid {NAVY}; }}
td {{ font-size: 26px; padding: 15px 20px 15px 0; border-bottom: 1px solid #E5E7EB; line-height: 1.3;
      vertical-align: top; }}
td:first-child {{ font-weight: 700; color: {NAVY}; width: 30%; }}
table.comp td:first-child {{ width: 52%; }}
tr.us td {{ background: #E7F4F5; color: #0B5F66; font-weight: 600; border-bottom: none; }}
tr.us td:first-child {{ padding-left: 16px; color: {TEAL}; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); margin-bottom: 30px; }}
.kpi {{ padding: 0 28px; border-left: 1px solid #E5E7EB; }}
.kpi:first-child {{ padding-left: 0; border-left: none; }}
.kpi b {{ display: block; font-size: 58px; font-weight: 700; color: {TEAL}; white-space: nowrap;
          letter-spacing: -1px; }}
.kpi span {{ font-size: 23px; line-height: 1.3; color: #4B5563; }}
.grid {{ display: grid; grid-template-columns: repeat(4, 1fr); grid-template-rows: 1fr 1fr; gap: 10px 30px;
         flex: 1; min-height: 0; }}
.grid .fig img {{ max-height: 210px; }}
.grid .cap {{ color: #374151; font-size: 23px; }}
.title {{ padding: 0; flex-direction: row; }}
.title .l {{ flex: 1.25; padding: 70px 80px 60px 90px; display: flex; flex-direction: column; }}
.title .r {{ flex: 1; position: relative; }}
.title .logos {{ display: flex; gap: 34px; align-items: center; }}
.title .logos img {{ height: 84px; }}
.title h1 {{ font-size: 50px; font-weight: 700; color: {NAVY}; line-height: 1.18; margin: 70px 0 26px;
             letter-spacing: -.5px; }}
.title .brand {{ font-size: 30px; color: {TEAL}; font-weight: 700; }}
.title .brand span {{ color: #64748B; font-weight: 400; }}
.title .who {{ margin-top: auto; display: flex; gap: 50px; }}
.title .who div:first-child {{ white-space: nowrap; }}
.title .who b {{ display: block; font-size: 19px; color: #94A3B8; font-weight: 600; text-transform: uppercase;
                 letter-spacing: 1.5px; margin-bottom: 8px; }}
.title .who span {{ font-size: 26px; line-height: 1.4; }}
.title .r img {{ position: absolute; }}
.end {{ background: {NAVY}; color: #fff; align-items: center; justify-content: center; text-align: center; }}
.end h2 {{ color: #fff; font-size: 64px; margin-bottom: 60px; }}
.links {{ display: flex; gap: 90px; justify-content: center; }}
.links > div {{ display: flex; flex-direction: column; align-items: center; gap: 14px; }}
.links img {{ width: 250px; height: 250px; background: #fff; padding: 14px; border-radius: 10px; }}
.links b {{ font-size: 28px; font-weight: 600; }}
.links span {{ font-size: 24px; color: #9FD8DD; }}
.end .q {{ font-size: 28px; color: #CBD5E1; margin-top: 56px; }}
"""


def g(f):
    return f"{A}/gen/{f}"


PHOTOS = {  # file, credit as the licence asks
    "icu": ("icu.jpg", "BBD Editor / Wikimedia Commons, CC BY-SA 4.0"),
    "bp": ("bp_cuff.jpg", "Víctor Santa María / Wikimedia Commons, CC BY 2.0"),
    "board": ("breadboard.jpg", "RetroEditor / Wikimedia Commons, CC BY-SA 4.0"),
    "printer": ("printer.jpg", "Leonhard Lenz / Wikimedia Commons, CC BY-SA 4.0"),
}


def slide(title, body, n, lang, photo=None):
    foot = "KazRoboProject-2026 &nbsp;·&nbsp; SepRx"
    style, ph = "", ""
    if photo:
        key, side, pos = photo
        f, credit = PHOTOS[key]
        style = f"padding-{side}:{PW + 70}px;--fl:{PW + 70 if side == 'left' else 90}px;" \
                f"--fr:{PW + 70 if side == 'right' else 90}px"
        ph = (f'<div class="photo" style="{side}:0"><img src="photos/{f}" style="object-position:{pos}">'
              f'<span>Photo: {credit}</span></div>')
    return (f'<section class="slide" style="{style}">{ph}<h2>{title}</h2>{body}'
            f'<div class="foot"><img src="{A}/logo_kazrobotics.png"><span>{foot}</span>'
            f'<span class="n">{n}</span></div></section>')


def lines(items):
    return '<ul class="lines">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def num(items, cls=""):
    return f'<ol class="num {cls}">' + "".join(f"<li><span>{x}</span></li>" for x in items) + "</ol>"


def deck(lang, qr_video, qr_git):
    t, s = P[lang], S[lang]
    out = []
    who = "".join(f"<div><b>{k}</b><span>{v}</span></div>" for k, v in s["who"])
    out.append(
        f'<section class="slide title"><div class="l"><div class="logos"><img src="{A}/logo_kazrobotics.png">'
        f'<img src="{A}/logo_kazroboproject.png"></div><h1>{t["title"]}</h1>'
        f'<div class="brand">SepRx <span>&nbsp;|&nbsp; {s["nom"]}</span></div><div class="who">{who}</div></div>'
        f'<div class="r panel">'
        f'<img src="{g("r_patch_lid.png")}" style="width:470px;left:90px;top:90px">'
        f'<img src="{g("r_patch_base.png")}" style="width:520px;left:60px;top:330px">'
        f'<img src="{g("r_cartridge.png")}" style="width:300px;left:320px;top:640px">'
        f'</div></section>')
    pages = [
        (t["problem_h"],
         f'<p class="lead" style="font-size:33px">{s["prob"]}</p><div class="pair">'
         f'<div><div class="big">{t["stat1"][0]}</div><div class="bigcap">{t["stat1"][1]}</div></div>'
         f'<div><div class="big">{t["stat2"][0]}</div><div class="bigcap">{t["stat2"][1]}</div></div></div>',
         ("icu", "right", "30% center")),
        (s["an_h"],
         '<table><tr>' + "".join(f"<th>{c}</th>" for c in s["an_cols"]) + "</tr>"
         + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in s["an"])
         + f'<tr class="us"><td>{s["an_us"][0]}</td><td colspan="2">{s["an_us"][1]}</td></tr></table>'),
        (t["goal_h"],
         f'<p class="lead" style="margin-bottom:34px">{t["goal"]}</p>{num(t["tasks"])}',
         ("bp", "left", "62% center")),
        (t["prin_h"],
         f'<div class="row"><div class="col fig" style="flex:1.15"><img src="{g(f"cycle_{lang}.svg")}">'
         f'<div class="cap">{t["cycle_cap"]}</div></div><div class="col">{num(t["steps"])}</div></div>'),
        (s["parts_h"],
         '<div class="grid">' + "".join(
             f'<div class="fig"><img src="{g(f"r_{f}.png")}"><div class="cap">{c}</div></div>'
             for f, c in zip(("bench_box_base", "bench_box_lid", "optode_holder", "cuff_bladder", "patch_base",
                              "patch_lid", "cartridge", "reader_dock"), s["parts"]))
         + f'</div><p class="muted" style="font-size:25px;margin-top:14px">{s["parts_note"]}</p>'),
        (t["tech_h"],
         f'<div class="row"><div class="col"><table class="comp"><tr><th>{s["comp_h"][0]}</th><th>{s["comp_h"][1]}</th></tr>'
         + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in s["comp"])
         + f'</table><p style="font-size:27px;margin-top:30px">{t["safety"]}</p></div></div>',
         ("board", "right", "center")),
        (t["res_h"],
         '<div class="kpis">' + "".join(f'<div class="kpi"><b>{v}</b><span>{x}</span></div>' for v, x in t["kpi"])
         + f'</div><div class="fig" style="flex:1"><img src="{g(f"sbp_{lang}.svg")}">'
         f'<div class="cap">{t["sbp_cap"]}</div></div>'),
        (s["res2_h"],
         f'<div class="row"><div class="col fig" style="flex:1.4"><img src="{g(f"vp_{lang}.svg")}">'
         f'<div class="cap">{t["vp_cap"]}</div></div><div class="col">{lines(s["res2"])}</div></div>'),
        (s["next_h"],
         f'<p class="muted" style="font-size:23px;margin-bottom:6px">{s["next_l"]}</p>'
         f'<div class="tight">{lines(t["con"])}</div>'
         f'<p class="muted" style="font-size:23px;margin:18px 0 4px">{s["next_r"]}</p>'
         + num(t["pers"], "tight grid2"),
         ("printer", "left", "center")),
    ]
    for i, (title, body, *ph) in enumerate(pages, start=2):
        out.append(slide(title, body, i, lang, ph[0] if ph else None))
    out.append(f'<section class="slide end"><h2>{s["end_h"]}</h2><div class="links">'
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
