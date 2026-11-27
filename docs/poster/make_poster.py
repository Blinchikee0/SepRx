"""A1 poster (Russian) for science fairs, built from the repository's own figures and results.

    python docs/poster/make_poster.py      -> docs/poster/SepRx_poster.pdf (+ preview PNG)
Edit TEXT below (author, school, supervisor) before printing.
"""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIG = ROOT / "docs" / "figures"
RES = ROOT / "docs" / "results"
OUT = pathlib.Path(__file__).resolve().parent

AUTHOR = "Автор: ____________   Руководитель: ____________   Школа/вуз: ____________"
BLUE, DARK, RED = "#1b4f72", "#1b2631", "#922b21"


def load(name):
    try:
        return json.load(open(RES / name, encoding="utf-8"))
    except Exception:
        return {}


def panel(fig, rect, title, color=BLUE):
    ax = fig.add_axes(rect)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.0,rounding_size=0.015",
                                transform=ax.transAxes, fc="#fbfcfc", ec=color, lw=2))
    ax.text(0.02, 0.985, title, transform=ax.transAxes, fontsize=24, weight="bold", color=color, va="top")
    return ax


def text(ax, x, y, s, size=16, **kw):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=size, va="top", color=DARK, wrap=True, **kw)


def image(fig, rect, path):
    if not pathlib.Path(path).exists():
        return
    ax = fig.add_axes(rect)
    ax.imshow(plt.imread(path))
    ax.axis("off")


def main():
    e2 = load("exp02_summary.json")
    e7 = load("exp07_summary.json")
    e9 = load("exp09.json")
    fig = plt.figure(figsize=(23.39, 33.11))     # A1 portrait
    fig.patch.set_facecolor("white")

    # title
    t = fig.add_axes([0.02, 0.935, 0.96, 0.06])
    t.axis("off")
    t.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", transform=t.transAxes,
                               fc=BLUE, ec=BLUE))
    t.text(0.5, 0.68, "SEPSIS-λ / SepRx: спросить организм и измерить ответ",
           ha="center", va="center", fontsize=46, color="white", weight="bold", transform=t.transAxes)
    t.text(0.5, 0.25, "Активное измерение устойчивости для предсказания септического шока и функциональный иммунный эндотип у постели",
           ha="center", va="center", fontsize=22, color="white", transform=t.transAxes)
    fig.text(0.5, 0.925, AUTHOR, ha="center", fontsize=16, color=DARK)

    # problem
    a = panel(fig, [0.02, 0.775, 0.47, 0.14], "1. Проблема")
    text(a, 0.03, 0.80,
         "• 166 млн случаев сепсиса и 21,4 млн смертей в год (GBD 2021).\n"
         "• При септическом шоке каждый час задержки: +1,8 % абсолютной смертности;\n"
         "  до шока время почти «бесплатно» → ценно знать срыв ЗАРАНЕЕ.\n"
         "• «Сепсис» — разные иммунные состояния (MALS / иммунопаралич).\n"
         "  Терапия по эндотипу доказана (ImmunoSep, JAMA), но эндотип\n"
         "  измеряют только в крупных лабораториях.", 17)

    # hypothesis
    a = panel(fig, [0.51, 0.775, 0.47, 0.14], "2. Гипотеза (фальсифицируемая)")
    text(a, 0.03, 0.82, "Шок = седло-узловая бифуркация. Тогда скорость восстановления после\n"
                        "стандартного возмущения (60-с окклюзия предплечья, NIRS) падает по закону", 17)
    a.text(0.5, 0.42, r"$k_{rec}(t)=a+b\sqrt{(t_c-t)_+}\qquad(\lambda_1^2\propto t_c-t)$", transform=a.transAxes,
           ha="center", fontsize=30, color=RED)
    text(a, 0.03, 0.25, "Альтернатива H_level: «просто биомаркёр» (линейный спад). Байес-фактор между ними —\n"
                        "заранее объявленная научная конечная точка.", 16)

    # how it works
    a = panel(fig, [0.02, 0.50, 0.96, 0.265], "3. Как работает одно измерение")
    image(fig, [0.03, 0.505, 0.94, 0.23], FIG / "how_it_works.png")

    # results 1
    a = panel(fig, [0.02, 0.30, 0.47, 0.19], "4. Активное vs пассивное (теория + Монте-Карло)")
    image(fig, [0.025, 0.335, 0.46, 0.13], FIG / "exp01_passive_vs_active.png")
    text(a, 0.03, 0.17, "При окрашенном шуме, нестационарности и дрейфе пассивные индикаторы смещены на ~100 %,\n"
                        "активная проба — несмещена (≤ 14 %). Выигрыш — в робастности, не в точности.", 15)

    a = panel(fig, [0.51, 0.30, 0.47, 0.19], "5. Виртуальная Фаза 3")
    image(fig, [0.515, 0.335, 0.46, 0.13], FIG / "exp02_lead_time_hypothesis.png")
    lead = e2.get("lead_time_h_median", float("nan"))
    fa = e2.get("false_alarms_per_patient_day", float("nan"))
    text(a, 0.03, 0.17, f"Упреждение тревоги: медиана {lead:.1f} ч; ложные тревоги {fa:.3f} на пациенто-день.\n"
                        f"log BF: {e2.get('logBF_dynamic_median', float('nan')):+.1f} (H_dyn) против "
                        f"{e2.get('logBF_level_median', float('nan')):+.1f} (H_level).", 15)

    # results 2
    a = panel(fig, [0.02, 0.10, 0.47, 0.19], "6. ImmunoChip: что нужно от сенсора")
    image(fig, [0.025, 0.135, 0.46, 0.13], FIG / "exp04_endotype_design_space.png")
    text(a, 0.03, 0.17, "Аптамер TNF с K_d = 1 нМ за 30 мин: AUROC 0.80. Нужно K_d ≤ 10 пМ (30 мин)\n"
                        "или ≤ 100 пМ (60 мин). Неоднозначность MALS↔иммунопаралич → DISCORDANT.", 15)

    a = panel(fig, [0.51, 0.10, 0.47, 0.19], "7. Ещё результаты")
    ad, hr = e7.get("adaptive", {}), e7.get("hourly", {})
    text(a, 0.03, 0.86,
         f"• Адаптивные окклюзии (байесовский дизайн эксперимента): {ad.get('occlusions_per_day', float('nan')):.1f}/сут\n"
         f"  вместо {hr.get('occlusions_per_day', float('nan')):.0f}/сут.\n"
         f"• Честные интервалы: байес 80 % → покрытие {100 * e9.get('raw_bayes_coverage', float('nan')):.0f} %,\n"
         f"  с конформной поправкой {100 * e9.get('cqr_coverage', float('nan')):.0f} %.\n"
         "• Цвет кожи: StO₂ смещается до −4 п.п., k_rec — ≤ 2 %.\n"
         "• Нейро-SDE без меток находит скорость восстановления (Спирмен 0.76).\n"
         "• Два расстояния NIRS: доля кожи/жира 52–73 % → 34 %.\n"
         "• Прошивка: 8/8 сценариев безопасности; 3 независимых уровня защиты.", 19)

    # conclusions
    a = panel(fig, [0.02, 0.012, 0.96, 0.08], "8. Выводы и ограничения", color=RED)
    text(a, 0.02, 0.62,
         "Проект превращает гипотезу о критическом замедлении в проверяемое измерение и даёт готовые инструменты: устройство-стенд,\n"
         "математику прогноза с честной неопределённостью и план валидации. Все результаты — на симуляторе; клинической проверки нет.\n"
         "Следующие шаги: MIMIC-IV (пассивная базовая линия), стенд на добровольцах, Фазы 0–1 с медицинским партнёром.", 15)

    fig.savefig(OUT / "SepRx_poster.pdf")
    fig.savefig(OUT / "SepRx_poster_preview.png", dpi=40)
    print("poster written")


if __name__ == "__main__":
    main()
