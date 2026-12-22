# Firmware of the bench rig (ESP32-S3)

The rig closes a cuff on somebody's arm, so the program has one habit: when anything looks wrong, it opens the valve
and says why. It never starts a test by itself. A person or the bedside program on the PC asks for it, and the rig may
refuse.

Everything that decides something is plain C++ without Arduino code. The same source runs on the chip and on a PC,
where it can be tried against leaks, dead sensors and restarts before any arm is involved.

| File | What it does |
|---|---|
| `src/config.h` | pins, times, pressure limits |
| `src/vot_fsm.*` | the sequence of one test and all reasons to stop it |
| `src/oscillometry.*` | finds the systolic pressure while the cuff inflates |
| `src/app.*` | checks the sensors, follows the zero of the cuff sensor, obeys commands, reports |
| `src/protocol.*` | lines with number and checksum, command words |
| `src/main.cpp` | the only file that knows pins, tasks and flash memory |
| `src/i2c_sensors.*` | drivers for the pressure, motion and temperature sensors |
| `src/nirs_ads1256.*` | switches the LEDs and reads the 24-bit converter |
| `host_sim/world.h` | the simulated arm: cuff, pump, valve, artery, muscle oxygen, light in tissue |
| `host_sim/scenarios.h` | 22 things the rig has to survive |
| `host_sim/device_sim.cpp` | the whole rig as a program on the PC, used by `python -m seprx live --sim` |

Three tasks share the chip. The control loop runs 100 times a second at the highest priority on its own core. Light
measurement and serial output run beside it and can never delay it. If the output cannot keep up, lines are dropped and
counted; the control loop does not wait for them.

## Build and test

No library has to be installed, only the ESP32 platform, which PlatformIO loads the first time:

```powershell
pio run -e esp32s3 -t upload
```

The scenarios need any C++17 compiler:

```powershell
cd host_sim; g++ -std=c++17 -I../src sim_main.cpp ../src/vot_fsm.cpp ../src/oscillometry.cpp ../src/protocol.cpp ../src/app.cpp -o sim; ./sim
```

`pio test -e native` runs the same list. Every push builds the real firmware for the ESP32-S3 and plays all scenarios.
The build uses 10% of the flash and 6% of the memory. The program has not run on a real board yet.

## What it does when things go wrong

- **Not ready.** Before a test it wants a fresh reading from the cuff sensor, the motion sensor and the light sensor, a
  released STOP button, a quiet comparator, a closed hardware window and an empty cuff. Whatever is missing is named in
  the refusal.
- **Two pressure sensors.** The control sensor (MPRLS) steers the pump. The safety sensor is a separate XGZP6847A that
  feeds the comparator directly. The processor only reads a copy and cannot move the trip point. If the two differ by
  more than 25 mmHg for half a second, the test stops. A blocked hose shows up this way.
- **Leak or slipping cuff.** If the pressure falls close to the systolic pressure for a second, blood gets through and
  the measurement is worthless, so the test ends.
- **Valve stuck.** If the cuff is not empty ten seconds after a stop, the buzzer sounds and the PC gets a fault.
- **Restart.** The number of tests is kept in flash. After a restart the program assumes that the last test has just
  ended, so nobody can shorten the pause by pulling the plug.
- **Weather.** The cuff sensor measures absolute pressure and its zero moves with the weather. The zero follows while
  the cuff is at rest, but only if the second sensor agrees that the cuff is empty.
- **Hanging program.** The watchdog resets the chip after one second without a sign of life. The outputs fall to zero
  and the valve opens.

## Lines on the serial port (921600 baud)

Every line ends with a number and a checksum: `P,81230,143.20,3,2051,142.8|01F4*9C3A`. The number counts up, so the PC
knows how many lines were lost. The checksum is CRC-16/CCITT-FALSE over everything before the star.

| Line | Rate | Content |
|---|---|---|
| `P,t_ms,p_mmHg,phase,ecg,p_safety` | 100 Hz in a test, 1 Hz at rest | cuff pressure, phase, ECG sample, second pressure sensor |
| `N,t_ms,d1_760,d2_760,d1_850,d2_850,dark1,dark2,motion,flags` | about 9 Hz in a test, 1 Hz at rest | light at both detectors without the dark level; flags 1 converter late, 2 detector saturated, 4 too much daylight |
| `T,t_ms,t_skin,t_outer` | 1 Hz | temperatures, only if both sensors are connected |
| `E,t_ms,EVENT,...` | when it happens | BOOT, START (ok, or refused with the reason), PHASE, STOP, FAULT, INFO |

Commands are `start`, `stop`, `reset` and `info`, or their first letters, each with a line end. A single `x` stops at
once, even in the middle of another word.

On the PC `python -m seprx live --port COM5` runs the bedside program. `python -m seprx.io.bench log` only records, and
`python -m seprx.io.bench analyze session.csv` works on a recording.

I2C addresses: MPRLS 0x18 (fixed), LIS3DH 0x19 (SDO to 3.3 V), TMP117 0x48 and 0x49.
