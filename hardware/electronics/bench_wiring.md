# Wiring of the bench rig

![Wiring diagram](wiring_diagram.png)

Every cable of the rig is on this page: which connector, which pin, what colour, and where the air tubes go. The same
information exists in other forms, so take the one that suits the job.

| File | Good for |
|---|---|
| [`wiring_diagram.pdf`](wiring_diagram.pdf), [`.svg`](wiring_diagram.svg) | printing and hanging next to the soldering iron |
| [`wiring_table.csv`](wiring_table.csv) | cables between the boards and everything else, to tick off wire by wire |
| [`board_wires.csv`](board_wires.csv) | the 199 wires on the solder side of the boards, with holes and lengths |
| [`schematic.pdf`](schematic.pdf) | five A3 sheets with every part and value |
| [`seprx_bench.sch`](seprx_bench.sch) | opening the circuit in Fusion: File > Open > Open from my computer (EAGLE format) |
| [`circuit.py`](circuit.py) | changing something; `python hardware/electronics/schematics.py` then draws all of the above again |

Nobody has soldered this circuit yet. Treat every value as a design value until your multimeter agrees.

**Power comes from a 5 V power bank and nothing else.** A device on your arm must not be connected to a laptop that is
charging from the mains. Run the laptop on its battery or put a USB isolator in between.

## Why there are two boards

The safety board carries both pressure sensors, the comparator, the 555 timer, the four power transistors and the
connectors for pump, valve and STOP. It works without the main board. That is the point: you can build it first, test it
alone, and trust it even when the processor hangs.

The main board has the ESP32-S3, the LED drivers, the buzzer and the plugs for converter, sensor head, ECG and lamps. A
ribbon with 14 wires joins the two. Apart from +5V, nothing in the ribbon goes above 3.3 V.

## Building the boards

Both boards are ordinary perfboard, 90 x 70 mm with 31 x 26 holes. The holes are named like squares on a chess board:
a letter for the row, a number for the column. The upper drawing shows the parts, the lower one the wires as you see
them when you turn the board over.

![Safety board](board_safety.png)

![Main board](board_main.png)

1. Drill the four corner holes to 3.2 mm. On the main board widen N21 and N27 to 1.5 mm for the thick leads of D5.
2. Solder low parts first: resistors and small diodes, then sockets, capacitors, connectors, transistors last. A square
   marks pin 1, the plus of an electrolytic capacitor or the cathode of a diode.
3. Lay the wires in the order of [`board_wires.csv`](board_wires.csv): ground and supply come first. Use insulated wire
   of 0.8 mm for ground, 5 V, pump and valve, and 0.5 mm for the rest.
4. Every wire goes from one pin to another; there are no joints in mid-air. Tick a wire off and check it with the
   beeper before you take the next.

The small board of the sensor head is built the same way, only that parts and wires share the upper side, because the
detectors look down at the skin.

![Optode board](board_optode.png)

A program found the ways of the wires (`board_plan.py route`). You are free to lay a wire differently as long as it
ends on the same two pins.

## Pins of the ESP32-S3-DevKitC-1

| GPIO | Signal | Goes to |
|---|---|---|
| 8 / 9 | I2C SDA / SCL | MPRLS (0x18, fixed), LIS3DH (0x19, SDO to 3.3 V), 2 x TMP117 (0x48, 0x49) |
| 12 / 11 / 13 / 10 | SPI SCLK / MOSI / MISO / CS | ADS1256 |
| 14 | DRDY | ADS1256 |
| 4 / 5 | LED_760 / LED_850 | LED current drivers |
| 6 / 7 | PUMP_EN / VALVE_EN | gates of Q1 (pump) and Q3 (valve) |
| 16 | SAFE_ARM | base of Q5; its edge starts the 555 window |
| 17 | SAFE_OK_SENSE | 555 output through a 10k/20k divider |
| 18 | STOP_SENSE | second contact of the STOP button; pressed or a broken wire reads LOW |
| 21 | OVERP_SENSE | second half of the LM393, 10k pull-up to 3.3 V |
| 1 | P_SAFETY_ADC | XGZP6847A through 100k/200k; the firmware compares it with the MPRLS |
| 3 | ECG_ADC | AD8232 output |
| 2 / 38 / 39 | BUZZER / LED_ARMED / LED_OCCL | Q8 and the lamps |

The two TMP117 sensors are optional. If both answer, the firmware sends their readings once a second. If you want a
second XGZP6847A in place of the MPRLS, read it through the free input AIN2 of the ADS1256. The safety sensor stays on
its own.

These numbers also stand in [`config.h`](../../firmware/bench_esp32/src/config.h). `tests/test_hardware.py` reads both
files and fails if they differ.

## Safety circuit

![Safety circuit](schematic_2_safety.png)

Pump and valve get current only while four things are true together: the firmware asks for it, the 555 window is open,
STOP is released with its wire intact, and the separate sensor reads less than the limit. Lose any one of them and the
valve, which is open without current, lets the air out.

| Block | How it works | Numbers |
|---|---|---|
| Pressure limit | U3 gives 0.5-4.5 V for 0-300 mmHg. R1/R2 bring it down to 3.0 V at most, because the LM393 accepts inputs only up to about 2 V below its supply | cuts at 252 mmHg, releases at 247 (P_THR = 2.58 V at 5.00 V) |
| Window | TLC555, one pulse of 1.1 x R12 x (C1 + C2) | 121 s nominal; accept 100-140 s; must be longer than the 92 s of the firmware |
| Start | C15 lets only the edge of SAFE_ARM through, D6 clamps the trigger | a processor stuck with GPIO16 high cannot keep the window open |
| STOP | the first contact feeds the RESET pin of the 555 through R7, R8 pulls it down | 4.5 V released, 0 V when pressed or broken |
| Outputs | Q1 and Q3 follow the firmware, Q2 and Q4 follow SAFE_OK, in series | 10k pull-down on every gate |

In `circuit.py` the timer looks like this. Each part lists its pins and the net every pin belongs to, and a check
compares the drawn wires with it:

```python
add("U5", "TLC555", block(10, [("4", "RESET", 0), ("2", "TRIG", -6), ("7", "DISCH", -12), ("6", "THRES", -14)],
                          [("8", "VDD", 0), ("3", "OUT", -4), ("5", "CONT", -10), ("1", "GND", -14)]),
    {4: "WIN_RESET", 2: "WIN_TRIG", 7: "WIN_RC", 6: "WIN_RC", 8: "+5V", 3: "SAFE_OK", 5: "WIN_CV", 1: "GND"}, "U5", SAFE)
add("R12", "1M", resistor(), {1: "+5V", 2: "WIN_RC"}, "R", SAFE)
add("C1", "100 uF low leak", capacitor(True), {1: "WIN_RC", 2: "GND"}, "C", SAFE)
```

Three things to know before you trust it:

- The circuit does not enforce the pause between two occlusions. The firmware does (10 minutes, also after a restart),
  but a firmware fault that keeps sending start pulses could open a new window soon after the last. One more reason for
  the second person at the STOP button.
- The length of the window depends on C1. A leaky electrolytic capacitor stretches it or never ends it. Buy the
  low-leakage type and time the window with a stopwatch on every day you measure.
- The STOP button needs two normally closed contact blocks; the usual 22 mm mushroom buttons take several. Never connect
  the 5 V RESET node to an input of the ESP32.

## Light sensor

![LED drivers and converter](schematic_4_led_adc.png)

- LED current: 3.3 V x 10k / 66k across 10 Ohm makes 50 mA. Check once: 0.50 V across R16 and R20 while the LED is on.
- OPT101: a resistor in parallel with 10 pF between pins 2 and 5, pin 4 open, 100 nF at the supply pin. The near
  detector (15 mm) gets 1 MOhm, the far one (30 mm) 10 MOhm. Do not swap them: with 10 MOhm the near one is blinded by
  its own LEDs. The shielded cable is cut to 37 cm; do not make it longer.
- ADS1256: AIN0 is the near detector (15 mm), AIN1 the far one (30 mm), both against AINCOM, and AINCOM must be tied to
  GND.

One reading is dark, then 760 nm, then 850 nm, with both detectors each time. After switching a LED the firmware waits
0.8 ms, eight time constants of the detector amplifier. Sixteen readings are averaged, which gives about nine values a
second. The resistors are 1% parts and the detectors differ a little, so measure the true ratio on a block of silicone
with TiO2 and ink and save it with `seprx.io.cycle.LightCalibration`; the programs take the file with `--calibration`.

## Test order, still without a person

1. Power: polarity at J8, then 5 V on the rail and 3.3 V from the DevKit. Nothing gets warm.
2. Safety board with LEDs where pump and valve belong. After switching on, SAFE_OK is low. One start pulse opens the
   window for 100-140 s. Hold the start signal high: the window still has to end. STOP puts both LEDs out, and so does
   pulling the STOP wire.
3. Valve without current: air passes. With current: it holds, and the coil has about 3 V.
4. Cuff around an empty half-litre bottle: inflate, hold, release. With the gauge on a T piece, the control sensor is
   within 3 mmHg from 0 to 250.
5. Comparator: pump to 250 by hand. The power to pump and valve has to drop between 245 and 255 on the gauge, otherwise
   turn RV1.
6. Relief valve: blows at about 300.
7. Now, and not earlier, the cuff on your own arm, sitting, with the second person beside you.
