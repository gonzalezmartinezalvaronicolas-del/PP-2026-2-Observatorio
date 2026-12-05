"""ENASIC 2022: prueba de universo, factor y base de UPM antes de difundir.

Tres comprobaciones, solo con resultados agregados:

1. FACTOR / UNIVERSO. Suma de FAC_CUI en TPOB_CUI y en el dominio P6_1=1,
   proporcion de mujeres y cansancio/horas por sexo, frente a cifras del
   boletin INEGI ENASIC 2022 (comunicado 2023): 31.7 millones de personas
   cuidadoras de 15+ (75.1 % mujeres); 2.8 millones de personas cuidadoras
   principales de poblacion con discapacidad o dependencia; cansancio 39.1 %
   mujeres / 15.2 % hombres; horas promedio de cuidadoras(es) principales
   38.9 mujeres / 30.6 hombres. Si coinciden, se confirma empiricamente que
   FAC_CUI expande a esos universos y que P6_1=1 corresponde al dominio.
2. BASE DE UPM. Compara las UPM/estratos de TVIVIENDA (muestra completa de
   viviendas) con las presentes en TPOB_CUI.
3. SENSIBILIDAD DE VARIANZA. Recalcula EE Taylor de los 7 indicadores del
   dominio con (a) las UPM de TPOB_CUI y (b) TODAS las UPM de TVIVIENDA
   (las ausentes aportan cero). Si (b) difiere, la base correcta es (b).

Entradas locales: 04_DATOS_LIMPIOS/ENASIC_2022/{tpob_cui,tvivienda}.parquet
(de limpiar_enasic.py). Salida: 08_DOCUMENTACION/auditorias/ENASIC_2022/
auditoria_universo_factor_enasic_2022.json (solo agregados).

Uso: python 03_ETL/auditar_universo_factor_enasic_2022.py [--datos DIR --salida X.json]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "04_DATOS_LIMPIOS/ENASIC_2022"
OUT = ROOT / "08_DOCUMENTACION/auditorias/ENASIC_2022/auditoria_universo_factor_enasic_2022.json"
PUBLISHED = {
    "personas_cuidadoras_15_mas": 31.7e6,
    "porcentaje_mujeres_cuidadoras": 75.1,
    "cuidadoras_principales_discapacidad_dependencia": 2.8e6,
    "cansancio_mujeres_pct": 39.1,
    "cansancio_hombres_pct": 15.2,
    "horas_principales_mujeres": 38.9,
    "horas_principales_hombres": 30.6,
}
SOURCE_NOTE = ("INEGI, comunicado de prensa ENASIC 2022 (2023): "
               "https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2023/enasic/ENASIC_23.pdf")
METRICS = {
    "cansancio_si": lambda d: d.P6_11_3.eq("1"),
    "dejar_trabajo_si": lambda d: d.P6_12_2.eq("1"),
    "jornada_horario_si": lambda d: d.P6_12_5.eq("1"),
    "alguna_dos_afectaciones_laborales": lambda d: d.P6_12_2.eq("1") | d.P6_12_5.eq("1"),
    "cuidado_40_horas_o_mas": lambda d: pd.to_numeric(d.P6_7, errors="coerce").ge(40),
    "sin_apoyo_familiar": lambda d: d.P6_8.eq("2"),
    "insatisfaccion_tiempo_libre": lambda d: d.P6_39_1.eq("2"),
}
SEX_CANDIDATES = ["SEXO", "SEXO_CUI", "SEX"]


def taylor_se(strata, psu, w, dom, y, extra_psu: pd.DataFrame | None = None):
    den = float(np.sum(w * dom))
    ratio = float(np.sum(w * dom * y) / den)
    z = w * dom * (y - ratio)
    t = pd.DataFrame({"h": strata, "j": psu, "z": z}).groupby(["h", "j"]).z.sum().reset_index()
    if extra_psu is not None:
        missing = extra_psu.merge(t[["h", "j"]], on=["h", "j"], how="left", indicator=True)
        missing = missing.loc[missing._merge == "left_only", ["h", "j"]].assign(z=0.0)
        t = pd.concat([t, missing], ignore_index=True)
    n_h = t.groupby("h").z.transform("size")
    if (n_h < 2).any():
        raise ValueError("Estrato con una sola UPM en la base de diseno")
    c = t.z - t.groupby("h").z.transform("mean")
    return ratio, float(np.sqrt(np.sum(n_h / (n_h - 1) * c ** 2)) / den), int(len(t))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, default=DATA)
    ap.add_argument("--salida", type=Path, default=OUT)
    args = ap.parse_args()
    cui = pd.read_parquet(args.datos / "tpob_cui.parquet")
    viv = pd.read_parquet(args.datos / "tvivienda.parquet", columns=["EST_DIS", "UPM_DIS"])
    for f in ("EST_DIS", "UPM_DIS", "FAC_CUI", "P6_1"):
        if f not in cui.columns:
            raise ValueError(f"Falta {f} en TPOB_CUI")
    sex_col = next((c for c in SEX_CANDIDATES if c in cui.columns), None)
    w = pd.to_numeric(cui.FAC_CUI, errors="coerce").to_numpy(float)
    if not np.isfinite(w).all() or (w <= 0).any():
        raise ValueError("FAC_CUI invalido")
    dom = cui.P6_1.eq("1").to_numpy(float)
    result: dict = {"fecha_utc": datetime.now(timezone.utc).isoformat(),
                    "fuente_referencias": SOURCE_NOTE, "registros_tpob_cui": int(len(cui)),
                    "registros_dominio_p6_1": int(dom.sum())}

    # 1) Factor / universo.
    checks = {"suma_fac_cui_total": float(w.sum()),
              "suma_fac_cui_dominio_p6_1": float((w * dom).sum())}
    checks["relativo_total_vs_31_7_millones"] = checks["suma_fac_cui_total"] / PUBLISHED["personas_cuidadoras_15_mas"]
    checks["relativo_dominio_vs_2_8_millones"] = checks["suma_fac_cui_dominio_p6_1"] / PUBLISHED["cuidadoras_principales_discapacidad_dependencia"]
    if sex_col:
        women = cui[sex_col].eq("2").to_numpy(float)
        men = cui[sex_col].eq("1").to_numpy(float)
        checks["variable_sexo"] = sex_col
        checks["porcentaje_mujeres_total"] = float(100 * (w * women).sum() / w.sum())
        checks["porcentaje_mujeres_dominio"] = float(100 * (w * women * dom).sum() / (w * dom).sum())
        hours = pd.to_numeric(cui.P6_7, errors="coerce").fillna(0).to_numpy(float)
        tired = cui.P6_11_3.eq("1").to_numpy(float)
        for label, s in (("mujeres", women), ("hombres", men)):
            dd = dom * s
            checks[f"cansancio_{label}_dominio_pct"] = float(100 * (w * dd * tired).sum() / (w * dd).sum())
            checks[f"horas_promedio_{label}_dominio_p6_7_98_como_98"] = float((w * dd * hours).sum() / (w * dd).sum())
    else:
        checks["variable_sexo"] = "NO_ENCONTRADA: revisar diccionario TPOB_CUI"
    checks["referencias_publicadas"] = PUBLISHED
    result["factor_y_universo"] = checks

    # 2) Base de UPM.
    viv_psu = viv[["EST_DIS", "UPM_DIS"]].drop_duplicates().rename(columns={"EST_DIS": "h", "UPM_DIS": "j"})
    cui_psu = cui[["EST_DIS", "UPM_DIS"]].drop_duplicates().rename(columns={"EST_DIS": "h", "UPM_DIS": "j"})
    merged = viv_psu.merge(cui_psu, on=["h", "j"], how="outer", indicator=True)
    result["base_upm"] = {
        "upm_tvivienda": int(len(viv_psu)), "estratos_tvivienda": int(viv_psu.h.nunique()),
        "upm_tpob_cui": int(len(cui_psu)), "estratos_tpob_cui": int(cui_psu.h.nunique()),
        "upm_en_tvivienda_sin_cuidadores": int((merged._merge == "left_only").sum()),
        "upm_en_tpob_cui_no_en_tvivienda": int((merged._merge == "right_only").sum()),
    }

    # 3) Sensibilidad de la varianza a la base de UPM.
    strata, psu = cui.EST_DIS.to_numpy(), cui.UPM_DIS.to_numpy()
    rows = []
    for name, fn in METRICS.items():
        y = fn(cui).fillna(False).to_numpy(float)
        r_a, se_a, n_a = taylor_se(strata, psu, w, dom, y)
        r_b, se_b, n_b = taylor_se(strata, psu, w, dom, y, extra_psu=viv_psu)
        rows.append({"indicador": name, "estimacion": r_a,
                     "ee_base_tpob_cui": se_a, "upm_base_tpob_cui": n_a,
                     "ee_base_tvivienda": se_b, "upm_base_tvivienda": n_b,
                     "razon_ee_b_sobre_a": se_b / se_a,
                     "cv_base_tvivienda": se_b / r_a if r_a > 0 else None})
    result["sensibilidad_varianza"] = rows
    result["advertencias"] = [
        "Resultados agregados; los microdatos permanecen locales.",
        "Coincidir con totales publicados confirma el factor, no certifica todas las rutas del cuestionario.",
        "P6_7 tiene tope 98 (98 o mas): la media con 98 es cota inferior.",
        "ENASIC no identifica discapacidad intelectual.",
    ]
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("factor_y_universo", "base_upm")}, ensure_ascii=False, indent=2))
    for r in rows:
        print(f"{r['indicador']}: est={r['estimacion']:.4f} ee_a={r['ee_base_tpob_cui']:.4f} "
              f"ee_b={r['ee_base_tvivienda']:.4f} razon={r['razon_ee_b_sobre_a']:.3f}")
    print("REPORTE:", args.salida)


if __name__ == "__main__":
    main()
