# Cierre metodológico — ENUT 2024, ENIGH 2024 y ENASIC 2022 (Bloque 4)

**Estado (8 dic 2026): CERRADO.** Los tres bloques se corrieron con microdatos reales en la Mac del equipo (R 4.6.2, survey 4.5; Python 3.9). Todas las validaciones R/Python pasaron. Los resultados están en §4.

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

## 4. Resultados con microdatos reales (8 dic 2026)

Estimaciones propias con diseño muestral; **no son cifras publicadas por INEGI**.

### ENUT 2024: validación

- 24 de 24 estimadores reproducidos entre R y Python (diferencia máxima 1.6e-12; EE 1.6e-15).
- 8 de 8 contrastes mujeres−hombres reproducidos entre R y Python (diferencia máxima 2.6e-12).
- El EE con diseño es **menor** que el EE bajo independencia (razón 0.66 a 0.95), porque la covarianza M–H es positiva. Las diferencias aproximadas que se usaban antes eran conservadoras.

### ENUT 2024: contrastes mujeres − hombres (gl = 3,858; Holm sobre 8 pruebas)

| Variable | Medida | Mujeres | Hombres | M−H (IC 95 %) | p Holm |
|---|---|---:|---:|---:|---:|
| Trabajo no remunerado de cuidados al hogar | participación % | 70.85 | 64.21 | 6.64 (5.77 a 7.51) | <0.001 |
| Trabajo no remunerado de cuidados al hogar | horas entre quienes participan | 13.60 | 8.66 | 4.94 (4.67 a 5.22) | <0.001 |
| Cuidado especial a integrantes del hogar, sin pasivos | participación % | 8.82 | 6.80 | 2.02 (1.59 a 2.45) | <0.001 |
| Cuidado especial a integrantes del hogar, sin pasivos | horas | 12.79 | 7.55 | 5.24 (4.53 a 5.96) | <0.001 |
| Cuidado especial a integrantes del hogar, con pasivos | participación % | 9.18 | 7.39 | 1.79 (1.35 a 2.22) | <0.001 |
| Cuidado especial a integrantes del hogar, con pasivos | horas | 23.77 | 13.13 | 10.64 (9.26 a 12.03) | <0.001 |
| Ayuda a otros hogares por enfermedad o discapacidad (`cuid_esp_disc_enf`) | participación % | 3.29 | 2.21 | 1.09 (0.82 a 1.36) | <0.001 |
| Ayuda a otros hogares por enfermedad o discapacidad (`cuid_esp_disc_enf`) | horas | 8.05 | 6.70 | 1.35 (0.06 a 2.64) | 0.040 |

**Redacción:** se puede decir «brecha» en los primeros 7 renglones, con la cifra y el IC. En las **horas de `cuid_esp_disc_enf`** la diferencia es marginal: p Holm = 0.040, el IC casi toca 0 y el IC de la razón M/H (0.99 a 1.42) incluye 1. **No se llama «brecha»**; se describe como «diferencia marginal, poco robusta».

### ENIGH 2024: controles nacionales (diseño INEGI)

| Control | Estimado | Publicado | Diferencia |
|---|---:|---:|---:|
| Hogares | 38,830,230 | 38.83 M | <0.001 % |
| Ingreso corriente promedio trimestral | $77,863.8 | $77,864 | <0.001 % |
| Gasto corriente monetario promedio trimestral | $47,674.4 | $47,674 | <0.001 % |

Hay 62 estimadores (medias, diferencias y controles) reproducidos entre R y Python, con una diferencia relativa máxima de 1.5e-12. Las medianas solo se calcularon en R. La estimación usa 681 estratos, ninguno con una sola UPM, y gl = 9,888. Las cifras ponderadas de ENIGH **pueden presentarse como estimaciones poblacionales propias**, en pesos trimestrales por hogar.

### ENIGH 2024: hogares con alguna dificultad funcional grave frente al resto (pesos trimestrales)

| Variable | Con dificultad | Sin dificultad | Diferencia (IC 95 %) | Razón | p Holm |
|---|---:|---:|---:|---:|---:|
| Ingreso corriente (media) | 71,766 | 78,440 | −6,674 (−9,076 a −4,272) | 0.91 | <0.001 |
| Ingreso corriente (mediana) | 55,958 | 59,563 | IC sin traslape | — | — |
| Ingreso corriente por integrante | 19,208 | 23,643 | −4,435 (−5,125 a −3,745) | 0.81 | <0.001 |
| Gasto monetario | 42,944 | 48,121 | −5,177 (−6,541 a −3,813) | 0.89 | <0.001 |
| Gasto en salud (media) | 2,877 | 1,485 | +1,392 (999 a 1,785) | 1.94 | <0.001 |
| Gasto en salud (mediana) | 489 | 205 | IC sin traslape | — | — |
| Gasto en alimentación | 16,533 | 18,119 | −1,586 (−2,025 a −1,147) | 0.91 | <0.001 |
| Gasto en cuidados de la casa | 2,256 | 2,224 | +32 (−123 a 187) | 1.01 | 1.00 |

Por tipo de dificultad, los patrones son iguales en «recordar o concentrarse» y en «actividades cotidianas». En **«hablar o comunicarse»**, la diferencia de ingreso corriente (p Holm = 0.14) y la de alimentación (p Holm = 0.13) **no son significativas**. Sí lo son el ingreso por integrante (−5,418), el gasto monetario y el gasto en salud (razón 2.07). El gasto en cuidados de la casa no difiere en ningún grupo.

**Redacción:** «Los hogares con al menos una persona con dificultad funcional grave tienen un ingreso corriente trimestral 9 % menor y un gasto en salud casi del doble (estimaciones propias con diseño, ENIGH 2024)». La dificultad funcional no es discapacidad intelectual y la comparación no es causal.

### Archivos

Las salidas completas quedan en `08_DOCUMENTACION/auditorias/` de la copia local, excluida por `.gitignore`.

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
