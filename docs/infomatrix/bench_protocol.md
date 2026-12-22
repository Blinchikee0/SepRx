# Optional: own measurements before the deadline

Open data are enough for this section, so this part is optional. If the bench rig is ready in time, these two tests give
the project its own measurements. **No test here involves a person.** A cuff on a person needs ethics approval and written consent, for
participants under 18 also from their parents.

If the rig is not ready, leave this out. Never fill the table with expected or simulated values: the rules punish invented measurements
with disqualification.

Build the rig in the order given in [../07_build_guide.md](../07_build_guide.md): safety circuit first, then pneumatics, then optics.

## Test 1: does the sensor measure a known recovery time?

Question: can the optical channel and the analysis recover a known time constant?

Statement written before the test: the median error is below 5% for every set value, and the repeats differ by less than 5%
(coefficient of variation).

1. Put the sensor and an extra LED face to face in a dark box, distance fixed.
2. Drive the LED with a microcontroller so that its brightness follows 1 - exp(-t / tau). Check the LED once with a multimeter and a resistor.
3. Set tau to 5, 10, 20 and 40 s, 10 repeats each, 40 runs in random order. Draw the order before you start and write it down.
4. The person who runs the analysis does not know the set value until all runs are analysed.
5. Note room temperature and time. Record every run, also failed ones, with the reason.

## Test 2: does the cuff do what the program says?

Cuff on a rigid tube of about 8 cm diameter, 20 cycles.

| Quantity | Instrument | Expected |
|---|---|---|
| pressure during the hold | separate manometer | within 5 mmHg of the program |
| time with the valve closed | stopwatch or video | 92 s at most |
| time from release to below 20 mmHg | video of the manometer | below 3 s |
| STOP button, power cut, each 5 times | video | pressure falls every time |

## Table to fill in

[bench_data_template.csv](bench_data_template.csv) has the columns: `run`, `date`, `time`, `test`, `set_value`, `measured_value`, `unit`,
`room_temperature_c`, `operator`, `valid` (yes or no), `reason_if_not_valid`.

## Analysis

- Test 1: ratio of measured to set value for every run; median and range per set value; plot of measured against set value with all 40
  points. `seprx.stats.agreement` has the functions for repeatability and limits of agreement.
- Report runs marked "no" and why. Do not remove a run because its value looks wrong.
- Add the result to section 3 (own data) and section 4 of the documentation, also if the statement is disproved.
