---
name: mantener-wiki
description: Mantener la LLM Wiki del proyecto — registrar decisiones D##, actualizar calidad Q##, archivar consultas valiosas, regenerar el índice y pasar el lint (enlaces rotos, huérfanas, métricas sin página). Úsala tras cualquier decisión, consulta importante o cambio de métricas.
---

# Mantener la wiki

Reglas completas en AGENTS.md §7. Resumen operativo:

- **Decisión nueva:** crea `wiki/decisions/D<nn>.md` con frontmatter (`titulo`, `tipo: decision`,
  `actualizado`, `fuentes`, `estado`, `resumen`) y la tabla contexto / opciones / decisión / fecha /
  quién aprobó. Anota una entrada `decision` en el log.
- **Calidad:** `wiki/quality/problemas.md` es la única fuente de verdad de Q01…; actualiza la columna
  de estado, no dupliques en otros archivos.
- **Métricas:** las páginas de `wiki/metrics/` se generan desde `METRICAS` en
  `src/influencia/metricas.py`; cambia el registro y ejecuta
  `uv run python -c "from influencia.proyecto import Proyecto; from influencia.wiki import paginas_metricas, actualizar_indice; p=Proyecto(); paginas_metricas(p); actualizar_indice(p)"`.
- **Consulta valiosa:** archívala como página nueva (p. ej. en `wiki/entities/`) citando `run_id`.
- **Log:** solo anexión (`influencia.wiki.anexar_log`); nunca edites entradas previas.
- Cierra siempre con `uv run influencia lint-wiki` hasta que dé 0 problemas.
- Cada cifra cita su origen (lote, `run_id` o archivo) y se marca como observado, supuesto o decisión.
