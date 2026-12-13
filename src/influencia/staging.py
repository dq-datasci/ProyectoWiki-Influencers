"""Staging: une todos los lotes aceptados, tipa, deduplica y marca banderas de calidad.

Reglas de fusión por entidad (wiki/decisions/D10):
- publicaciones e interacciones son eventos: se anexan por ID. El mismo ID con el mismo contenido
  es un duplicado (se cuenta y se ignora); con contenido distinto es un conflicto: gana el lote más
  reciente y se cuenta.
- relaciones: unión por par (seguidor, seguido); se conserva la primera fecha vista. Sin bajas (Q11).
- usuarios: la versión del lote más reciente gana (sin SCD2 hasta que llegue un cambio real, D07).

Nada se descarta en silencio: cada conteo queda en `ResultadoStaging.conteos`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .lotes import ENTIDADES, leer_manifiesto
from .proyecto import Proyecto

CLAVES = {
    "usuarios": ["usuario_id"],
    "relaciones": ["seguidor_id", "seguido_id"],
    "publicaciones": ["publicacion_id"],
    "interacciones": ["interaccion_id"],
}
FECHAS = {
    "usuarios": "fecha_registro",
    "relaciones": "fecha_seguimiento",
    "publicaciones": "fecha_publicacion",
    "interacciones": "fecha_interaccion",
}


@dataclass
class ResultadoStaging:
    tablas: dict[str, pd.DataFrame]
    conteos: dict[str, dict[str, int]] = field(default_factory=dict)


def _leer_entidad(p: Proyecto, entidad: str, man: pd.DataFrame) -> pd.DataFrame:
    filas = man[(man.entidad == entidad) & (man.estado == "aceptado")]
    partes = []
    for orden, (_, f) in enumerate(filas.iterrows()):
        df = pd.read_csv(p.raiz / f["archivo"], dtype=str, keep_default_na=False)
        df["_lote"] = f["lote"]
        df["_orden_lote"] = orden
        partes.append(df)
    if not partes:
        raise ValueError(f"No hay archivos aceptados de {entidad}")
    return pd.concat(partes, ignore_index=True)


def _tipar(entidad: str, df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df[FECHAS[entidad]] = pd.to_datetime(df[FECHAS[entidad]], format="%Y-%m-%d")
    if entidad == "usuarios":
        df["verificado"] = df["verificado"].str.upper().eq("TRUE")
        df["latitud"] = df["latitud"].astype(float)
        df["longitud"] = df["longitud"].astype(float)
    if entidad == "publicaciones":
        df["calidad_contenido"] = df["calidad_contenido"].astype(float)
        df["impresiones"] = df["impresiones"].astype(int)
    return df


def construir(p: Proyecto) -> ResultadoStaging:
    man = leer_manifiesto(p)
    tablas: dict[str, pd.DataFrame] = {}
    conteos: dict[str, dict[str, int]] = {}
    for entidad in ENTIDADES:
        df = _tipar(entidad, _leer_entidad(p, entidad, man))
        leidas = len(df)
        clave = CLAVES[entidad]
        contenido = [c for c in df.columns if not c.startswith("_")]
        exactos = df.duplicated(subset=contenido, keep="first")
        df = df[~exactos]
        c = {"filas_leidas": leidas, "duplicados_exactos": int(exactos.sum()), "conflictos": 0}
        if entidad == "relaciones":
            df = df.sort_values(["_orden_lote", "fecha_seguimiento"], kind="stable")
            rep = df.duplicated(subset=clave, keep="first")
            c["conflictos"] = int(rep.sum())  # mismo par con otra fecha: se conserva la primera
            df = df[~rep]
        else:
            rep = df.duplicated(subset=clave, keep="last")
            c["conflictos"] = int(rep.sum())  # mismo ID con contenido distinto: gana el lote más reciente
            df = df[~rep]
        df = df.sort_values(clave, kind="stable").reset_index(drop=True)
        c["filas_finales"] = len(df)
        assert c["filas_finales"] + c["duplicados_exactos"] + c["conflictos"] == leidas
        tablas[entidad] = df
        conteos[entidad] = c

    u = tablas["usuarios"].set_index("usuario_id")
    alta = u["fecha_registro"]
    rel, pub, inter = tablas["relaciones"], tablas["publicaciones"], tablas["interacciones"]

    # Q01: actividad anterior al registro del perfil implicado. Se marca, no se descarta (D02).
    rel["flag_previo_registro"] = (rel.fecha_seguimiento < rel.seguidor_id.map(alta)) | (
        rel.fecha_seguimiento < rel.seguido_id.map(alta)
    )
    pub["flag_previo_registro"] = pub.fecha_publicacion < pub.autor_id.map(alta)
    inter["flag_previo_registro"] = inter.fecha_interaccion < inter.usuario_id.map(alta)
    for nombre, df in (("relaciones", rel), ("publicaciones", pub), ("interacciones", inter)):
        conteos[nombre]["flag_previo_registro"] = int(df.flag_previo_registro.sum())

    # Integridad referencial: bloqueante.
    ids = set(u.index)
    huerfanos = {
        "relaciones": int((~rel.seguidor_id.isin(ids) | ~rel.seguido_id.isin(ids)).sum()),
        "publicaciones": int((~pub.autor_id.isin(ids)).sum()),
        "interacciones": int((~inter.usuario_id.isin(ids) | ~inter.publicacion_id.isin(set(pub.publicacion_id))).sum()),
    }
    for nombre, n in huerfanos.items():
        conteos[nombre]["huerfanos"] = n
    inter = inter.merge(
        pub[["publicacion_id", "autor_id", "fecha_publicacion"]], on="publicacion_id", how="left", validate="m:1"
    )
    conteos["interacciones"]["previas_a_publicacion"] = int((inter.fecha_interaccion < inter.fecha_publicacion).sum())
    conteos["interacciones"]["autointeracciones"] = int((inter.usuario_id == inter.autor_id).sum())
    conteos["relaciones"]["autoseguimientos"] = int((rel.seguidor_id == rel.seguido_id).sum())
    tablas["interacciones"] = inter
    return ResultadoStaging(tablas, conteos)


def guardar(p: Proyecto, st: ResultadoStaging) -> None:
    destino = p.processed / "staging"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, df in st.tablas.items():
        df.to_parquet(destino / f"{nombre}.parquet", index=False)


def a_fecha_corte(st: ResultadoStaging, fecha_corte: pd.Timestamp, censura_dias: int) -> dict[str, pd.DataFrame]:
    """Vista "as-of": solo eventos ocurridos hasta la fecha de corte (D01, Q02)."""
    t = st.tablas
    pub = t["publicaciones"][t["publicaciones"].fecha_publicacion <= fecha_corte].copy()
    # Q15: las interacciones llegan hasta 14 días después; las publicaciones más nuevas están incompletas.
    pub["flag_censura"] = pub.fecha_publicacion > fecha_corte - pd.Timedelta(days=censura_dias)
    inter = t["interacciones"]
    inter = inter[(inter.fecha_interaccion <= fecha_corte) & inter.publicacion_id.isin(set(pub.publicacion_id))]
    rel = t["relaciones"][t["relaciones"].fecha_seguimiento <= fecha_corte]
    return {"usuarios": t["usuarios"], "relaciones": rel, "publicaciones": pub, "interacciones": inter}
