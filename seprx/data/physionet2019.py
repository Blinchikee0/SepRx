r"""PhysioNet/CinC Challenge 2019 "Early Prediction of Sepsis from Clinical Data" — loader and labels.

Data: 40,336 ICU stays from two hospitals (training set A 20,336, set B 20,000), one pipe-separated
file per stay, one row per hour, 40 clinical variables + SepsisLabel.  License CC BY 4.0, open access.
Cite: Reyna MA et al. Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing in
Cardiology Challenge 2019. Crit Care Med 48(2):210-217 (2020); PhysioNet doi:10.13026/v64v-d857.

Download (official open S3 bucket, no login; integrity checked against S3 ETag = MD5):
    python -m seprx.data.physionet2019 download --dest data/physionet2019
    python -m seprx.data.physionet2019 build    --dest data/physionet2019     (-> one parquet file)

Labelling convention of the Challenge: SepsisLabel = 1 for t >= t_sepsis - 6 h, i.e. the label is
shifted 6 h EARLY.  Hence t_sepsis = first hour with SepsisLabel = 1 plus 6 h (onset of Sepsis-3).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import pathlib
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import List, Tuple

import numpy as np

BUCKET = "https://physionet-open.s3.amazonaws.com"
PREFIX = "challenge-2019/1.0.0/training/"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
VITALS = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2"]
LABS = ["BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN", "Alkalinephos", "Calcium", "Chloride",
        "Creatinine", "Bilirubin_direct", "Glucose", "Lactate", "Magnesium", "Phosphate", "Potassium",
        "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC", "Fibrinogen", "Platelets"]
DEMO = ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"]


def list_keys(prefix: str = PREFIX) -> List[Tuple[str, int, str]]:
    """All (key, size, md5) under the prefix, via anonymous S3 ListObjectsV2 (1000 keys per page)."""
    out, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        with urllib.request.urlopen(f"{BUCKET}/?{urllib.parse.urlencode(q)}", timeout=60) as r:
            root = ET.fromstring(r.read())
        for c in root.iter(f"{NS}Contents"):
            key = c.find(f"{NS}Key").text
            if key.endswith(".psv"):
                out.append((key, int(c.find(f"{NS}Size").text), c.find(f"{NS}ETag").text.strip('"')))
        nxt = root.find(f"{NS}NextContinuationToken")
        if nxt is None:
            return out
        token = nxt.text


_local = __import__("threading").local()


def _session():
    """One persistent HTTPS session per thread: the TLS handshake (1.5-5 s from far regions) is
    paid once per thread instead of once per 5-kB file."""
    s = getattr(_local, "s", None)
    if s is None:
        import requests
        s = requests.Session()
        s.mount("https://", requests.adapters.HTTPAdapter(pool_connections=1, pool_maxsize=1, max_retries=2))
        _local.s = s
    return s


def _fetch(item, dest: pathlib.Path, retries: int = 4):
    key, size, md5 = item
    rel = key[len(PREFIX):]
    path = dest / rel
    if path.exists() and path.stat().st_size == size:
        return "skip"
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BUCKET}/{urllib.parse.quote(key)}"
    for _ in range(retries):
        try:
            r = _session().get(url, timeout=60)
            if r.status_code != 200:
                continue
            data = r.content
            if hashlib.md5(data).hexdigest() != md5:
                continue
            tmp = path.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(path)
            return "ok"
        except Exception:  # noqa: BLE001 — network hiccup: retry
            continue
    return "fail"


def download(dest: str, workers: int = 64) -> dict:
    d = pathlib.Path(dest)
    d.mkdir(parents=True, exist_ok=True)
    keys = list_keys()
    stats = {"ok": 0, "skip": 0, "fail": 0}
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, s in enumerate(ex.map(lambda it: _fetch(it, d), keys)):
            stats[s] += 1
            if (i + 1) % 2000 == 0:
                print(f"{i + 1}/{len(keys)} {stats}", flush=True)
    stats["files"] = len(keys)
    stats["bytes"] = int(sum(k[1] for k in keys))
    print(stats, flush=True)
    return stats


def build(dest: str, out: str = None):
    """Concatenate all stays into one parquet file with columns: pid, site, hour, <vars>, SepsisLabel."""
    import pandas as pd
    d = pathlib.Path(dest)
    frames = []
    for site in ("training_setA", "training_setB"):
        for f in sorted((d / site).glob("*.psv")):
            df = pd.read_csv(f, sep="|")
            df.insert(0, "hour", np.arange(len(df), dtype=np.int16))
            df.insert(0, "site", site[-1])
            df.insert(0, "pid", f.stem)
            frames.append(df)
    allf = pd.concat(frames, ignore_index=True)
    out = out or str(d / "physionet2019.parquet")
    allf.to_parquet(out, index=False)
    print(f"{allf.pid.nunique()} stays, {len(allf)} hours -> {out}")
    return out


def load(path: str):
    import pandas as pd
    return pd.read_parquet(path)


def onsets(df) -> "pd.Series":
    """pid -> sepsis onset hour t_sepsis = first SepsisLabel==1 hour + 6 (Challenge convention)."""
    first = df.loc[df.SepsisLabel == 1].groupby("pid")["hour"].min()
    return first + 6


def main(argv=None):
    ap = argparse.ArgumentParser(prog="seprx.data.physionet2019")
    ap.add_argument("cmd", choices=["download", "build"])
    ap.add_argument("--dest", default="data/physionet2019")
    a = ap.parse_args(argv)
    if a.cmd == "download":
        download(a.dest)
    else:
        build(a.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
