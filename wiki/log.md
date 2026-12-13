---
titulo: Log de la wiki
tipo: log
actualizado: 2026-11-11
estado: activo (solo anexión)
---

# Log

Registro cronológico, solo de anexión. Formato: `## [AAAA-MM-DD] <operación> | <título>`.
Consultar las últimas entradas con: `grep "^## \[" wiki/log.md | tail -5`.

## [2026-11-11] setup | Estructura inicial del proyecto

- Creadas carpetas: `wiki/` (con `sources/`, `metrics/`, `quality/`, `decisions/`, `runs/`, `entities/`), `skills/`, `data/processed/`, `data/outputs/`, `src/`, `reports/`, `dashboards/` (con `.gitkeep`).
- Creados `AGENTS.md`, `wiki/index.md`, `wiki/log.md`, `wiki/objectives.md`.
- `data/raw/` no fue modificado.

## [2026-11-11] diagnostico | Perfilado del lote inicial L0000

- Fuentes leídas (solo lectura): `usuarios.csv` (650 filas), `relaciones.csv` (8 133), `publicaciones.csv` (5 200), `interacciones.csv` (35 810), `diccionario_datos.csv` (7).
- Huellas SHA-256 registradas en `docs/data_dictionary.md` §1.
- Integridad estructural limpia: sin vacíos, sin duplicados, PK únicas, integridad referencial 100 %.
- Hallazgos principales: actividad anterior a `fecha_registro` (Q01), ventanas temporales desalineadas (Q02), interacciones casi desacopladas del grafo de seguimiento (Q03, 2,3 %), reciprocidad de seguimiento baja (Q04, 106 pares mutuos), coordenadas incoherentes con el país (Q05), `verificado` ficticio y correlacionado con influencia (Q07), censura de borde en publicaciones recientes (Q15).
- Resultado: `docs/data_dictionary.md` creado. Plan de acción presentado al usuario; pendiente de aprobación.

## [2026-12-13] ingesta | Lote L0000

- Aceptados: 5; rechazados: 0; ya registrados: 0.

## [2026-12-13] decision | Plan aprobado como MVP de 4 fases; decisiones D01–D11

- Aprobadas por David Quintela (visto bueno general, 2026-12-13): D01 corte 2025-10-01, D02 fecha_registro solo como bandera, D03 P2 global (V1) + V2 secundario, D04 pesos 1/2/3/4, D05 verificado solo contraste, D06 censura 14 días, D07 MVP sin SCD2 ni carpeta de cuarentena, D08 Parquet, D09 versionado, D10 lotes y fusión (manifiesto versionado en data/), D11 CLAUDE.md + 4 skills.
- Calidad Q01–Q17 movida a wiki/quality/problemas.md (única fuente de verdad).

## [2026-12-13] decision | D12 · Score de P1 elegido en desarrollo y probado una vez

- Observado: metricas_v1 (con engagement) anticipa peor los seguidores futuros que la línea base (Spearman 0,438 frente a 0,495).
- 4 candidatos declarados en config/candidatos_p1.yaml (commit f9a4b61) antes de la prueba final; ganó C3 en desarrollo (0,413 frente a 0,402).
- Prueba final única: 0,523 frente a 0,495; IC 95 % de la diferencia [0,002; 0,054]. Pasa a config/metricas_v2.yaml.

## [2026-12-13] corrida | 2025-10-01_20261213T120253

- Corte 2025-10-01, metricas_v2, lotes L0000.
- Validaciones OK; vigente.
- Spearman fuera de muestra 0.5232 (línea base 0.4951).
