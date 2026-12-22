# Worksheet: sections 4 and 5 in your own words

Rule A4.2.3 says that the analysis and the conclusion must be the participants' own. The text that is in the
documentation now is a draft by an AI assistant, and the declaration in Appendix D says so. This sheet helps you to
replace it.

How to work with it:

1. Close the documentation. Keep only the tables, the figures and this sheet open.
2. Answer every question aloud, in any language. Record yourself if you like.
3. Write down what you said, in English, in short sentences. Mistakes in grammar are no problem at this stage.
4. Compare with the draft. If a number differs, yours or the draft's is wrong, so look it up in the table.
5. Put your text into `build_documentation.py` (functions `analysis` and `conclusion`), run the script, and then change
   Appendix D so that it describes what the AI assistant still did.

Do not go through the draft and swap words. That stays the draft of somebody else, and in the interview you will notice
the difference yourself.

## Section 4.1, Table 4 and Figure 3

- Read out one row of Table 4 and say what each number means.
- Which indicator is furthest from 0.5? Is that far? Compare it with the mean heart rate in Figure 4A.
- The two hospitals disagree about the autocorrelation of heart rate. What do you conclude from that?
- What would the table look like if you were wrong?

## Section 4.2, Table 5 and Figure 4

- Why is "we found nothing" worthless without this section?
- Explain the hidden slowing to a classmate. What was added, to whose records, and how often was it found?
- What kind of slowing could still be there without us seeing it?

## Section 4.3, Table 6

- Choose the column that convinces you most and say why.
- Choose the column that worries you most and say why.
- Ghalati and colleagues saw something 35 hours before shock. Name two differences between their study and ours.

## Section 4.4, Table 7 and Figure 5

- Calculate Hedges g for Doerschug 2010 by hand (section 2.3 has the numbers).
- The answer changed when the fourth study was added. Was it right to add it? What would you say to somebody who thinks
  that we searched until the result fitted?
- Why are healthy volunteers a weak comparison for a hospital?

## Section 4.5, Table 8 and Figure 6

- Start `python -m seprx live --sim`, unplug the light sensor in the simulation and describe what happens.
- Why does Table 8 say nothing about real patients? Who put the slowing in?
- What will go wrong on a real arm that the simulated one does not have?

## Section 5

- Say in one sentence what SepRx does, and in one what has been shown so far.
- One sentence for P, one for A, one for the whole hypothesis. No sentence longer than 20 words.
- Which limitation do you find the most serious? Put that one first.
- What result of the next experiment would make you give up the idea?

## Appendix D, yellow fields

Write only what is true, also if it is little.

- Where did the idea come from, and when?
- Who chose the data set, and why this one?
- Which decisions did you take yourself? Examples: the hypothesis, the section of the competition, what to build first.
- Which results did you check, and how? "I ran exp25 on my computer and compared all eight rows with Table 4" is a good
  answer if you did it.
- Which mistake did you find or understand yourself?
- What did you change in the text?

## Before you call it finished

- [ ] I can explain every table without notes.
- [ ] Every number in my text is in a table or in `docs/results`.
- [ ] Sentences that I would never say have gone.
- [ ] Appendix D matches how the work was really done.
