"""Pruebas del modelo de vinculación (casos sintéticos).

Ejecutar desde la raíz del repositorio:
    python -m unittest discover -s 07_MODELO_VINCULACION/pruebas -v

Cubre la validación pendiente del Segundo Avance: casos compatibles,
incompatibles, incompletos, con cupo agotado y con oferta vencida; ausencia de
violaciones de restricciones; estabilidad; trazabilidad; y optimalidad de la
asignación frente a enumeración exhaustiva en instancias pequeñas.
"""
from __future__ import annotations

import dataclasses
import itertools
import random
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from escenarios import generar_escenario  # noqa: E402
from modelo import (  # noqa: E402
    Oferta, Solicitud, evaluar_par, faltantes, linea_base_filtros_fifo, motivos_incompatibilidad,
    prioridad, vincular,
)

HOY = date(2026, 12, 1)


def sol(id="S1", **kw) -> Solicitud:
    base = dict(id=id, fecha_solicitud=HOY - timedelta(days=10), tipo_apoyo="respiro_relevo", zona="Z01",
                franjas=frozenset({"lv_tarde", "fds_manana"}), costo_max_mensual=500,
                horas_semana_requeridas=4.0, accesibilidad_requerida=frozenset({"lectura_facil"}),
                preferencias=frozenset({"en_centro"}), requiere_experiencia_di=True,
                carga_cuidador="media", sin_red_apoyo=False, consentimiento=True)
    base.update(kw)
    return Solicitud(**base)


def ofe(id="O1", **kw) -> Oferta:
    base = dict(id=id, tipo_oferente="organizacion", tipos_apoyo=frozenset({"respiro_relevo"}),
                cobertura=frozenset({"Z01", "Z02"}), zona_sede="Z01",
                franjas=frozenset({"lv_tarde"}), cupo=1, costo_mensual=200, horas_semana_por_cupo=4,
                accesibilidad=frozenset({"lectura_facil"}), modalidades=frozenset({"en_centro"}),
                experiencia_di=True, vigente_hasta=HOY + timedelta(days=90), verificada_el=HOY - timedelta(days=30))
    base.update(kw)
    return Oferta(**base)


class CasosDelSegundoAvance(unittest.TestCase):
    def test_compatible_se_asigna_con_motivo(self):
        d, = vincular([sol()], [ofe()], HOY)
        self.assertEqual(d.estado, "ASIGNADA_PROPUESTA")
        self.assertEqual(d.oferta_id, "O1")
        self.assertEqual(d.estado_revision, "PENDIENTE_REVISION_HUMANA")
        self.assertTrue(d.motivo)
        self.assertEqual(set(d.alternativas[0]["componentes"]),
                         {"traslape_horario", "asequibilidad", "cobertura_horas", "preferencias", "cercania", "experiencia_di"})

    def test_cada_incompatibilidad_tiene_motivo_explicito(self):
        casos = {
            "TIPO_APOYO_NO_OFRECIDO": ofe(tipos_apoyo=frozenset({"capacitacion"})),
            "FUERA_DE_COBERTURA": ofe(cobertura=frozenset({"Z05"})),
            "SIN_TRASLAPE_HORARIO": ofe(franjas=frozenset({"lv_manana"})),
            "COSTO_SUPERA_TOPE": ofe(costo_mensual=800),
            "ACCESIBILIDAD_FALTANTE:lectura_facil": ofe(accesibilidad=frozenset()),
            "SIN_EXPERIENCIA_DI": ofe(experiencia_di=False),
            "OFERTA_VENCIDA": ofe(vigente_hasta=HOY - timedelta(days=1)),
            "VERIFICACION_NO_VIGENTE": ofe(verificada_el=HOY - timedelta(days=181)),
            "SIN_CUPO": ofe(cupo=0),
        }
        for esperado, o in casos.items():
            with self.subTest(esperado):
                self.assertEqual(motivos_incompatibilidad(sol(), o, HOY), [esperado])
                d, = vincular([sol()], [o], HOY)
                self.assertEqual(d.estado, "SIN_ASIGNAR")
                self.assertIn("SIN_OPCION_ADMISIBLE", d.motivo)
                self.assertIn(esperado.split(":")[0], d.motivo)

    def test_varios_motivos_se_registran_todos(self):
        m = motivos_incompatibilidad(sol(), ofe(cobertura=frozenset({"Z09"}), costo_mensual=9999), HOY)
        self.assertEqual(m, ["FUERA_DE_COBERTURA", "COSTO_SUPERA_TOPE"])

    def test_solo_gratuito(self):
        self.assertIn("COSTO_SUPERA_TOPE", motivos_incompatibilidad(sol(costo_max_mensual=0), ofe(costo_mensual=1), HOY))
        self.assertEqual(motivos_incompatibilidad(sol(costo_max_mensual=0), ofe(costo_mensual=0), HOY), [])

    def test_incompleta_no_se_procesa_y_dice_que_falta(self):
        d, = vincular([sol(zona=None, franjas=frozenset())], [ofe()], HOY)
        self.assertEqual(d.estado, "NO_PROCESADA")
        self.assertIn("zona", d.motivo)
        self.assertIn("franjas", d.motivo)

    def test_sin_consentimiento_no_se_procesa(self):
        d, = vincular([sol(consentimiento=False)], [ofe()], HOY)
        self.assertEqual(d.estado, "NO_PROCESADA")
        self.assertIn("SIN_CONSENTIMIENTO", d.motivo)

    def test_cupo_agotado_prioriza_y_deja_lista_de_espera(self):
        alta = sol("S_alta", carga_cuidador="alta", fecha_solicitud=HOY)
        baja = sol("S_baja", carga_cuidador="baja", fecha_solicitud=HOY - timedelta(days=5))
        ds = {d.solicitud_id: d for d in vincular([baja, alta], [ofe(cupo=1)], HOY)}
        self.assertEqual(ds["S_alta"].estado, "ASIGNADA_PROPUESTA")
        self.assertEqual(ds["S_baja"].estado, "SIN_ASIGNAR")
        self.assertIn("CUPO_AGOTADO", ds["S_baja"].motivo)
        self.assertEqual(ds["S_baja"].alternativas[0]["oferta_id"], "O1")

    def test_cupo_mayor_a_uno(self):
        ds = vincular([sol("A"), sol("B"), sol("C")], [ofe(cupo=2)], HOY)
        self.assertEqual(sum(d.estado == "ASIGNADA_PROPUESTA" for d in ds), 2)

    def test_modelo_supera_a_codicioso_cuando_el_orden_importa(self):
        # S1 llega primero y puede ir a O1 u O2; S2 solo puede ir a O1.
        s1 = sol("S1", fecha_solicitud=HOY - timedelta(days=20), zona="Z02")
        s2 = sol("S2", fecha_solicitud=HOY - timedelta(days=1), zona="Z01")
        o1 = ofe("O1", cobertura=frozenset({"Z01", "Z02"}))
        o2 = ofe("O2", cobertura=frozenset({"Z02"}))
        fifo = linea_base_filtros_fifo([s1, s2], [o1, o2], HOY)
        self.assertEqual(fifo, {"S1": "O1"})
        modelo = {d.solicitud_id: d.oferta_id for d in vincular([s1, s2], [o1, o2], HOY) if d.oferta_id}
        self.assertEqual(modelo, {"S1": "O2", "S2": "O1"})

    def test_id_duplicado_es_error(self):
        with self.assertRaises(ValueError):
            vincular([sol("X"), sol("X")], [ofe()], HOY)


class PropiedadesDeLaAsignacion(unittest.TestCase):
    def _optimo_exhaustivo(self, S, O):
        """Mejor (cardinalidad, Σ prioridad×puntaje) por enumeración."""
        opciones = []
        for s in S:
            adm = [o for o in O if evaluar_par(s, o, HOY).admisible]
            opciones.append([None] + adm)
        mejor = (-1, -1)
        for combo in itertools.product(*opciones):
            uso = {}
            ok = True
            for o in combo:
                if o is not None:
                    uso[o.id] = uso.get(o.id, 0) + 1
                    if uso[o.id] > o.cupo:
                        ok = False
                        break
            if not ok:
                continue
            card = sum(o is not None for o in combo)
            val = sum(round(prioridad(s, HOY)[0] * evaluar_par(s, o, HOY).puntaje * 1000)
                      for s, o in zip(S, combo) if o is not None)
            mejor = max(mejor, (card, val))
        return mejor

    def test_optimalidad_contra_enumeracion(self):
        r = random.Random(7)
        for semilla in range(40):
            S, O = generar_escenario(semilla, n_solicitudes=7, n_ofertas=4, fecha_corte=HOY)
            S = [s for s in S if s.consentimiento and not faltantes(s)]
            # concentrar zonas y abrir filtros para que haya competencia por cupo
            S = [dataclasses.replace(s, zona="Z01", requiere_experiencia_di=False, accesibilidad_requerida=frozenset(),
                                      costo_max_mensual=2000 if s.costo_max_mensual is not None else None) for s in S]
            O = [dataclasses.replace(o, cobertura=o.cobertura | {"Z01"}, cupo=r.randint(0, 2)) for o in O]
            ds = vincular(S, O, HOY)
            asig = {d.solicitud_id: d.oferta_id for d in ds if d.oferta_id}
            sd = {s.id: s for s in S}
            od = {o.id: o for o in O}
            card = len(asig)
            val = sum(round(prioridad(sd[s], HOY)[0] * evaluar_par(sd[s], od[o], HOY).puntaje * 1000) for s, o in asig.items())
            with self.subTest(semilla=semilla):
                self.assertEqual((card, val), self._optimo_exhaustivo(S, O))

    def test_escenarios_sin_violaciones_estables_y_trazables(self):
        for semilla in range(10):
            S, O = generar_escenario(semilla, fecha_corte=HOY)
            ds = vincular(S, O, HOY)
            sd, od = {s.id: s for s in S}, {o.id: o for o in O}
            asig = {d.solicitud_id: d.oferta_id for d in ds if d.oferta_id}
            uso: dict[str, int] = {}
            for s, o in asig.items():
                self.assertEqual(motivos_incompatibilidad(sd[s], od[o], HOY), [])
                uso[o] = uso.get(o, 0) + 1
            for o, n in uso.items():
                self.assertLessEqual(n, od[o].cupo)
            self.assertTrue(all(d.motivo for d in ds))
            # estabilidad: mismo resultado con otro orden de entrada
            S2, O2 = S[::-1], O[::-1]
            self.assertEqual(asig, {d.solicitud_id: d.oferta_id for d in vincular(S2, O2, HOY) if d.oferta_id})
            # nunca asigna menos que la línea base codiciosa con los mismos filtros
            self.assertGreaterEqual(len(asig), len(linea_base_filtros_fifo(S, O, HOY)))

    def test_minimizacion_de_datos(self):
        campos = {f.name for f in dataclasses.fields(Solicitud)}
        for prohibido in ("nombre", "domicilio", "direccion", "curp", "telefono", "diagnostico", "sexo", "edad", "ingreso"):
            self.assertNotIn(prohibido, campos)


if __name__ == "__main__":
    unittest.main()
