# Questions the jury may ask

Short answers to learn from, not to read out. If you cannot explain an answer further, work on that part first.

**What is your hypothesis, in one sentence?** The loss of resilience before sepsis cannot be seen reliably in hourly vital
signs, but it shows as slower recovery after a short occlusion of the arm.

**Did you write it before you had the data?** The hypothesis yes, on 27 November 2026. The exact limits on 22 December, before
the two final tests, but after a first simple look at the passive data. We say so in the documentation.

**You did not collect the data. What is your own work?** The rules of the section allow open data. Then
name only what you really did yourself: the idea, decisions, checks, conclusions. Do not claim steps that the AI assistant did; the
declaration lists them.

**What is AUROC?** Take one patient with sepsis and one without. AUROC is the probability that the indicator is higher in the
first. 0.5 is a coin flip, 1.0 is perfect.

**What are variance and autocorrelation?** Variance: how large the ups and downs are. Autocorrelation: how similar a value is to
the value one hour before. Both should rise when recovery slows down.

**What is Kendall's tau?** Compare every pair of hours and count how often the later value is higher. All higher: +1, all lower: -1.

**Why 20 controls at the same hour?** Patients change during a stay in intensive care even without sepsis. If you compare hour 60 of one
patient with the last hour of another, you measure the time in hospital, not sepsis.

**Why is "no difference" a result? Maybe you had too little data.** That is why we fixed a range, 0.45-0.55, and asked whether the whole 90%
interval lies inside it. We also added artificial slowing: 1.5 standard deviations is found in every run, 1 in 60% of the runs, 0.5
never. So we can exclude moderate slowing, not weak slowing.

**Why 90% intervals and not 95%?** The question "is it inside the range" is two one-sided tests at 5% each. That is the same as a 90%
interval inside the range.

**Heart rate variance rises just before onset in your Figure 2. Is that not a signal?** At onset itself AUROC is 0.54. That is weak and gives
no warning time. Six hours before it is 0.52 and not significant after correction for eight tests.

**Why does heart rate work and variance not?** The level of the heart rate changes because the body is already fighting the infection. That
is an ordinary sign of illness, not a sign that recovery is slowing down.

**Half of your cases were lost. Is that a problem?** Yes, for late sepsis. Records without sepsis stop at about hour 58 in hospital A, so late
cases there have no fair controls. With early cases alone the result is the same. All late cases were compared with themselves.

**Your second result changed when you added one study.** Yes. With three studies the interval included zero. We searched again with
broader words, found one more study that fits the rule we already had, and then it did not. Without any one study it includes zero
again. So we call the evidence weak.

**What is Hedges g?** The difference between two means divided by the standard deviation, with a small correction for small groups.
-1.89 means that the average patient is almost two standard deviations below the average volunteer.

**A paper says that transitions are visible 35 hours before shock.** Ghalati 2019. They used another measure and another end point. In their
paper variance and autocorrelation worked worse than their measure, which fits our result.

**Does your device work?** We do not know. It is designed and simulated, not built. The simulation assumes that our idea is right, so it is no
evidence.

**Is a cuff every hour safe?** The design has a pressure limit, a time limit, a rest of 10 minutes, at most 24 cycles in 24 hours, a second
hardware timer and a valve that opens without power. This has been tested only in a simulator. Tests on people need ethics approval.

**What did AI do in your project?** An AI assistant wrote much of the code, proposed the statistical methods, the decision rules and
the checks, searched for literature and wrote the first draft of the texts. It is in our declaration. (Then say what you decided and checked yourself.)

**Did you show this project before?** An earlier stage, the design of the device and the computer model, at KazRoboProject-2026. New are the two
tests with fixed rules and the corrected analysis.

**Who needs this result?** People who build early warning systems: these two indicators on hourly charts will not help them. And it shows a trap in a
data set that many teams use.

**What would you do with one more month?** Build the bench rig and measure a test object with known recovery times.
