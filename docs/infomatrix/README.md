# Infomatrix 2027

Documents for INFOMATRIX-ASIA 2027, section Science and Data (called Applied Science Projects in 2026).

| File | For | Made by |
|---|---|---|
| [out/SepRx_Infomatrix2027_documentation.docx](out/SepRx_Infomatrix2027_documentation.docx) | application, one printed copy for the jury | `build_documentation.py` |
| [out/abstract.txt](out/abstract.txt) | application form, 150 words at most | `build_documentation.py` |
| `data/infomatrix/SepRx_Infomatrix2027_dataset.xlsx` | application, recommended by the rules. Not in git: one row per patient | `build_dataset.py` |
| [video_script.md](video_script.md) | video on YouTube, public or unlisted | |
| [out/SepRx_Infomatrix2027_slides.pptx](out/SepRx_Infomatrix2027_slides.pptx) | 10 minute interview at the final, speaker notes included | `build_slides.py` |
| [out/SepRx_Infomatrix2027_poster.pdf](out/SepRx_Infomatrix2027_poster.pdf) | stand, A0 portrait (84 x 119 cm; the limit is 165 x 125 cm) | `build_stand.py` |
| [out/SepRx_Infomatrix2027_handout.pdf](out/SepRx_Infomatrix2027_handout.pdf) | A4 handout for the jury | `build_stand.py` |
| [jury_questions.md](jury_questions.md) | practice before the final | |
| [analysis_plan.md](analysis_plan.md) | proof that the rules came before the tests, with all changes | |
| [bench_protocol.md](bench_protocol.md) | optional own measurements, without people | |

The numbers in all documents come from `docs/results/exp25_passive_matched.json` and `exp26_vot_literature.json`. After a
change of the analysis run `exp25`, `exp26`, `experiments/fig_infomatrix.py` and then the build scripts. They need
`python-docx`, `python-pptx`, `openpyxl` and `qrcode`:

```powershell
python -m pip install -e ".[data,docs]"
```

## Checklist

Dates are from the 2027 rules. Check them again on [infomatrix.asia](https://www.infomatrix.asia) before sending.

Before 31 January 2027, 23:59 Astana time (teams from Kazakhstan):

- [ ] Ask the organisers (infomatrix@bil.edu.kz) whether Science and Data is the right section for this project.
- [ ] Decide who is in the team (1 to 3 students, grades 7 to 12, one supervisor). Names are in [team.py](team.py): change them there
      and run the build scripts again.
- [ ] Every participant reads the documentation and can explain every number in it without notes.
- [ ] Every participant runs `exp25` and `exp26` and compares the output with the tables.
- [ ] Read at least the abstracts of all sources, and Creteur 2007, Shapiro 2011 and Reyna 2020 in full.
- [ ] Go through sections 4 and 5 and write the analysis and the conclusion yourselves. The rules (A4.2.3) say that they must belong to
      the participants.
- [ ] Fill in the yellow fields in Appendix C (AI Use Declaration) in your own words. Sign it.
- [ ] Correct anything in the texts that is not how you did it or how you would say it.
- [ ] Record the video and upload it. Open the link in a private window to test it.
- [ ] Push the repository, so that the link in the documents shows this version.
- [ ] Fill in the form: names in Latin and Cyrillic letters, IIN, supervisor, abstract, files. Nothing can be replaced after the
      deadline.

After the selection results on 21 February 2027 (final 25 to 27 March 2027 in Astana, judging on 26 March):

- [ ] Rebuild the poster and the handout with the video link: `python docs/infomatrix/build_stand.py --video <link>`.
- [ ] Print the poster, 30 handouts and one copy of the documentation.
- [ ] Practise: 6 minutes of slides, 4 minutes of questions. All participants must be present; the supervisor may not answer.
- [ ] Prepare the laptop so that everything works offline. No double-sided tape on the stand walls, no mains-voltage exhibits.

## Older documents

`docs/SepRx_project_documentation.docx`, `docs/poster/kazroboproject` and `docs/presentation/kazroboproject` were made for
KazRoboProject-2026 and still show the first version of the passive analysis. Do not hand them in here.
