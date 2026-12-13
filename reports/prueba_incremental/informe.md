# Prueba incremental (P3)

Reproducible con `uv run influencia demo-incremental`: trabaja en una **copia temporal** del proyecto,
con dos lotes sintéticos (semilla 20251130); los crudos reales no se tocan.

| Comprobación | Resultado |
|---|---|
| Lote válido `20251130_01` | 4 archivos aceptados |
| Lote roto `20251130_02` (le falta `tipo_interaccion`) | rechazado: columnas ['interaccion_id', 'usuario_id', 'publicacion_id', 'fecha_interaccion'] ≠ contrato ['interaccion_id', 'usuario_id', 'publicacion_id', 'tipo_interaccion', 'fecha_interaccion'] |
| Registrar otra vez el mismo lote | 4 archivos ignorados; manifiesto sin cambios: True |
| Crudos de L0000 y corrida anterior intactos | ✅ |
| Corrida nueva `2025-11-30_demo_incremental` (corte 2025-11-30) | validaciones OK; vigente: True |

**Fusión sin pérdida de filas** (leídas = duplicados exactos + conflictos + finales):

| Entidad | Leídas | Duplicados exactos | Conflictos | Finales |
|---|---:|---:|---:|---:|
| usuarios | 652 | 0 | 1 | 651 |
| relaciones | 8338 | 5 | 5 | 8328 |
| publicaciones | 5350 | 0 | 0 | 5350 |
| interacciones | 37012 | 1 | 1 | 37010 |

**Cambios en el ranking de influencia** frente a `2025-10-01_20261213T120253`: Spearman 0.9875,
1 perfil nuevo, altas en el top-20 USR0445, USR0558,
bajas USR0137, USR0157.
