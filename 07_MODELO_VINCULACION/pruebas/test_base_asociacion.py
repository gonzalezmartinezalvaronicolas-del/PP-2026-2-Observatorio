"""Pruebas del adaptador base de la asociación → Solicitud.

Usan una fila INVENTADA (no proviene de la base); la base real no se versiona.
"""
from __future__ import annotations

import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from base_asociacion import a_solicitud, ofertas_para_zonas  # noqa: E402
from modelo import faltantes, vincular  # noqa: E402
from evaluar import FECHA_CORTE  # noqa: E402

FILA = {
    "perfil_id": "PRUEBA-001", "edad_anios": "25", "zona_procedencia": "Zona A", "carga_cuidados": "Muy alta",
    "descanso_sede_horas_sem": "0", "interes_laboral": "Sí", "vinculacion_externa": "Ninguna",
    "plan_emergencias": "Sí", "contacto_si_cuidador_enferma": "Sí", "reduccion_laboral": "Sí",
    "segmento_economico": "Recursos escasos", "horas_cuidado_dia": "12", "apoyo_comunicacion": "Alto",
    "lectura": "No desarrollada", "silla_ruedas": "No", "acompanamiento_traslado": "Sí", "traslado_solo": "No",
    "cuidado_alternativo": "Ninguno", "apoyo_entre_familias": "Ninguno",
    # columnas que NO deben llegar al modelo
    "condicion": "Síndrome de Down", "ingreso_hogar_mxn_mes": "9000", "parentesco_cuidador": "Madre",
}


class TestAdaptador(unittest.TestCase):
    def test_origen_pendiente_no_se_procesa(self):
        s = a_solicitud(FILA, "pendiente")
        self.assertIn("consentimiento", faltantes(s))
        d = vincular([s], ofertas_para_zonas(1, ["Zona A"]), FECHA_CORTE)
        self.assertEqual(d[0].estado, "NO_PROCESADA")

    def test_origen_mixto_es_dato_personal(self):
        s = a_solicitud(FILA, "mixto")
        self.assertEqual(faltantes(s), [])
        self.assertFalse(s.sintetico)
        self.assertTrue(s.consentimiento)

    def test_origen_invalido(self):
        with self.assertRaises(ValueError):
            a_solicitud(FILA, "otro")

    def test_mapeo(self):
        s = a_solicitud(FILA, "construido")
        self.assertEqual(faltantes(s), [])
        self.assertTrue(s.sintetico)
        self.assertEqual(s.tipo_apoyo, "respiro_relevo")  # carga alta sin descanso
        self.assertEqual(s.carga_cuidador, "alta")
        self.assertEqual(s.costo_max_mensual, 0)
        self.assertTrue(s.sin_red_apoyo)
        self.assertEqual(s.horas_semana_requeridas, 8.0)  # tope
        self.assertEqual(s.accesibilidad_requerida,
                         {"comunicacion_alternativa", "lectura_facil", "acompanamiento_traslado"})
        self.assertNotIn("lv_manana", s.franjas)

    def test_menor_no_recibe_orientacion_laboral(self):
        fila = {**FILA, "edad_anios": "15", "carga_cuidados": "Moderada"}
        self.assertNotEqual(a_solicitud(fila, "construido").tipo_apoyo, "orientacion_vinculacion")

    def test_minimizacion(self):
        campos = {f.name for f in dataclasses.fields(a_solicitud(FILA, "construido"))}
        for prohibido in ("condicion", "edad", "ingreso", "parentesco", "sexo"):
            self.assertFalse(any(prohibido in c for c in campos), prohibido)

    def test_ofertas_cubren_solo_zonas_de_la_base(self):
        zonas = ["Zona A", "Zona B"]
        for o in ofertas_para_zonas(3, zonas):
            self.assertTrue(o.cobertura <= set(zonas))
            self.assertTrue(o.sintetico)


if __name__ == "__main__":
    unittest.main()
