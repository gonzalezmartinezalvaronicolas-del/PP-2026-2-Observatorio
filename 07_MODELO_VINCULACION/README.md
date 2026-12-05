# 07_MODELO_VINCULACION — modelo de vinculación solicitud ↔ apoyo

Función avanzada del PP 2026-2: filtra ofertas con restricciones duras, ordena las admisibles con un puntaje explicable y propone una asignación óptima con cupos para **revisión humana**. Ficha completa: `08_DOCUMENTACION/fichas_metodologicas/modelo_vinculacion_especificacion_y_validacion.md`.

**Estado:** prueba técnica con casos **sintéticos** y con los 50 perfiles de la asociación (origen mixto: registros con consentimiento + relatos; base local no versionada). No hay oferta real.

| Archivo | Función |
|---|---|
| `modelo.py` | Completitud, restricciones, puntaje, prioridad, asignación con cupos (flujo de costo mínimo) y dos líneas base. |
| `escenarios.py` | Generador de casos sintéticos y derivación de `parametros_escenario.json` desde agregados ENASIC/ENUT. |
| `parametros_escenario.json` | Parámetros con fuente y nivel de evidencia (solo proporciones y medias agregadas). |
| `evaluar.py` | Compara modelo y líneas base en 30 + 30 escenarios; escribe el informe en `08_DOCUMENTACION/auditorias/MODELO_VINCULACION/` (local). |
| `pruebas/test_modelo.py` | 13 pruebas: casos del Segundo Avance, optimalidad contra enumeración, estabilidad, trazabilidad, minimización. |
| `base_asociacion.py` | Adaptador de los 50 perfiles de la asociación (base local, no versionada) a solicitudes; corre el modelo contra catálogos sintéticos. `--origen pendiente` (defecto) no procesa nada; esta base se corre con `--origen mixto`. Ficha: `08_DOCUMENTACION/fichas_metodologicas/base_asociacion_validacion_y_mapeo.md`. |
| `pruebas/test_base_asociacion.py` | 7 pruebas del adaptador con una fila inventada. |

Solo biblioteca estándar (Python 3.10+). Desde la raíz del repositorio:

```bash
python -m unittest discover -s 07_MODELO_VINCULACION/pruebas -v
python 07_MODELO_VINCULACION/evaluar.py
# Opcional: regenerar parámetros si cambian los agregados revisados
python 07_MODELO_VINCULACION/escenarios.py --agregados 08_DOCUMENTACION/auditorias
```

En Windows CMD usar `.venv\Scripts\python.exe` en lugar de `python`.

## Reglas

- No versionar microdatos con llaves (p. ej. `base_minima_enut_2024_para_R.csv`) ni la base de la asociación (va en `10_ASOCIACION_RESTRINGIDO/`, excluida). El modelo solo necesita id aleatorio, zona amplia, franjas, tipo de apoyo, tope de costo, requisitos de accesibilidad y preferencias.
- Toda salida es propuesta `PENDIENTE_REVISION_HUMANA`.
- Antes de usar solicitudes reales: dictamen de protección de datos, aviso, consentimiento, canal ARCO y resguardo acordados con la organización (ver contexto maestro §10).
