"""Modelo de vinculación (matching) solicitud ↔ oferta de apoyo — PP 2026-2.

Implementa la función avanzada especificada en el Segundo Avance (22 oct 2026):

    solicitud completa → filtro de alternativas → orden explicable
    → asignación con restricciones de cupo → revisión humana → seguimiento

Principios de diseño:
- Restricciones DURAS (tipo de apoyo, cobertura, horario, costo, accesibilidad,
  experiencia pertinente, vigencia/verificación y cupo) nunca se relajan.
  Si una oferta no las cumple, se registra el motivo explícito.
- El ORDEN de las alternativas admisibles es una suma ponderada con
  componentes visibles: la persona revisora puede ver por qué una opción
  quedó arriba.
- La ASIGNACIÓN con cupos se resuelve como flujo de costo mínimo:
  primero maximiza el número de solicitudes con opción asignada y, entre
  esas soluciones, maximiza prioridad × compatibilidad. Es determinista e
  independiente del orden de entrada (se ordena por id internamente).
- El resultado es una PROPUESTA con estado PENDIENTE_REVISION_HUMANA.
  El modelo no decide por las familias ni por la organización.

Protección de datos: el modelo solo usa id aleatorio, zona amplia, franjas
horarias, tipo de apoyo, tope de costo, requisitos de accesibilidad y
preferencias pertinentes. No recibe nombres, domicilios, diagnósticos ni
expedientes; tampoco sexo o edad (no intervienen en el puntaje).

Solo biblioteca estándar de Python (3.10+), para que corra offline.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable

ESTADO_PROPUESTA = "PENDIENTE_REVISION_HUMANA"

TIPOS_APOYO = (
    "orientacion_vinculacion",
    "respiro_relevo",
    "organizacion_apoyos",
    "capacitacion",
)
FRANJAS = ("lv_manana", "lv_tarde", "lv_noche", "fds_manana", "fds_tarde")
ACCESIBILIDAD = (
    "comunicacion_alternativa",
    "lectura_facil",
    "acceso_silla_ruedas",
    "acompanamiento_traslado",
)
MODALIDADES = ("en_domicilio", "en_centro", "a_distancia", "grupal", "individual")

# Pesos del orden explicable (suman 1). Documentados en la ficha metodológica.
PESOS = {
    "traslape_horario": 0.30,
    "asequibilidad": 0.20,
    "cobertura_horas": 0.20,
    "preferencias": 0.15,
    "cercania": 0.10,
    "experiencia_di": 0.05,
}

# Componentes de la prioridad (explicables; no usan sexo, edad ni ingreso).
PRIORIDAD_BASE = 1.0
PRIORIDAD_CARGA = {"alta": 1.0, "media": 0.5, "baja": 0.0}
PRIORIDAD_SIN_RED = 0.5
PRIORIDAD_ESPERA_MAX = 1.0  # +1 por cada 30 días de espera, hasta este tope

VIGENCIA_VERIFICACION_DIAS = 180
CAMPOS_OBLIGATORIOS = ("tipo_apoyo", "zona", "franjas", "costo_max_mensual", "consentimiento")


@dataclass(frozen=True)
class Solicitud:
    """Solicitud «Necesito apoyo» (binomio persona con DI + persona cuidadora)."""

    id: str
    fecha_solicitud: date | None
    tipo_apoyo: str | None
    zona: str | None
    franjas: frozenset[str] = frozenset()
    costo_max_mensual: int | None = None  # 0 = solo opciones gratuitas
    horas_semana_requeridas: float | None = None
    accesibilidad_requerida: frozenset[str] = frozenset()
    preferencias: frozenset[str] = frozenset()  # modalidades preferidas (opcional)
    requiere_experiencia_di: bool = True
    carga_cuidador: str | None = None  # alta | media | baja (autorreporte en rangos)
    sin_red_apoyo: bool = False
    consentimiento: bool | None = None
    sintetico: bool = True


@dataclass(frozen=True)
class Oferta:
    """Oferta «Puedo apoyar» de una organización o persona verificada."""

    id: str
    tipo_oferente: str  # organizacion | persona
    tipos_apoyo: frozenset[str]
    cobertura: frozenset[str]
    zona_sede: str | None
    franjas: frozenset[str]
    cupo: int
    costo_mensual: int
    horas_semana_por_cupo: float
    accesibilidad: frozenset[str] = frozenset()
    modalidades: frozenset[str] = frozenset()
    experiencia_di: bool = False
    vigente_hasta: date | None = None
    verificada_el: date | None = None
    sintetico: bool = True


@dataclass
class Evaluacion:
    solicitud_id: str
    oferta_id: str
    admisible: bool
    motivos_rechazo: list[str]
    puntaje: float = 0.0
    componentes: dict[str, float] = field(default_factory=dict)


@dataclass
class DecisionSolicitud:
    solicitud_id: str
    estado: str  # ASIGNADA_PROPUESTA | SIN_ASIGNAR | NO_PROCESADA
    oferta_id: str | None
    puntaje: float | None
    prioridad: float | None
    motivo: str
    alternativas: list[dict]  # top-k admisibles con componentes
    rechazos_resumen: dict[str, int]  # conteo de motivos sobre todas las ofertas
    estado_revision: str = ESTADO_PROPUESTA


# ---------------------------------------------------------------------------
# 1. Completitud de la solicitud
# ---------------------------------------------------------------------------

def faltantes(s: Solicitud) -> list[str]:
    """Campos obligatorios ausentes o inválidos. Lista vacía = solicitud completa."""
    out: list[str] = []
    if not s.tipo_apoyo:
        out.append("tipo_apoyo")
    elif s.tipo_apoyo not in TIPOS_APOYO:
        out.append("tipo_apoyo(valor_no_reconocido)")
    if not s.zona:
        out.append("zona")
    if not s.franjas:
        out.append("franjas")
    if s.costo_max_mensual is None or s.costo_max_mensual < 0:
        out.append("costo_max_mensual")
    if s.consentimiento is None:
        out.append("consentimiento")
    return out


# ---------------------------------------------------------------------------
# 2. Filtro de restricciones duras y 3. orden explicable
# ---------------------------------------------------------------------------

def motivos_incompatibilidad(s: Solicitud, o: Oferta, fecha_corte: date) -> list[str]:
    """Todas las restricciones duras que fallan (no solo la primera)."""
    m: list[str] = []
    if s.tipo_apoyo not in o.tipos_apoyo:
        m.append("TIPO_APOYO_NO_OFRECIDO")
    if s.zona not in o.cobertura:
        m.append("FUERA_DE_COBERTURA")
    if not (s.franjas & o.franjas):
        m.append("SIN_TRASLAPE_HORARIO")
    if s.costo_max_mensual is not None and o.costo_mensual > s.costo_max_mensual:
        m.append("COSTO_SUPERA_TOPE")
    for a in sorted(s.accesibilidad_requerida - o.accesibilidad):
        m.append(f"ACCESIBILIDAD_FALTANTE:{a}")
    if s.requiere_experiencia_di and not o.experiencia_di:
        m.append("SIN_EXPERIENCIA_DI")
    if o.vigente_hasta is None or o.vigente_hasta < fecha_corte:
        m.append("OFERTA_VENCIDA")
    if o.verificada_el is None or (fecha_corte - o.verificada_el).days > VIGENCIA_VERIFICACION_DIAS:
        m.append("VERIFICACION_NO_VIGENTE")
    if o.cupo <= 0:
        m.append("SIN_CUPO")
    return m


def componentes_puntaje(s: Solicitud, o: Oferta) -> dict[str, float]:
    """Componentes en [0, 1] del orden explicable. Solo para pares admisibles."""
    traslape = len(s.franjas & o.franjas) / len(s.franjas)
    if s.costo_max_mensual == 0:
        asequible = 1.0  # solo pasan ofertas gratuitas
    else:
        asequible = 1.0 - o.costo_mensual / s.costo_max_mensual
    if s.horas_semana_requeridas and s.horas_semana_requeridas > 0:
        horas = min(1.0, o.horas_semana_por_cupo / s.horas_semana_requeridas)
    else:
        horas = 1.0
    if s.preferencias:
        pref = len(s.preferencias & o.modalidades) / len(s.preferencias)
    else:
        pref = 1.0
    cercania = 1.0 if o.zona_sede == s.zona else 0.5
    exp = 1.0 if o.experiencia_di else 0.0
    return {
        "traslape_horario": round(traslape, 4),
        "asequibilidad": round(max(0.0, asequible), 4),
        "cobertura_horas": round(horas, 4),
        "preferencias": round(pref, 4),
        "cercania": cercania,
        "experiencia_di": exp,
    }


def puntaje(componentes: dict[str, float]) -> float:
    return round(100 * sum(PESOS[k] * v for k, v in componentes.items()), 2)


def evaluar_par(s: Solicitud, o: Oferta, fecha_corte: date) -> Evaluacion:
    if faltantes(s):
        return Evaluacion(s.id, o.id, False, ["SOLICITUD_INCOMPLETA"])
    motivos = motivos_incompatibilidad(s, o, fecha_corte)
    if motivos:
        return Evaluacion(s.id, o.id, False, motivos)
    comp = componentes_puntaje(s, o)
    return Evaluacion(s.id, o.id, True, [], puntaje(comp), comp)


def prioridad(s: Solicitud, fecha_corte: date) -> tuple[float, dict[str, float]]:
    """Prioridad explicable: carga de cuidado, red de apoyo y tiempo de espera."""
    carga = PRIORIDAD_CARGA.get(s.carga_cuidador or "baja", 0.0)
    red = PRIORIDAD_SIN_RED if s.sin_red_apoyo else 0.0
    dias = max(0, (fecha_corte - s.fecha_solicitud).days) if s.fecha_solicitud else 0
    espera = min(PRIORIDAD_ESPERA_MAX, dias / 30)
    detalle = {"base": PRIORIDAD_BASE, "carga": carga, "sin_red": red, "espera": round(espera, 3)}
    return round(sum(detalle.values()), 3), detalle


# ---------------------------------------------------------------------------
# 4. Asignación con cupos: flujo de costo mínimo (Dijkstra con potenciales)
# ---------------------------------------------------------------------------

class _FlujoCostoMinimo:
    def __init__(self, n: int):
        self.n = n
        self.g: list[list[list[int]]] = [[] for _ in range(n)]  # [destino, cap, costo, idx_rev]

    def arista(self, u: int, v: int, cap: int, costo: int) -> None:
        self.g[u].append([v, cap, costo, len(self.g[v])])
        self.g[v].append([u, 0, -costo, len(self.g[u]) - 1])

    def resolver(self, s: int, t: int, potenciales: list[int]) -> None:
        """Aumenta mientras el camino más corto tenga costo negativo (gana peso)."""
        h = potenciales[:]
        INF = float("inf")
        while True:
            dist = [INF] * self.n
            prev: list[tuple[int, int] | None] = [None] * self.n
            dist[s] = 0
            pq = [(0, s)]
            while pq:
                d, u = heapq.heappop(pq)
                if d > dist[u]:
                    continue
                for i, (v, cap, c, _) in enumerate(self.g[u]):
                    if cap > 0:
                        nd = d + c + h[u] - h[v]
                        if nd < dist[v]:
                            dist[v] = nd
                            prev[v] = (u, i)
                            heapq.heappush(pq, (nd, v))
            if dist[t] == INF:
                return
            for v in range(self.n):
                if dist[v] < INF:
                    h[v] += dist[v]
            if h[t] - h[s] >= 0:  # costo real del camino ya no mejora el objetivo
                return
            v = t
            while v != s:
                u, i = prev[v]  # type: ignore[misc]
                self.g[u][i][1] -= 1
                self.g[v][self.g[u][i][3]][1] += 1
                v = u


def asignar_con_cupos(
    solicitudes: list[Solicitud],
    ofertas: list[Oferta],
    evaluaciones: dict[tuple[str, str], Evaluacion],
    prioridades: dict[str, float],
) -> dict[str, str]:
    """Devuelve {solicitud_id: oferta_id}. Objetivo lexicográfico:
    1) máximo número de solicitudes asignadas; 2) máxima Σ prioridad × puntaje."""
    S = sorted(solicitudes, key=lambda x: x.id)
    O = sorted(ofertas, key=lambda x: x.id)
    ns, no = len(S), len(O)
    fuente, sumidero = 0, 1 + ns + no
    red = _FlujoCostoMinimo(ns + no + 2)
    # Peso por asignación que domina a cualquier Σ prioridad × puntaje posible
    # (prioridad ≤ 3.5, puntaje ≤ 100, escala 1000) → objetivo lexicográfico.
    tope_prio = PRIORIDAD_BASE + max(PRIORIDAD_CARGA.values()) + PRIORIDAD_SIN_RED + PRIORIDAD_ESPERA_MAX
    GRANDE = (ns + 1) * int(tope_prio * 100 * 1000 + 1)
    for i, s in enumerate(S):
        red.arista(fuente, 1 + i, 1, 0)
        for j, o in enumerate(O):
            ev = evaluaciones.get((s.id, o.id))
            if ev and ev.admisible:
                peso = GRANDE + int(round(prioridades[s.id] * ev.puntaje * 1000))
                red.arista(1 + i, 1 + ns + j, 1, -peso)
    for j, o in enumerate(O):
        red.arista(1 + ns + j, sumidero, max(0, o.cupo), 0)
    # Potenciales iniciales (grafo acíclico por capas): distancias más cortas.
    pot = [0] * (ns + no + 2)
    for i in range(ns):
        for v, cap, c, _ in red.g[1 + i]:
            if cap > 0 and c < pot[v]:
                pot[v] = c
    pot[sumidero] = min([pot[1 + ns + j] for j in range(no)] + [0])
    red.resolver(fuente, sumidero, pot)
    out: dict[str, str] = {}
    for i, s in enumerate(S):
        for v, cap, c, _ in red.g[1 + i]:
            if 1 + ns <= v < 1 + ns + no and cap == 0 and c < 0:
                out[s.id] = O[v - 1 - ns].id
    return out


# ---------------------------------------------------------------------------
# 5. Orquestación: propuesta trazable para revisión humana
# ---------------------------------------------------------------------------

def vincular(
    solicitudes: Iterable[Solicitud],
    ofertas: Iterable[Oferta],
    fecha_corte: date,
    top_k: int = 3,
) -> list[DecisionSolicitud]:
    solicitudes = list(solicitudes)
    ofertas = list(ofertas)
    ids_s = [s.id for s in solicitudes]
    ids_o = [o.id for o in ofertas]
    if len(set(ids_s)) != len(ids_s) or len(set(ids_o)) != len(ids_o):
        raise ValueError("Los id de solicitudes y de ofertas deben ser únicos.")

    procesables: list[Solicitud] = []
    decisiones: dict[str, DecisionSolicitud] = {}
    for s in solicitudes:
        falta = faltantes(s)
        if falta:
            decisiones[s.id] = DecisionSolicitud(
                s.id, "NO_PROCESADA", None, None, None,
                "SOLICITUD_INCOMPLETA: falta " + ", ".join(falta), [], {})
        elif s.consentimiento is False:
            decisiones[s.id] = DecisionSolicitud(
                s.id, "NO_PROCESADA", None, None, None,
                "SIN_CONSENTIMIENTO: no se tratan datos para vinculación", [], {})
        else:
            procesables.append(s)

    evaluaciones: dict[tuple[str, str], Evaluacion] = {}
    prioridades: dict[str, float] = {}
    for s in procesables:
        prioridades[s.id], _ = prioridad(s, fecha_corte)
        for o in ofertas:
            evaluaciones[(s.id, o.id)] = evaluar_par(s, o, fecha_corte)

    asignacion = asignar_con_cupos(procesables, ofertas, evaluaciones, prioridades)

    for s in procesables:
        evs = [evaluaciones[(s.id, o.id)] for o in ofertas]
        adm = sorted((e for e in evs if e.admisible), key=lambda e: (-e.puntaje, e.oferta_id))
        resumen: dict[str, int] = {}
        for e in evs:
            for m in e.motivos_rechazo:
                clave = m.split(":")[0]
                resumen[clave] = resumen.get(clave, 0) + 1
        alternativas = [
            {"oferta_id": e.oferta_id, "puntaje": e.puntaje, "componentes": e.componentes}
            for e in adm[:top_k]
        ]
        _, det_prio = prioridad(s, fecha_corte)
        if s.id in asignacion:
            oid = asignacion[s.id]
            ev = evaluaciones[(s.id, oid)]
            pos = [a.oferta_id for a in adm].index(oid) + 1
            motivo = (f"Opción admisible #{pos} de {len(adm)} por compatibilidad; "
                      f"prioridad {prioridades[s.id]} ({det_prio}).")
            if pos > 1:
                motivo += " Las opciones mejor puntuadas quedaron con otras solicitudes para ampliar cobertura o atender mayor prioridad."
            decisiones[s.id] = DecisionSolicitud(
                s.id, "ASIGNADA_PROPUESTA", oid, ev.puntaje, prioridades[s.id], motivo, alternativas, resumen)
        elif adm:
            decisiones[s.id] = DecisionSolicitud(
                s.id, "SIN_ASIGNAR", None, None, prioridades[s.id],
                "CUPO_AGOTADO: hay opciones admisibles, pero su cupo se asignó a solicitudes "
                "con igual o mayor prioridad; queda en lista de espera.", alternativas, resumen)
        else:
            principal = max(resumen.items(), key=lambda kv: (kv[1], kv[0]))[0] if resumen else "SIN_OFERTAS"
            decisiones[s.id] = DecisionSolicitud(
                s.id, "SIN_ASIGNAR", None, None, prioridades[s.id],
                f"SIN_OPCION_ADMISIBLE: motivo más frecuente {principal}.", [], resumen)

    return [decisiones[i] for i in ids_s]


# ---------------------------------------------------------------------------
# Líneas base para comparar
# ---------------------------------------------------------------------------

def linea_base_disponibilidad(solicitudes: Iterable[Solicitud], ofertas: Iterable[Oferta]) -> dict[str, str]:
    """Regla sencilla de disponibilidad (como operaría una lista manual):
    por orden de llegada, primera oferta del catálogo que ofrece el tipo de
    apoyo y aún tiene cupo. No revisa cobertura, horario, costo,
    accesibilidad, experiencia ni vigencia."""
    restante = {o.id: o.cupo for o in ofertas}
    catalogo = list(ofertas)
    out: dict[str, str] = {}
    orden = sorted((s for s in solicitudes if not faltantes(s) and s.consentimiento),
                   key=lambda s: (s.fecha_solicitud or date.min,))
    for s in orden:
        for o in catalogo:
            if s.tipo_apoyo in o.tipos_apoyo and restante[o.id] > 0:
                out[s.id] = o.id
                restante[o.id] -= 1
                break
    return out


def linea_base_filtros_fifo(solicitudes: Iterable[Solicitud], ofertas: Iterable[Oferta], fecha_corte: date) -> dict[str, str]:
    """Línea base fuerte: mismos filtros duros que el modelo, pero asignación
    codiciosa por orden de llegada a la primera oferta admisible del catálogo.
    Aísla el aporte del orden explicable y de la optimización con cupos."""
    restante = {o.id: o.cupo for o in ofertas}
    catalogo = list(ofertas)
    out: dict[str, str] = {}
    orden = sorted((s for s in solicitudes if not faltantes(s) and s.consentimiento),
                   key=lambda s: (s.fecha_solicitud or date.min,))
    for s in orden:
        for o in catalogo:
            if restante[o.id] > 0 and not motivos_incompatibilidad(s, o, fecha_corte):
                out[s.id] = o.id
                restante[o.id] -= 1
                break
    return out
