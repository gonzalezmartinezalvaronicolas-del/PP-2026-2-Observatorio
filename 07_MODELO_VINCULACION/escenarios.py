"""Escenarios SINTÉTICOS para probar el modelo de vinculación — PP 2026-2.

No existen todavía solicitudes ni ofertas reales: no hay familias inscritas,
catálogo verificado ni autorización para levantar datos individuales. Por eso
el modelo se prueba con casos sintéticos, marcados `sintetico=True`.

La mezcla de casos se calibra, donde es pertinente, con AGREGADOS ya revisados
del Observatorio (nunca con microdatos ni llaves):

- ENASIC 2022 (descriptivo muestral, PRELIMINAR_NO_POBLACIONAL):
  proporción de cuidadoras(es) con 40 h o más de cuidado exclusivo, con
  afectación laboral y sin apoyo económico o en especie de la familia.
- ENUT 2024 (estimación ponderada preliminar, R survey):
  horas semanales medias de cuidado especial a integrantes del hogar.
- ENIGH 2024: NO se usa numéricamente. El periodo de referencia de los montos
  sigue PENDIENTE, así que convertirlos a pesos mensuales sería un supuesto
  no verificado. El tope de costo es un SUPUESTO explícito.

`derivar_parametros()` lee los agregados locales y reescribe
`parametros_escenario.json` con trazabilidad de cada valor. Ese JSON contiene
solo proporciones y medias agregadas que ya aparecen en las fichas
metodológicas versionadas.
"""
from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

from modelo import ACCESIBILIDAD, FRANJAS, MODALIDADES, TIPOS_APOYO, Oferta, Solicitud

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parent
PARAMETROS = AQUI / "parametros_escenario.json"
AGREGADOS_DEFECTO = ROOT / "08_DOCUMENTACION" / "auditorias"

ZONAS = tuple(f"Z{i:02d}" for i in range(1, 9))  # zonas amplias genéricas; territorio sin confirmar


def _leer_enasic(ruta: Path) -> dict[str, float]:
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = {r["indicador_exploratorio"]: r for r in csv.DictReader(f)}
    return {k: float(filas[k]["porcentaje_muestral_sin_ponderar"]) / 100 for k in
            ("horas_40_o_mas", "afectacion_laboral_alguna_dos_opciones", "sin_apoyo_economico_o_especie_familiar")}


def _leer_enut(ruta: Path) -> float:
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if (r["grupo"], r["variable"], r["medida"]) == (
                    "total", "cuid_esp_int_hog_con_cp", "media_condicional_unidad_original"):
                return float(r["estimacion"])
    raise ValueError("No se encontró cuid_esp_int_hog_con_cp / total / media en el agregado ENUT.")


def derivar_parametros(dir_agregados: Path = AGREGADOS_DEFECTO, salida: Path = PARAMETROS) -> dict:
    enasic = _leer_enasic(dir_agregados / "ENASIC_2022" / "hallazgos_preliminares_cuidados.csv")
    horas_enut = _leer_enut(dir_agregados / "ENUT_2024" / "indicadores_cuidados_ponderados_preliminares.csv")
    params = {
        "advertencia": "Parámetros para generar casos SINTÉTICOS de prueba. No describen a la población ni a la organización aliada.",
        "calibrados_con_agregados": {
            "p_carga_alta": {
                "valor": round(enasic["horas_40_o_mas"], 4),
                "fuente": "ENASIC 2022, hallazgos_preliminares_cuidados.csv, horas_40_o_mas (189/636)",
                "nivel_evidencia": "PRELIMINAR_NO_POBLACIONAL",
                "uso": "Probabilidad de que una solicitud reporte carga de cuidado alta.",
            },
            "p_afectacion_laboral": {
                "valor": round(enasic["afectacion_laboral_alguna_dos_opciones"], 4),
                "fuente": "ENASIC 2022, afectacion_laboral_alguna_dos_opciones (192/636)",
                "nivel_evidencia": "PRELIMINAR_NO_POBLACIONAL",
                "uso": "Probabilidad de que la persona cuidadora solo pueda recibir apoyo fuera del horario laboral (tarde/noche/fin de semana). Mapeo = SUPUESTO.",
            },
            "p_sin_red_apoyo": {
                "valor": round(enasic["sin_apoyo_economico_o_especie_familiar"], 4),
                "fuente": "ENASIC 2022, sin_apoyo_economico_o_especie_familiar (617/636)",
                "nivel_evidencia": "PRELIMINAR_NO_POBLACIONAL",
                "uso": "Proxy de ausencia de red de apoyo familiar. Discrimina poco porque casi todo el grupo observado la reporta.",
            },
            "horas_cuidado_semana_referencia": {
                "valor": round(horas_enut, 2),
                "fuente": "ENUT 2024, cuid_esp_int_hog_con_cp, total, media condicional (R survey, preliminar)",
                "nivel_evidencia": "ESTIMACION_PONDERADA_PRELIMINAR",
                "uso": "Escala de horas de apoyo solicitadas: entre 15% y 50% de esta referencia (fracción = SUPUESTO).",
            },
        },
        "supuestos": {
            "mezcla_tipos_apoyo": {"orientacion_vinculacion": 0.40, "respiro_relevo": 0.30,
                                    "organizacion_apoyos": 0.15, "capacitacion": 0.15},
            "fraccion_horas_solicitadas": [0.15, 0.50],
            "p_solo_gratuito": 0.45,
            "topes_costo_mensual_pesos": [300, 600, 1000, 1500],
            "p_requiere_accesibilidad": 0.35,
            "p_requiere_experiencia_di": 0.85,
            "p_incompleta": 0.08,
            "p_sin_consentimiento": 0.02,
            "p_oferta_vencida": 0.10,
            "p_oferta_sin_verificacion_vigente": 0.08,
            "nota": "Valores de trabajo para estresar el modelo; reemplazar con el diagnóstico de la organización cuando exista.",
        },
        "enigh_2024": "No usado numéricamente: periodo de los montos PENDIENTE de confirmar.",
    }
    salida.write_text(json.dumps(params, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return params


def cargar_parametros(ruta: Path = PARAMETROS) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _muestra(r: random.Random, pool, kmin: int, kmax: int) -> frozenset[str]:
    return frozenset(r.sample(list(pool), r.randint(kmin, kmax)))


def generar_escenario(semilla: int, n_solicitudes: int = 120, n_ofertas: int = 24,
                      fecha_corte: date = date(2026, 12, 1), params: dict | None = None,
                      escasez: float = 1.0) -> tuple[list[Solicitud], list[Oferta]]:
    """Genera un escenario sintético reproducible. `escasez` < 1 reduce cupos."""
    p = params or cargar_parametros()
    cal = {k: v["valor"] for k, v in p["calibrados_con_agregados"].items()}
    sup = p["supuestos"]
    r = random.Random(semilla)
    tipos, pesos_tipos = zip(*sup["mezcla_tipos_apoyo"].items())

    solicitudes: list[Solicitud] = []
    for i in range(n_solicitudes):
        laboral = r.random() < cal["p_afectacion_laboral"]
        if laboral:
            franjas = _muestra(r, ("lv_tarde", "lv_noche", "fds_manana", "fds_tarde"), 1, 3)
        else:
            franjas = _muestra(r, FRANJAS, 1, 3)
        carga = "alta" if r.random() < cal["p_carga_alta"] else r.choice(("media", "baja"))
        solo_gratis = r.random() < sup["p_solo_gratuito"]
        lo, hi = sup["fraccion_horas_solicitadas"]
        s = Solicitud(
            id=f"S{semilla:03d}-{i:04d}",
            fecha_solicitud=fecha_corte - timedelta(days=r.randint(0, 90)),
            tipo_apoyo=r.choices(tipos, pesos_tipos)[0],
            zona=r.choice(ZONAS),
            franjas=franjas,
            costo_max_mensual=0 if solo_gratis else r.choice(sup["topes_costo_mensual_pesos"]),
            horas_semana_requeridas=round(cal["horas_cuidado_semana_referencia"] * r.uniform(lo, hi), 1),
            accesibilidad_requerida=_muestra(r, ACCESIBILIDAD, 1, 2) if r.random() < sup["p_requiere_accesibilidad"] else frozenset(),
            preferencias=_muestra(r, MODALIDADES, 0, 2),
            requiere_experiencia_di=r.random() < sup["p_requiere_experiencia_di"],
            carga_cuidador=carga,
            sin_red_apoyo=r.random() < cal["p_sin_red_apoyo"],
            consentimiento=r.random() >= sup["p_sin_consentimiento"],
        )
        if r.random() < sup["p_incompleta"]:
            campo = r.choice(("tipo_apoyo", "zona", "franjas", "costo_max_mensual", "consentimiento"))
            vacio = {"franjas": frozenset()}.get(campo)
            s = Solicitud(**{**s.__dict__, campo: vacio})
        solicitudes.append(s)

    ofertas: list[Oferta] = []
    for j in range(n_ofertas):
        org = r.random() < 0.6
        sede = r.choice(ZONAS)
        vecinas = {sede} | set(r.sample(ZONAS, r.randint(1, 4 if org else 2)))
        vencida = r.random() < sup["p_oferta_vencida"]
        sin_verif = r.random() < sup["p_oferta_sin_verificacion_vigente"]
        gratuita = r.random() < 0.5
        ofertas.append(Oferta(
            id=f"O{semilla:03d}-{j:03d}",
            tipo_oferente="organizacion" if org else "persona",
            tipos_apoyo=_muestra(r, TIPOS_APOYO, 1, 3 if org else 1),
            cobertura=frozenset(vecinas),
            zona_sede=sede,
            franjas=_muestra(r, FRANJAS, 2, 4),
            cupo=max(0, round(r.randint(2, 8) * escasez)) if org else max(0, round(r.randint(1, 2) * escasez)),
            costo_mensual=0 if gratuita else r.choice((200, 400, 800, 1200)),
            horas_semana_por_cupo=r.choice((2, 4, 6, 8)),
            accesibilidad=_muestra(r, ACCESIBILIDAD, 0, 3),
            modalidades=_muestra(r, MODALIDADES, 1, 3),
            experiencia_di=r.random() < (0.8 if org else 0.5),
            vigente_hasta=fecha_corte - timedelta(days=r.randint(1, 60)) if vencida else fecha_corte + timedelta(days=r.randint(30, 365)),
            verificada_el=fecha_corte - timedelta(days=r.randint(200, 400)) if sin_verif else fecha_corte - timedelta(days=r.randint(0, 150)),
        ))
    return solicitudes, ofertas


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Deriva parametros_escenario.json desde agregados locales revisados.")
    ap.add_argument("--agregados", type=Path, default=AGREGADOS_DEFECTO,
                    help="Carpeta con ENASIC_2022/ y ENUT_2024/ (por defecto 08_DOCUMENTACION/auditorias)")
    a = ap.parse_args()
    out = derivar_parametros(a.agregados)
    for k, v in out["calibrados_con_agregados"].items():
        print(f"{k}: {v['valor']}  <- {v['fuente']}")
    print(f"Escrito: {PARAMETROS.relative_to(ROOT)}")
