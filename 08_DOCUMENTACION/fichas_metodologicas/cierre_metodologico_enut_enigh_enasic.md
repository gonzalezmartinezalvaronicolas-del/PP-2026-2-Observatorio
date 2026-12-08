# Cierre metodológico — ENUT 2024, ENIGH 2024 y ENASIC 2022 (Bloque 4)

**Estado (8 dic 2026):** ENASIC auditada con microdatos (ver §3). ENUT y ENIGH pendientes de R.

**Estado previo (5 dic 2026):** scripts listos y probados con datos sintéticos (R y Python coinciden a 1e-14). **Faltan las corridas con microdatos**, que solo pueden hacerse en la computadora del equipo porque los microdatos no se versionan. Hasta tener esas salidas, las vistas conservan sus leyendas actuales.

## 1. ENUT 2024: contraste formal mujeres − hombres

**Problema que cierra.** Las diferencias M−H mostradas hasta ahora usaban `EE = √(EE_M² + EE_H²)`, que supone independencia entre grupos. Mujeres y hombres comparten estratos y UPM, así que hay covarianza y ese EE puede quedar sesgado en cualquier dirección.

**Método.** `svyby(..., covmat=TRUE)` sobre el diseño completo (`ids=~upm_dis, strata=~est_dis, weights=~fac_per, nest=TRUE`) y `svycontrast` para:
- diferencia M−H (lineal) con IC 95 % (t con gl del diseño);
- razón M/H (método delta);
- p crudo y **p ajustado por Holm** para los 8 contrastes simultáneos (4 variables × 2 medidas).

El script también informa el EE bajo independencia y la razón entre ambos EE, y comprueba que las estimaciones por grupo coinciden con las 24 ya reproducidas (tolerancia 1e-8).

**Verificación independiente.** `validar_contraste_sexo_enut_2024_python.py` recalcula las 8 diferencias y sus EE sin R (diferencia de razones linealizada, todas las UPM con aportación cero fuera del dominio). En datos sintéticos coincidió con R a 9e-15.

**Redacción permitida después de correr:**
- Si `p_valor_holm < 0.05`: «diferencia estadísticamente significativa entre mujeres y hombres (contraste con diseño muestral, ajuste de Holm)». Se puede decir «brecha» **solo para esos indicadores** y con la cifra, el IC y la nota de que es una estimación propia, no una cifra publicada por INEGI.
- Si no: «sin diferencia estadísticamente significativa con el diseño muestral».
- Siempre: `cuid_esp_disc_enf` es ayuda a otros hogares por enfermedad o discapacidad; no identifica discapacidad intelectual. Ninguna diferencia implica causa.
- Se mantiene la redacción obligatoria: «reproducción numérica de 24 estimadores y sus errores estándar entre R y Python»; los contrastes se describen aparte como «8 contrastes mujeres−hombres reproducidos entre R y Python».

## 2. ENIGH 2024: periodo de los montos y ponderación

**Periodo: CONFIRMADO.** INEGI, *ENIGH 2024 Nueva serie. Descripción de la base de datos* (2025), p. 12: «todos los ingresos y gastos registrados en esta tabla son trimestrales» (tabla CONCENTRADOHOGAR). La vista debe decir **«pesos trimestrales por hogar»**; el equivalente mensual (÷3) puede mostrarse como referencia. El documento no indica deflactación a un mes base; no afirmarlo.
Fuente: https://www.inegi.org.mx/contenidos/programas/enigh/nc/2024/microdatos/889463924494.pdf

**Columna `cuidados`: RESUELTO (8 dic 2026).** Según el diccionario de datos dentro del ZIP ENIGH 2024, `cuidados` = **«Cuidados de la casa»** (gasto en cuidado de la vivienda). No es gasto en cuidado de personas. Antes se rotulaba por error como «cuidados personales» (que es `cuida_pers`); se corrigieron scripts, vista y fichas. «Cuidados de la salud» es `salud`.

**Ponderación: SÍ, con controles.** `estimar_economia_enigh_2024_R.R` usa el diseño de la guía de precisiones de INEGI (`ids=~upm, strata=~est_dis, weights=~factor`) y **se detiene** si no reproduce dentro de ±0.5 % tres cifras publicadas:

| Control | Publicado INEGI |
|---|---:|
| Hogares | 38.83 millones |
| Ingreso corriente promedio trimestral por hogar | $77,864 |
| Gasto corriente monetario promedio trimestral por hogar | $47,674 |

Si pasa, las cifras pueden presentarse como **estimaciones poblacionales propias** (medias y medianas trimestrales con IC, contrastes con/sin dificultad grave con p de Holm, e ingreso por integrante para controlar el tamaño del hogar). `validar_economia_enigh_2024_python.py` reproduce sin R las medias, diferencias y controles (62 estimadores en la prueba sintética; las medianas se declaran no reproducidas). La dificultad funcional grave no equivale a discapacidad intelectual y la comparación no es causal.

## 3. ENASIC 2022: universo, factor y difusión

**Lo que ya existía.** 7 proporciones del dominio `P6_1=1` (636 registros) con Taylor, reproducidas entre R y Python, pero con dos dudas abiertas: qué universo expande `FAC_CUI` y si la base de UPM de `TPOB_CUI` basta para la varianza.

**Prueba nueva** (`auditar_universo_factor_enasic_2022.py`), contra el comunicado ENASIC 2022 de INEGI:

| Comprobación | Referencia publicada |
|---|---:|
| Σ FAC_CUI en TPOB_CUI | 31.7 millones de personas cuidadoras de 15+ |
| % mujeres | 75.1 % |
| Σ FAC_CUI en `P6_1=1` | 2.8 millones de cuidadoras(es) principales de población con discapacidad o dependencia |
| Cansancio en el dominio, por sexo | 39.1 % mujeres / 15.2 % hombres |
| Horas promedio en el dominio, por sexo | 38.9 / 30.6 |

Además compara las UPM de `TVIVIENDA` con las de `TPOB_CUI` y recalcula los EE con la base completa de UPM (en la prueba sintética coincide con R `survey`).

**Regla de decisión:**
- **Si las sumas coinciden (±1 %) y el cansancio por sexo se reproduce:** queda confirmado que `FAC_CUI` expande a personas cuidadoras y que `P6_1=1` es el dominio de cuidadoras(es) principales de población con discapacidad o dependencia. Se pueden difundir las 7 proporciones como estimaciones propias, con EE de la base de UPM correcta y semáforo por CV (bajo 15 % alta, 15–30 % moderada, más de 30 % baja: no publicar sin advertencia).
- **Si no coinciden:** ENASIC queda **descriptiva con leyenda** («porcentajes de la muestra sin ponderar; no representan a la población nacional»), que es como está hoy la vista.

**Resultado con microdatos reales (8 dic 2026, corrida en la Mac):**

| Comprobación | Obtenido | Publicado | Veredicto |
|---|---:|---:|---|
| Σ FAC_CUI en TPOB_CUI | 31,652,127 | 31.7 M | Coincide (99.8 %) |
| % mujeres (todas las cuidadoras) | 75.09 % | 75.1 % | Coincide |
| Σ FAC_CUI en `P6_1=1` | 3,513,257 | 2.8 M | **No coincide (+25.5 %)** |
| Cansancio en el dominio M / H | 54.75 % / 26.66 % | 39.1 % / 15.2 % | **No coincide** |
| Horas en el dominio M / H (cota inferior) | 33.89 / 29.26 | 38.9 / 30.6 | **No coincide** |

UPM: TVIVIENDA 896 en 148 estratos; TPOB_CUI 861 en 148. Las 35 UPM sin cuidadores casi no cambian el EE (razón 0.999–1.001), así que la base de UPM no es problema.

**Decisión aplicada:** `FAC_CUI` queda confirmado como factor de personas cuidadoras de 15+. Pero `P6_1=1` **no** reproduce el universo publicado de «cuidadoras(es) principales de población con discapacidad o dependencia», y las cifras del cansancio tampoco coinciden. Por tanto, las 7 proporciones **no se difunden** como estimaciones de ese universo. La vista ENASIC sigue **descriptiva con leyenda**. Para reabrirlo hay que identificar en el cuestionario qué población define `P6_1` (y qué variable usa INEGI para «cuidadora principal») y repetir la auditoría.

Estimaciones de referencia del dominio `P6_1=1` (uso interno, NO difundir con ese rótulo): cansancio 46.8 % (CV 6.8 %), dejar de trabajar 23.1 % (11.5 %), reducir jornada 14.4 % (11.8 %), alguna de las dos 29.8 % (8.8 %), 40+ horas 33.0 % (9.1 %), sin apoyo familiar 97.2 % (0.9 %), insatisfacción con tiempo libre 15.6 % (14.8 %).

**Pendiente de ENUT y ENIGH:** los tres scripts de R no corrieron porque la Mac no tiene R. Falta instalar R y el paquete survey para terminarlos.

## Cómo correr (desde la raíz del repositorio, con microdatos locales)

```bash
# ENUT (requiere base_minima_enut_2024_para_R.csv ya exportada)
Rscript 03_ETL/contrastar_sexo_enut_2024_R.R
python 03_ETL/validar_contraste_sexo_enut_2024_python.py
# ENIGH
python 03_ETL/exportar_enigh_2024_para_R.py
Rscript 03_ETL/estimar_economia_enigh_2024_R.R
python 03_ETL/validar_economia_enigh_2024_python.py
# ENASIC
python 03_ETL/auditar_universo_factor_enasic_2022.py
```

Salidas (solo agregados, en `08_DOCUMENTACION/auditorias/`, excluidas por `.gitignore`): `contrastes_sexo_enut_2024.csv`, `validacion_contrastes_sexo_python_R.json`, `economia_hogares_ponderada_enigh_2024.csv`, `validacion_economia_python_R_enigh_2024.json`, `auditoria_universo_factor_enasic_2022.json`. Las bases mínimas (`base_minima_*_para_R.csv`) son microdatos: no se copian ni se suben.
