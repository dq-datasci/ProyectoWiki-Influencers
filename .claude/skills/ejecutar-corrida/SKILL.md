---
name: ejecutar-corrida
description: Ejecutar el pipeline completo a una fecha de corte (staging, métricas, scores P1/P2, validaciones, comparación con la corrida vigente), publicar informe, dashboard y página de la corrida. Úsala tras ingerir un lote, al cambiar la configuración o cuando el usuario pida resultados actualizados.
---

# Ejecutar una corrida

1. `uv run influencia correr` (por defecto `config/metricas_v2.yaml` y su `fecha_corte`).
   - Otra fecha: `--fecha-corte AAAA-MM-DD`. Prueba que no debe quedar vigente: `--no-vigente`.
   - Verifica las huellas primero y se detiene si un crudo cambió.
   - Escribe `data/outputs/runs/<run_id>/` (inmutable) y solo mueve `data/outputs/latest.json` si
     pasan **todas** las validaciones bloqueantes.
2. Lee `data/outputs/runs/<run_id>/validacion.json`:
   - `validaciones.todas_ok` debe ser `true`; si no, la corrida no es vigente: investiga y reporta.
   - Reporta `fuera_de_muestra_p1` frente a la línea base: no afirmes que el score "funciona" si no
     la supera.
3. Revisa `comparacion_vs_anterior.json` (altas/bajas del top-20, Spearman) y explica los cambios.
4. Se regeneran solos `reports/<run_id>/informe.md`, `dashboards/index.html` (si quedó vigente) y
   `wiki/runs/<run_id>.md`, con entrada `corrida` en el log.
5. Para cambiar pesos o métricas: crea `config/metricas_vN.yaml` (nunca edites la versión usada por
   corridas anteriores), registra la decisión con la skill `mantener-wiki` y, si el cambio busca
   mejorar la validación, decláralo antes en un archivo de candidatos (ver D12): elegir mirando la
   prueba final es sobreajuste.
