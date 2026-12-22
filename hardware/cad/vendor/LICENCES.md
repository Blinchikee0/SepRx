# Where the 3D models come from

`models.csv` lists every file with its source path, licence and checksum. None of these models was drawn for this project.

| Library | Author | Licence | Version |
|---|---|---|---|
| [kicad-packages3D](https://gitlab.com/kicad/libraries/kicad-packages3D) | KiCad Library Team | [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad library exception](https://www.kicad.org/libraries/license/) | 9.0.0 |
| [Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts) | Adafruit Industries | [MIT](https://github.com/adafruit/Adafruit_CAD_Parts/blob/main/LICENSE) | commit 0be074c |

The files in `step/` are unchanged. Two files in `derived/` were modified for this project by `prepare.py`:

- `to220_cut.step`: KiCad model of the TO-220 package, leads cut 3 mm under the board. Licence as the original.
- `jst_sh4.step`: the JST SH socket taken out of the Adafruit SHT40 board model. Licence as the original.

`meshes.npz` holds the same models as triangles. `../fusion/SepRx_*.step` contain copies of them inside the assemblies. The KiCad
part of this folder stays under CC-BY-SA 4.0, whatever the licence of the rest of the repository.

Dimensions, not files, were taken from: the board files of the SparkFun AD8232 (CC-BY-SA 3.0) and Adafruit TMP117 boards, the
Espressif drawing of the ESP32-S3-DevKitC-1, the Raspberry Pi 5 STEP model and the drawing of the Global Shutter Camera, and the
data sheets of Bourns (MF-R160) and Schneider Electric (XB4BS8444).
