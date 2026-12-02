"""Evalúa el modelo de vinculación contra dos líneas base en escenarios SINTÉTICOS.

Uso (desde la raíz del repositorio):
    python 07_MODELO_VINCULACION/evaluar.py
    python 07_MODELO_VINCULACION/evaluar.py --escenarios 30 --semilla 2026

Escribe:
- 08_DOCUMENTACION/auditorias/MODELO_VINCULACION/evaluacion_sintetica.json (local, ignorado por Git)
- 08_DOCUMENTACION/auditorias/MODELO_VINCULACION/propuesta_ejemplo.json (decisiones de un escenario)
- imprime una tabla Markdown para la ficha metodológica.

Métricas (todas sobre casos sintéticos; NO son desempeño observado):
- violaciones: asignaciones que incumplen al menos una restricción dura.
- cobertura_valida: solicitudes con asignación válida / solicitudes completas con
  al menos una opción admisible (KPI «cobertura de recomendación» operativo).
- cobertura_carga_alta: lo mismo restringido a carga de cuidado alta.
- puntaje_medio: compatibilidad media de las asignaciones válidas (0–100).
- estabilidad: Jaccard entre asignaciones con el orden de entrada original y
  con 5 reordenamientos aleatorios (1 = idéntica).
- trazabilidad: solicitudes con motivo registrado / solicitudes.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from dataclasses import asdict
from datetime import date, datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from escenarios import ROOT, cargar_parametros, generar_escenario  # noqa: E402
from modelo import (  # noqa: E402
    evaluar_par, faltantes, linea_base_disponibilidad, linea_base_filtros_fifo,
    VIGENCIA_VERIFICACION_DIAS, motivos_incompatibilidad, prioridad, vincular,
)

SALIDA = ROOT / "08_DOCUMENTACION" / "auditorias" / "MODELO_VINCULACION"
FECHA_CORTE = date(2026, 12, 1)


def _jaccard(a: dict[str, str], b: dict[str, str]) -> float:
    A, B = set(a.items()), set(b.items())
    return 1.0 if not A and not B else len(A & B) / len(A | B)


def _metodos(S, O):
    return {
        "modelo": lambda S, O: {d.solicitud_id: d.oferta_id for d in vincular(S, O, FECHA_CORTE) if d.oferta_id},
        "base_disponibilidad": lambda S, O: linea_base_disponibilidad(S, O),
        "base_filtros_fifo": lambda S, O: linea_base_filtros_fifo(S, O, FECHA_CORTE),
    }


def medir(S, O, semilla: int) -> dict:
    ofertas = {o.id: o for o in O}
    sol = {s.id: s for s in S}
    completas = [s for s in S if not faltantes(s) and s.consentimiento]
    elegibles = {s.id for s in completas if any(not motivos_incompatibilidad(s, o, FECHA_CORTE) for o in O)}
    elegibles_alta = {i for i in elegibles if sol[i].carga_cuidador == "alta"}
    cupo_vigente = sum(o.cupo for o in O
                       if o.vigente_hasta and o.vigente_hasta >= FECHA_CORTE and o.verificada_el
                       and (FECHA_CORTE - o.verificada_el).days <= VIGENCIA_VERIFICACION_DIAS)
    r = random.Random(semilla)
    res = {"n_solicitudes": len(S), "n_completas": len(completas), "n_elegibles": len(elegibles),
           "n_elegibles_carga_alta": len(elegibles_alta), "cupo_vigente": cupo_vigente}
    decisiones = vincular(S, O, FECHA_CORTE)
    for nombre, f in _metodos(S, O).items():
        asig = f(S, O)
        violaciones: dict[str, int] = {}
        validas = {}
        for sid, oid in asig.items():
            m = motivos_incompatibilidad(sol[sid], ofertas[oid], FECHA_CORTE)
            if m:
                for x in m:
                    k = x.split(":")[0]
                    violaciones[k] = violaciones.get(k, 0) + 1
            else:
                validas[sid] = oid
        puntajes = [evaluar_par(sol[s], ofertas[o], FECHA_CORTE).puntaje for s, o in validas.items()]
        prio_ponderada = sum(prioridad(sol[s], FECHA_CORTE)[0] * evaluar_par(sol[s], ofertas[o], FECHA_CORTE).puntaje
                             for s, o in validas.items())
        jac = []
        for _ in range(5):
            S2, O2 = S[:], O[:]
            r.shuffle(S2)
            r.shuffle(O2)
            # en un reordenamiento cambia el orden del catálogo y, para las líneas
            # base, el desempate entre solicitudes con la misma fecha.
            jac.append(_jaccard(asig, f(S2, O2)))
        if nombre == "modelo":
            traz = sum(1 for d in decisiones if d.motivo) / len(S)
        elif nombre == "base_filtros_fifo":
            traz = sum(1 for s in completas if s.id in asig) / len(S)  # solo registra a quién asignó
        else:
            traz = 0.0
        res[nombre] = {
            "asignaciones": len(asig),
            "asignaciones_con_violacion": len(asig) - len(validas),
            "violaciones_por_tipo": dict(sorted(violaciones.items())),
            "asignaciones_validas": len(validas),
            "cobertura_valida": len(validas) / len(elegibles) if elegibles else None,
            "cobertura_carga_alta": len(set(validas) & elegibles_alta) / len(elegibles_alta) if elegibles_alta else None,
            "puntaje_medio": st.mean(puntajes) if puntajes else None,
            "objetivo_prioridad_x_puntaje": round(prio_ponderada, 1),
            "estabilidad_reordenamiento": st.mean(jac),
            "trazabilidad": traz,
        }
    return res


def resumir(corridas: list[dict]) -> dict:
    out = {}
    for m in ("modelo", "base_filtros_fifo", "base_disponibilidad"):
        out[m] = {}
        for k in ("asignaciones", "asignaciones_con_violacion", "asignaciones_validas", "cobertura_valida",
                  "cobertura_carga_alta", "puntaje_medio", "objetivo_prioridad_x_puntaje",
                  "estabilidad_reordenamiento", "trazabilidad"):
            vals = [c[m][k] for c in corridas if c[m][k] is not None]
            out[m][k] = {"media": round(st.mean(vals), 4), "min": round(min(vals), 4), "max": round(max(vals), 4)}
    return out


def tabla_md(resumen: dict, titulo: str) -> str:
    filas = [
        ("Asignaciones con violación de restricciones", "asignaciones_con_violacion", "{:.1f}"),
        ("Asignaciones válidas", "asignaciones_validas", "{:.1f}"),
        ("Cobertura válida (sobre elegibles)", "cobertura_valida", "{:.1%}"),
        ("Cobertura válida, carga alta", "cobertura_carga_alta", "{:.1%}"),
        ("Puntaje medio de compatibilidad (0–100)", "puntaje_medio", "{:.1f}"),
        ("Σ prioridad × puntaje", "objetivo_prioridad_x_puntaje", "{:.0f}"),
        ("Estabilidad ante reordenamiento (Jaccard)", "estabilidad_reordenamiento", "{:.3f}"),
        ("Trazabilidad (solicitudes con motivo)", "trazabilidad", "{:.0%}"),
    ]
    lin = [f"**{titulo}** (media de escenarios; entre paréntesis mín–máx)", "",
           "| Métrica | Modelo | Base: filtros + FIFO | Base: disponibilidad |", "|---|---|---|---|"]
    for etiqueta, k, fmt in filas:
        celdas = []
        for m in ("modelo", "base_filtros_fifo", "base_disponibilidad"):
            v = resumen[m][k]
            celdas.append(f"{fmt.format(v['media'])} ({fmt.format(v['min'])}–{fmt.format(v['max'])})")
        lin.append(f"| {etiqueta} | " + " | ".join(celdas) + " |")
    return "\n".join(lin)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--escenarios", type=int, default=30)
    ap.add_argument("--semilla", type=int, default=2026)
    a = ap.parse_args()
    params = cargar_parametros()
    bloques = {"base": 1.0, "escasez": 0.5}
    informe = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "estado": "PRUEBA_TECNICA_CON_CASOS_SINTETICOS",
        "advertencia": "Ningún resultado describe familias, organizaciones ni desempeño observado.",
        "fecha_corte": FECHA_CORTE.isoformat(),
        "parametros": params,
        "resultados": {},
    }
    for nombre, esc in bloques.items():
        corridas = []
        for k in range(a.escenarios):
            semilla = a.semilla + k
            S, O = generar_escenario(semilla, params=params, escasez=esc, fecha_corte=FECHA_CORTE)
            corridas.append({"semilla": semilla, **medir(S, O, semilla)})
        informe["resultados"][nombre] = {"escasez_cupos": esc, "resumen": resumir(corridas), "corridas": corridas}
        titulo = "Escenario base" if esc == 1.0 else f"Escenario con cupos reducidos al {esc:.0%}"
        print(tabla_md(informe["resultados"][nombre]["resumen"], f"{titulo} — {a.escenarios} escenarios sintéticos × 120 solicitudes × 24 ofertas"))
        print()
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "evaluacion_sintetica.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    S, O = generar_escenario(a.semilla, params=params, fecha_corte=FECHA_CORTE)
    ejemplo = [asdict(d) for d in vincular(S, O, FECHA_CORTE)]
    (SALIDA / "propuesta_ejemplo.json").write_text(json.dumps(ejemplo, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"Informe local: {(SALIDA / 'evaluacion_sintetica.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
