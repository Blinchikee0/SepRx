"""Download the 3D models of bought parts that are listed in models.csv.

    python hardware/cad/vendor/fetch.py           # fetch what is missing, then compare checksums
    python hardware/cad/vendor/fetch.py --pin     # also write the checksum of new files into models.csv

The files are kept in the repository, so this is only needed after adding a line to the table. LICENCES.md says who
made them and under which terms.
"""
import csv
import hashlib
import pathlib
import sys
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
TABLE, STEP = HERE / "models.csv", HERE / "step"
BASE = {
    "kicad": "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/9.0.0/",
    "adafruit": "https://raw.githubusercontent.com/adafruit/Adafruit_CAD_Parts/0be074c1c4855bdb660f1d18809d5897756d6f3c/",
}


def rows():
    with open(TABLE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(row):
    url = BASE[row["library"]] + urllib.parse.quote(row["path"])
    request = urllib.request.Request(url, headers={"User-Agent": "cad-model-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=60) as r:
        data = r.read()
    if b"ISO-10303-21" not in data[:200]:
        raise ValueError("this is not a STEP file")
    (STEP / (row["model"] + ".step")).write_bytes(data)


def main():
    table, bad = rows(), 0
    STEP.mkdir(exist_ok=True)
    for row in table:
        path = STEP / (row["model"] + ".step")
        try:
            if not path.exists():
                download(row)
                print("fetched", row["model"], path.stat().st_size)
            if not row["sha256"] and "--pin" in sys.argv:
                row["sha256"] = digest(path)
            if row["sha256"] != digest(path):
                bad += 1
                print("checksum differs:", row["model"])
        except (OSError, ValueError) as err:
            bad += 1
            print("failed:", row["model"], err)
    if "--pin" in sys.argv:
        with open(TABLE, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(table[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(table)
    print(len(table), "models,", bad, "problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
