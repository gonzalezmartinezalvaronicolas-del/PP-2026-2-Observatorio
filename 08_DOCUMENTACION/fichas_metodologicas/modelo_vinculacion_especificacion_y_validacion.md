# Modelo de vinculación solicitud ↔ apoyo — especificación, implementación y validación técnica

**Estado al 2 de diciembre de 2026:** `PRUEBA_TECNICA_CON_CASOS_SINTETICOS`.
El modelo está implementado y probado con casos sintéticos. **No hay familias inscritas, catálogo de oferta verificado, piloto ni desempeño observado.** Ninguna cifra de esta ficha describe a la población, a la asociación ni a un resultado del programa.

Código: `07_MODELO_VINCULACION/` (solo biblioteca estándar de Python 3.10+, funciona offline).

## 1. Requisito que atiende

| UCA / componente | Requisito | Qué aporta esta entrega | Qué sigue pendiente |
|---|---|---|---|
| Herramientas y Técnicas Avanzadas para Ciencia de Datos | Modelo avanzado validado y documentado para una función pertinente de matching, recomendación u optimización; comparar con línea base; mostrar desempeño y límites. | Filtro con restricciones duras, orden explicable, asignación óptima con cupos (flujo de costo mínimo), dos líneas base, 13 pruebas automáticas y evaluación en 60 escenarios sintéticos. | Validar pesos y reglas con la organización; medir pertinencia y aceptación solo con autorización y casos reales. |
| Programa social (orientación y vinculación a apoyos) | Flujo «Necesito apoyo» / «Puedo apoyar» → filtro → orden explicable → revisión humana → seguimiento. | Implementa los pasos de filtro, orden y propuesta; toda salida queda en `PENDIENTE_REVISION_HUMANA`. | Seguimiento, incidencias y canal de atención son procesos institucionales, no código. |
| Protección y gobernanza | Minimización de datos, restricciones obligatorias, vigencia de ofertas, revisión humana, trazabilidad. | El modelo no recibe nombre, domicilio, diagnóstico, sexo, edad ni ingreso (prueba automática). Cada decisión tiene motivo. Exige consentimiento registrado. | Dictamen LFPDPPP/LGPDPPSO, aviso, ARCO y resguardo antes de levantar datos individuales. |
| Inteligencia de negocios (KPI de piloto) | Cobertura de recomendación, acceso confirmado, tiempo de respuesta, satisfacción, costo por vinculación. | Define y calcula de forma operativa la cobertura de recomendación y la cobertura válida de asignación. | Acceso confirmado, tiempo de respuesta, satisfacción y costo requieren operación real. |

Fuente de la especificación: Segundo Avance (corte 22 oct 2026), secciones de programa y vinculación; contexto maestro §9.

## 2. Funcionamiento

1. **Completitud.** Campos obligatorios: tipo de apoyo, zona amplia, franjas horarias, tope de costo mensual y consentimiento. Si falta alguno, la solicitud queda `NO_PROCESADA` y el motivo nombra los campos. Sin consentimiento no se procesa.
2. **Restricciones duras** (nunca se relajan; se registran **todas** las que fallan):
   `TIPO_APOYO_NO_OFRECIDO`, `FUERA_DE_COBERTURA`, `SIN_TRASLAPE_HORARIO`, `COSTO_SUPERA_TOPE`, `ACCESIBILIDAD_FALTANTE:<requisito>`, `SIN_EXPERIENCIA_DI`, `OFERTA_VENCIDA`, `VERIFICACION_NO_VIGENTE` (más de 180 días sin verificar), `SIN_CUPO`.
3. **Orden explicable** de las opciones admisibles, puntaje 0–100 = 100 × Σ peso × componente:

   | Componente | Peso | Definición |
   |---|---|---|
   | Traslape horario | 0.30 | franjas compartidas / franjas solicitadas |
   | Asequibilidad | 0.20 | 1 − costo / tope (1 si solo gratuito y la oferta es gratuita) |
   | Cobertura de horas | 0.20 | min(1, horas por cupo / horas solicitadas) |
   | Preferencias | 0.15 | modalidades preferidas atendidas / preferidas (1 si no declaró) |
   | Cercanía | 0.10 | 1 si la sede está en la zona; 0.5 si solo la cubre |
   | Experiencia en DI | 0.05 | 1 si la oferta la acredita |

   Los pesos son un **supuesto de trabajo** para discutir con la organización; no se estimaron con datos.
4. **Prioridad** explicable = 1 + carga de cuidado (alta 1, media 0.5) + 0.5 si no tiene red de apoyo + espera (1 por cada 30 días, máximo 1). No usa sexo, edad ni ingreso.
5. **Asignación con cupos.** Flujo de costo mínimo con objetivo lexicográfico: (1) máximo número de solicitudes con opción asignada; (2) entre esas soluciones, máxima Σ prioridad × puntaje. Es determinista e independiente del orden de captura.
6. **Salida.** Por solicitud: estado (`ASIGNADA_PROPUESTA`, `SIN_ASIGNAR`, `NO_PROCESADA`), oferta propuesta, top 3 alternativas con componentes, conteo de motivos de rechazo y motivo en texto (`CUPO_AGOTADO` → lista de espera; `SIN_OPCION_ADMISIBLE` con el motivo más frecuente). Toda propuesta queda en `PENDIENTE_REVISION_HUMANA`.

## 3. Líneas base

- **Base de disponibilidad:** por orden de llegada, la primera oferta del catálogo que ofrece el tipo de apoyo y tiene cupo. Representa una lista manual sin filtros.
- **Base filtros + FIFO:** mismos filtros duros que el modelo, pero asignación codiciosa por orden de llegada. Aísla lo que aportan el orden explicable y la optimización con cupos.
- La «revisión humana» de la especificación no se puede simular; en el modelo es una etapa obligatoria posterior.

## 4. Casos sintéticos y calibración con agregados

`07_MODELO_VINCULACION/escenarios.py` genera escenarios reproducibles por semilla. Parámetros en `parametros_escenario.json`, derivados por script desde agregados ya revisados (nunca microdatos):

| Parámetro | Valor | Fuente | Nivel de evidencia |
|---|---|---|---|
| Probabilidad de carga alta | 0.2972 | ENASIC 2022, 40 h o más de cuidado exclusivo (189/636) | Preliminar, no poblacional |
| Solo puede recibir apoyo fuera de horario laboral | 0.3019 | ENASIC 2022, afectación laboral (192/636); el mapeo es supuesto | Preliminar, no poblacional |
| Sin red de apoyo (proxy) | 0.9701 | ENASIC 2022, sin apoyo económico o en especie familiar (617/636) | Preliminar, no poblacional |
| Horas semanales de referencia | 19.39 | ENUT 2024, `cuid_esp_int_hog_con_cp`, media condicional total | Estimación ponderada preliminar (R survey) |

**ENIGH 2024 no se usa numéricamente**: el periodo de referencia de los montos sigue PENDIENTE, así que no se convierte a pesos mensuales. Los topes de costo, la mezcla de tipos de apoyo, la oferta y las tasas de incompletitud y vencimiento son **supuestos** declarados en el mismo JSON.

## 5. Resultados de la prueba técnica

`python 07_MODELO_VINCULACION/evaluar.py` · 30 escenarios por bloque, semillas 2026–2055, fecha de corte 1 dic 2026. En promedio cada escenario tiene 108.6 solicitudes completas, de las cuales 61.9 tienen al menos una opción admisible; los cupos vigentes suman 74.6 (base) y 36.2 (escasez).

**Escenario base**

| Métrica | Modelo | Base: filtros + FIFO | Base: disponibilidad |
|---|---|---|---|
| Asignaciones con violación de restricciones | 0.0 | 0.0 | 73.9 (60–90) |
| Asignaciones válidas | 43.0 (28–59) | 40.2 (28–55) | 8.8 (2–18) |
| Cobertura válida (sobre elegibles) | 71.2% | 66.4% | 14.1% |
| Cobertura válida, carga alta | 87.5% | 67.0% | 13.4% |
| Puntaje medio de compatibilidad | 76.8 | 73.8 | 72.9 |
| Estabilidad ante reordenamiento (Jaccard) | 1.000 | 0.572 | 0.089 |
| Solicitudes con motivo registrado | 100% | 33% | 0% |

**Cupos reducidos al 50%**

| Métrica | Modelo | Base: filtros + FIFO | Base: disponibilidad |
|---|---|---|---|
| Asignaciones con violación de restricciones | 0.0 | 0.0 | 36.6 (23–44) |
| Asignaciones válidas | 26.7 (18–37) | 25.9 (17–37) | 5.2 (2–11) |
| Cobertura válida (sobre elegibles) | 46.4% | 44.9% | 9.0% |
| Cobertura válida, carga alta | 70.5% | 44.4% | 9.6% |
| Puntaje medio de compatibilidad | 77.0 | 72.7 | 74.9 |
| Estabilidad ante reordenamiento (Jaccard) | 1.000 | 0.604 | 0.097 |
| Solicitudes con motivo registrado | 100% | 22% | 0% |

Lectura:
- La regla de disponibilidad produce en promedio 74 asignaciones por escenario que incumplen alguna restricción; las más frecuentes son fuera de cobertura (50.7), accesibilidad faltante (28.4) y costo sobre el tope (27.2). **El filtro de restricciones duras es lo que más aporta.**
- Frente a la base fuerte (mismos filtros), el modelo asigna algo más (+2.8 en promedio; nunca menos, comprobado en pruebas) y sobre todo **reordena hacia carga alta** (+20.5 y +26.1 puntos porcentuales), con mejor compatibilidad y resultado idéntico sin importar el orden de captura.
- La trazabilidad de 33% / 22% de la base FIFO cuenta solo a quienes asignó: no registra por qué los demás quedaron fuera.
- Que solo ~57% de las solicitudes completas tenga alguna opción admisible es efecto de los supuestos de oferta sintética, no un hallazgo sobre el territorio. Con datos reales, este indicador (cobertura de recomendación) señalaría huecos del catálogo.

## 6. Verificación del algoritmo

`python -m unittest discover -s 07_MODELO_VINCULACION/pruebas -v` (13 pruebas, todas pasan):
- Compatible, cada una de las 9 incompatibilidades, varios motivos simultáneos, solo gratuito, incompleta, sin consentimiento, cupo agotado con lista de espera, cupo mayor a uno, id duplicado.
- Caso en que la base codiciosa deja a una familia sin opción y el modelo atiende a ambas.
- **Optimalidad:** en 40 instancias pequeñas la asignación coincide con el óptimo por enumeración exhaustiva (cardinalidad y Σ prioridad × puntaje). Una corrida adicional de 300 instancias, 231 con competencia por cupo, tampoco tuvo diferencias.
- En 10 escenarios completos: cero violaciones, cupos respetados, todas las solicitudes con motivo, mismo resultado al invertir el orden de entrada y nunca menos asignaciones que la base con filtros.
- Minimización: la estructura de solicitud no contiene nombre, domicilio, CURP, teléfono, diagnóstico, sexo, edad ni ingreso.

## 7. Límites

- Casos sintéticos: los resultados validan la lógica, no la pertinencia social ni la aceptación de las familias.
- Pesos y prioridad son supuestos explicables, no estimados; deben revisarse con la organización y documentar el cambio.
- La prioridad por «sin red de apoyo» discrimina poco con el proxy ENASIC (97% lo reporta).
- El objetivo maximiza primero el número de asignaciones; esto puede dejar a una solicitud de mayor prioridad con una opción de menor puntaje para no dejar a otra sin opción. Es una decisión de política que la organización puede cambiar.
- Zonas genéricas (Z01–Z08): el territorio (CDMX o Estado de México) sigue sin confirmar.
- Una propuesta no es acceso: medir acceso confirmado, tiempo de respuesta, satisfacción y costo por vinculación exige operación con autorización. Cualquier afirmación de impacto exige diseño y evidencia adecuados.
