---
name: perfilar-csv
description: Perfilar uno o varios CSV (filas, tipos, nulos, claves, rangos de fechas, cardinalidades) en solo lectura para diagnosticar un lote nuevo o actualizar docs/data_dictionary.md. Úsala antes de proponer cambios de contrato o cuando un lote es rechazado.
---

# Perfilar CSV (solo lectura)

1. Nunca abras archivos de `data/raw/` en modo escritura; verifica antes y después con
   `uv run influencia verificar` (o `sha256sum`).
2. Perfila con pandas en una sesión de `uv run python`: `shape`, `dtypes`, nulos y vacíos por columna,
   claves únicas, patrones de ID, rangos de fechas, valores de dominio (`tipo_interaccion`) y
   comparación de columnas con `CONTRATOS` en `src/influencia/lotes.py`.
3. Si aparece un problema nuevo, agrégalo como Q<nn> en `wiki/quality/problemas.md` (severidad,
   hallazgo observado, impacto, tratamiento propuesto, estado `abierto`) y anota `diagnostico` en el log.
4. Actualiza `docs/data_dictionary.md` solo en lo descriptivo (columnas, tipos, cobertura); la calidad
   vive en la wiki.
