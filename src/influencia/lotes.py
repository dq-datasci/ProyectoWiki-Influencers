"""Registro de lotes con huellas, verificación de inmutabilidad y contratos de esquema (P3).

- El lote inicial L0000 son los CSV de `data/raw/`; los nuevos van en `data/raw/lotes/<AAAAMMDD>_<nn>/`.
- Un archivo cuya huella ya está registrada no se reprocesa (idempotencia).
- Si cambia la huella de un archivo registrado, todo se detiene (AGENTS.md §3.4).
- Un archivo que no cumple su contrato queda `rechazado` en el manifiesto y no se procesa: es la
  cuarentena mínima (D07 del MVP: sin carpeta aparte hasta que llegue un lote real con problemas).
"""

from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from .proyecto import Proyecto

ENTIDADES = ("usuarios", "relaciones", "publicaciones", "interacciones")
COLUMNAS_MANIFIESTO = ["lote", "archivo", "entidad", "sha256", "filas", "estado", "motivo", "registrado"]
TIPOS_INTERACCION = {"Me_gusta", "Guardado", "Comentario", "Compartido"}

# Contrato por entidad: columnas exactas y reglas por columna.
CONTRATOS: dict[str, dict[str, str]] = {
    "usuarios": {
        "usuario_id": r"id:USR\d{4}",
        "usuario": "texto",
        "nombre": "texto",
        "ocupacion": "texto",
        "organizacion": "texto",
        "pais": "texto",
        "nicho": "texto",
        "fecha_registro": "fecha",
        "latitud": "numero",
        "longitud": "numero",
        "verificado": "booleano",
    },
    "relaciones": {"seguidor_id": r"id:USR\d{4}", "seguido_id": r"id:USR\d{4}", "fecha_seguimiento": "fecha"},
    "publicaciones": {
        "publicacion_id": r"id:PUB\d{6}",
        "autor_id": r"id:USR\d{4}",
        "fecha_publicacion": "fecha",
        "tipo_contenido": "texto",
        "tema": "texto",
        "calidad_contenido": "proporcion",
        "impresiones": "entero_positivo",
    },
    "interacciones": {
        "interaccion_id": r"id:INT\d{7}",
        "usuario_id": r"id:USR\d{4}",
        "publicacion_id": r"id:PUB\d{6}",
        "tipo_interaccion": "tipo_interaccion",
        "fecha_interaccion": "fecha",
    },
}


class HuellaAlterada(RuntimeError):
    """Un archivo registrado cambió: hay que detenerse y avisar al usuario."""


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def leer_manifiesto(p: Proyecto) -> pd.DataFrame:
    if not p.manifiesto.exists():
        return pd.DataFrame(columns=COLUMNAS_MANIFIESTO)
    return pd.read_csv(p.manifiesto, dtype=str, keep_default_na=False)


def _guardar_manifiesto(p: Proyecto, df: pd.DataFrame) -> None:
    p.manifiesto.parent.mkdir(parents=True, exist_ok=True)
    df[COLUMNAS_MANIFIESTO].to_csv(p.manifiesto, index=False, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")


def validar_contrato(entidad: str, df: pd.DataFrame) -> list[str]:
    """Devuelve la lista de incumplimientos (vacía si el archivo cumple el contrato)."""
    contrato = CONTRATOS[entidad]
    errores: list[str] = []
    if list(df.columns) != list(contrato):
        return [f"columnas {list(df.columns)} ≠ contrato {list(contrato)}"]
    for col, regla in contrato.items():
        s = df[col]
        if s.isna().any() or (s.astype(str).str.strip() == "").any():
            errores.append(f"{col}: valores vacíos")
            continue
        if regla.startswith("id:"):
            malos = ~s.astype(str).str.fullmatch(regla[3:])
        elif regla == "fecha":
            malos = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce").isna()
        elif regla == "numero":
            malos = pd.to_numeric(s, errors="coerce").isna()
        elif regla == "proporcion":
            v = pd.to_numeric(s, errors="coerce")
            malos = v.isna() | (v < 0) | (v > 1)
        elif regla == "entero_positivo":
            v = pd.to_numeric(s, errors="coerce")
            malos = v.isna() | (v <= 0) | (v % 1 != 0)
        elif regla == "booleano":
            malos = ~s.astype(str).str.upper().isin({"TRUE", "FALSE"})
        elif regla == "tipo_interaccion":
            malos = ~s.isin(TIPOS_INTERACCION)
        else:
            malos = pd.Series(False, index=s.index)
        if malos.any():
            errores.append(f"{col}: {int(malos.sum())} valores no cumplen «{regla}»")
    clave = next(iter(contrato)) if entidad != "relaciones" else None
    if clave and df[clave].duplicated().any():
        errores.append(f"{clave}: {int(df[clave].duplicated().sum())} claves repetidas dentro del archivo")
    return errores


def _entidad_de(ruta: Path) -> str | None:
    nombre = ruta.stem.lower()
    return nombre if nombre in ENTIDADES else None


@dataclass
class ResultadoRegistro:
    lote: str
    aceptados: list[str]
    rechazados: dict[str, list[str]]
    ya_registrados: list[str]


def registrar_lote(p: Proyecto, carpeta: Path, lote: str, *, hoy: date | None = None) -> ResultadoRegistro:
    """Registra los CSV de una carpeta como lote. Nunca modifica los archivos."""
    hoy = hoy or date.today()
    man = leer_manifiesto(p)
    huellas = set(man["sha256"])
    res = ResultadoRegistro(lote, [], {}, [])
    filas_nuevas = []
    archivos = sorted(carpeta.glob("*.csv"))
    if lote == "L0000":
        archivos = [carpeta / "diccionario_datos.csv", *[carpeta / f"{e}.csv" for e in ENTIDADES]]
    for ruta in archivos:
        rel = ruta.relative_to(p.raiz).as_posix()
        huella = sha256(ruta)
        if huella in huellas:
            res.ya_registrados.append(rel)
            continue
        entidad = "metadato" if ruta.name == "diccionario_datos.csv" else _entidad_de(ruta)
        df = pd.read_csv(ruta, dtype=str, keep_default_na=False)
        errores = ["nombre de archivo sin entidad conocida"] if entidad is None else []
        if entidad in CONTRATOS:
            errores = validar_contrato(entidad, df)
        estado = "rechazado" if errores else "aceptado"
        (res.rechazados.__setitem__(rel, errores) if errores else res.aceptados.append(rel))
        filas_nuevas.append(
            {
                "lote": lote,
                "archivo": rel,
                "entidad": entidad or "desconocida",
                "sha256": huella,
                "filas": str(len(df)),
                "estado": estado,
                "motivo": "; ".join(errores),
                "registrado": hoy.isoformat(),
            }
        )
    if filas_nuevas:
        _guardar_manifiesto(p, pd.concat([man, pd.DataFrame(filas_nuevas)], ignore_index=True))
    return res


def verificar_huellas(p: Proyecto) -> pd.DataFrame:
    """Comprueba que cada archivo registrado sigue idéntico. Lanza HuellaAlterada si no."""
    man = leer_manifiesto(p)
    if man.empty:
        raise HuellaAlterada("No hay lotes registrados: ejecuta `registrar-lote` para L0000 primero")
    alterados = []
    for _, fila in man.iterrows():
        ruta = p.raiz / fila["archivo"]
        if not ruta.exists():
            alterados.append(f"{fila['archivo']}: falta")
        elif sha256(ruta) != fila["sha256"]:
            alterados.append(f"{fila['archivo']}: huella distinta")
    if alterados:
        raise HuellaAlterada("Archivos registrados alterados: " + "; ".join(alterados))
    return man


def siguiente_lote(p: Proyecto, dia: date) -> str:
    """Nombre de la próxima carpeta de lote para un día: <AAAAMMDD>_<nn>."""
    base = dia.strftime("%Y%m%d")
    existentes = [d.name for d in p.lotes.glob(f"{base}_*")] if p.lotes.exists() else []
    n = max((int(m.group(1)) for d in existentes if (m := re.fullmatch(rf"{base}_(\d+)", d))), default=0)
    return f"{base}_{n + 1:02d}"
