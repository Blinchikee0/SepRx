# Прошивка стенда SepRx (ESP32-S3)

| Файл | Что |
|---|---|
| `src/config.h` | выводы, протокол, программные пределы |
| `src/vot_fsm.*` | конечный автомат цикла VOT (переносимый C++, без Arduino) |
| `src/oscillometry.*` | онлайн-оценка САД во время накачки (биквады, огибающая, 0.55·a_max) |
| `src/nirs_ads1256.*` | драйвер ADS1256 + мультиплексирование LED 760/850 с вычитанием темнового сигнала |
| `src/main.cpp` | Arduino-обвязка: датчики, 100 Гц цикл, сторожевой таймер, CSV-протокол |
| `host_sim/` | симулятор «пневматика + артерия + окно 555» и 8 сценариев безопасности |
| `test/test_native/` | те же сценарии как Unity-тесты PlatformIO |

```powershell
pio run -e esp32s3 -t upload
```
```powershell
pio test -e native
```
Без PlatformIO (любой g++ / clang / zig c++):
```powershell
cd host_sim; g++ -std=c++17 -I../src sim_main.cpp ../src/vot_fsm.cpp ../src/oscillometry.cpp -o sim; ./sim
```

Статус: автомат и осциллометрия скомпилированы и проверены хост-симулятором (8/8). `main.cpp` и
`nirs_ads1256.cpp` (зависят от Arduino-ESP32 и библиотек Adafruit) **не компилировались** — при первой сборке
в PlatformIO возможны мелкие правки API (например, сигнатура `esp_task_wdt_reconfigure` зависит от версии ядра).

Протокол последовательного порта (921600): `P,t,p,phase` (100 Гц), `N,t,d1_760,d2_760,d1_850,d2_850,dark1,dark2,motion,ecg`
(~10 Гц), `E,t,EVENT,...`. Команды: `s` старт, `r` сброс после аборта, `x` программный аборт, `i` инфо.
Разбор на ПК: `python -m seprx.io.bench analyze session.csv`.
