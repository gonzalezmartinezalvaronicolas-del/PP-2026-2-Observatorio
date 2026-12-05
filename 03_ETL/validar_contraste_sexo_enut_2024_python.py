"""Verifica SIN R los 8 contrastes mujeres - hombres de ENUT 2024.

Implementacion independiente (numpy/pandas) de la varianza Taylor de una
diferencia de razones entre dominios que comparten estratos y UPM:

    D = R_M - R_H,   z_i = w_i [d_Mi (y_i - R_M x_i) / X_M - d_Hi (y_i - R_H x_i) / X_H]
    V(D) = sum_h n_h/(n_h-1) sum_j (z_hj - zbar_h)^2

donde z_hj es la suma de z_i en la UPM j del estrato h (todas las UPM de la
muestra completa, con aportacion cero fuera del dominio). Asi se incluye la
covarianza entre mujeres y hombres que el calculo "bajo independencia" omite.

Entradas locales NO versionadas en 08_DOCUMENTACION/auditorias/ENUT_2024:
base_minima_enut_2024_para_R.csv y contrastes_sexo_enut_2024.csv (de R).
Salida: solo un JSON agregado.

Uso: python 03_ETL/validar_contraste_sexo_enut_2024_python.py
     [--insumo X.csv --contrastes Y.csv --salida Z.json --n 74053]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "08_DOCUMENTACION/auditorias/ENUT_2024"
VARIABLES = ["cuid_esp_int_hog_sin_cp", "cuid_esp_int_hog_con_cp",
             "trab_no_rem_cuid_hog", "cuid_esp_disc_enf"]
TOLERANCE = 1e-8


def taylor_variance(strata: np.ndarray, psu: np.ndarray, z: np.ndarray) -> float:
    frame = pd.DataFrame({"h": strata, "j": psu, "z": z})
    totals = frame.groupby(["h", "j"], sort=False).z.sum().reset_index()
    n_h = totals.groupby("h").z.transform("size")
    if (n_h < 2).any():
        raise ValueError("Estrato con una sola UPM en la muestra completa")
    centred = totals.z - totals.groupby("h").z.transform("mean")
    return float(np.sum(n_h / (n_h - 1) * centred ** 2))


def domain_ratio(w, dom, y, x):
    num, den = np.sum(w * dom * y), np.sum(w * dom * x)
    if den <= 0:
        raise ValueError("Denominador no positivo")
    ratio = num / den
    return ratio, w * dom * (y - ratio * x) / den


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--insumo", type=Path, default=DIRECTORY / "base_minima_enut_2024_para_R.csv")
    parser.add_argument("--contrastes", type=Path, default=DIRECTORY / "contrastes_sexo_enut_2024.csv")
    parser.add_argument("--salida", type=Path, default=DIRECTORY / "validacion_contrastes_sexo_python_R.json")
    parser.add_argument("--n", type=int, default=74053)
    args = parser.parse_args()
    if not args.insumo.is_file() or not args.contrastes.is_file():
        raise SystemExit("Faltan insumo local o resultados de R")

    data = pd.read_csv(args.insumo, dtype={"est_dis": "string", "upm_dis": "string",
                                           "sexo": "string"})
    r = pd.read_csv(args.contrastes)
    if len(data) != args.n or len(r) != 8:
        raise ValueError("Conteos inesperados")
    if set(data.sexo.unique()) != {"1", "2"}:
        raise ValueError("Codigos sexo inesperados")
    w = data.fac_per.to_numpy(dtype=float)
    if not np.isfinite(w).all() or (w <= 0).any():
        raise ValueError("FAC_PER invalido")
    strata = data.est_dis.to_numpy()
    psu = data.upm_dis.to_numpy()
    women = data.sexo.eq("2").to_numpy(dtype=float)
    men = data.sexo.eq("1").to_numpy(dtype=float)

    max_gap = {"diferencia": 0.0, "ee_diferencia": 0.0, "ee_independencia": 0.0,
               "covarianza": 0.0}
    detail = []
    for row in r.itertuples(index=False):
        if row.variable not in VARIABLES:
            raise ValueError(f"Variable desconocida {row.variable}")
        raw = data[row.variable].to_numpy(dtype=float)
        if not np.isfinite(raw).all() or (raw < 0).any():
            raise ValueError(f"Tiempo invalido {row.variable}")
        active = (raw > 0).astype(float)
        if row.medida == "participacion_porcentaje":
            y, x, scale = active, np.ones_like(raw), 100.0
        elif row.medida == "media_condicional_unidad_original":
            y, x, scale = raw, active, 1.0
        else:
            raise ValueError(f"Medida desconocida {row.medida}")
        r_m, z_m = domain_ratio(w, women, y, x)
        r_h, z_h = domain_ratio(w, men, y, x)
        var_m = taylor_variance(strata, psu, z_m)
        var_h = taylor_variance(strata, psu, z_h)
        var_d = taylor_variance(strata, psu, z_m - z_h)
        cov = (var_m + var_h - var_d) / 2.0
        diff = (r_m - r_h) * scale
        se_d = np.sqrt(var_d) * scale
        se_ind = np.sqrt(var_m + var_h) * scale
        gaps = {
            "diferencia": abs(diff - row.diferencia_m_menos_h),
            "ee_diferencia": abs(se_d - row.ee_diferencia_diseno),
            "ee_independencia": abs(se_ind - row.ee_diferencia_bajo_independencia),
            "covarianza": abs(cov * scale ** 2 - row.covarianza_mh),
        }
        for key, gap in gaps.items():
            if not np.isfinite(gap) or gap > TOLERANCE * max(1.0, abs(diff)):
                raise ValueError(f"Discrepancia {key} en {row.variable}/{row.medida}: {gap}")
            max_gap[key] = max(max_gap[key], gap)
        detail.append({"variable": row.variable, "medida": row.medida,
                       "diferencia_m_menos_h": diff, "ee_diseno": se_d,
                       "ee_bajo_independencia": se_ind,
                       "razon_ee": se_d / se_ind})

    report = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "estado": "COINCIDENCIA_NUMERICA_8_DE_8_CONTRASTES",
        "metodo": "Taylor de conglomerados ultimos; diferencia de razones de dominio con covarianza",
        "origen": "Python numpy/pandas, independiente de R survey",
        "n_registros": int(len(data)),
        "contrastes_verificados": len(detail),
        "diferencias_maximas_vs_R": max_gap,
        "detalle": detail,
        "advertencias": [
            "Validacion numerica, NO certificacion oficial del INEGI.",
            "cuid_esp_disc_enf mide ayuda a otros hogares; no identifica discapacidad intelectual.",
            "Una diferencia significativa por sexo es descriptiva: no implica causa.",
            "Los microdatos permanecen locales.",
        ],
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("VALIDACION CONTRASTES COMPLETADA:", len(detail), "de 8")
    print("DIFERENCIAS MAXIMAS:", max_gap)
    print("REPORTE:", args.salida)


if __name__ == "__main__":
    main()
