# Diccionario de datos — base de perfiles de la asociación aliada

**Fuente:** base de 50 perfiles entregada por el equipo el 4 de diciembre de 2026 (Fundación Sembrando Esperanza, sede Casa Popular San Jerónimo Lídice, La Magdalena Contreras). 50 filas × 86 columnas, UTF-8 con BOM.

**Origen de los datos: MIXTO** (confirmado el 5 dic 2026): registros de personas reales, con consentimiento, completados con datos de sus relatos. Se trata como dato personal. **El origen no está desagregado por columna:** el equipo no puede distinguir qué columnas vienen del registro y cuáles del relato, y considera que la información es mayormente verídica. Por eso ninguna columna se presenta como medición verificada; todas son «perfil de trabajo». Ver `fichas_metodologicas/base_asociacion_validacion_y_mapeo.md`.

**Resguardo:** la base NO se versiona. Va en `10_ASOCIACION_RESTRINGIDO/base_asociacion_fse.csv` (excluido por `.gitignore`). Este diccionario no contiene valores individuales ni conteos.

Las descripciones se infieren del nombre de la columna y de sus valores; **confirmar con la asociación**. «Equivalente» indica la variable más cercana en las encuestas; nunca hay unión de registros.

| # | Columna | Bloque | Descripción | Tipo | Unidad | Valores permitidos / rango observado | Sensibilidad | Equivalente en encuestas |
|---|---|---|---|---|---|---|---|---|
| 1 | `perfil_id` | Identificación | Folio de la persona con DI | texto | folio | folio con prefijo FSE-/SEDE- | Llave interna (no publicar) |  |
| 2 | `procedencia` | Identificación | Organización que aporta el perfil | constante | texto | (constante) |  |  |
| 3 | `hogar_id` | Identificación | Folio del hogar | texto | folio | folio con prefijo FSE-/SEDE- | Llave interna (no publicar) |  |
| 4 | `sede_id` | Identificación | Folio de la sede | texto | folio | folio con prefijo FSE-/SEDE- |  |  |
| 5 | `edad_anios` | Persona con DI | Edad cumplida | numérico | años | 10 – 50 | Cuasi-identificador | ENIGH/ENUT: edad |
| 6 | `grupo_etario` | Persona con DI | Grupo de edad derivado de edad_anios | categórico | categoría | 10–17 · 18–29 · 30–39 · 40–50 | Usar en lugar de la edad al compartir |  |
| 7 | `condicion` | Persona con DI | Condición reportada | categórico | categoría | Discapacidad intelectual sin especificación · Síndrome de Down | Dato sensible (salud) | Ninguna encuesta identifica DI; ENIGH/ENUT solo dificultad funcional |
| 8 | `integrantes_hogar` | Hogar | Personas que viven en el hogar | categórico | personas | 2 · 3 · 4 · 5 · 6 | Cuasi-identificador | ENIGH: tot_integ |
| 9 | `hermanos_total` | Hogar | Hermanos de la persona con DI | categórico | personas | 0 · 1 · 2 · 3 |  |  |
| 10 | `hermanos_convivientes` | Hogar | Hermanos que viven en el mismo hogar | categórico | personas | 0 · 1 · 2 · 3 |  |  |
| 11 | `cuidado_alternativo` | Cuidados | Frecuencia con que otra persona releva al cuidador principal | categórico | categoría | Ninguno · Ocasional · Regular |  | ENASIC: apoyo de otras personas (proxy) |
| 12 | `cuidador_id` | Cuidados | Folio de la persona cuidadora principal | texto | folio | folio con prefijo FSE-/SEDE- | Llave interna (no publicar) |  |
| 13 | `carga_cuidados` | Cuidados | Nivel de carga; en la base es función exacta de horas_cuidado_dia (Baja 1–2, Moderada 4–6, Alta 7–10, Muy alta 11–15) | categórico | categoría | Alta · Baja · Moderada · Muy alta |  | ENASIC: horas ≥40 (proxy) |
| 14 | `horas_cuidado_dia` | Cuidados | Horas diarias de cuidado del cuidador principal | numérico | horas/día | 1 – 15 |  | ENUT: horas semanales de cuidado (×7); ENASIC: horas exclusivas semanales |
| 15 | `horas_sueno_noche` | Cuidados | Horas de sueño por noche del cuidador | numérico | horas | 4 – 8.5 |  | ENUT: sueño (no procesado aún) |
| 16 | `agotamiento_fisico` | Bienestar del cuidador | Autopercepción de agotamiento físico | categórico | categoría | Alto · Bajo · Medio | Dato sensible (salud) | ENASIC: bloque de bienestar (sin mapeo exacto) |
| 17 | `agotamiento_emocional` | Bienestar del cuidador | Autopercepción de agotamiento emocional | categórico | categoría | Alto · Bajo · Medio | Dato sensible (salud) | ENASIC: bloque de bienestar (sin mapeo exacto) |
| 18 | `problema_salud_cronico` | Bienestar del cuidador | El cuidador tiene un problema de salud crónico | categórico | Sí/No | No · Sí | Dato sensible (salud) |  |
| 19 | `reduccion_laboral` | Bienestar del cuidador | El cuidador redujo su actividad laboral por cuidar | categórico | Sí/No | No · Sí |  | ENASIC: afectación laboral P6_12 (proxy) |
| 20 | `descanso_sede_horas_sem` | Bienestar del cuidador | Horas semanales en que el cuidador descansa mientras la persona está en la sede | categórico | horas/semana | 0 · 1 · 2 · 3 · 4 |  |  |
| 21 | `apoyo_psicologico` | Bienestar del cuidador | El cuidador recibe apoyo psicológico | categórico | Sí/No | No · Sí | Dato sensible (salud) |  |
| 22 | `plan_emergencias` | Bienestar del cuidador | Existe plan si el cuidador no puede cuidar | categórico | Sí/No | No · Sí |  |  |
| 23 | `parentesco_cuidador` | Cuidados | Parentesco del cuidador principal | categórico | categoría | Madre · Padre | Cuasi-identificador | ENUT/ENASIC: sexo de quien cuida (madre≈mujer, padre≈hombre) |
| 24 | `edad_cuidador_anios` | Cuidados | Edad del cuidador principal | numérico | años | 40 – 73 | Cuasi-identificador; quitar al compartir |  |
| 25 | `segmento_economico` | Economía del hogar | Segmento; en la base es función exacta del ingreso del hogar | categórico | categoría | Estabilidad limitada · Recursos escasos · Solvencia alta |  |  |
| 26 | `ingreso_laboral_otros_mxn_mes` | Economía del hogar | Ingreso laboral y otros ingresos de los demás integrantes | numérico | MXN/mes | 2100 – 49900 |  | ENIGH: ingreso corriente (solo cocientes; periodo ENIGH PENDIENTE) |
| 27 | `ingreso_propio_mxn_mes` | Economía del hogar | Ingreso propio de la persona con DI | categórico | MXN/mes | 0 · 1200 · 800 · 900 |  |  |
| 28 | `pension_mxn_mes` | Economía del hogar | Pensión (tipo por confirmar: ¿orfandad, contributiva?) | numérico | MXN/mes | 0 – 3100 |  | ENIGH: jubilaciones/pensiones |
| 29 | `apoyo_publico_mxn_mes` | Economía del hogar | Apoyo público (¿pensión para personas con discapacidad?) | numérico | MXN/mes | 0 – 2200 |  | ENIGH: transferencias de programas sociales |
| 30 | `ingreso_hogar_mxn_mes` | Economía del hogar | Suma de los cuatro rubros anteriores (se cumple en 50/50) | numérico | MXN/mes | 5900 – 49900 |  | ENIGH: ingreso corriente (solo cocientes) |
| 31 | `integrantes_trabajan` | Economía del hogar | Integrantes con trabajo | categórico | personas | 1 · 2 · 3 |  | ENIGH: perceptores |
| 32 | `cobertura_medica` | Economía del hogar | Afiliación a servicios de salud | categórico | categoría | Privada · Pública · Sin cobertura |  | ENIGH/ENUT: afiliación |
| 33 | `alimentacion_mxn_mes` | Gasto | Gasto en alimentos | numérico | MXN/mes | 2800 – 7400 |  | ENIGH: gasto en alimentos (cociente con ingreso) |
| 34 | `gasto_medico_mxn_mes` | Gasto | Gasto médico | numérico | MXN/mes | 0 – 1750 |  | ENIGH: gasto en salud (cociente con ingreso) |
| 35 | `traslado_sede_mxn_mes` | Gasto | Gasto de traslado a la sede = costo_mxn_ida_vuelta × visitas_mes (identidad exacta) | numérico | MXN/mes | 96 – 735 |  |  |
| 36 | `aportacion_voluntaria_mxn_mes` | Relación con la asociación | Aportación voluntaria a la asociación | numérico | MXN/mes | 0 – 1050 |  |  |
| 37 | `voluntariado_horas_mes` | Relación con la asociación | Horas de voluntariado de la familia | numérico | horas/mes | 0 – 10 |  | ENUT: trabajo voluntario |
| 38 | `apoyo_entre_familias` | Relación con la asociación | Apoyo recibido de otras familias de la sede | categórico | categoría | Acompañamiento · En especie · Ninguno |  | ENASIC P6_8 (proxy débil: allí es la propia familia) |
| 39 | `capacidad_ahorro` | Economía del hogar | El hogar puede ahorrar | categórico | Sí/No | No · Sí |  |  |
| 40 | `alimentacion` | Autonomía | Apoyo que requiere para alimentarse | categórico | categoría | Apoyo total · Con apoyo · Independiente |  | ENIGH/ENUT: dificultad para autocuidado (proxy) |
| 41 | `vestido` | Autonomía | Apoyo que requiere para vestirse | categórico | categoría | Apoyo total · Con apoyo · Independiente |  | ENIGH/ENUT: dificultad para autocuidado (proxy) |
| 42 | `higiene` | Autonomía | Apoyo que requiere para el aseo | categórico | categoría | Apoyo total · Con apoyo · Independiente |  | ENIGH/ENUT: dificultad para autocuidado (proxy) |
| 43 | `autonomia_basica` | Autonomía | Valoración global de autonomía | categórico | categoría | Alta · Baja · Media |  |  |
| 44 | `manejo_dinero` | Autonomía | Apoyo que requiere para manejar dinero | categórico | categoría | Apoyo total · Con apoyo · Independiente |  |  |
| 45 | `traslado_solo` | Autonomía | Se traslada sin acompañamiento | categórico | Sí/No | No · Sí |  |  |
| 46 | `actividad_principal` | Actividades | Actividad principal en la sede | categórico | categoría | Apoyo externo en alcaldía · Cocina · Convivencia · Deportes · Educación y taller recreativo · Limpieza · Manualidades |  |  |
| 47 | `lectura` | Habilidades | Nivel de lectura | categórico | categoría | Alta · No desarrollada · Parcial |  |  |
| 48 | `escritura` | Habilidades | Nivel de escritura | categórico | categoría | Alta · No desarrollada · Parcial |  |  |
| 49 | `matematicas` | Habilidades | Nivel de matemáticas | categórico | categoría | Alta · Básica · No desarrollada |  |  |
| 50 | `habilidad_culinaria` | Habilidades | Habilidad culinaria | categórico | categoría | No · Parcial · Sí |  |  |
| 51 | `habilidad_manual` | Habilidades | Habilidad manual | categórico | categoría | No · Parcial · Sí |  |  |
| 52 | `habilidad_digital` | Habilidades | Habilidad digital | categórico | categoría | No · Parcial · Sí |  |  |
| 53 | `trabajo_equipo` | Habilidades | Trabajo en equipo | categórico | categoría | Con apoyo · Independiente |  |  |
| 54 | `seguimiento_instrucciones` | Habilidades | Seguimiento de instrucciones | categórico | categoría | Alto · Bajo · Medio |  |  |
| 55 | `participacion_deportiva` | Actividades | Participa en deporte | categórico | Sí/No | No · Sí |  |  |
| 56 | `actividad_productiva_interna` | Inclusión laboral | Actividad productiva dentro de la sede | categórico | Sí/No | No · Sí |  |  |
| 57 | `actividad_laboral_externa` | Inclusión laboral | Actividad laboral fuera de la sede | categórico | Sí/No | No · Sí |  | ENIGH: condición de actividad |
| 58 | `remuneracion` | Inclusión laboral | La actividad externa es remunerada | categórico | categoría | No · No aplica · Sí |  |  |
| 59 | `interes_laboral` | Inclusión laboral | Interés en trabajar (No aplica en menores de 18) | categórico | categoría | No · No aplica · No determinado · Sí |  |  |
| 60 | `vinculacion_externa` | Inclusión laboral | Tipo de entidad de la actividad externa | categórico | categoría | Ninguna · Pública |  |  |
| 61 | `apoyo_comunicacion` | Necesidades de apoyo | Nivel de apoyo para comunicarse | categórico | categoría | Alto · Ninguno · Parcial | Dato sensible (salud) | ENIGH/ENUT: dificultad para comunicarse (proxy) |
| 62 | `apoyo_movilidad` | Necesidades de apoyo | Nivel de apoyo para moverse | categórico | categoría | Alto · Ninguno · Parcial | Dato sensible (salud) | ENIGH/ENUT: dificultad para caminar (proxy) |
| 63 | `silla_ruedas` | Necesidades de apoyo | Usa silla de ruedas | categórico | Sí/No | No · Sí | Dato sensible (salud) |  |
| 64 | `medicacion` | Salud | Toma medicamento de forma regular | categórico | Sí/No | No · Sí | Dato sensible (salud) |  |
| 65 | `consultas_mes` | Salud | Consultas médicas al mes | categórico | consultas | 0 · 1 · 2 · 3 | Dato sensible (salud) |  |
| 66 | `vigilancia_nocturna` | Cuidados | Requiere vigilancia nocturna | categórico | Sí/No | No · Sí |  | ENUT: cuidados pasivos (proxy) |
| 67 | `zona_procedencia` | Traslado | Colonia o zona de procedencia | categórico | categoría | El Oyamel · Otros alrededores de Contreras · San Bernabé · San Nicolás | Cuasi-identificador; quitar al compartir |  |
| 68 | `modo_transporte` | Traslado | Medio de transporte a la sede | categórico | categoría | Automóvil · Transporte público |  |  |
| 69 | `distancia_km_ida` | Traslado | Distancia a la sede | numérico | km | 3 – 9.8 |  |  |
| 70 | `tiempo_min_ida` | Traslado | Tiempo de traslado de ida | numérico | minutos | 12 – 62 |  | ENUT: traslados (no procesado) |
| 71 | `costo_mxn_ida_vuelta` | Traslado | Costo por visita, ida y vuelta | numérico | MXN | 12 – 80 |  |  |
| 72 | `transbordos_ida` | Traslado | Transbordos de ida | categórico | número | 0 · 1 · 2 |  |  |
| 73 | `pendiente_trayecto` | Traslado | El trayecto tiene pendientes pronunciadas | categórico | Sí/No | No · Sí |  |  |
| 74 | `acompanamiento_traslado` | Traslado | Necesita acompañamiento en el traslado | categórico | Sí/No | No · Sí |  |  |
| 75 | `barrera_principal` | Traslado | Principal barrera para llegar a la sede | categórico | categoría | Acceso a unidad · Costo · Ninguna · Pendiente · Transbordos |  |  |
| 76 | `visitas_mes` | Uso de la sede | Visitas a la sede al mes | numérico | visitas | 4 – 16 |  |  |
| 77 | `horas_por_visita` | Uso de la sede | Horas de permanencia por visita | categórico | horas | 2 · 2.5 · 3 · 3.5 · 4 |  |  |
| 78 | `excursion_12_meses` | Uso de la sede | Asistió a una excursión en los últimos 12 meses | categórico | Sí/No | No · Sí |  |  |
| 79 | `convivencia_grupal` | Uso de la sede | Criterio de agrupación en actividades | categórico | categoría | Mixta · Por edad · Por habilidades |  |  |
| 80 | `contacto_si_cuidador_enferma` | Bienestar del cuidador | Hay a quién llamar si el cuidador enferma | categórico | Sí/No | No · Sí |  |  |
| 81 | `sede` | Sede | Nombre de la sede (constante) | constante | texto | (constante) |  |  |
| 82 | `alcaldia` | Sede | Alcaldía de la sede (constante) | constante | texto | (constante) |  |  |
| 83 | `cuota_mxn_visita` | Sede | Cuota por visita (constante = 0) | constante | MXN | (constante) |  |  |
| 84 | `vinculo_gubernamental` | Sede | Constante: «Vinculación reportada en el relato del usuario» | constante | texto | (constante) |  | Señal de origen: relato, no registro |
| 85 | `alianzas_externas` | Sede | Constante: «En búsqueda según el relato» | constante | texto | (constante) |  | Señal de origen: relato, no registro |
| 86 | `servicios_descritos` | Sede | Servicios que ofrece la sede (constante) | constante | texto | (constante) |  |  |
