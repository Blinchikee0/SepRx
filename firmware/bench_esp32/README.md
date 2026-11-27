# SepRx bench firmware (ESP32-S3)

| File | What |
|---|---|
| `src/config.h` | pins, protocol, software limits |
| `src/vot_fsm.*` | VOT cycle state machine (portable C++, no Arduino dependency) |
| `src/oscillometry.*` | online SBP estimate during inflation (biquads, envelope, 0.55 a_max) |
| `src/nirs_ads1256.*` | ADS1256 driver plus 760/850 LED multiplexing with dark subtraction |
| `src/main.cpp` | Arduino glue: sensors, 100 Hz loop, watchdog, CSV protocol |
| `host_sim/` | simulator of the pneumatics, artery and 555 window, with 8 safety scenarios |
| `test/test_native/` | the same scenarios as PlatformIO Unity tests |

```powershell
pio run -e esp32s3 -t upload
```
```powershell
pio test -e native
```

Without PlatformIO (any g++, clang or zig c++):

```powershell
cd host_sim; g++ -std=c++17 -I../src sim_main.cpp ../src/vot_fsm.cpp ../src/oscillometry.cpp -o sim; ./sim
```

Status: the state machine and oscillometry compile and pass the host simulator (8/8). `main.cpp` and
`nirs_ads1256.cpp` depend on Arduino-ESP32 and the Adafruit libraries and have not been compiled yet. Expect small
API fixes on the first PlatformIO build (for example, the signature of `esp_task_wdt_reconfigure` depends on the core
version).

Pressure sensors: the control channel can be the Adafruit MPRLS (I2C) or a second XGZP6847A 40 kPa read through the
ADS1256. The safety channel is always its own XGZP6847A wired only to the LM393 comparator, never shared with the MCU.

Serial protocol (921600): `P,t,p,phase` (100 Hz), `N,t,d1_760,d2_760,d1_850,d2_850,dark1,dark2,motion,ecg`
(~10 Hz), `E,t,EVENT,...`. Commands: `s` start, `r` reset after an abort, `x` software abort, `i` info.
On the PC: `python -m seprx.io.bench analyze session.csv`.
