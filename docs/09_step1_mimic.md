# 09. Шаг 1: пассивная базовая линия на реальных данных

> **Быстрый путь без аккредитации (v0.2):** открытые данные PhysioNet/CinC Challenge 2019 (40 336 пациентов, CC BY 4.0):
> ```powershell
> python -m seprx.data.physionet2019 download --dest data/physionet2019
> ```
> ```powershell
> python -m seprx.data.physionet2019 build --dest data/physionet2019
> ```
> ```powershell
> python experiments/exp12_physionet2019.py
> ```
> Результаты — [06_results.md §15](06_results.md). Ниже — путь через MIMIC-IV (нужна аккредитация), он даёт септический шок
> и более частые записи.

## MIMIC-IV

> «Шаг 1 не требует ни денег, ни разрешений, ни пациентов» — из отчёта. Нужен только доступ к PhysioNet.

## Получение доступа
1. Аккаунт на physionet.org → курс CITI «Data or Specimens Only Research» → загрузить сертификат.
2. Подписать Data Use Agreement для MIMIC-IV.
3. Скачать модули `icu` и `hosp` **или** привязать Google-аккаунт и работать в BigQuery.
Данные MIMIC **нельзя** коммитить в репозиторий, публиковать или передавать (в т.ч. в облачные LLM).

## Выгрузка производных таблиц (BigQuery)

Имена наборов зависят от версии: `physionet-data.mimiciv_3_1_icu` / `mimiciv_3_1_hosp` / `mimiciv_3_1_derived`
(v3.1) или `mimiciv_icu` / `mimiciv_hosp` / `mimiciv_derived` (v2.x).

```sql
-- sepsis3.csv
SELECT stay_id, sepsis3, suspected_infection_time, sofa_time
FROM `physionet-data.mimiciv_3_1_derived.sepsis3`;

-- vasoactive_agent.csv
SELECT stay_id, starttime, endtime, norepinephrine, epinephrine, dopamine, phenylephrine, vasopressin
FROM `physionet-data.mimiciv_3_1_derived.vasoactive_agent`;

-- lactate.csv  (лактат, привязанный к ICU-пребыванию)
SELECT ie.stay_id, le.charttime, le.valuenum
FROM `physionet-data.mimiciv_3_1_hosp.labevents` le
JOIN `physionet-data.mimiciv_3_1_icu.icustays` ie
  ON le.hadm_id = ie.hadm_id
 AND le.charttime BETWEEN DATETIME_SUB(ie.intime, INTERVAL 6 HOUR) AND ie.outtime
WHERE le.itemid = 50813 AND le.valuenum IS NOT NULL;
```

`icustays.csv.gz` и `chartevents.csv.gz` — из модуля `icu` (chartevents читается потоково, фильтр по itemid).

## Запуск

```powershell
python -m pip install pandas
```
```powershell
python -m seprx.data.mimic --icu D:\mimic-iv\icu --derived D:\mimic-derived --out mimic_results
```
Проверка конвейера без данных:
```powershell
python -m seprx.data.mimic --synthetic 160 --out mimic_synth
```

## Что считается (`seprx/data/mimic.py`)
- **Шок:** первый вазопрессор у Sepsis-3 пациента при лактате > 2 ммоль/л в пределах ±6 ч.
- **Контроль:** Sepsis-3 без вазопрессоров, выравнивание по псевдо-началу из распределения начала шока.
- **Сигналы:** ЧСС, САД (среднее), ЧД, SpO₂ — почасовые медианы, детрендирование гауссовым ядром 6 ч.
- **Индикаторы** (окно 12 ч): дисперсия, AR(1), γ(2)/γ(1), кросс-корреляция ЧСС–САД.
- **Тренд:** τ Кендалла индикатора за 24 ч до момента «начало − упреждение».
- **Оценка:** AUROC шок/контроль для упреждений 0, 6, 12, 24, 36 ч.

## Результат на синтетике (проверка конвейера, не доказательство)
160 госпитализаций, 58 шоков: лучший индикатор AUROC 0.87 (0 ч), 0.71 (6 ч), 0.64 (12 ч), 0.61 (24 ч), 0.63 (36 ч).
Внимание: «лучший из 13 индикаторов» — оптимистичная оценка (множественные сравнения); на реальных данных
индикатор и упреждение нужно **объявить заранее**, а остальные считать исследовательскими.

## Как это встраивается в проект
Это та самая базовая линия, которую патч должен превзойти. Для научной работы:
1. Воспроизвести/опровергнуть «критические переходы за > 35 ч» на MIMIC-IV.
2. Показать, что γ(2)/γ(1) (устойчивый к шуму измерения) и AR(1) дают разные выводы — прямое следствие
   [04_mathematics.md](04_mathematics.md) §3.
3. Сравнить с NEWS2/qSOFA на тех же окнах (следующее расширение кода).
