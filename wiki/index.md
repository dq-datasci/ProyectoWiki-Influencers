---
titulo: Índice de la wiki
tipo: indice
actualizado: 2026-12-13
estado: activo
---

# Índice

Catálogo de la wiki del proyecto de BI de influencia en redes sociales. Reglas de mantenimiento en
[AGENTS.md](../AGENTS.md) §7. Leer este índice antes de responder cualquier consulta.

## Base

| Página | Resumen |
|---|---|
| [objectives.md](objectives.md) | Preguntas de negocio P1–P3, alcance, criterios de éxito y restricciones. |
| [log.md](log.md) | Registro cronológico (solo anexión) de setup, diagnósticos, decisiones, ingestas y corridas. |

## Documentación de referencia (fuera de `wiki/`)

| Documento | Resumen |
|---|---|
| [docs/data_dictionary.md](../docs/data_dictionary.md) | Inventario de los 5 CSV crudos, columnas, tipos, claves, relaciones, cobertura temporal, problemas de calidad Q01–Q17, huellas SHA-256 del lote L0000. |
| [docs/llm-wiki.md](../docs/llm-wiki.md) | Patrón LLM Wiki en el que se basa esta wiki (fuentes crudas → wiki → esquema). |
| [AGENTS.md](../AGENTS.md) | Esquema y reglas: preservación de crudos, reproducibilidad, versionado, mantenimiento de la wiki. |

## Secciones · Fuentes (lotes)

| Página | Resumen |
|---|---|
| [Lote L0000](sources/L0000.md) | 5 archivos registrados (5 aceptados). |

## Secciones · Métricas

| Página | Resumen |
|---|---|
| [A1 · Actividad ponderada](metrics/A1.md) | P2: Interacciones realizadas × peso por tipo. |
| [A3 · Profundidad](metrics/A3.md) | P2: Proporción de interacciones realizadas de mayor esfuerzo (Comentario, Compartido o Guardado). |
| [A4 · Diversidad](metrics/A4.md) | P2: Autores distintos con cuyas publicaciones interactuó. |
| [I1 · Seguidores](metrics/I1.md) | P1 (línea base): Número de perfiles que siguen a la cuenta a la fecha de corte (grado de entrada). |
| [I2 · Centralidad (PageRank)](metrics/I2.md) | P1 · P2: PageRank de la red de seguimiento (α = 0,85): un seguidor que a su vez es muy seguido pesa más. |
| [I3 · Alcance mediano](metrics/I3.md) | P1: Mediana de impresiones por publicación propia (0 si no publica). |
| [I4 · Engagement ponderado](metrics/I4.md) | P1: Suma de interacciones recibidas × peso por tipo (Me_gusta 1, Guardado 2, Comentario 3, Compartido 4). |
| [I5 · Tasa de engagement](metrics/I5.md) | P1: Mediana por publicación de interacciones / impresiones, sin las publicaciones censuradas (< 14 días). |
| [I6 · Audiencia activa única](metrics/I6.md) | P1: Perfiles distintos que interactuaron con alguna publicación de la cuenta. |
| [I7 · Amplificación](metrics/I7.md) | contexto: Compartidos recibidos por publicación. |
| [I8 · Calidad media](metrics/I8.md) | P1 (opcional): Media de calidad_contenido de las publicaciones propias. |
| [R1 · Seguimientos mutuos](metrics/R1.md) | contexto: Perfiles con los que el seguimiento es recíproco. |
| [R3 · Reciprocidad de interacción](metrics/R3.md) | P2: Perfiles con los que la interacción es mutua: A interactuó con contenido de B y B con contenido de A. |

## Secciones · Calidad

| Página | Resumen |
|---|---|
| [Problemas de calidad Q01–Q17](quality/problemas.md) | Única fuente de verdad de los problemas de calidad, con su tratamiento y estado. |

## Secciones · Decisiones

| Página | Resumen |
|---|---|
| [D01 · Fecha de corte](decisions/D01.md) | 2025-10-01. Todo se calcula a esa fecha; los 1 573 seguimientos posteriores sirven como prueba fuera de muestra. |
| [D02 · Uso de fecha_registro](decisions/D02.md) | Se marca con `flag_previo_registro` y no se usa para filtrar ni puntuar. Conteos en cada corrida. |
| [D03 · Definición de P2](decisions/D03.md) | V1 global como respuesta principal; V2 por cuenta para el top-20 de influencia como análisis secundario. |
| [D04 · Pesos por tipo de interacción](decisions/D04.md) | Me_gusta 1, Guardado 2, Comentario 3, Compartido 4. Normalización por percentiles. Es arbitrario: se publica su sensibilidad (±25 %). |
| [D05 · Variables fuera del score](decisions/D05.md) | `verificado` solo como contraste; coordenadas excluidas; `calidad_media` con peso 0 y probada en la sensibilidad. |
| [D06 · Regla de censura](decisions/D06.md) | Excluir de la tasa de engagement las publicaciones con menos de 14 días a la fecha de corte. Con D01 no hay ninguna: la última publicación es de 2025-… |
| [D07 · Dependencias y alcance del MVP](decisions/D07.md) | MVP de 4 fases. Dependencias: pandas, pyarrow, networkx, scipy, pyyaml, plotly; pytest y ruff en dev. SCD2 y la carpeta de cuarentena se posponen: bas… |
| [D08 · Formato intermedio](decisions/D08.md) | Parquet en `data/processed/staging/`. Las salidas de cada corrida van en CSV/JSON, legibles y pequeñas. |
| [D09 · Qué se versiona en git](decisions/D09.md) | Se versionan `data/outputs/`, `reports/`, `dashboards/` y el manifiesto; `data/processed/` va al `.gitignore`. |
| [D10 · Convenciones de lotes y fusión](decisions/D10.md) | Lotes en `data/raw/lotes/<AAAAMMDD>_<nn>/`; L0000 = `data/raw/*.csv`. Manifiesto versionado en `data/manifiesto_lotes.csv` (ajuste: en `processed` se … |
| [D11 · CLAUDE.md y skills](decisions/D11.md) | `CLAUDE.md` importa `@AGENTS.md`; 4 skills en `.claude/skills/`. |
| [D12 · Score de P1 elegido fuera de muestra](decisions/D12.md) | Se declararon 4 candidatos en `config/candidatos_p1.yaml` (commit f9a4b61) antes de evaluar la prueba final. Se eligió en dos ventanas de desarrollo (… |

## Secciones · Corridas

| Página | Resumen |
|---|---|
| [Corrida 2025-10-01_20261213T120253](runs/2025-10-01_20261213T120253.md) | Corte 2025-10-01, metricas_v2, lotes L0000. |

## Secciones · Entidades

Sin páginas todavía.
