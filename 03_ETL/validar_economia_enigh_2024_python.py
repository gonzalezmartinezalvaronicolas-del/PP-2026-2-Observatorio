"""Verifica SIN R las medias ponderadas ENIGH 2024 y sus contrastes.

Recalcula con numpy/pandas, de forma independiente, las medias trimestrales
por grupo, las diferencias con/sin dificultad grave y sus errores estandar
Taylor (conglomerados ultimos; estratos con una UPM centrados en la media
global de UPM, como survey.lonely.psu="adjust"). Las medianas no se
reproducen aqui (dependen del metodo de Woodruff de R) y se declaran asi.

Uso: python 03_ETL/validar_economia_enigh_2024_python.py
     [--insumo X.csv --resultados Y.csv --salida Z.json --n 91414]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "08_DOCUMENTACION/auditorias/ENIGH_2024"
MONEY = {"ingreso_corriente": "ing_cor", "gasto_monetario": "gasto_mon",
         "gasto_salud": "salud", "gasto_alimentacion": "alimentos",
         "gasto_rubro_cuidados": "cuidados"}
GROUPS = {"alguna_dificultad_grave": "grave_alguna",
          "dificultad_grave_recordar_concentrarse": "grave_apren",
          "dificultad_grave_hablar_comunicarse": "grave_habla",
          "dificultad_grave_actividades_cotidianas": "grave_acti"}
TOLERANCE = 1e-7


def taylor_variance(strata, psu, z) -> float:
    frame = pd.DataFrame({"h": strata, "j": psu, "z": z})
    t = frame.groupby(["h", "j"], sort=False).z.sum().reset_index()
    n_h = t.groupby("h").z.transform("size").to_numpy()
    centre = t.groupby("h").z.transform("mean").to_numpy().copy()
    lonely = n_h == 1
    centre[lonely] = t.z.mean()          # lonely.psu = "adjust"
    scale = np.where(lonely, 1.0, n_h / np.maximum(n_h - 1, 1))
    return float(np.sum(scale * (t.z.to_numpy() - centre) ** 2))


def domain_mean(w, dom, y):
    den = np.sum(w * dom)
    mean = np.sum(w * dom * y) / den
    return mean, w * dom * (y - mean) / den


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--insumo", type=Path, default=DIRECTORY / "base_minima_enigh_2024_para_R.csv")
    ap.add_argument("--resultados", type=Path, default=DIRECTORY / "economia_hogares_ponderada_enigh_2024.csv")
    ap.add_argument("--salida", type=Path, default=DIRECTORY / "validacion_economia_python_R_enigh_2024.json")
    ap.add_argument("--n", type=int, default=91414)
    args = ap.parse_args()
    d = pd.read_csv(args.insumo, dtype={"est_dis": "string", "upm": "string"})
    r = pd.read_csv(args.resultados)
    if len(d) != args.n:
        raise ValueError("Conteo inesperado")
    w = d.factor.to_numpy(float)
    strata, psu = d.est_dis.to_numpy(), d.upm.to_numpy()
    checked, max_est, max_se = 0, 0.0, 0.0

    def compare(sel, est, se):
        nonlocal checked, max_est, max_se
        if len(sel) != 1:
            raise ValueError("Fila de R ausente o duplicada")
        ge = abs(est - sel.estimacion.iloc[0]); gs = abs(se - sel.error_estandar.iloc[0])
        if ge > TOLERANCE * max(1, abs(est)) or gs > TOLERANCE * max(1, se):
            raise ValueError(f"Discrepancia: {sel.iloc[0].to_dict()} vs {est}, {se}")
        max_est, max_se = max(max_est, ge / max(1, abs(est))), max(max_se, gs / max(1, se))
        checked += 1

    ones = np.ones(len(d))
    for label in ("ingreso_corriente", "gasto_monetario"):
        m, z = domain_mean(w, ones, d[MONEY[label]].to_numpy(float))
        compare(r[(r.bloque == "control_nacional") & (r.variable == label)], m,
                np.sqrt(taylor_variance(strata, psu, z)))
    for gname, gvar in GROUPS.items():
        g1 = d[gvar].to_numpy(float); g0 = 1.0 - g1
        for label, field in MONEY.items():
            y = d[field].to_numpy(float)
            m1, z1 = domain_mean(w, g1, y)
            m0, z0 = domain_mean(w, g0, y)
            base = r[(r.grupo == gname) & (r.variable == label)]
            compare(base[(base.medida == "media_trimestral") & (base.valor_grupo == 1)],
                    m1, np.sqrt(taylor_variance(strata, psu, z1)))
            compare(base[(base.medida == "media_trimestral") & (base.valor_grupo == 0)],
                    m0, np.sqrt(taylor_variance(strata, psu, z0)))
            compare(base[base.medida == "diferencia_media_con_menos_sin"],
                    m1 - m0, np.sqrt(taylor_variance(strata, psu, z1 - z0)))
    report = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "estado": f"COINCIDENCIA_NUMERICA_{checked}_ESTIMADORES",
        "alcance": "medias trimestrales por grupo, diferencias y controles nacionales; medianas no reproducidas",
        "diferencia_relativa_maxima_estimacion": max_est,
        "diferencia_relativa_maxima_error_estandar": max_se,
        "advertencias": ["Validacion numerica, NO certificacion INEGI.",
                         "Dificultad funcional grave no equivale a discapacidad intelectual.",
                         "Diferencias descriptivas; sin control de confusores salvo tamano del hogar."],
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(report["estado"], "| max rel est:", max_est, "| max rel ee:", max_se)


if __name__ == "__main__":
    main()
