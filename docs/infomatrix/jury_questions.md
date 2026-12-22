# Questions the jury may ask

Learn the reasoning, not the sentences. For every answer, be ready for one more "why". Where you are not, start there.

## The idea

**What is your solution, in one sentence?** A cuff on the forearm that closes for one minute every few hours, times how fast
oxygen returns to the muscle, and calls the doctor when that gets slower than it was in the same patient before.

**Is this a device or a study?** A solution with its proof still in progress. The device is designed and its programs
run. Before building it we checked the claim it stands on, because a well-built cuff would be useless if recovery did
not slow down.

**Hospitals already have monitors. Why another one?** Monitors watch. We tested whether watching shows the slowing in
hourly records, and it does not. SepRx gives a small push and measures the answer, which is a different kind of
information.

**The occlusion test exists. What is new?** The test is known from research, usually done once with a long occlusion. New
in SepRx are the short test repeated around the clock, the comparison with the patient's own normal value, and a program
that decides when the next test is worth it. We do not claim to have invented the test.

**What is your hypothesis, in one sentence?** Before sepsis the body recovers more slowly from small disturbances;
hourly vital signs do not show that reliably, but a cuff that closes the arm for a short time does.

**Where does the idea come from?** From physics. A system close to collapse settles slowly after a push. Scheffer and
colleagues described it in Nature in 2009, for lakes and climate among others, and Olde Rikkert and colleagues suggested
it for patients.

**Did you write the hypothesis before you had the data?** The idea yes, on 27 November 2026. The exact limits are from
22 December. By then we had seen a first simple analysis of the passive data, but not the two final tests. The
documentation says so.

**You did not collect the data. What did you do yourself?** Open data are allowed in this section. Then name what you
really did: idea, decisions, checks, conclusions. Do not claim steps of the AI assistant, the declaration lists them.

## The passive test

**What is AUROC?** Take one patient with sepsis and one without. AUROC is the chance that the indicator is higher in the
first. A coin gives 0.5, a perfect test 1.0.

**What are variance and autocorrelation?** Variance is the size of the ups and downs. Autocorrelation is how much a
value resembles the one an hour before. If the body corrects deviations more slowly, both should grow.

**What is Kendall's tau?** Look at every pair of hours and count how often the later value is higher. It is +1 if it
always is and -1 if it never is.

**Why 20 controls, and why at the same hour?** People change during a stay in intensive care, sick or not. If you
compare hour 60 of one patient with the last hour before another goes home, you measure the length of the stay. Twenty
instead of one makes the comparison steadier.

**You found no difference. Maybe you had too few patients?** That is why we did not stop at "p is large". We fixed a
range, 0.45 to 0.55, and asked if the whole 90% interval lies inside. And we hid artificial slowing in real records. At
1.5 standard deviations the method found it in 20 of 20 runs, at 1 in 12 of 20, at 0.5 never. So we would have seen
moderate slowing, but not weak slowing.

**Why a 90% interval and not 95%?** "Is it inside?" is two questions, one for each end of the range. Each is tested at
5%, together that is a 90% interval.

**Why did you choose 0.05 as the margin?** It was a choice, and we made it before the test. To judge its size, look at
the plain mean heart rate, which reaches 0.57 in the same patients. Anything inside the range is worse than that.

**In Figure 3 the variance rises just before onset. Is that not a signal?** At onset AUROC is 0.54. That is weak, and
there is no time left for a warning. Six hours earlier it is 0.52 and not significant after correction for eight tests.

**Why does heart rate work and its variance not?** A fast heart shows that the body is already fighting an infection.
How well it recovers from a disturbance is a different question.

**Half of your cases are gone. Is that a problem?** For late sepsis it is. In hospital A no record without sepsis goes
beyond hour 58, so late cases have no fair partners there. We checked in two ways: the early cases alone give the same
answer, and late cases compared with their own past do not show a trend either.

## The cuff test

**What is Hedges g?** The difference between two means, divided by the standard deviation, with a small correction for
small groups. At -1.89 the average patient lies almost two standard deviations below the average volunteer.

**Your result changed when you added one study.** Yes. With three studies the interval included zero. We searched again
with broader words and found a fourth that fits the rule we already had. Now the interval does not include zero, but if
you leave out any one of the four, it does again. That is why we call the evidence weak.

**Did you search until it fitted?** We searched once more, because three studies are few. The rule for accepting a study
stayed the same, and we report both results. You can see the effect of every study in Table 7.

**A paper sees transitions 35 hours before shock. Does that contradict you?** No. Ghalati and colleagues used another
measure and looked at septic shock. In their paper, too, variance and autocorrelation did worse than their measure.

## The device

**Does your device work?** We do not know yet. It has been designed and simulated, not built. Our simulation assumes
that the idea is right, so it says nothing about people.

**What can you show us today?** The complete program with a simulated arm: `python -m seprx live --sim`. The code of the
control box is the same that is compiled for the chip. We can unplug a sensor or press STOP and you see what it does.

**A simulated arm always does what you expect. What is it good for?** For finding our own mistakes. One example: the
cuff sensor measures absolute pressure, so a change of weather looked like air in the cuff, and the box refused to start.
Another: the near light detector had too much amplification and would have been blinded. Both were found and corrected on
the PC.

**Can somebody in the network start the cuff?** No. The program shows its screen on the same computer only and accepts a
button press only from its own page. STOP works in three ways: on the screen, on the cable and with the red button.

**How do you know that the CAD model fits the circuit?** Both are made from one list of parts, pins and connections. A
test follows every wire of the model from pin to pin and compares it with that list. It also checks that no two parts
overlap and that no wire runs through a part. What it cannot check is a real soldering joint.

**Is a cuff every hour safe?** The design limits pressure, time and number: ten minutes of rest, at most 24 tests in 24
hours, a second timer in hardware, and a valve that opens when the power goes. So far only the program has been tested,
in 22 simulated situations. People come after an ethics committee has agreed.

## The project

**What did AI do?** An AI assistant wrote much of the code, including the programs of the device and the bedside screen, the
CAD model and the circuit description. It proposed the statistical methods, decision rules and checks, searched for
literature, and drafted and edited the texts. All of that is in our declaration. (Then say what you decided and checked yourself.)

**Did you show this project before?** An earlier stage, the design and the computer model, at KazRoboProject-2026. New
are the two tests with fixed rules and the corrected first analysis.

**Who needs SepRx?** Wards where one nurse looks after many patients and blood pressure is taken a few times a day. And the
result of the first test already helps teams that build early warning systems: these two indicators on hourly charts are
not worth their time, and we describe a trap in a data set that many of them use.

**What would you do with one more month?** Build the bench rig and time an object whose recovery we know. If the error
is above 5%, the sensor has to be improved before anything else.
