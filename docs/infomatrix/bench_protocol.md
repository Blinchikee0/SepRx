# Optional: measurements of our own

The section allows open data, so the application is complete without this. If the bench rig is ready in time, two tests
can add our own numbers.

**No test here involves a person.** Closing a cuff on somebody's arm needs ethics approval and written consent, for
participants under 18 also from their parents.

If the rig is not ready, leave this part out. Do not put expected or simulated values into the table: invented
measurements lead to disqualification.

Build the rig in the order of [../07_build_guide.md](../07_build_guide.md): safety circuit, pneumatics, optics.

## Test 1. Can the sensor time a recovery that we know?

The muscle is replaced by an LED. We decide how fast its light "recovers", and the sensor with its analysis has to find
that time without being told.

Written down before the test: the median error is below 5% at every setting, and repeats differ by less than 5%
(coefficient of variation).

1. Put the sensor and the extra LED face to face in a dark box and fix the distance.
2. Let a microcontroller drive the LED so that its brightness follows 1 - exp(-t / tau). Check the current once with a
   multimeter across a resistor.
3. Use tau of 5, 10, 20 and 40 s, ten times each. Draw the order of the 40 runs before you start and write it down.
4. One person sets tau, another one analyses. The second learns the settings only after the last run.
5. Write down room temperature and time. Keep every run, also the failed ones, with the reason.

## Test 2. Does the cuff do what the program says?

Cuff on a rigid tube of about 8 cm, 20 cycles.

| What | Measured with | Should be |
|---|---|---|
| pressure while the cuff is closed | separate manometer | within 5 mmHg of the program |
| time with the valve closed | stopwatch or video | 92 s at most |
| from release to below 20 mmHg | video of the manometer | under 3 s |
| STOP button and power cut, 5 times each | video | the pressure falls every time |

## Writing it down

[bench_data_template.csv](bench_data_template.csv) has the columns `run`, `date`, `time`, `test`, `set_value`,
`measured_value`, `unit`, `room_temperature_c`, `operator`, `valid` (yes or no) and `reason_if_not_valid`.

For test 1, divide each measured value by its setting, give median and range per setting, and plot all 40 points. The
functions for repeatability and limits of agreement are in `seprx.stats.agreement`. Say how many runs were marked "no"
and why. A run is dropped only for a reason that was visible before anybody saw its value, for example a loose cable.

The result goes into sections 3 and 4 of the documentation, also when it contradicts the statement above.
