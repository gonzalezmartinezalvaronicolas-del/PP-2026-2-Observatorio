"""ENIGH 2024: base minima LOCAL por hogar para estimacion con diseno en R.

Sin folios ni llaves: solo campos de diseno (est_dis, upm, factor), montos del
concentrado (TRIMESTRALES segun INEGI, Descripcion de la base de datos ENIGH
2024 NS, p. 12) y banderas de dificultad funcional grave (codigos 3 o 4) por
hogar. Mismo criterio de grupos que comparar_economia_hogares_enigh_2024.py.

Entradas locales: 05_BASE_ANALITICA/ENIGH_2024/hogares_economica_preliminar.parquet
(de construir_base_economica_enigh_2024.py) y la tabla poblacion del ZIP.
Salida LOCAL (NO versionar): 08_DOCUMENTACION/auditorias/ENIGH_2024/base_minima_enigh_2024_para_R.csv
"""
from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "01_DATOS_RAW/INEGI/ENIGH_2024/conjunto_de_datos_enigh2024_ns_csv.zip"
BASE = ROOT / "05_BASE_ANALITICA/ENIGH_2024/hogares_economica_preliminar.parquet"
OUT_DIR = ROOT / "08_DOCUMENTACION/auditorias/ENIGH_2024"
OUT = OUT_DIR / "base_minima_enigh_2024_para_R.csv"
REPORT = OUT_DIR / "exportacion_base_minima_enigh_2024.json"
KEY = ["folioviv", "foliohog"]
FUNCTIONAL = ["disc_apren", "disc_habla", "disc_acti"]
MONEY = {"ing_cor": "ing_cor_num", "gasto_mon": "gasto_mon_num",
         "salud": "salud_num", "alimentos": "alimentos_num",
         "cuidados": "cuidados_num"}


def poblacion_name(z: zipfile.ZipFile) -> str:
    found = [n for n in z.namelist()
             if "/conjunto_de_datos/" in n.lower() and n.lower().endswith(".csv")
             and Path(n).stem.lower().replace("conjunto_de_datos_", "")
             .replace("_enigh2024_ns", "") == "poblacion"]
    if len(found) != 1:
        raise ValueError("No se encontro exactamente un CSV de poblacion")
    return found[0]


def main() -> None:
    if not BASE.is_file() or not ZIP.is_file():
        raise SystemExit("Faltan la base hogar (parquet) o el ZIP ENIGH 2024")
    h = pd.read_parquet(BASE)
    if len(h) != 91414 or h.duplicated(KEY).any():
        raise ValueError("Base hogar invalida")
    with zipfile.ZipFile(ZIP) as z, z.open(poblacion_name(z)) as f:
        p = pd.read_csv(f, usecols=KEY + ["numren"] + FUNCTIONAL, dtype="string",
                        keep_default_na=False, low_memory=False, encoding="utf-8-sig")
    if len(p) != 308598:
        raise ValueError("Base poblacion invalida")
    for field in FUNCTIONAL:
        extra = set(p[field].unique()) - {"1", "2", "3", "4", "&", ""}
        if extra:
            raise ValueError(f"Codigos imprevistos en {field}: {sorted(extra)}")
    flags = p[KEY].copy()
    for field in FUNCTIONAL:
        flags[field] = p[field].isin(["3", "4"])
    flags = flags.groupby(KEY, sort=False)[FUNCTIONAL].any().reset_index()
    hh = h.merge(flags, on=KEY, how="left", validate="one_to_one")
    if hh[FUNCTIONAL].isna().any().any():
        raise ValueError("Union hogar-persona incompleta")

    out = pd.DataFrame({
        "est_dis": hh["est_dis"].astype("string"),
        "upm": hh["upm"].astype("string"),
        "factor": pd.to_numeric(hh["factor"], errors="coerce"),
        "tot_integ": pd.to_numeric(hh["tot_integ"], errors="coerce"),
    })
    for name, field in MONEY.items():
        out[name] = pd.to_numeric(hh[field], errors="coerce")
    out["grave_apren"] = hh["disc_apren"].astype(int)
    out["grave_habla"] = hh["disc_habla"].astype(int)
    out["grave_acti"] = hh["disc_acti"].astype(int)
    out["grave_alguna"] = hh[FUNCTIONAL].any(axis=1).astype(int)
    if out.isna().any().any():
        raise ValueError("Valores faltantes en la base minima")
    if (out.factor <= 0).any() or (out.tot_integ < 1).any():
        raise ValueError("Factor o tamano de hogar invalido")
    # Mezclar filas para que el orden no reproduzca el de los folios.
    out = out.sample(frac=1.0, random_state=20241).reset_index(drop=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False, encoding="utf-8")
    report = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "estado": "EXPORTACION_LOCAL_NO_PUBLICABLE",
        "hogares": int(len(out)),
        "estratos": int(out.est_dis.nunique()),
        "upm": int(out[["est_dis", "upm"]].drop_duplicates().shape[0]),
        "hogares_grave_alguna": int(out.grave_alguna.sum()),
        "periodo_montos": "trimestral (INEGI, Descripcion de la base de datos ENIGH 2024 NS, p. 12)",
        "sin_llaves": True,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("BASE LOCAL (NO VERSIONAR):", OUT)


if __name__ == "__main__":
    main()
