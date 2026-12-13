---
name: ingerir-lote
description: Registrar un lote nuevo de CSV (usuarios, relaciones, publicaciones, interacciones) sin tocar los crudos — huellas, contrato de esquema, manifiesto, página de fuente y log. Úsala cuando llegan datos nuevos o el usuario pide incorporar un lote.
---

# Ingerir un lote

1. Pide al usuario (o crea, si él lo aprobó) la carpeta `data/raw/lotes/<AAAAMMDD>_<nn>/` con los CSV
   nombrados por entidad: `usuarios.csv`, `relaciones.csv`, `publicaciones.csv`, `interacciones.csv`
   (puede venir solo una parte). **Nunca** muevas ni edites archivos ya registrados (AGENTS.md §3).
2. Verifica que nada cambió: `uv run influencia verificar`. Si falla, detente y avisa.
3. Registra: `uv run influencia registrar-lote data/raw/lotes/<carpeta>`.
   - Valida cada archivo contra su contrato (`src/influencia/lotes.py`, `CONTRATOS`).
   - Si un archivo no cumple, queda `rechazado` en `data/manifiesto_lotes.csv` con el motivo y no se procesa. Informa al usuario.
   - Un archivo con huella ya registrada se ignora (idempotencia).
   - Escribe `wiki/sources/<lote>.md`, anexa una entrada `ingesta` al log y regenera el índice.
4. Si hubo aceptados, sigue con la skill `ejecutar-corrida`.
5. Revisa en `metadata.json` de la corrida los conteos de `duplicados_exactos` y `conflictos` por
   entidad. Si son altos, anótalo en `wiki/quality/problemas.md` (no borres filas: se cuentan).
