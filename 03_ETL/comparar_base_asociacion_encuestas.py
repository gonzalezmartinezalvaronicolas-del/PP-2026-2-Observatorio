"""Comparación DESCRIPTIVA de la base de la asociación con ENUT 2024, ENASIC 2022 y ENIGH 2024.

No hay unión de registros: las encuestas son anónimas y no comparten llaves
con la asociación. Solo se comparan indicadores construidos con definiciones
lo más cercanas posible; cada fila declara su nivel de equivalencia:

- EQUIVALENTE_APROXIMADO: misma magnitud y unidad, distinta pregunta o universo.
- PROXY: concepto relacionado, no la misma medición.
- COCIENTE_INVARIANTE_AL_PERIODO: solo ENIGH; se comparan cocientes gasto/ingreso
  porque el periodo de referencia de los montos ENIGH sigue PENDIENTE de
  confirmar. No se convierten montos ENIGH a pesos mensuales.

Entradas: base local (10_ASOCIACION_RESTRINGIDO/, no versionada) y agregados
locales revisados en 08_DOCUMENTACION/auditorias/{ENUT_2024,ENASIC_2022,ENIGH_2024}.
Salida: comparacion_base_asociacion_encuestas.csv/.json en
08_DOCUMENTACION/auditorias/ASOCIACION/ (local).

Los intervalos Wilson de la base solo tienen sentido si los 50 perfiles son
registros reales; aun así describen a las familias de una sede, no a una población.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE_DEFECTO = ROOT / "10_ASOCIACION_RESTRINGIDO" / "base_asociacion_fse.csv"
AGREGADOS = ROOT / "08_DOCUMENTACION" / "auditorias"
OUT = AGREGADOS / "ASOCIACION"
GRUPO_ENIGH = "alguna_dificultad_recordar_concentrarse"  # el más cercano a DI; no la identifica


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    medio = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(100 * (centro - medio), 1), round(100 * (centro + medio), 1))


def prop(mask: pd.Series) -> dict:
    k, n = int(mask.sum()), int(mask.notna().sum())
    lo, hi = wilson(k, n)
    return {"base_valor": round(100 * k / n, 1), "base_k": k, "base_n": n, "base_ic95_wilson": f"{lo}–{hi}"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", type=Path, default=BASE_DEFECTO)
    ap.add_argument("--agregados", type=Path, default=AGREGADOS)
    ap.add_argument("--salida", type=Path, default=OUT)
    a = ap.parse_args()

    df = pd.read_csv(a.base, encoding="utf-8-sig", dtype=str)
    n = lambda c: pd.to_numeric(df[c])  # noqa: E731
    h_sem = n("horas_cuidado_dia") * 7

    with (a.agregados / "ENASIC_2022" / "hallazgos_preliminares_cuidados.csv").open(encoding="utf-8-sig") as f:
        enasic = {r["indicador_exploratorio"]: r for r in csv.DictReader(f)}
    with (a.agregados / "ENUT_2024" / "indicadores_cuidados_ponderados_preliminares.csv").open(encoding="utf-8-sig") as f:
        enut = {(r["grupo"], r["variable"], r["medida"]): r for r in csv.DictReader(f)}
    enigh = json.loads((a.agregados / "ENIGH_2024" / "comparacion_economica_exploratoria.json").read_text(encoding="utf-8"))
    g = enigh["grupos"][GRUPO_ENIGH]["variables"]

    filas: list[dict] = []

    def fila(**kw) -> None:
        filas.append({"indicador": "", "fuente": "", "definicion_base": "", "definicion_fuente": "",
                      "base_valor": "", "base_k": "", "base_n": "", "base_ic95_wilson": "",
                      "fuente_valor": "", "fuente_ic95": "", "unidad": "", "equivalencia": "",
                      "nivel_evidencia_fuente": "", "advertencia": "", **kw})

    # ---- ENUT 2024: horas semanales de cuidado ----
    for grupo, filtro, etiqueta in (("total", slice(None), "todas las personas cuidadoras"),
                                    ("mujeres", df["parentesco_cuidador"] == "Madre", "madres"),
                                    ("hombres", df["parentesco_cuidador"] == "Padre", "padres")):
        r = enut[(grupo, "cuid_esp_int_hog_con_cp", "media_condicional_unidad_original")]
        hs = h_sem[filtro]
        fila(indicador=f"horas_semanales_cuidado_media__{grupo}", fuente="ENUT 2024",
             definicion_base=f"media de horas_cuidado_dia × 7, {etiqueta}",
             definicion_fuente=f"cuid_esp_int_hog_con_cp, media condicional, {grupo}",
             base_valor=round(float(hs.mean()), 1), base_n=int(hs.size),
             fuente_valor=round(float(r["estimacion"]), 2),
             fuente_ic95=f"{float(r['lim_inf_95']):.2f}–{float(r['lim_sup_95']):.2f}",
             unidad="horas por semana", equivalencia="EQUIVALENTE_APROXIMADO",
             nivel_evidencia_fuente="ESTIMACION_PONDERADA_PRELIMINAR",
             advertencia=("La base pregunta horas de cuidado al día (incluye supervisión); ENUT mide "
                          "horas de una actividad específica en la semana de referencia. Madre/padre "
                          "se usa como aproximación de mujer/hombre."))
    # ---- ENASIC 2022 ----
    pares = [
        ("horas_40_o_mas", h_sem >= 40, "horas_cuidado_dia × 7 ≥ 40", "EQUIVALENTE_APROXIMADO",
         "ENASIC pregunta horas exclusivas a la semana; la base, horas al día."),
        ("afectacion_laboral_alguna_dos_opciones", df["reduccion_laboral"] == "Sí",
         "reduccion_laboral = Sí", "PROXY",
         "ENASIC suma dos opciones de P6_12; la base solo registra reducción de jornada."),
        ("sin_apoyo_economico_o_especie_familiar",
         (df["apoyo_entre_familias"] == "Ninguno") & (df["cuidado_alternativo"] == "Ninguno"),
         "apoyo_entre_familias = Ninguno y cuidado_alternativo = Ninguno", "PROXY",
         "ENASIC pregunta por apoyo económico o en especie de la propia familia; la base registra "
         "apoyo entre familias de la sede y relevo en el cuidado. No es la misma medición."),
    ]
    for clave, mask, defb, eq, adv in pares:
        r = enasic[clave]
        fila(indicador=clave, fuente="ENASIC 2022", definicion_base=defb,
             definicion_fuente=r["definicion"], **prop(mask),
             fuente_valor=float(r["porcentaje_muestral_sin_ponderar"]),
             fuente_ic95="no aplica (muestral sin ponderar)", unidad="% de personas cuidadoras",
             equivalencia=eq, nivel_evidencia_fuente=r["validacion"], advertencia=adv)
    # ---- ENIGH 2024: cocientes ----
    for rubro_b, rubro_e, nombre in (("alimentacion_mxn_mes", "gasto_alimentacion", "alimentacion"),
                                     ("gasto_medico_mxn_mes", "gasto_salud", "salud")):
        cociente_b = n(rubro_b) / n("ingreso_hogar_mxn_mes")
        cociente_e = g[rubro_e]["mediana_sin_ponderar"] / g["ingreso_corriente"]["mediana_sin_ponderar"]
        fila(indicador=f"cociente_gasto_{nombre}_ingreso", fuente="ENIGH 2024",
             definicion_base=f"mediana por hogar de {rubro_b} / ingreso_hogar_mxn_mes",
             definicion_fuente=f"mediana {rubro_e} / mediana ingreso_corriente, grupo {GRUPO_ENIGH} (sin ponderar)",
             base_valor=round(100 * float(cociente_b.median()), 1), base_n=int(cociente_b.size),
             fuente_valor=round(100 * cociente_e, 1), fuente_ic95="no aplica (sin ponderar)",
             unidad="% del ingreso", equivalencia="COCIENTE_INVARIANTE_AL_PERIODO",
             nivel_evidencia_fuente=enigh["estado"],
             advertencia=("Periodo de montos ENIGH PENDIENTE: solo se comparan cocientes, nunca niveles. "
                          "Cociente de medianas ≠ mediana de cocientes. ENIGH no identifica DI; el ingreso "
                          "corriente ENIGH incluye rubros que la base no capta."))

    a.salida.mkdir(parents=True, exist_ok=True)
    with (a.salida / "comparacion_base_asociacion_encuestas.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    (a.salida / "comparacion_base_asociacion_encuestas.json").write_text(json.dumps(
        {"estado": "COMPARACION_DESCRIPTIVA_SIN_UNION_DE_REGISTROS",
         "origen_base": "PENDIENTE_CONFIRMAR", "filas": filas}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in filas:
        print(f"{r['indicador']:<48} base {r['base_valor']:>6}  fuente {r['fuente_valor']:>6}  {r['equivalencia']}")


if __name__ == "__main__":
    main()
