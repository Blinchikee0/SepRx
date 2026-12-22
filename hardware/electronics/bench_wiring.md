# Bench rig (step 2): wiring

| File | What |
|---|---|
| [`wiring_diagram.pdf`](wiring_diagram.pdf), [`.svg`](wiring_diagram.svg), [`.png`](wiring_diagram.png) | all cables on one page: connector, pin, wire colour, where it goes, and the air tubes |
| [`wiring_table.csv`](wiring_table.csv) | the same as a list, one line per wire |
| [`schematic.pdf`](schematic.pdf) | circuit diagram, five A3 sheets with every part and value |
| [`seprx_bench.sch`](seprx_bench.sch) | the circuit diagram for Fusion: File > Open > Open from my computer (EAGLE format) |
| [`circuit.py`](circuit.py) | the source of all of the above; run `python hardware/electronics/schematics.py` after a change |

![Wiring diagram](wiring_diagram.png)

`circuit.py` compares the drawn wires with the list of nets, and `tests/test_hardware.py` compares the circuit with the
firmware pins, the parts list and the 3D model. The circuit has not been built yet, so treat every value as a design value
until you have measured it.

Power only from a 5 V battery or power bank. Never connect a device that is on your arm to a laptop that is charging
from the mains. Run the laptop on battery or use a USB isolator.

## Two boards

- Main board: ESP32-S3, LED drivers, buzzer, connectors for the converter, the optode, the ECG module and the lamps.
- Safety board: both pressure sensors, comparator, 555 window, the four power transistors, connectors for the pump, the valve
  and the STOP button. It works without the main board, so it can be built and tested first.

A 14-wire ribbon joins them. Apart from +5V, everything in the ribbon stays at 3.3 V or below.

## ESP32-S3-DevKitC-1 pin map

| GPIO | Signal | Goes to |
|---|---|---|
| 8 / 9 | I2C SDA / SCL | MPRLS (0x18, fixed), LIS3DH (0x19, SDO to 3.3 V), 2 x TMP117 (0x48, 0x49) |
| 12/11/13/10 | SPI SCLK/MOSI/MISO/CS | ADS1256 |
| 14 | DRDY | ADS1256 |
| 4 / 5 | LED_760 / LED_850 | LED current drivers |
| 6 / 7 | PUMP_EN / VALVE_EN | gates of Q1 (pump) and Q3 (valve) |
| 16 | SAFE_ARM | base of Q5; its edge starts the 555 window |
| 17 | SAFE_OK_SENSE | 555 output through a 10k/20k divider |
| 18 | STOP_SENSE | second NC contact of the STOP button. Pressed or broken wire reads LOW |
| 21 | OVERP_SENSE | second half of the LM393, 10k pull-up to 3.3 V |
| 1 | P_SAFETY_ADC | XGZP6847A through 100k/200k, monitoring only |
| 3 | ECG_ADC | AD8232 output |
| 2 / 38 / 39 | BUZZER / LED_ARMED / LED_OCCL | Q8 and the lamps |

The firmware does not read the two TMP117 sensors yet. They are wired so that it can be added without opening the box.

If you use a second XGZP6847A instead of the MPRLS for the control channel, read it through a free ADS1256 input
(AIN2). The safety sensor stays separate.

## Safety circuit (build this first and test it without a person)

![Safety circuit](schematic_2_safety.png)

The pump and valve get current only when all of these hold at once: (1) the firmware wants it, (2) the 555 window is
open, (3) STOP is not pressed and its wire is intact, (4) the independent sensor reads below the limit. The valve is
normally open, so on any failure it opens and the cuff deflates.

| Block | How it works | Numbers |
|---|---|---|
| Pressure limit | U3 gives 0.5-4.5 V for 0-300 mmHg. R1/R2 scale it to 3.0 V at most, because the LM393 only accepts inputs up to about 2 V below its supply | trips at 252 mmHg, releases at 247 (P_THR = 2.58 V at 5.00 V) |
| Window | TLC555, one pulse of 1.1 x R12 x (C1 + C2) | 121 s nominal, accept 100-140 s, must exceed the 92 s of the firmware |
| Start | C15 passes only the edge of SAFE_ARM, D6 clamps the trigger | a processor stuck with GPIO16 high cannot hold the window open |
| STOP | first contact feeds the RESET pin of the 555 through R7, R8 pulls it down | 4.5 V released, 0 V pressed or wire broken |
| Outputs | Q1 and Q3 follow the firmware, Q2 and Q4 follow SAFE_OK, in series | 10k pull-downs on every gate |

What the hardware does not limit: the rest between two occlusions. A firmware fault that keeps sending start pulses could open
a new window soon after the last one. The 10 minute rest is enforced by the firmware only, which is one more reason for the
second person at the STOP button.

The window depends on C1. An electrolytic capacitor with a high leakage current stretches the window or never ends it, so buy the
low-leakage type and time the window with a stopwatch before every session day.

The STOP button needs two normally closed contact blocks (typical 22 mm mushroom buttons take stackable blocks). Never connect
the 5 V RESET node to an ESP32 input.

## NIRS front end

![LED drivers and converter](schematic_4_led_adc.png)

- LED current: 3.3 V x 10k / 66k across 10 Ohm, 50 mA. Check once with a multimeter: 0.50 V across R16 and R20 while the LED is on.
- OPT101: external 10 MOhm || 10 pF between pins 2 and 5, pin 4 open, 100 nF at the supply pin, shielded cable of 30 cm or less.
- ADS1256: AIN0 is the 15 mm detector, AIN1 the 30 mm detector, both against AINCOM, which must be tied to GND.

Frame: dark, then 760, then 850, both detectors each time; averaging 20 frames gives about 10 Hz. Calibrate the gain
ratio of the two detectors on a homogeneous phantom (silicone with TiO2 and ink) or with
`seprx.physio.nirs.SRSCalibration`.

## Test order (no person yet)

1. Power path: polarity at J8, then 5 V on the rail, 3.3 V from the DevKit, no warm parts.
2. Safety board with LEDs in place of the pump and valve. After switching on, SAFE_OK must be low. Give one start pulse: the
   window should last 100-140 s. Hold the start signal high: the window must still end. STOP turns both LEDs off. Pulling the STOP
   wire turns both off.
3. Valve without current: air passes. With current: it holds pressure, and the coil has about 3 V.
4. Pneumatics on an empty 0.5 L bottle instead of an arm: inflate, hold, release. With a tee to the reference gauge,
   the control sensor error should be within 3 mmHg over 0-250.
5. Comparator: pump up to 250 with the hand bulb. Power to the pump and valve must drop at 245-255 on the gauge, otherwise turn RV1.
6. Mechanical valve: vents at about 300.
7. Only after all of that: the cuff on your own arm, seated, with a second person next to you.
