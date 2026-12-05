"""Validación de la base de perfiles de la asociación aliada — PP 2026-2.

Lee la base LOCAL (no versionada; vive en 10_ASOCIACION_RESTRINGIDO/, excluida
por .gitignore) y escribe un informe AGREGADO en
08_DOCUMENTACION/auditorias/ASOCIACION/ (también local).

Revisa:
1. Estructura: 86 columnas esperadas, folios únicos, sin vacíos.
2. Dominios: categorías permitidas y rangos numéricos.
3. Consistencia entre columnas (reglas R01–R16).
4. Señales sobre el ORIGEN de los datos (registro real vs. perfiles construidos).
5. Riesgo de reidentificación (k-anonimato con cuasi-identificadores).

No imprime filas completas; las incidencias se reportan por folio y regla.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE_DEFECTO = ROOT / "10_ASOCIACION_RESTRINGIDO" / "base_asociacion_fse.csv"
OUT = ROOT / "08_DOCUMENTACION" / "auditorias" / "ASOCIACION"

SI_NO = {"Sí", "No"}
DOMINIOS: dict[str, set[str]] = {
    "grupo_etario": {"10–17", "18–29", "30–39", "40–50"},
    "condicion": {"Síndrome de Down", "Discapacidad intelectual sin especificación"},
    "cuidado_alternativo": {"Ninguno", "Ocasional", "Regular"},
    "carga_cuidados": {"Baja", "Moderada", "Alta", "Muy alta"},
    "agotamiento_fisico": {"Bajo", "Medio", "Alto"},
    "agotamiento_emocional": {"Bajo", "Medio", "Alto"},
    "parentesco_cuidador": {"Madre", "Padre", "Abuela", "Abuelo", "Hermana", "Hermano", "Otro"},
    "segmento_economico": {"Recursos escasos", "Estabilidad limitada", "Solvencia alta"},
    "cobertura_medica": {"Pública", "Privada", "Sin cobertura"},
    "apoyo_entre_familias": {"Ninguno", "En especie", "Acompañamiento"},
    "alimentacion": {"Independiente", "Con apoyo", "Apoyo total"},
    "vestido": {"Independiente", "Con apoyo", "Apoyo total"},
    "higiene": {"Independiente", "Con apoyo", "Apoyo total"},
    "manejo_dinero": {"Independiente", "Con apoyo", "Apoyo total"},
    "autonomia_basica": {"Alta", "Media", "Baja"},
    "lectura": {"Alta", "Parcial", "No desarrollada"},
    "escritura": {"Alta", "Parcial", "No desarrollada"},
    "matematicas": {"Alta", "Básica", "No desarrollada"},
    "habilidad_culinaria": {"Sí", "Parcial", "No"},
    "habilidad_manual": {"Sí", "Parcial", "No"},
    "habilidad_digital": {"Sí", "Parcial", "No"},
    "trabajo_equipo": {"Independiente", "Con apoyo"},
    "seguimiento_instrucciones": {"Alto", "Medio", "Bajo"},
    "remuneracion": {"Sí", "No", "No aplica"},
    "interes_laboral": {"Sí", "No", "No determinado", "No aplica"},
    "vinculacion_externa": {"Ninguna", "Pública", "Privada", "Social"},
    "apoyo_comunicacion": {"Ninguno", "Parcial", "Alto"},
    "apoyo_movilidad": {"Ninguno", "Parcial", "Alto"},
    "modo_transporte": {"Transporte público", "Automóvil", "A pie", "Otro"},
    "barrera_principal": {"Ninguna", "Costo", "Pendiente", "Transbordos", "Acceso a unidad"},
    "convivencia_grupal": {"Mixta", "Por edad", "Por habilidades"},
}
for c in ("problema_salud_cronico", "reduccion_laboral", "apoyo_psicologico", "plan_emergencias",
          "capacidad_ahorro", "traslado_solo", "participacion_deportiva", "actividad_productiva_interna",
          "actividad_laboral_externa", "silla_ruedas", "medicacion", "vigilancia_nocturna",
          "pendiente_trayecto", "acompanamiento_traslado", "excursion_12_meses", "contacto_si_cuidador_enferma"):
    DOMINIOS[c] = SI_NO

RANGOS = {  # (mínimo, máximo) plausibles; fuera de rango = incidencia
    "edad_anios": (0, 99), "integrantes_hogar": (1, 15), "hermanos_total": (0, 15),
    "hermanos_convivientes": (0, 15), "horas_cuidado_dia": (0, 24), "horas_sueno_noche": (0, 14),
    "descanso_sede_horas_sem": (0, 60), "edad_cuidador_anios": (15, 99),
    "ingreso_laboral_otros_mxn_mes": (0, 500_000), "ingreso_propio_mxn_mes": (0, 100_000),
    "pension_mxn_mes": (0, 100_000), "apoyo_publico_mxn_mes": (0, 50_000),
    "ingreso_hogar_mxn_mes": (0, 500_000), "integrantes_trabajan": (0, 15),
    "alimentacion_mxn_mes": (0, 100_000), "gasto_medico_mxn_mes": (0, 100_000),
    "traslado_sede_mxn_mes": (0, 20_000), "aportacion_voluntaria_mxn_mes": (0, 20_000),
    "voluntariado_horas_mes": (0, 200), "consultas_mes": (0, 31), "distancia_km_ida": (0, 100),
    "tiempo_min_ida": (0, 300), "costo_mxn_ida_vuelta": (0, 1000), "transbordos_ida": (0, 10),
    "visitas_mes": (0, 31), "horas_por_visita": (0, 12), "cuota_mxn_visita": (0, 5000),
}
CUASI_IDENTIFICADORES = ["edad_anios", "condicion", "parentesco_cuidador", "edad_cuidador_anios",
                         "zona_procedencia", "integrantes_hogar"]
CUASI_GENERALIZADOS = ["grupo_etario", "condicion", "parentesco_cuidador", "zona_procedencia"]


def reglas(df: pd.DataFrame) -> dict[str, tuple[str, pd.Series]]:
    n = lambda c: pd.to_numeric(df[c], errors="coerce")  # noqa: E731
    edad = n("edad_anios")
    grupo = pd.cut(edad, [9, 17, 29, 39, 50], labels=["10–17", "18–29", "30–39", "40–50"]).astype(str)
    suma_ing = (n("ingreso_laboral_otros_mxn_mes") + n("ingreso_propio_mxn_mes")
                + n("pension_mxn_mes") + n("apoyo_publico_mxn_mes"))
    gasto = (n("alimentacion_mxn_mes") + n("gasto_medico_mxn_mes") + n("traslado_sede_mxn_mes")
             + n("aportacion_voluntaria_mxn_mes"))
    vel = n("distancia_km_ida") / (n("tiempo_min_ida") / 60)
    dif_edad = n("edad_cuidador_anios") - edad
    return {
        "R01": ("ingreso_hogar = laboral_otros + propio + pensión + apoyo público", suma_ing != n("ingreso_hogar_mxn_mes")),
        "R02": ("grupo_etario coherente con edad_anios", grupo != df["grupo_etario"]),
        "R03": ("hermanos_convivientes ≤ hermanos_total", n("hermanos_convivientes") > n("hermanos_total")),
        "R04": ("integrantes_hogar ≥ persona + cuidador + hermanos convivientes", n("integrantes_hogar") < 2 + n("hermanos_convivientes")),
        "R05": ("integrantes_trabajan ≤ integrantes_hogar", n("integrantes_trabajan") > n("integrantes_hogar")),
        "R06": ("horas_cuidado_dia + horas_sueno_noche ≤ 24", n("horas_cuidado_dia") + n("horas_sueno_noche") > 24),
        "R07": ("diferencia de edad cuidador − persona entre 16 y 50 años", (dif_edad < 16) | (dif_edad > 50)),
        "R08": ("traslado_sede_mxn_mes = costo_ida_vuelta × visitas_mes", n("costo_mxn_ida_vuelta") * n("visitas_mes") != n("traslado_sede_mxn_mes")),
        "R09": ("remuneración ≠ 'No aplica' solo con actividad laboral externa", (df["remuneracion"] != "No aplica") != (df["actividad_laboral_externa"] == "Sí")),
        "R10": ("ingreso_propio > 0 solo con remuneración = Sí", (n("ingreso_propio_mxn_mes") > 0) != (df["remuneracion"] == "Sí")),
        "R11": ("vinculación externa ≠ Ninguna solo con actividad laboral externa", (df["vinculacion_externa"] != "Ninguna") != (df["actividad_laboral_externa"] == "Sí")),
        "R12": ("menores de 18: interés laboral = 'No aplica'", (edad < 18) & (df["interes_laboral"] != "No aplica")),
        "R13": ("automóvil sin transbordos", (df["modo_transporte"] == "Automóvil") & (n("transbordos_ida") > 0)),
        "R14": ("silla de ruedas ⇒ apoyo de movilidad Alto", (df["silla_ruedas"] == "Sí") & (df["apoyo_movilidad"] != "Alto")),
        "R15": ("velocidad de traslado entre 3 y 40 km/h", (vel < 3) | (vel > 40)),
        "R16": ("gastos listados ≤ ingreso del hogar", gasto > n("ingreso_hogar_mxn_mes")),
    }


def observaciones(df: pd.DataFrame) -> dict[str, tuple[str, pd.Series]]:
    """Combinaciones posibles pero que conviene confirmar con la asociación."""
    n = lambda c: pd.to_numeric(df[c], errors="coerce")  # noqa: E731
    return {
        "O01": ("capacidad de ahorro = Sí con segmento 'Recursos escasos'",
                (df["capacidad_ahorro"] == "Sí") & (df["segmento_economico"] == "Recursos escasos")),
        "O02": ("pensión > 0 en menores de 18 (¿pensión de orfandad o es el apoyo público?)",
                (n("pension_mxn_mes") > 0) & (n("edad_anios") < 18)),
        "O03": ("apoyo público = 0 (¿no inscrito en la pensión para personas con discapacidad?)",
                n("apoyo_publico_mxn_mes") == 0),
        "O04": ("actividad laboral externa con remuneración 'No'",
                (df["actividad_laboral_externa"] == "Sí") & (df["remuneracion"] == "No")),
    }


def senales_origen(df: pd.DataFrame, incidencias_duras: int) -> dict:
    n = lambda c: pd.to_numeric(df[c], errors="coerce")  # noqa: E731
    constantes = [c for c in df.columns if df[c].nunique() == 1]
    texto_relato = [c for c in df.columns if df[c].astype(str).str.contains("relato", case=False).any()]
    carga_por_horas = df.groupby("carga_cuidados")["horas_cuidado_dia"].apply(
        lambda s: [float(pd.to_numeric(s).min()), float(pd.to_numeric(s).max())]).to_dict()
    seg_por_ingreso = df.groupby("segmento_economico")["ingreso_hogar_mxn_mes"].apply(
        lambda s: [float(pd.to_numeric(s).min()), float(pd.to_numeric(s).max())]).to_dict()

    def sin_traslape(d: dict) -> bool:
        iv = sorted(d.values())
        return all(a[1] < b[0] for a, b in zip(iv, iv[1:]))

    montos = [c for c in df.columns if c.endswith("_mxn_mes") and c != "traslado_sede_mxn_mes"]
    redondeo_100 = all((n(c).fillna(0) % 50 == 0).all() for c in montos)
    folios_cuidador = sorted(int(x.split("-")[-1]) for x in df["cuidador_id"])
    return {
        "columnas_constantes": constantes,
        "columnas_con_texto_relato": texto_relato,
        "incidencias_en_16_reglas_de_consistencia": incidencias_duras,
        "carga_cuidados_bandas_de_horas": carga_por_horas,
        "carga_cuidados_es_funcion_exacta_de_horas": sin_traslape(carga_por_horas),
        "segmento_bandas_de_ingreso": seg_por_ingreso,
        "segmento_es_funcion_exacta_de_ingreso": sin_traslape(seg_por_ingreso),
        "montos_mensuales_multiplos_de_50": redondeo_100,
        "traslado_mensual_identidad_exacta": bool((n("costo_mxn_ida_vuelta") * n("visitas_mes") == n("traslado_sede_mxn_mes")).all()),
        "cuidador_id_rango": [folios_cuidador[0], folios_cuidador[-1]],
        "lectura": ("Cero incidencias en reglas cruzadas, categorías derivadas como funciones exactas de "
                    "una variable numérica, identidades aritméticas exactas, montos redondeados y columnas "
                    "con la leyenda 'según el relato' son rasgos típicos de perfiles CONSTRUIDOS a partir de "
                    "relatos o reglas, no de un registro administrativo levantado en campo. No lo prueban: "
                    "el origen debe confirmarlo la asociación o el equipo."),
    }


def k_anonimato(df: pd.DataFrame, cols: list[str]) -> dict:
    k = df.groupby(cols).size()
    return {"cuasi_identificadores": cols, "clases": int(len(k)), "registros_unicos_k1": int((k == 1).sum()),
            "registros_en_clases_k_menor_3": int(k[k < 3].sum()), "k_minimo": int(k.min())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", type=Path, default=BASE_DEFECTO)
    ap.add_argument("--salida", type=Path, default=OUT)
    a = ap.parse_args()
    df = pd.read_csv(a.base, encoding="utf-8-sig", dtype=str)

    estructura = {
        "filas": len(df), "columnas": df.shape[1],
        "folios_perfil_unicos": bool(df["perfil_id"].is_unique),
        "folios_hogar_unicos": bool(df["hogar_id"].is_unique),
        "folios_cuidador_unicos": bool(df["cuidador_id"].is_unique),
        "celdas_vacias": int(df.isna().sum().sum()),
        "filas_duplicadas_sin_folios": int(df.drop(columns=["perfil_id", "hogar_id", "cuidador_id"]).duplicated().sum()),
    }
    dominio = {}
    for c, permitidos in DOMINIOS.items():
        fuera = sorted(set(df[c].dropna()) - permitidos)
        if fuera:
            dominio[c] = fuera
    rango = {}
    for c, (lo, hi) in RANGOS.items():
        v = pd.to_numeric(df[c], errors="coerce")
        malos = df.loc[v.isna() | (v < lo) | (v > hi), "perfil_id"].tolist()
        if malos:
            rango[c] = malos

    def evaluar(d: dict) -> dict:
        return {k: {"regla": txt, "incidencias": int(m.fillna(False).sum()),
                    "folios": df.loc[m.fillna(False), "perfil_id"].tolist()} for k, (txt, m) in d.items()}

    res_reglas = evaluar(reglas(df))
    total_duras = sum(v["incidencias"] for v in res_reglas.values())
    informe = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "estado": "VALIDACION_ESTRUCTURAL_Y_DE_CONSISTENCIA",
        "origen_de_los_datos": "PENDIENTE_CONFIRMAR (real con consentimiento vs. construido a partir de relatos)",
        "estructura": estructura,
        "valores_fuera_de_dominio": dominio,
        "valores_fuera_de_rango": rango,
        "reglas_consistencia": res_reglas,
        "observaciones_para_confirmar": evaluar(observaciones(df)),
        "senales_sobre_origen": senales_origen(df, total_duras),
        "reidentificacion": {
            "completo": k_anonimato(df, CUASI_IDENTIFICADORES),
            "generalizado": k_anonimato(df, CUASI_GENERALIZADOS),
            "recomendacion": ("No versionar ni publicar la base. Para compartir: usar grupo_etario en lugar de "
                              "edad, quitar edad_cuidador_anios y zona_procedencia, y suprimir celdas < 5 en tablas."),
        },
    }
    a.salida.mkdir(parents=True, exist_ok=True)
    ruta = a.salida / "validacion_base_asociacion.json"
    ruta.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Filas {estructura['filas']} × columnas {estructura['columnas']}; vacíos {estructura['celdas_vacias']}")
    print(f"Fuera de dominio: {len(dominio)} columnas; fuera de rango: {len(rango)} columnas")
    print(f"Incidencias en 16 reglas: {total_duras}")
    for k, v in informe["observaciones_para_confirmar"].items():
        print(f"{k} {v['regla']}: {v['incidencias']}")
    print("k-anonimato:", informe["reidentificacion"]["completo"], informe["reidentificacion"]["generalizado"], sep="\n  ")
    print(f"Escrito: {ruta.relative_to(ROOT) if ruta.is_relative_to(ROOT) else ruta}")


if __name__ == "__main__":
    main()
