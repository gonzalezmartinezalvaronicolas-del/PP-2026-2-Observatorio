# Base de perfiles de la asociación aliada — validación, mapeo a encuestas y uso en el modelo de vinculación

**Estado al 5 de diciembre de 2026:** `VALIDADA_ESTRUCTURALMENTE · ORIGEN_MIXTO_CONFIRMADO`.

**Origen (confirmado por el equipo el 5 dic 2026):** fusión de registros de personas reales, con consentimiento, y datos completados a partir de sus relatos. Por eso se trata como **dato personal** (resguardo estricto, sin publicar) y sus cifras se presentan como **perfiles de trabajo**, no como medición de las familias. El origen no está desagregado por columna (el equipo no puede distinguirlo y considera la información mayormente verídica); es una limitación declarada.

Base: 50 perfiles (persona con discapacidad intelectual + cuidador principal) de la Fundación Sembrando Esperanza, sede Casa Popular San Jerónimo Lídice, La Magdalena Contreras; 86 columnas; folios en lugar de nombres. Diccionario: `08_DOCUMENTACION/diccionarios/diccionario_base_asociacion.md`.

**Resguardo.** La base no se versiona (repositorio público). Copia local en `10_ASOCIACION_RESTRINGIDO/base_asociacion_fse.csv`, excluida por `.gitignore`. Los informes con folios se escriben en `08_DOCUMENTACION/auditorias/` (también excluida). Esta ficha contiene solo agregados.

## 1. Cómo reproducir

```bash
python 03_ETL/validar_base_asociacion.py                     # calidad, consistencia, origen, k-anonimato
python 03_ETL/comparar_base_asociacion_encuestas.py          # requiere agregados ENUT/ENASIC/ENIGH en auditorias/
python 07_MODELO_VINCULACION/base_asociacion.py              # origen pendiente → todo NO_PROCESADA
python 07_MODELO_VINCULACION/base_asociacion.py --origen mixto
python -m unittest discover -s 07_MODELO_VINCULACION/pruebas -v   # 20 pruebas
```

## 2. Calidad y consistencia

| Revisión | Resultado |
|---|---|
| Estructura | 50 filas × 86 columnas; 0 celdas vacías; folios de persona, hogar y cuidador únicos; 0 filas duplicadas. |
| Dominios y rangos | 0 valores fuera de las categorías permitidas o de rangos plausibles. |
| 16 reglas de consistencia cruzada (R01–R16) | **0 incidencias.** Incluye: ingreso del hogar = suma de sus cuatro componentes; gasto de traslado = costo por visita × visitas; grupo de edad coherente; remuneración e ingreso propio solo con actividad laboral externa; menores sin interés laboral evaluado; velocidad de traslado plausible; gastos ≤ ingreso. |
| Observaciones para confirmar con la asociación | O01: 5 hogares de «Recursos escasos» declaran capacidad de ahorro. O02: 2 menores con pensión (¿orfandad?). O03: 13 personas sin apoyo público (¿no inscritas en la pensión para personas con discapacidad?). O04: 1 actividad laboral externa no remunerada. |

## 3. Origen de los datos: mixto

El equipo confirmó que la base fusiona registros reales con consentimiento y datos completados a partir de relatos. Los rasgos observados son coherentes con esa parte construida:

- Cero incidencias en 16 reglas cruzadas (un registro levantado en campo casi siempre tiene alguna).
- `carga_cuidados` es función exacta de `horas_cuidado_dia` (Baja 1–2 h, Moderada 4–6, Alta 7–10, Muy alta 11–15, sin traslapes) y `segmento_economico` es función exacta del ingreso.
- Identidades aritméticas exactas (traslado mensual, ingreso del hogar) y todos los montos en múltiplos de 50.
- Ocho columnas constantes; dos dicen literalmente «Vinculación reportada en el relato del usuario» y «En búsqueda según el relato».

**Regla de comunicación:** presentar la base como «50 perfiles de trabajo elaborados con registros y relatos de familias de la asociación, con su consentimiento», nunca como «datos de 50 familias» ni como medición representativa. Como incluye datos de personas reales, el aviso de privacidad y el consentimiento (LFPDPPP 2025) deben quedar documentados en el expediente del proyecto.

## 4. Riesgo de reidentificación

| Cuasi-identificadores | Clases | Registros únicos (k = 1) |
|---|---|---|
| edad, condición, parentesco, edad del cuidador, zona, integrantes | 50 | **50 de 50** |
| grupo de edad, condición, parentesco, zona | 33 | 22 de 50 |

En una sede pequeña, cualquiera que conozca a las familias podría reconocerlas. Para compartir fuera del equipo: usar `grupo_etario` en lugar de la edad, quitar `edad_cuidador_anios` y `zona_procedencia`, y suprimir celdas menores a 5 en tablas.

## 5. Comparación descriptiva con ENUT 2024, ENASIC 2022 y ENIGH 2024

No hay unión de registros (las encuestas son anónimas). Se comparan indicadores con definiciones cercanas. Los valores de la base describen 50 perfiles de una sede, no a una población.

| Indicador | Base asociación | Fuente oficial | Equivalencia |
|---|---|---|---|
| Horas semanales de cuidado, media (horas/día × 7) | 51.1 | ENUT 2024: 19.39 (IC95 18.48–20.30) | Equivalente aproximado |
| … madres / mujeres | 50.1 (n = 39) | ENUT 2024 mujeres: 23.77 | Equivalente aproximado |
| … padres / hombres | 54.7 (n = 11) | ENUT 2024 hombres: 13.13 | Equivalente aproximado |
| Cuidadores con 40 h o más a la semana | 66.0 % (33/50; IC95 Wilson 52.2–77.6) | ENASIC 2022: 29.72 % (muestral, sin ponderar) | Equivalente aproximado |
| Afectación laboral | 34.0 % (17/50; reducción de jornada) | ENASIC 2022: 30.19 % (dos opciones de P6_12) | Proxy |
| Sin apoyo familiar ni relevo | 18.0 % (9/50) | ENASIC 2022: 97.01 % sin apoyo económico o en especie | Proxy débil (no es la misma pregunta) |
| Gasto en alimentos / ingreso (mediana) | 34.8 % | ENIGH 2024, hogares con dificultad para recordar o concentrarse: 25.0 % | Cociente invariante al periodo |
| Gasto médico / ingreso (mediana) | 4.4 % | ENIGH 2024, mismo grupo: 0.9 % | Cociente invariante al periodo |

Lectura:

- La base reporta **más del doble de horas de cuidado** que la media de ENUT y más del doble de cuidadores con 40 h o más que ENASIC. Es coherente con que la base mida horas de supervisión diaria de una persona con DI y ENUT una actividad específica, así que la diferencia no es una cifra de política pública.
- En la base los **padres reportan en promedio más horas que las madres** (54.7 contra 50.1; solo 11 padres). Es lo contrario a ENUT, donde las mujeres reportan más horas. Con 11 casos y origen sin confirmar no se puede sacar conclusión; no usar este dato para contradecir ni reforzar el hallazgo de ENUT («más horas en mujeres»).
- ENIGH: el periodo de los montos sigue PENDIENTE, por eso solo se comparan cocientes gasto/ingreso (que no dependen del periodo) y nunca niveles en pesos. Cociente de medianas (ENIGH) y mediana de cocientes (base) no son idénticos.

## 6. Uso en el modelo de vinculación

`07_MODELO_VINCULACION/base_asociacion.py` convierte cada perfil en una solicitud con solo los campos que el modelo usa. Condición, edad, ingreso y parentesco no pasan al modelo.

| Campo de la solicitud | Origen |
|---|---|
| zona | `zona_procedencia` |
| carga | `carga_cuidados` (Muy alta/Alta → alta; Moderada → media; Baja → baja) |
| sin red de apoyo | `cuidado_alternativo` = Ninguno y `apoyo_entre_familias` = Ninguno |
| accesibilidad | comunicación Alto, lectura no desarrollada, silla de ruedas, acompañamiento en el traslado |
| tipo de apoyo | **SUPUESTO** por reglas (carga alta sin descanso → respiro; adulto con interés laboral sin vinculación → orientación; sin plan de emergencias → organización de apoyos; resto → capacitación) |
| franjas, tope de costo, horas solicitadas | **SUPUESTOS** (ver `MAPEO` en el código) |
| consentimiento | depende de `--origen`; con `pendiente` todas quedan `NO_PROCESADA`; con `mixto` (el de esta base) se registra consentimiento y `sintetico=False` |

No existe catálogo real de ofertas: se usan 30 catálogos sintéticos de 24 ofertas con cobertura reasignada a las cuatro zonas de la base.

Resultados con `--origen mixto` (perfiles de trabajo contra ofertas sintéticas; no es desempeño observado):

| Métrica (media de 30 catálogos) | Modelo | Filtros + FIFO | Disponibilidad |
|---|---|---|---|
| Asignaciones con violación de restricciones | 0.0 | 0.0 | 46.9 |
| Asignaciones válidas | 13.4 | 12.6 | 2.8 |
| Cobertura válida sobre perfiles con opción | 75.1 % | 70.3 % | 14.5 % |
| Cobertura válida, carga alta | 82.3 % | 73.4 % | 16.8 % |
| Estabilidad ante reordenamiento (Jaccard) | 1.000 | 0.474 | 0.080 |

Con cupos al 50 %: cobertura válida 59.8 % (modelo) contra 56.7 % y 14.7 %; carga alta 70.4 % contra 59.7 % y 16.0 %.

**Hallazgo operativo:** en promedio solo 18.9 de los 50 perfiles tienen al menos una opción admisible. Lo que más limita es la accesibilidad: 37 perfiles requieren acompañamiento en el traslado y 34 solo pueden recibir apoyos gratuitos. Si las ofertas no exigieran acompañamiento al traslado (por ejemplo, apoyo en domicilio o con traslado incluido), los perfiles con opción pasarían de 18.9 a 29.2. Esto sugiere priorizar en el catálogo ofertas gratuitas con acompañamiento o en domicilio; es una lectura de escenario sintético que se debe validar con la asociación.

## 7. Pendientes

1. Archivar el aviso de privacidad y los consentimientos. Limitación declarada: no se sabe qué columnas vienen del registro y cuáles del relato.
2. Confirmar con la asociación las 4 observaciones (O01–O04) y las descripciones del diccionario.
3. Validar las reglas SUPUESTO de tipo de apoyo, franjas y tope de costo.
4. Catálogo real de ofertas verificadas en Magdalena Contreras.
5. ENIGH: confirmar periodo de los montos antes de comparar niveles.
