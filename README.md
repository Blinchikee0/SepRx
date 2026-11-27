# SepRx — программная и техническая часть проекта SEPSIS-λ

**Когда пациент с инфекцией сорвётся в септический шок — и каким иммунным эндотипом он болен?**

SepRx — исследовательская реализация концепции SEPSIS-λ: носимый патч ежечасно (или адаптивно) делает
60-секундную микроокклюзию предплечья и по скорости реоксигенации (NIRS) измеряет **устойчивость** организма;
при тревоге 100 мкл крови уходят в настольный **ImmunoChip**, который за ~45–60 минут определяет эндотип
(MALS / иммунопаралич / промежуточный) с честной, конформно откалиброванной неопределённостью.

> ⚠️ **Не медицинское изделие.** Только для исследований и обучения. Все численные результаты получены на
> симуляторе. Прочитайте правила безопасности в [docs/07_build_guide.md](docs/07_build_guide.md) до сборки стенда.

![demo](docs/figures/demo_screen.png)

## Что внутри

| Часть | Где | Содержание |
|---|---|---|
| Оценка | [docs/00_assessment.md](docs/00_assessment.md) | оригинальность, научный потенциал, **8 исправлений к исходному отчёту** |
| Архитектура | [docs/01_architecture.md](docs/01_architecture.md) | как работает контур, цикл VOT, три уровня безопасности |
| Патч | [docs/02_patch_hardware.md](docs/02_patch_hardware.md) | детали, 3D-модели, протокол, энергобюджет |
| ImmunoChip | [docs/03_immunochip.md](docs/03_immunochip.md) | картридж ID-1, ридер, требования к сенсору TNF |
| Математика | [docs/04_mathematics.md](docs/04_mathematics.md) | складка и закон √, Фишер/Уиттл, точная модель VOT, байесовский прогноз, Брук–Эванс, EIG, DMD, конформные множества |
| ML | [docs/05_ml.md](docs/05_ml.md) | латентное нейро-SDE, фильтр частиц, SimCLR + Set Transformer |
| Результаты | [docs/06_results.md](docs/06_results.md) | 8 вычислительных экспериментов + тесты прошивки |
| Сборка | [docs/07_build_guide.md](docs/07_build_guide.md) | от нуля до первого измерения τ_rec |
| Валидация | [docs/08_validation_ethics.md](docs/08_validation_ethics.md) | фазы, этика, подача на конкурс |
| Постер A1 | [docs/poster/SepRx_poster.pdf](docs/poster/SepRx_poster.pdf) | для научного конкурса (впишите автора в `make_poster.py`) |
| Шаг 1: MIMIC-IV | [docs/09_step1_mimic.md](docs/09_step1_mimic.md) | пассивная базовая линия на реальных данных ОРИТ: SQL, запуск, оценка |
| Железо | [hardware/](hardware/) | BOM (3 шт.), параметрический CAD → STL + чертежи A3 (PDF), электрические схемы, энергобюджет |
| Прошивка | [firmware/bench_esp32/](firmware/bench_esp32/) | ESP32-S3: автомат VOT, онлайн-осциллометрия, NIRS на ADS1256, хост-тесты |
| Код | [seprx/](seprx/) | Python-пакет (numpy/scipy; torch — опционально) |

## Ключевые результаты на реальных данных (v0.2)

PhysioNet/CinC Challenge 2019: 40 336 пациентов ОРИТ из двух больниц, открытые данные (CC BY 4.0).
- **Пассивные тренды критического замедления не предсказывают сепсис** (AUROC 0.52 при упреждении 0–12 ч).
- **В сильной модели раннего предупреждения** (полезность Challenge 0.38, уровень лучших команд) физиологически корректные
  индикаторы замедления почти ничего не добавляют. Кажущийся прирост AUPRC 0.108 → 0.183 оказался **артефактом паттерна
  записей** (`exp12c`).
- Вывод: в рутинных пассивных данных ОРИТ нет устойчивого сигнала устойчивости — нужен *активный* зонд, как и утверждает
  концепция.

## Ключевые результаты (симулятор)

- **Активное зондирование несмещено** там, где пассивные индикаторы критического замедления ошибаются на ~100 %
  (окрашенный шум, нестационарность, дрейф) — эксп. 1.
- **Упреждение тревоги 11.3 ч** (медиана), 0.017 ложных тревог на пациенто-день — эксп. 2.
- **Фальсифицируемый тест гипотезы:** log BF «закон √ против линейного спада» +19.5 vs −5.1 — эксп. 2.
- **Адаптивное расписание: 9 окклюзий/сутки вместо 24** — эксп. 7.
- **Требование к сенсору TNF:** K_d ≤ 10 пМ (30 мин) или ≤ 100 пМ (60 мин); типичный аптамер 1 нМ даёт AUROC 0.80 — эксп. 4.
- **Нейро-SDE без меток** восстанавливает скорость восстановления (Спирмен 0.76) — эксп. 6.
- **k_rec нечувствителен к цвету кожи** (≤ 2 %), абсолютный StO₂ — до −4 п.п. — эксп. 8.
- **Честные интервалы:** байесовский 80 % интервал времени до срыва покрывает лишь 68.5 %; с конформной поправкой — 86.6 % — эксп. 9.
- **Два расстояния NIRS** снижают долю кожи/жира в сигнале с 52–73 % до 34 % (диффузионная теория).

## Быстрый старт

```powershell
python -m pip install -e ".[dev,ml,cad]"
```
```powershell
python -m pytest
```
```powershell
python -m seprx demo --out demo.png
```
```powershell
python hardware/cad/build.py
```

Эксперименты: `python experiments/exp01_passive_vs_active.py` … `exp09_calibrated_time_to_tip.py`, `fig_how_it_works.py` (результаты → `docs/results`, графики → `docs/figures`).

## Структура пакета `seprx`

```
physio/     systemic (складка), microvascular (точная модель VOT), nirs (диффузия + SRS + MBLL),
            oscillometry, patient (виртуальные пациенты, гипотезы H_dyn / H_level)
signal/     vot: запись, механистическая подгонка, QC (движение, полнота окклюзии)
ews/        passive, fisher (CRLB), tipping (байесовский закон √), cusum (Брук–Эванс), adaptive (EIG)
koopman/    dmd, Hankel-DMD, DMDc, порог Гавиша–Донохо, проверка согласованности
conformal/  APS/LAC, Мондриан по классу/группе, CQR
endotype/   synth (правило PROVIDE), tnf (кинетика + аптамерный сенсор + KDM), cells, classical
ml/         latent_sde, set_transformer, contrastive (SimCLR), endotype_net        [требует torch]
filtering/  particle filter
pipeline/   closed_loop: монитор, ImmunoChip-анализатор, экран врача
io/         bench: логгер и разбор данных стенда
data/       mimic: Шаг 1 (MIMIC-IV); physionet2019: загрузка открытых данных с проверкой MD5;
            sepsis_features: 207 причинных почасовых признаков + официальная полезность Challenge 2019
stats/      agreement: повторяемость, Бланд–Альтман, перестановочные тесты, объёмы выборки
```

## Статус и ограничения
- Концепция и код. Стенд не собран, на людях ничего не проверено. Прошивка: логика проверена хост-симулятором
  (8/8 сценариев), Arduino-обвязка не компилировалась в этой среде.
- Синтетика иммунологии (кинетика TNF, морфология клеток) — допущения для отладки методов.
- Ссылки на литературу в документах нужно сверить по первоисточникам перед публикацией.

## Лицензия
MIT (см. [LICENSE](LICENSE)) с медицинским дисклеймером.

---

## English abstract

**SepRx** is research code for SEPSIS-λ, a two-device concept for sepsis: (1) a wearable forearm patch that
performs an automated 60-s vascular occlusion test every 1–4 h and tracks the near-infrared tissue-oxygen
*recovery rate* as a direct, actively probed measure of physiological resilience; (2) a bedside cartridge
reader that infers the immune endotype (MALS / immunoparalysis / intermediate) from functional assays.
The core hypothesis is falsifiable: if septic shock is a saddle-node bifurcation, the recovery rate must
decay as a + b·sqrt(t_c − t) before shock. The repository provides an exact VOT oxygen-balance model,
Cramér–Rao/Whittle analysis of active vs passive early-warning signals, a closed-form Bayesian square-root
tipping forecaster with a Bayes-factor test of the hypothesis, a self-starting CUSUM calibrated by the
Brook–Evans method, Bayesian adaptive probing, DMD consistency checks, conformal prediction (APS/Mondrian/CQR),
a latent neural SDE with control, a Set Transformer endotyper, parametric CAD with drawings, schematics,
ESP32 firmware with layered safety and a host simulator. All numbers come from simulation; **not a medical device**.
