---
titulo: Objetivos del proyecto
tipo: objetivos
actualizado: 2026-12-13
fuentes: [docs/data_dictionary.md]
estado: aprobado
---

# Objetivos

## Preguntas de negocio

| # | Pregunta | Unidad de análisis | Producto esperado |
|---|---|---|---|
| P1 | ¿Qué cuentas tienen mayor potencial de influencia? | Perfil (como autor / nodo seguido) | Ranking de influencia con desglose por componente y por nicho |
| P2 | ¿Qué perfiles son seguidores de alto valor por actividad y reciprocidad? | Perfil (como seguidor) y par seguidor→cuenta | Ranking de valor de seguidor global (V1) y, como análisis secundario, por cuenta del top-20 (V2, [D03](decisions/D03.md)) |
| P3 | ¿Cómo se actualizan los resultados al recibir nuevos datos? | Lote de datos / corrida | Proceso documentado de ingesta incremental, corridas versionadas y comparación entre corridas |

## Alcance

- Dentro: los cuatro CSV de `data/raw/` (usuarios, relaciones, publicaciones, interacciones) y lotes futuros con el mismo contrato.
- Fuera (por ahora): datos externos, análisis geográfico (coordenadas no fiables, ver Q05 en [calidad](quality/problemas.md)), análisis de texto o sentimiento (no hay texto).

## Criterios de éxito y cumplimiento

| # | Criterio | Cumplimiento (observado, 2026-12-13) |
|---|---|---|
| 1 | Cada métrica tiene definición escrita, insumos trazables y su limitación documentada. | Sí: `wiki/metrics/`, generadas desde el registro del código. |
| 2 | Los rankings son reproducibles: misma `fecha_corte` + mismos lotes + misma configuración ⇒ mismo resultado. | Sí: dos corridas dan la misma huella de resultados (test `test_corrida_determinista_y_sin_datos_personales`). |
| 3 | Los rankings son estables ante pequeñas variaciones de pesos (análisis de sensibilidad documentado). | Sí: con ±25 % por componente, el top-20 conserva ≥ 85 % de sus perfiles (P1 y P2); ver el informe de cada corrida. |
| 4 | Añadir un lote nuevo no altera `data/raw/` existente ni corridas previas, y produce un informe de cambios. | Sí: `reports/prueba_incremental/informe.md` (`uv run influencia demo-incremental`). |
| 5 | La wiki refleja el estado actual: índice completo, log al día, sin páginas huérfanas. | Sí: `uv run influencia lint-wiki` da 0 problemas (también en CI). |
| 6 | (agregado) El score de P1 supera a una línea base ingenua fuera de muestra. | Por poco: Spearman 0,523 frente a 0,495, IC 95 % de la diferencia [0,002; 0,054] ([D12](decisions/D12.md)). |

## Restricciones

- `data/raw/` es inmutable (ver `AGENTS.md` §3).
- Entorno `uv`, Python 3.12.
- Datos sintéticos: los resultados ilustran el método, no describen un mercado real.

## Estado

F0 (diagnóstico y diseño) completada el 2026-11-11. MVP de 4 fases aprobado e implementado el 2026-12-13 ([D07](decisions/D07.md)); corrida vigente en `data/outputs/latest.json` y en [runs](index.md).
