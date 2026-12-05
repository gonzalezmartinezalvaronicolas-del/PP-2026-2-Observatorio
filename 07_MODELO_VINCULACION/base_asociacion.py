"""Adaptador: perfiles de la asociación aliada → solicitudes del modelo de vinculación.

Convierte cada fila de la base local de la asociación (50 perfiles, 86
columnas; vive en 10_ASOCIACION_RESTRINGIDO/, excluida de Git) en una
`Solicitud` con SOLO los campos que el modelo necesita (minimización). La
edad, la condición, el ingreso y el parentesco no pasan al modelo; la edad
solo se usa aquí para no proponer orientación laboral a menores de 18.

La base NO registra todos los campos de una solicitud «Necesito apoyo». Los
que faltan se derivan con reglas marcadas SUPUESTO (ver MAPEO) y deben
validarse con la organización antes de cualquier uso con familias.

ORIGEN de los datos (--origen):
- pendiente (por defecto): el consentimiento queda sin registrar, así que
  TODAS las solicitudes salen NO_PROCESADA. Es el comportamiento correcto
  mientras no se confirme si los perfiles son reales y con qué autorización.
- construido: perfiles armados a partir de relatos; se tratan como casos de
  prueba (sintetico=True, consentimiento=True porque no son personas).
- real_con_consentimiento: solo si existe aviso de privacidad y
  consentimiento documentado para vinculación (sintetico=False).
- mixto: lo que confirmó el equipo el 5 dic 2026 para esta base. Perfiles
  que combinan registros de personas reales (con consentimiento) con datos
  completados a partir de sus relatos. Se tratan como DATOS PERSONALES
  (sintetico=False, consentimiento=True), con el resguardo más estricto, y sus
  resultados se reportan como perfiles de trabajo, no como medición.

Tampoco existe un catálogo real de ofertas: se usan ofertas SINTÉTICAS del
generador, con su cobertura reasignada a las zonas de procedencia de la base.

Uso (desde la raíz del repositorio):
    python 07_MODELO_VINCULACION/base_asociacion.py --origen mixto
Salida local: 08_DOCUMENTACION/auditorias/MODELO_VINCULACION/base_asociacion_*.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from escenarios import ROOT, ZONAS, cargar_parametros, generar_escenario  # noqa: E402
from evaluar import FECHA_CORTE, medir, resumir, tabla_md  # noqa: E402
from modelo import Oferta, Solicitud, vincular  # noqa: E402

BASE_DEFECTO = ROOT / "10_ASOCIACION_RESTRINGIDO" / "base_asociacion_fse.csv"
SALIDA = ROOT / "08_DOCUMENTACION" / "auditorias" / "MODELO_VINCULACION"
ORIGENES = ("pendiente", "construido", "real_con_consentimiento", "mixto")

CARGA = {"Muy alta": "alta", "Alta": "alta", "Moderada": "media", "Baja": "baja"}
# SUPUESTO: tope mensual que la familia puede pagar por el apoyo, por segmento.
TOPE_COSTO_POR_SEGMENTO = {"Recursos escasos": 0, "Estabilidad limitada": 300, "Solvencia alta": 1000}
# SUPUESTO: franjas disponibles según si la persona cuidadora redujo su jornada laboral.
FRANJAS_TRABAJA = frozenset({"lv_tarde", "fds_manana", "fds_tarde"})
FRANJAS_NO_TRABAJA = frozenset({"lv_manana", "lv_tarde", "fds_manana"})
FRACCION_HORAS = 0.15  # SUPUESTO: horas de apoyo solicitadas = 15% de las horas semanales de cuidado
TOPE_HORAS = 8.0

MAPEO = {
    "id": "perfil_id (folio; ya seudonimizado)",
    "zona": "zona_procedencia",
    "carga_cuidador": "carga_cuidados: Muy alta/Alta→alta, Moderada→media, Baja→baja",
    "sin_red_apoyo": "cuidado_alternativo = Ninguno y apoyo_entre_familias = Ninguno",
    "accesibilidad_requerida": ("apoyo_comunicacion=Alto→comunicacion_alternativa; lectura=No desarrollada→lectura_facil; "
                                "silla_ruedas=Sí→acceso_silla_ruedas; acompanamiento_traslado=Sí y traslado_solo=No→acompanamiento_traslado"),
    "tipo_apoyo": ("SUPUESTO por reglas: carga alta sin descanso en sede→respiro_relevo; adulto con interés laboral Sí/No "
                   "determinado y sin vinculación→orientacion_vinculacion; sin plan de emergencias→organizacion_apoyos; "
                   "resto→capacitacion"),
    "franjas": "SUPUESTO: reduccion_laboral=Sí→tarde y fin de semana; No→mañana/tarde entre semana y sábado",
    "costo_max_mensual": f"SUPUESTO por segmento_economico: {TOPE_COSTO_POR_SEGMENTO}",
    "horas_semana_requeridas": f"SUPUESTO: min({TOPE_HORAS}, {FRACCION_HORAS} × horas_cuidado_dia × 7)",
    "fecha_solicitud": "no registrada → sin componente de espera en la prioridad",
    "consentimiento": "depende de --origen; con 'pendiente' queda sin registrar",
}


def tipo_apoyo(r: dict) -> str:
    if CARGA[r["carga_cuidados"]] == "alta" and float(r["descanso_sede_horas_sem"]) == 0:
        return "respiro_relevo"
    if int(r["edad_anios"]) >= 18 and r["interes_laboral"] in ("Sí", "No determinado") and r["vinculacion_externa"] == "Ninguna":
        return "orientacion_vinculacion"
    if r["plan_emergencias"] == "No" or r["contacto_si_cuidador_enferma"] == "No":
        return "organizacion_apoyos"
    return "capacitacion"


def accesibilidad(r: dict) -> frozenset[str]:
    req = set()
    if r["apoyo_comunicacion"] == "Alto":
        req.add("comunicacion_alternativa")
    if r["lectura"] == "No desarrollada":
        req.add("lectura_facil")
    if r["silla_ruedas"] == "Sí":
        req.add("acceso_silla_ruedas")
    if r["acompanamiento_traslado"] == "Sí" and r["traslado_solo"] == "No":
        req.add("acompanamiento_traslado")
    return frozenset(req)


def a_solicitud(r: dict, origen: str) -> Solicitud:
    if origen not in ORIGENES:
        raise ValueError(f"origen debe ser uno de {ORIGENES}")
    horas = min(TOPE_HORAS, round(FRACCION_HORAS * float(r["horas_cuidado_dia"]) * 7, 1))
    return Solicitud(
        id=r["perfil_id"],
        fecha_solicitud=None,
        tipo_apoyo=tipo_apoyo(r),
        zona=r["zona_procedencia"],
        franjas=FRANJAS_TRABAJA if r["reduccion_laboral"] == "Sí" else FRANJAS_NO_TRABAJA,
        costo_max_mensual=TOPE_COSTO_POR_SEGMENTO.get(r["segmento_economico"]),
        horas_semana_requeridas=horas,
        accesibilidad_requerida=accesibilidad(r),
        requiere_experiencia_di=True,
        carga_cuidador=CARGA[r["carga_cuidados"]],
        sin_red_apoyo=r["cuidado_alternativo"] == "Ninguno" and r["apoyo_entre_familias"] == "Ninguno",
        consentimiento=None if origen == "pendiente" else True,
        sintetico=origen == "construido",
    )


def leer_base(ruta: Path, origen: str) -> list[Solicitud]:
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return [a_solicitud(r, origen) for r in csv.DictReader(f)]


def ofertas_para_zonas(semilla: int, zonas: list[str], n_ofertas: int = 24, escasez: float = 1.0) -> list[Oferta]:
    """Ofertas sintéticas del generador con la cobertura reasignada a las zonas reales de la base."""
    _, O = generar_escenario(semilla, n_solicitudes=0, n_ofertas=n_ofertas, params=cargar_parametros(),
                             escasez=escasez, fecha_corte=FECHA_CORTE)
    zonas = sorted(zonas)
    m = {z: zonas[i % len(zonas)] for i, z in enumerate(ZONAS)}
    return [Oferta(**{**o.__dict__, "cobertura": frozenset(m[z] for z in o.cobertura),
                      "zona_sede": m.get(o.zona_sede)}) for o in O]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", type=Path, default=BASE_DEFECTO)
    ap.add_argument("--origen", choices=ORIGENES, default="pendiente")
    ap.add_argument("--escenarios", type=int, default=30)
    ap.add_argument("--semilla", type=int, default=2026)
    a = ap.parse_args()
    S = leer_base(a.base, a.origen)
    zonas = sorted({s.zona for s in S})
    perfil = {
        "n": len(S),
        "tipo_apoyo": dict(Counter(s.tipo_apoyo for s in S)),
        "carga": dict(Counter(s.carga_cuidador for s in S)),
        "sin_red_apoyo": sum(s.sin_red_apoyo for s in S),
        "requiere_accesibilidad": sum(bool(s.accesibilidad_requerida) for s in S),
        "accesibilidad": dict(Counter(x for s in S for x in s.accesibilidad_requerida)),
        "solo_gratuito": sum(s.costo_max_mensual == 0 for s in S),
    }
    print("Solicitudes derivadas:", json.dumps(perfil, ensure_ascii=False))
    informe = {"fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "origen": a.origen,
               "estado": "PRUEBA_TECNICA_PERFILES_ASOCIACION_CON_OFERTAS_SINTETICAS",
               "advertencia": "Ofertas sintéticas; campos de solicitud derivados con SUPUESTOS. No es desempeño observado.",
               "mapeo": MAPEO, "perfil_solicitudes": perfil, "resultados": {}}
    if a.origen == "pendiente":
        estados = Counter(d.estado for d in vincular(S, ofertas_para_zonas(a.semilla, zonas), FECHA_CORTE))
        print(f"Origen pendiente → {dict(estados)}. Confirmar el origen para correr la evaluación.")
        informe["resultados"] = {"estados": dict(estados)}
    else:
        for nombre, esc in {"base": 1.0, "escasez": 0.5}.items():
            corridas = [{"semilla": a.semilla + k, **medir(S, ofertas_para_zonas(a.semilla + k, zonas, escasez=esc), a.semilla + k)}
                        for k in range(a.escenarios)]
            informe["resultados"][nombre] = {"escasez_cupos": esc, "resumen": resumir(corridas),
                                             "elegibles_media": sum(c["n_elegibles"] for c in corridas) / len(corridas)}
            titulo = "Cupos completos" if esc == 1.0 else f"Cupos al {esc:.0%}"
            print(tabla_md(informe["resultados"][nombre]["resumen"],
                           f"{titulo} — 50 perfiles de la asociación × {a.escenarios} catálogos sintéticos de 24 ofertas"))
            print(f"Perfiles con al menos una opción admisible (media): {informe['resultados'][nombre]['elegibles_media']:.1f} de {len(S)}\n")
        decisiones = vincular(S, ofertas_para_zonas(a.semilla, zonas), FECHA_CORTE)
        motivos = Counter(d.motivo.split(":")[0] for d in decisiones if d.estado != "ASIGNADA_PROPUESTA")
        informe["motivos_sin_asignar_ejemplo"] = dict(motivos)
        print("Motivos sin asignar (catálogo semilla):", dict(motivos))
        (SALIDA).mkdir(parents=True, exist_ok=True)
        (SALIDA / "base_asociacion_propuesta_ejemplo.json").write_text(
            json.dumps([asdict(d) for d in decisiones], ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / f"base_asociacion_evaluacion_{a.origen}.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
