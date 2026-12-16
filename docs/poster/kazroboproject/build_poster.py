"""KazRoboProject-2026 poster (A1 portrait) in Russian and Kazakh, rendered to PDF with Microsoft Edge.

Run make_assets.py first, then from the repository root:
    python docs/poster/kazroboproject/build_poster.py [--video URL] [--email ADDRESS]
The QR card links to the project video; pass --video to change the link.
"""
from __future__ import annotations

import argparse
import html
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE / "assets"
GEN = ASSETS / "gen"
OUT = HERE / "out"
EDGE = next((p for p in [pathlib.Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
                          *sorted(pathlib.Path("C:/Program Files (x86)/Microsoft/Edge/Application").glob("*/msedge.exe")),
                          pathlib.Path("C:/Program Files/Google/Chrome/Application/chrome.exe")] if p.exists()), None)

ICONS = {
    "alert": '<path d="M12 3 2 21h20L12 3z"/><path d="M12 10v5"/><circle cx="12" cy="18" r=".7"/>',
    "box": '<path d="M12 2 3 7v10l9 5 9-5V7l-9-5z"/><path d="m3 7 9 5 9-5"/><path d="M12 12v10"/>',
    "bulb": '<path d="M9 18h6"/><path d="M10 21h4"/>'
            '<path d="M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "flow": '<rect x="3" y="3" width="7" height="6" rx="1"/><rect x="14" y="15" width="7" height="6" rx="1"/>'
            '<path d="M6.5 9v4a2 2 0 0 0 2 2H14"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/>'
           '<path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "chart": '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>',
    "heart": '<path d="M12 20s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9z"/>'
             '<path d="M3 12h4l2-3 3 6 2-3h7"/>',
    "list": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m8 9 2 2 4-4"/><path d="M8 16h8"/>',
    "trend": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "qr": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/>'
          '<rect x="3" y="14" width="7" height="7"/><path d="M14 14h3v3h-3zM21 14v.01M14 21h.01M17 21h4v-3"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "check": '<path d="m5 12 5 5 9-10"/>',
}

TONES = {  # card tint, title colour
    "rose": ("#FDF0F2", "#B4314F"), "blue": ("#EEF4FC", "#1F5592"), "green": ("#ECF7F0", "#1C7A4B"),
    "amber": ("#FEF6E4", "#94600F"), "violet": ("#F2F0FC", "#4F3FA6"), "teal": ("#E8F6F7", "#0B6E76"),
}

T = {
    "ru": {
        "lang": "ru",
        "title": "Ранний прогноз септического шока и определение иммунного эндотипа с помощью активного "
                 "мониторинга устойчивости",
        "meta": "<span class=\"pill\">SepRx</span> &nbsp;|&nbsp; Номинация: Дебют &nbsp;|&nbsp; Возрастная группа: 15-18 лет",
        "authors": "<b>Авторы:</b> Меңдіхан Абылайхан, Сырлыбай Алиби &nbsp;|&nbsp; НИШ г. Актобе &nbsp;|&nbsp; "
                   "<b>Руководитель:</b> Ұзақбаев Нұрлыбай",
        "problem_h": "Проблема и актуальность",
        "problem": ["Септический шок развивается за часы, а давление и пульс меняются, когда органы уже "
                    "отказывают."],
        "stat1": ("7,6%", "выживаемости теряется за каждый час задержки антибиотиков"),
        "stat2": ("0,52", "AUROC обычных записей реанимации (40 336 пребываний): почти угадывание"),
        "proto_h": "Прототип",
        "proto_main": "корпус стенда 130&nbsp;×&nbsp;90&nbsp;×&nbsp;50&nbsp;мм",
        "proto_parts": ["держатель оптики", "носимый пластырь", "картридж ImmunoChip"],
        "proto_note": "3D-модели деталей готовы к печати, стенд собирается после закупки.",
        "nov_h": "Новизна",
        "nov": ["Прибор сам раз в час даёт организму безопасный толчок и измеряет, как быстро он "
                "восстанавливается.",
                "Следим за трендом скорости восстановления, а не за разовым показателем.",
                "После тревоги картридж по капле крови определяет тип иммунного ответа."],
        "goal_h": "Цель и задачи",
        "goal": "<b>Цель:</b> прототип, который раз в час делает безопасный тест и заранее предупреждает о "
                "шоке.",
        "tasks": ["требования безопасности", "схемы и 3D-детали", "прошивка и проверка отказов",
                  "программа прогноза и тревоги", "закупка и испытания стенда"],
        "prin_h": "Принцип работы",
        "steps": ["Манжета пережимает предплечье на 60&nbsp;с",
                  "Свет 760 и 850 нм измеряет кислород в мышце",
                  "Программа находит скорость восстановления k<sub>rec</sub>",
                  "k<sub>rec</sub> падает от теста к тесту: тревога",
                  "ImmunoChip определяет тип иммунного ответа"],
        "cycle_cap": "Один цикл измерения длится 4 минуты (схема)",
        "safety": "<b>Защита в 3 уровня:</b> программа 240, компаратор 250, клапан 300&nbsp;мм&nbsp;рт.&nbsp;ст. Без питания "
                  "манжета сдувается сама.",
        "tech_h": "Техническое решение",
        "tech": ["<b>ESP32-S3</b>: управление, цикл 100 Гц", "<b>ADS1256</b> 24 бит и 2 × <b>OPT101</b>",
                 "светодиоды <b>760 и 850 нм</b>", "датчики давления <b>MPRLS</b> и <b>XGZP6847A</b>",
                 "насос и нормально открытый клапан", "<b>TLC555 + LM393</b>: защита без программы"],
        "tech_cost": "Стенд: 885 юаней по списку из 32 позиций",
        "res_h": "Результаты испытаний",
        "kpi": [("8 / 8", "сценариев отказа пройдено на симуляторе"), ("85 / 85", "автотестов программы"),
                ("9,5-13,5 ч", "опережение тревоги на виртуальных пациентах"),
                ("0 из 30", "ложных тревог у стабильных пациентов")],
        "sbp_cap": "Прибор сам находит САД: ошибка не больше 4,1&nbsp;мм&nbsp;рт.&nbsp;ст.",
        "vp_cap": "Виртуальный пациент: время восстановления растёт, тревога до шока",
        "sig_h": "Практическая значимость",
        "sig": ["<b>Где:</b> реанимации, приёмные отделения", "<b>Кому:</b> врачам и медсёстрам",
                "<b>Польза:</b> тревога на часы раньше", "<b>Стенд:</b> 885 юаней"],
        "con_h": "Выводы",
        "con": ["Обычные записи не видят замедления перед шоком: организм нужно проверять активно.",
                "Прошивка прошла 8 сценариев отказа: при любой неисправности манжета сдувается.",
                "На виртуальных пациентах тревога приходит в среднем за 9,5-13,5&nbsp;ч&nbsp;до шока.",
                "Готов комплект для сборки стенда: детали, схемы, прошивка, программа, закупка."],
        "pers_h": "Перспективы развития",
        "pers": ["сборка и испытания стенда", "носимый пластырь на 7 дней", "картридж ImmunoChip",
                 "разрешение этической комиссии"],
        "qr_h": "QR-код",
        "qr_text": "Видео о проекте",
        "qr_empty": "место для QR-кода<br>видео на YouTube",
        "cont_h": "Контакты",
        "cont": ["НИШ г. Актобе", "Руководитель: Ұзақбаев Нұрлыбай, учитель информатики",
                 "Авторы: ученики 10 и 11 классов"],
        "foot": "KazRoboProject-2026 &nbsp;|&nbsp; Федерация KazRobotics &nbsp;|&nbsp; SepRx",
    },
    "kk": {
        "lang": "kk",
        "title": "Белсенді тұрақтылық мониторингі арқылы септикалық шокты ерте болжау және иммундық эндотипті "
                 "анықтау",
        "meta": "<span class=\"pill\">SepRx</span> &nbsp;|&nbsp; Номинация: Дебют &nbsp;|&nbsp; Жас тобы: 15-18 жас",
        "authors": "<b>Авторлары:</b> Меңдіхан Абылайхан, Сырлыбай Алиби &nbsp;|&nbsp; Ақтөбе қ. НЗМ "
                   "&nbsp;|&nbsp; <b>Жетекші:</b> Ұзақбаев Нұрлыбай",
        "problem_h": "Мәселе және өзектілігі",
        "problem": ["Септикалық шок бірнеше сағатта дамиды, ал қысым мен пульс ағзалар істен шыққанда ғана "
                    "өзгереді."],
        "stat1": ("7,6%", "антибиотикті әр сағат кешіктіргенде тірі қалу мүмкіндігі азаяды"),
        "stat2": ("0,52", "реанимацияның кәдімгі жазбаларының AUROC мәні (40 336 жағдай): кездейсоқпен шамалас"),
        "proto_h": "Прототип",
        "proto_main": "стенд корпусы 130&nbsp;×&nbsp;90&nbsp;×&nbsp;50&nbsp;мм",
        "proto_parts": ["оптика ұстағышы", "тағылатын пластырь", "ImmunoChip картриджі"],
        "proto_note": "Бөлшектердің 3D-модельдері басуға дайын, стенд сатып алғаннан кейін жиналады.",
        "nov_h": "Жаңалығы",
        "nov": ["Құрылғы сағатына бір рет ағзаға қауіпсіз әсер беріп, оның қаншалықты тез қалпына келетінін "
                "өлшейді.",
                "Бір реттік көрсеткішті емес, қалпына келу жылдамдығының трендін бақылаймыз.",
                "Дабылдан кейін картридж бір тамшы қан арқылы иммундық жауаптың түрін анықтайды."],
        "goal_h": "Мақсаты мен міндеттері",
        "goal": "<b>Мақсаты:</b> сағатына бір рет қауіпсіз сынақ жасап, шок туралы алдын ала ескертетін "
                "прототип.",
        "tasks": ["қауіпсіздік талаптары", "сызбалар мен 3D-бөлшектер", "микробағдарлама, ақау сынағы",
                  "болжау және дабыл бағдарламасы", "сатып алу және стендті сынау"],
        "prin_h": "Жұмыс принципі",
        "steps": ["Манжета білекті 60&nbsp;с қысады",
                  "760 және 850 нм жарық бұлшықеттегі оттегіні өлшейді",
                  "Бағдарлама қалпына келу жылдамдығын k<sub>rec</sub> табады",
                  "k<sub>rec</sub> сынақтан сынаққа төмендесе: дабыл",
                  "ImmunoChip иммундық жауаптың түрін анықтайды"],
        "cycle_cap": "Бір өлшеу циклі 4 минутқа созылады (сызба)",
        "safety": "<b>Қорғаныстың 3 деңгейі:</b> бағдарлама 240, компаратор 250, клапан 300&nbsp;мм&nbsp;сын.&nbsp;бағ. Қуат "
                  "жоғалса, манжета өзі босайды.",
        "tech_h": "Техникалық шешім",
        "tech": ["<b>ESP32-S3</b>: басқару, 100 Гц цикл", "<b>ADS1256</b> 24 бит және 2 × <b>OPT101</b>",
                 "<b>760 және 850 нм</b> жарық диодтары", "<b>MPRLS</b> және <b>XGZP6847A</b> қысым датчиктері",
                 "сорғы және қалыпты ашық клапан", "<b>TLC555 + LM393</b>: бағдарламасыз қорғаныс"],
        "tech_cost": "Стенд: 32 позициялық тізім бойынша 885 юань",
        "res_h": "Сынақ нәтижелері",
        "kpi": [("8 / 8", "ақау сценарийі симуляторда өтті"), ("85 / 85", "бағдарлама автотесті"),
                ("9,5-13,5 сағ", "виртуалды пациенттерде дабыл ертерек"),
                ("30-дан 0", "тұрақты пациенттерде жалған дабыл")],
        "sbp_cap": "Құрылғы САҚ-ты өзі табады: қате 4,1&nbsp;мм&nbsp;сын.&nbsp;бағ.-нан аспайды",
        "vp_cap": "Виртуалды пациент: қалпына келу уақыты артады, дабыл шоктан бұрын",
        "sig_h": "Практикалық маңызы",
        "sig": ["<b>Қайда:</b> реанимация, қабылдау бөлімі", "<b>Кімге:</b> дәрігер мен мейірбикеге",
                "<b>Пайдасы:</b> дабыл сағаттар бұрын", "<b>Стенд:</b> 885 юань"],
        "con_h": "Қорытынды",
        "con": ["Кәдімгі жазбалар шок алдындағы баяулауды көрмейді: ағзаны белсенді тексеру керек.",
                "Микробағдарлама 8 ақау сценарийінен өтті: кез келген ақауда манжета босайды.",
                "Виртуалды пациенттерде дабыл шоктан орта есеппен 9,5-13,5&nbsp;сағат бұрын келеді.",
                "Стенд жинауға жиынтық дайын: бөлшектер, сызбалар, микробағдарлама, бағдарлама."],
        "pers_h": "Даму болашағы",
        "pers": ["стендті жинау және сынау", "7 күндік тағылатын пластырь", "ImmunoChip картриджі",
                 "этика комиссиясының рұқсаты"],
        "qr_h": "QR-код",
        "qr_text": "Жоба туралы видео",
        "qr_empty": "QR-кодқа арналған орын<br>YouTube-тағы видео",
        "cont_h": "Байланыс",
        "cont": ["Ақтөбе қ. НЗМ", "Жетекші: Ұзақбаев Нұрлыбай, информатика пәнінің мұғалімі",
                 "Авторлары: 10 және 11-сынып оқушылары"],
        "foot": "KazRoboProject-2026 &nbsp;|&nbsp; KazRobotics федерациясы &nbsp;|&nbsp; SepRx",
    },
}

CSS = """
@page { size: 594mm 841mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 594mm; height: 841mm; }
body { font-family: "Segoe UI", sans-serif; color: #1E293B; background: #F4F7FB;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 594mm; height: 841mm; padding: 13mm 15mm 8mm; display: flex; flex-direction: column; gap: 7mm; }
.hdr { background: #1F3A63; color: #fff; border-radius: 7mm; padding: 7mm 9mm 6mm;
       display: grid; grid-template-columns: 84mm 1fr 84mm; grid-template-rows: auto auto; column-gap: 9mm; }
.logo { background: #fff; border-radius: 5mm; display: flex; align-items: center; justify-content: center;
        padding: 4mm; height: 54mm; align-self: center; }
.logo img { max-width: 100%; max-height: 100%; }
.mid { text-align: center; display: flex; flex-direction: column; justify-content: center; gap: 3mm; }
.tag { align-self: center; background: #19B5BF; color: #08303A; font-weight: 800; font-size: 26pt;
       padding: 1mm 9mm; border-radius: 20mm; letter-spacing: .5pt; }
h1 { font-size: 40pt; line-height: 1.12; font-weight: 800; }
.meta { font-size: 25pt; color: #CFE1F4; }
.pill { background: #19B5BF; color: #08303A; font-weight: 800; padding: 0 5mm; border-radius: 10mm; }
.authors { grid-column: 1 / 4; margin-top: 5mm; padding-top: 4mm; border-top: .6mm solid rgba(255,255,255,.28);
           font-size: 24pt; text-align: center; color: #E8F0FA; }
.grid { flex: 1; display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8mm;
        grid-template-rows: 150fr 146fr 172fr 88fr 94fr; min-height: 0; gap: 7mm; }
.card { border-radius: 6mm; padding: 5.5mm 7mm; display: flex; flex-direction: column; gap: 3.5mm; min-height: 0;
        overflow: hidden; }
.card h2 { display: flex; align-items: center; gap: 4mm; font-size: 36pt; line-height: 1.05; font-weight: 800; }
.ic { flex: none; width: 15mm; height: 15mm; border-radius: 50%; display: flex; align-items: center;
      justify-content: center; color: #fff; }
.ic svg { width: 9mm; height: 9mm; fill: none; stroke: currentColor; stroke-width: 2.1;
          stroke-linecap: round; stroke-linejoin: round; }
.card p, .card li { font-size: 24pt; line-height: 1.22; }
ul.dots { list-style: none; display: flex; flex-direction: column; gap: 2.2mm; }
ul.dots li { padding-left: 8mm; position: relative; }
ul.dots li::before { content: ""; position: absolute; left: 0; top: .5em; width: 3.4mm; height: 3.4mm;
                     border-radius: 50%; background: var(--c); }
ul.checks { list-style: none; display: flex; flex-direction: column; gap: 2.6mm; }
ul.checks li { display: flex; gap: 3.5mm; align-items: flex-start; }
ul.checks svg { flex: none; width: 9mm; height: 9mm; margin-top: 1mm; fill: none; stroke: var(--c);
                stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
.stat { display: flex; gap: 5mm; align-items: center; background: #fff; border-radius: 4mm; padding: 3mm 5mm; }
.stat b { font-size: 46pt; font-weight: 800; color: var(--c); white-space: nowrap; line-height: 1; }
.stat span { font-size: 20pt; line-height: 1.2; }
.proto-main { flex: 1; min-height: 0; display: flex; flex-direction: column; align-items: center; background: #fff;
              border-radius: 4mm; padding: 3mm; }
.proto-main img { flex: 1; min-height: 0; max-width: 100%; object-fit: contain; }
.cap { font-size: 19pt; color: #475569; text-align: center; line-height: 1.2; }
.parts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }
.parts div { background: #fff; border-radius: 4mm; padding: 2mm; display: flex; flex-direction: column;
             align-items: center; gap: 1mm; }
.parts img { height: 24mm; max-width: 100%; object-fit: contain; }
.parts span { font-size: 17pt; text-align: center; color: #334155; line-height: 1.1; }
.note { font-size: 19pt; color: #475569; line-height: 1.2; }
.two { display: grid; grid-template-columns: 1fr 1.02fr; gap: 6mm; flex: 1; min-height: 0; }
.steps { list-style: none; display: flex; flex-direction: column; justify-content: space-around; gap: 2mm; counter-reset: s; }
.steps li { display: flex; gap: 4mm; align-items: flex-start; font-size: 24pt; line-height: 1.2; }
.steps li::before { counter-increment: s; content: counter(s); flex: none; width: 11mm; height: 11mm;
                    border-radius: 50%; background: var(--c); color: #fff; font-weight: 800; font-size: 20pt;
                    display: flex; align-items: center; justify-content: center; }
.fig { background: #fff; border-radius: 4mm; padding: 3mm; display: flex; flex-direction: column; gap: 1.5mm;
       min-height: 0; }
.fig img { flex: 1; min-height: 0; width: 100%; object-fit: contain; }
.safety { margin-top: auto; background: #fff; border-left: 2.2mm solid var(--c); border-radius: 3mm; padding: 2.5mm 4mm;
          font-size: 20pt; line-height: 1.22; }
.tasks { list-style: none; display: grid; grid-template-columns: 1fr; gap: 2mm; counter-reset: t; }
.tasks li { display: flex; gap: 4mm; align-items: center; background: #fff; border-radius: 3mm;
            padding: 1.2mm 4mm; font-size: 23pt; }
.tasks li::before { counter-increment: t; content: counter(t); flex: none; width: 9.5mm; height: 9.5mm;
                    border-radius: 50%; background: var(--c); color: #fff; font-weight: 800; font-size: 18pt;
                    display: flex; align-items: center; justify-content: center; }
.cost { margin-top: auto; background: #fff; border-radius: 3mm; padding: 2.5mm 4mm; font-size: 22pt;
        font-weight: 600; color: var(--c); }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4mm; }
.kpi { background: #fff; border-radius: 4mm; padding: 3mm 4mm; display: flex; flex-direction: column; gap: 1mm; }
.kpi b { font-size: 38pt; font-weight: 800; color: var(--c); line-height: 1.05; white-space: nowrap; }
.kpi span { font-size: 19pt; line-height: 1.15; color: #334155; }
.charts { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; flex: 1; min-height: 0; }
.qrbox { flex: 1; display: flex; gap: 5mm; align-items: center; min-height: 0; }
.qr { flex: none; width: 64mm; height: 64mm; background: #fff; border-radius: 3mm; display: flex;
      align-items: center; justify-content: center; text-align: center; font-size: 15pt; color: #64748B;
      border: .8mm dashed #94A3B8; padding: 3mm; }
.qr img { width: 100%; height: 100%; }
.qr.real { border: none; }
.qrbox .link { display: block; margin-top: 3mm; font-size: 24pt; color: #1F3A63; font-weight: 600; }
.foot { text-align: center; font-size: 17pt; color: #64748B; }
"""


def icon(name):
    return f'<svg viewBox="0 0 24 24">{ICONS[name]}</svg>'


def card(tone, ico, title, body, area):
    bg, fg = TONES[tone]
    return (f'<section class="card" style="background:{bg};--c:{fg};grid-area:{area}">'
            f'<h2 style="color:{fg}"><span class="ic" style="background:{fg}">{icon(ico)}</span>{title}</h2>'
            f"{body}</section>")


def dots(items):
    return '<ul class="dots">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def checks(items):
    return '<ul class="checks">' + "".join(f"<li>{icon('check')}<span>{x}</span></li>" for x in items) + "</ul>"


def page(t, qr_src, qr_link=None):
    lang = t["lang"]
    g = lambda n: f"assets/gen/{n}"  # noqa: E731
    problem = ("".join(f"<p>{p}</p>" for p in t["problem"])
               + "".join(f'<div class="stat"><b>{v}</b><span>{s}</span></div>' for v, s in (t["stat1"], t["stat2"])))
    parts = "".join(f'<div><img src="{g(f)}"><span>{n}</span></div>'
                    for f, n in zip(("r_optode_holder.png", "r_patch_base.png", "r_cartridge.png"),
                                    t["proto_parts"]))
    proto = (f'<div class="proto-main"><img src="{g("r_bench_box_base.png")}">'
             f'<div class="cap">{t["proto_main"]}</div></div><div class="parts">{parts}</div>'
             f'<div class="note">{t["proto_note"]}</div>')
    goal = f'<p>{t["goal"]}</p><ul class="tasks">' + "".join(f"<li>{x}</li>" for x in t["tasks"]) + "</ul>"
    prin = ('<div class="two"><ol class="steps">' + "".join(f"<li><span>{s}</span></li>" for s in t["steps"])
            + f'</ol><div class="fig"><img src="{g(f"cycle_{lang}.svg")}"><div class="cap">{t["cycle_cap"]}</div>'
            f'</div></div>')
    tech = dots(t["tech"]) + f'<div class="safety">{t["safety"]}</div>'
    res = ('<div class="kpis">' + "".join(f'<div class="kpi"><b>{v}</b><span>{s}</span></div>' for v, s in t["kpi"])
           + '</div><div class="charts">'
           + f'<div class="fig"><img src="{g(f"sbp_{lang}.svg")}"><div class="cap">{t["sbp_cap"]}</div></div>'
           + f'<div class="fig"><img src="{g(f"vp_{lang}.svg")}"><div class="cap">{t["vp_cap"]}</div></div></div>')
    qr_inner = (f'<div class="qr real"><img src="{qr_src}"></div>' if qr_src
                else f'<div class="qr">{t["qr_empty"]}</div>')
    link = f'<span class="link">{qr_link}</span>' if qr_link else ""
    qr = f'<div class="qrbox">{qr_inner}<p>{t["qr_text"]}{link}</p></div>'
    cont = dots(t["cont"] + ([t["email"]] if t.get("email") else []))
    cards = [
        card("rose", "alert", t["problem_h"], problem, "1 / 1 / 2 / 2"),
        card("blue", "box", t["proto_h"], proto, "1 / 2 / 2 / 3"),
        card("green", "bulb", t["nov_h"], checks(t["nov"]), "1 / 3 / 2 / 4"),
        card("amber", "target", t["goal_h"], goal, "2 / 1 / 3 / 2"),
        card("violet", "flow", t["prin_h"], prin, "2 / 2 / 3 / 4"),
        card("teal", "cpu", t["tech_h"], tech, "3 / 1 / 4 / 2"),
        card("blue", "chart", t["res_h"], res, "3 / 2 / 4 / 4"),
        card("green", "heart", t["sig_h"], dots(t["sig"]), "4 / 1 / 5 / 2"),
        card("violet", "list", t["con_h"], checks(t["con"]), "4 / 2 / 5 / 4"),
        card("rose", "trend", t["pers_h"], dots(t["pers"]), "5 / 1 / 6 / 2"),
        card("blue", "qr", t["qr_h"], qr, "5 / 2 / 6 / 3"),
        card("teal", "mail", t["cont_h"], cont, "5 / 3 / 6 / 4"),
    ]
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>SepRx</title>
<style>{CSS}</style></head><body><div class="page">
<header class="hdr">
 <div class="logo"><img src="assets/logo_kazrobotics.png" alt="KazRobotics"></div>
 <div class="mid"><h1>{t["title"]}</h1><div class="meta">{t["meta"]}</div></div>
 <div class="logo"><img src="assets/logo_kazroboproject.png" alt="KazRoboProject-2026"></div>
 <div class="authors">{t["authors"]}</div>
</header>
<main class="grid">{"".join(cards)}</main>
<div class="foot">{t["foot"]}</div>
</div></body></html>"""


VIDEO = "https://youtu.be/iDA5amLn6zI"


def make_qr(url):
    import qrcode
    import qrcode.image.svg

    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=1)
    path = GEN / "qr_video.svg"
    img.save(str(path))
    return "assets/gen/qr_video.svg"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=VIDEO, help="YouTube link for the QR code")
    ap.add_argument("--email", default=None, help="contact e-mail shown on the poster")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    qr_src = make_qr(a.video) if a.video else None
    for lang, t in T.items():
        t = dict(t)
        if a.email:
            t["email"] = "e-mail: " + html.escape(a.email)
        src = HERE / f"poster_{lang}.html"
        src.write_text(page(t, qr_src, a.video.replace('https://', '') if a.video else None), encoding="utf-8")
        pdf = OUT / f"SepRx_poster_KazRoboProject_{lang}.pdf"
        png = OUT / f"SepRx_poster_KazRoboProject_{lang}.png"
        common = [str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files",
                  "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000"]
        subprocess.run(common + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()], check=True,
                       capture_output=True)
        subprocess.run(common + ["--hide-scrollbars", "--window-size=2245,3179", f"--screenshot={png}",
                                 src.as_uri()], check=True, capture_output=True)
        print(pdf.name, pdf.stat().st_size)


if __name__ == "__main__":
    main()
