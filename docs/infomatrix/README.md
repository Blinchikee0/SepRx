# Infomatrix 2027

Everything for INFOMATRIX-ASIA 2027, section Science and Data (in 2026 it was called Applied Science Projects).

## How the project is presented

SepRx is a solution: a forearm cuff with a light sensor that is meant to warn of septic shock before blood pressure
falls. Every document starts with the problem and the device. The hypothesis comes second. It is the claim the device
stands on, and the two tests show how far that claim holds today.

Why this section and not another one:

| Section | Fits? | What is missing |
|---|---|---|
| Science and Data | yes. It asks for scientific ideas applied to real problems and allows prototypes | nothing. It does demand a claim that data can disprove, set before the tests, with data, analysis and conclusion |
| Hardware Control | only with a built device | an assembled rig at the final, a video of it working in the application, a dated record of the development |
| AI Solutions | hardly | the project is about a measurement, and the learned part is small |

If the bench rig is built and filmed before 31 January 2027, Hardware Control becomes possible. A participant can enter
only one project, so decide by the middle of January. This table was made from the rules for 2027 as we found them in
December 2026. Ask the organisers before you rely on it.

## Files

| File | What for | Made by |
|---|---|---|
| [out/SepRx_Infomatrix2027_documentation.docx](out/SepRx_Infomatrix2027_documentation.docx) | application, and one printed copy for the jury | `build_documentation.py` |
| [out/abstract.txt](out/abstract.txt) | application form, at most 150 words | `build_documentation.py` |
| `data/infomatrix/SepRx_Infomatrix2027_dataset.xlsx` | application, recommended by the rules. Not in git, because it has one row per patient | `build_dataset.py` |
| [video_script.md](video_script.md) | video on YouTube, public or unlisted | |
| [out/SepRx_Infomatrix2027_slides.pptx](out/SepRx_Infomatrix2027_slides.pptx) | 10 minute interview at the final, with speaker notes | `build_slides.py` |
| [out/SepRx_Infomatrix2027_poster.pdf](out/SepRx_Infomatrix2027_poster.pdf) | stand, A0 portrait (84 x 119 cm, allowed are 165 x 125 cm) | `build_stand.py` |
| [out/SepRx_Infomatrix2027_handout.pdf](out/SepRx_Infomatrix2027_handout.pdf) | one page for the jury to take away | `build_stand.py` |
| [jury_questions.md](jury_questions.md) | practice before the final | |
| [analysis_plan.md](analysis_plan.md) | the rules as they stood before the tests, and every later change | |
| [bench_protocol.md](bench_protocol.md) | optional measurements of our own, without people | |
| [own_words.md](own_words.md) | questions that lead to your own version of sections 4 and 5 and of the yellow fields | |

All numbers come from `exp25_passive_matched.json`, `exp26_vot_literature.json` and `exp27_device_in_the_loop.json` in
`docs/results/`. If something changes, run these three experiments and `experiments/fig_infomatrix.py`, then the build
scripts. They need a few extra packages:

```powershell
python -m pip install -e ".[data,docs]"
```

## To do before 31 January 2027, 23:59 Astana time

The dates are from the 2027 rules for teams from Kazakhstan. Look at [infomatrix.asia](https://www.infomatrix.asia)
again before sending.

- [ ] Ask the organisers (infomatrix@bil.edu.kz) whether Science and Data is the right section.
- [ ] Decide whether the bench rig will be built in time (see above).
- [ ] Settle the team: 1 to 3 students from grades 7 to 12 and one supervisor. The names are in [team.py](team.py).
  Change them there and run the build scripts again.
- [ ] Every participant can explain every number in the documentation without notes.
- [ ] Every participant has run `exp25` and `exp26` and compared the output with the tables.
- [ ] Read the abstracts of all sources, and Creteur 2007, Shapiro 2011 and Reyna 2020 in full.
- [ ] Write sections 4 and 5 yourself, with the help of [own_words.md](own_words.md). According to rule A4.2.3 the
  analysis and the conclusion must be the participants' own.
- [ ] Fill in the yellow fields of the AI Use Declaration (Appendix D) and sign it.
- [ ] Change every sentence that does not describe what you did.
- [ ] If the school checks the text for similarity, leave the list of sources out of the check. Titles and DOIs match
  everywhere. Text that is already in this public repository may be reported as well, and that is your own work.
- [ ] Record the video, upload it, and open the link in a private window.
- [ ] Push the repository, so that the link in the documents shows this version.
- [ ] Fill in the form: names in Latin and Cyrillic letters, IIN, supervisor, abstract, files. After the deadline
  nothing can be replaced.

## To do before the final

Results come on 21 February 2027. The final is in Astana from 25 to 27 March, judging on the 26th.

- [ ] Rebuild poster and handout with the video link: `python docs/infomatrix/build_stand.py --video <link>`.
- [ ] Print the poster, 30 handouts and one copy of the documentation.
- [ ] Practise six minutes of slides and four minutes of questions. Everybody has to be there, and the supervisor may
  not answer.
- [ ] Practise the live demonstration: `python -m seprx live --sim`. It runs without internet. The time between two tests
  is skipped, and a whole stay takes about four minutes. The speed can be changed on the screen.
- [ ] Make sure that the laptop needs no internet. Double-sided tape on the walls and exhibits on mains voltage are not
  allowed.

## Older documents

`docs/SepRx_project_documentation.docx`, `docs/poster/kazroboproject` and `docs/presentation/kazroboproject` belong to
KazRoboProject-2026. They still show the first version of the passive analysis, so do not hand them in here.
