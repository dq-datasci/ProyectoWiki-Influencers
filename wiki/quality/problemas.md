---
titulo: Problemas de calidad Q01–Q17
tipo: calidad
actualizado: '2026-12-13'
fuentes: [docs/data_dictionary.md (diagnóstico L0000), data/outputs/runs/]
estado: vigente
resumen: Única fuente de verdad de los problemas de calidad, con su tratamiento y estado.
---

# Problemas de calidad

**Única fuente de verdad** de los problemas de calidad (sugerencia 6 del informe U3-T3). El
diccionario de datos solo enlaza aquí. Los conteos son del diagnóstico del lote L0000 y cada corrida
los vuelve a calcular en `metadata.json` (`conteos_staging`).

Severidad: **Alta** = puede invalidar una métrica si no se trata; **Media** = sesga o limita la
interpretación; **Baja** = cosmético o de documentación.

| ID | Severidad | Hallazgo (observado) | Impacto | Tratamiento | Estado (2026-12-13) |
|---|---|---|---|---|---|
| Q01 | Alta | Actividad anterior a `fecha_registro`: 3 687 seguimientos (45,3 %) involucran a un perfil aún no registrado; 1 098 publicaciones (21,1 %) anteriores al registro del autor; 7 359 interacciones (20,6 %) anteriores al registro del usuario; 361 perfiles (55,5 %) con alguna actividad previa a su alta. | `fecha_registro` no es fiable para antigüedad ni para validar eventos. | No descartar eventos. Marcar con `flag_previo_registro`; no usar `fecha_registro` en scores salvo decisión explícita. | mitigado: `flag_previo_registro` en cada corrida; no se usa para puntuar (D02) |
| Q02 | Alta | Ventanas temporales desalineadas (sección 4). | Métricas de grafo y de contenido referidas a periodos distintos. | Definir `fecha_corte` y filtrar todo evento `<= fecha_corte` en cada corrida. | mitigado: fecha de corte única (D01) |
| Q03 | Alta | Las interacciones están casi desacopladas del grafo: 2,3 % de interacciones vienen de seguidores del autor; 9,5 % de aristas tienen alguna interacción. | "Seguidor activo con la cuenta que sigue" será una señal escasa. | Medir valor de seguidor con actividad global además de actividad dirigida; documentar la escasez. | abierto (es una propiedad de los datos): V1 global como respuesta principal, V2 secundario (D03) |
| Q04 | Media | Reciprocidad de seguimiento baja: 106 pares mutuos; 472 perfiles (72,6 %) sin ningún mutuo. | Baja capacidad discriminante de la reciprocidad de seguimiento. | Complementar con reciprocidad de interacción (3 140 pares dirigidos recíprocos). | mitigado: reciprocidad de interacción (R3) en lugar de la de seguimiento |
| Q05 | Media | `latitud`/`longitud` cubren todo el planeta dentro de cada país (p. ej. Argentina lat −89,5 → 88,2). | Coordenadas incoherentes con `pais`; no aptas para análisis geográfico. | Excluir de análisis; usar solo `pais`. | mitigado: coordenadas excluidas (D05) |
| Q06 | Media | Publicaciones `Historia` reciben interacciones hasta 14 días después (87 % a más de 1 día). Distribución de retraso idéntica en los 4 formatos. | Contradice la semántica efímera de una historia; sugiere generación sintética uniforme. | Tratar `Historia` como un formato más; registrar como supuesto. | cerrado: `Historia` se trata como un formato más (supuesto) |
| Q07 | Media | `verificado` es **ficticio** (oficial) y está muy asociado a la influencia: correlación 0,65 con seguidores; impresiones medias por publicación 873 (verificados) vs 349. Los 10 perfiles con más seguidores están verificados. | Riesgo de circularidad o de reforzar una etiqueta ficticia si entra al score. | Excluir del score; usarlo solo como variable de contraste/validación. | abierto: fuera del score (D05), pero el top-20 sigue concentrando verificados (riesgo de circularidad, ver corridas) |
| Q08 | Media | `impresiones` es **simulada** y sin definición operativa (¿únicas o totales? ¿acumuladas a qué fecha?). Siempre ≥ nº de interacciones. | Tasas de engagement dependen de su definición. | Usar como alcance relativo; documentar supuesto "impresiones acumuladas totales a la fecha de extracción". | abierto: falta la definición del proveedor; el alcance se usa como señal relativa |
| Q09 | Media | `calidad_contenido` es **simulada**, de origen desconocido; correlación 0,61 entre calidad media del autor y nº de seguidores. | Puede ser una variable "oráculo" de la simulación. | Usar como componente separado y opcional; evaluar sensibilidad con y sin ella. | mitigado: `calidad_media` con peso 0, probada solo en la sensibilidad (D05) |
| Q10 | Baja | `diccionario_datos.csv` documenta 7 de 26 columnas; la descripción de `tipo_interaccion` usa "Me gusta" y el dato real `Me_gusta`. | Semántica inferida en 19 columnas. | Confirmar descripciones inferidas con el proveedor de datos. | abierto: confirmar descripciones con el proveedor |
| Q11 | Media | No hay eventos de "dejar de seguir" ni estado de la relación; no se sabe si `relaciones.csv` es una foto (snapshot) o un log acumulado. | Afecta cómo integrar nuevos lotes y medir crecimiento neto. | Pregunta abierta; por defecto tratar como snapshot acumulado sin bajas. | abierto: por defecto, foto acumulada sin bajas (D10) |
| Q12 | Baja | Sesgo de composición: Bolivia = 40,6 % de los perfiles. | Rankings agregados por país desbalanceados. | Reportar rankings también normalizados/por segmento. | mitigado en parte: ranking por nicho en cada corrida; falta normalizar por país |
| Q13 | Baja | 4 perfiles sin publicaciones y 118 publicaciones sin interacciones. | Ceros legítimos, no faltantes. | Mantener con valor 0 (no imputar). | cerrado: ceros legítimos, sin imputar |
| Q14 | Baja | 166 pares (usuario, publicación) con dos interacciones de tipo distinto. | Doble conteo si se cuentan "usuarios que interactúan" sin `nunique`. | Contar eventos y usuarios únicos por separado. | cerrado: personas con `nunique` (I6, A4) y eventos por separado |
| Q15 | Media | Censura de borde: interacciones solo 0–14 días tras publicar; 117 publicaciones en los últimos 14 días del rango y meses finales parciales (2025-09, 2025-10). | Publicaciones recientes parecen peores de lo que son. | Excluir de métricas de engagement las publicaciones con menos de 14 días respecto a `fecha_corte`, o normalizar por ventana. | cerrado: con D01 ninguna publicación queda censurada (la última es de 2025-09-17) |
| Q16 | Baja | Campos de texto mezclan idiomas (`ocupacion`, `nombre` en inglés; categorías en español) y los nombres incluyen tratamientos/sufijos. | Solo presentación. | No normalizar; son atributos descriptivos. | cerrado: atributos descriptivos, sin normalizar |
| Q17 | Baja | Datos personales sintéticos (`nombre`, `organizacion`, coordenadas). | Si en el futuro llegan datos reales, aplican reglas de privacidad. | Minimizar PII en salidas: publicar `usuario_id`/`usuario`, no `nombre` ni coordenadas. | mitigado: las salidas no incluyen nombre, organización ni coordenadas (validación bloqueante) |

Comprobaciones superadas (sin incidencias): sin celdas vacías; sin filas duplicadas; claves primarias
únicas; IDs con patrón consistente y contiguos; integridad referencial 100 %; fechas válidas y no
futuras respecto al 2026-11-11; `calidad_contenido` dentro de [0,1]; `impresiones` > 0; sin
auto-seguimientos ni auto-interacciones; ninguna interacción anterior a su publicación.

Ver [índice](../index.md) y las decisiones citadas en [decisions](../decisions/D01.md).
