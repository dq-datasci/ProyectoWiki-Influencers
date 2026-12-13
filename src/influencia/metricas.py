"""Métricas por perfil a una fecha de corte. El registro METRICAS genera las páginas de wiki/metrics/."""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import pandas as pd


@dataclass(frozen=True)
class Metrica:
    id: str
    columna: str
    nombre: str
    pregunta: str  # P1, P2 o contexto
    definicion: str
    insumos: str
    calculable: str  # Sí / Parcial
    limitaciones: str


METRICAS: list[Metrica] = [
    Metrica(
        "I1",
        "seguidores",
        "Seguidores",
        "P1 (línea base)",
        "Número de perfiles que siguen a la cuenta a la fecha de corte (grado de entrada).",
        "relaciones (≤ fecha de corte)",
        "Sí",
        "Sin bajas (Q11): toda arista se asume vigente. Es la línea base ingenua contra la que se compara el score.",
    ),
    Metrica(
        "I2",
        "pagerank",
        "Centralidad (PageRank)",
        "P1 · P2",
        "PageRank de la red de seguimiento (α = 0,85): un seguidor que a su vez es muy seguido pesa más.",
        "relaciones (≤ fecha de corte)",
        "Sí",
        "Muy correlacionada con I1; solo mira la red explícita, que está casi desacoplada de las interacciones (Q03).",
    ),
    Metrica(
        "I3",
        "alcance_mediano",
        "Alcance mediano",
        "P1",
        "Mediana de impresiones por publicación propia (0 si no publica).",
        "publicaciones (≤ fecha de corte)",
        "Parcial",
        "Impresiones simuladas y sin definición operativa (Q08); son valores finales, no a la fecha de corte.",
    ),
    Metrica(
        "I4",
        "engagement_ponderado",
        "Engagement ponderado",
        "P1",
        "Suma de interacciones recibidas × peso por tipo (Me_gusta 1, Guardado 2, Comentario 3, Compartido 4).",
        "interacciones + publicaciones (≤ fecha de corte), pesos de config",
        "Sí",
        "Pesos arbitrarios (D04): su efecto se mide en el análisis de sensibilidad.",
    ),
    Metrica(
        "I5",
        "tasa_engagement",
        "Tasa de engagement",
        "P1",
        "Mediana por publicación de interacciones / impresiones, sin las publicaciones censuradas (< 14 días).",
        "interacciones + publicaciones (≤ fecha de corte)",
        "Sí",
        "Depende de la definición de impresiones (Q08); excluye publicaciones recientes por censura (Q15, D06).",
    ),
    Metrica(
        "I6",
        "audiencia_unica",
        "Audiencia activa única",
        "P1",
        "Perfiles distintos que interactuaron con alguna publicación de la cuenta.",
        "interacciones + publicaciones (≤ fecha de corte)",
        "Sí",
        "Cuenta personas, no eventos (evita el doble conteo de Q14).",
    ),
    Metrica(
        "I7",
        "compartidos_por_publicacion",
        "Amplificación",
        "contexto",
        "Compartidos recibidos por publicación.",
        "interacciones + publicaciones",
        "Sí",
        "Sin alcance secundario de lo compartido. Se reporta, no entra en el score.",
    ),
    Metrica(
        "I8",
        "calidad_media",
        "Calidad media",
        "P1 (opcional)",
        "Media de calidad_contenido de las publicaciones propias.",
        "publicaciones",
        "Parcial",
        "Variable simulada y posible oráculo (Q09): peso 0 en el score; solo se prueba en la sensibilidad.",
    ),
    Metrica(
        "A1",
        "actividad_ponderada",
        "Actividad ponderada",
        "P2",
        "Interacciones realizadas × peso por tipo.",
        "interacciones (≤ fecha de corte), pesos de config",
        "Sí",
        "Mismos pesos arbitrarios que I4.",
    ),
    Metrica(
        "A3",
        "profundidad",
        "Profundidad",
        "P2",
        "Proporción de interacciones realizadas de mayor esfuerzo (Comentario, Compartido o Guardado).",
        "interacciones",
        "Sí",
        "0 si el perfil no interactuó.",
    ),
    Metrica(
        "A4",
        "diversidad_autores",
        "Diversidad",
        "P2",
        "Autores distintos con cuyas publicaciones interactuó.",
        "interacciones + publicaciones",
        "Sí",
        "—",
    ),
    Metrica(
        "R1",
        "mutuos_seguimiento",
        "Seguimientos mutuos",
        "contexto",
        "Perfiles con los que el seguimiento es recíproco.",
        "relaciones",
        "Sí",
        "Solo 106 pares mutuos en L0000 (Q04): discrimina poco y por eso no entra en el score.",
    ),
    Metrica(
        "R3",
        "reciprocidad_interaccion",
        "Reciprocidad de interacción",
        "P2",
        "Perfiles con los que la interacción es mutua: A interactuó con contenido de B y B con contenido de A.",
        "interacciones + publicaciones",
        "Sí",
        "Sustituye a la reciprocidad de seguimiento (Q04).",
    ),
]
POR_COLUMNA = {m.columna: m for m in METRICAS}


def calcular(t: dict[str, pd.DataFrame], pesos_interaccion: dict[str, float]) -> pd.DataFrame:
    """Una fila por perfil (incluye ceros legítimos, Q13), ordenada por usuario_id."""
    u, rel, pub, inter = t["usuarios"], t["relaciones"], t["publicaciones"], t["interacciones"]
    ids = pd.Index(u.usuario_id, name="usuario_id")
    f = pd.DataFrame(index=ids)
    peso = inter.tipo_interaccion.map(pesos_interaccion).astype(float)
    if peso.isna().any():
        raise ValueError("Hay tipos de interacción sin peso en la configuración")
    inter = inter.assign(peso=peso)

    f["seguidores"] = rel.groupby("seguido_id").size().reindex(ids, fill_value=0)
    f["seguidos"] = rel.groupby("seguidor_id").size().reindex(ids, fill_value=0)
    g = nx.DiGraph()
    g.add_nodes_from(ids)
    g.add_edges_from(zip(rel.seguidor_id, rel.seguido_id, strict=True))
    pr = nx.pagerank(g, alpha=0.85, tol=1e-12, max_iter=500)
    f["pagerank"] = pd.Series(pr).reindex(ids)

    f["publicaciones"] = pub.groupby("autor_id").size().reindex(ids, fill_value=0)
    f["alcance_mediano"] = pub.groupby("autor_id").impresiones.median().reindex(ids, fill_value=0.0)
    f["calidad_media"] = pub.groupby("autor_id").calidad_contenido.mean().reindex(ids, fill_value=0.0)

    recibidas = inter.groupby("autor_id")
    f["engagement_ponderado"] = recibidas.peso.sum().reindex(ids, fill_value=0.0)
    f["audiencia_unica"] = recibidas.usuario_id.nunique().reindex(ids, fill_value=0)
    compartidos = inter[inter.tipo_interaccion == "Compartido"].groupby("autor_id").size().reindex(ids, fill_value=0)
    f["compartidos_por_publicacion"] = (compartidos / f.publicaciones.where(f.publicaciones > 0)).fillna(0.0)

    por_pub = inter.groupby("publicacion_id").size()
    elegibles = pub[~pub.flag_censura].assign(n=lambda d: d.publicacion_id.map(por_pub).fillna(0))
    elegibles = elegibles.assign(tasa=elegibles.n / elegibles.impresiones)
    f["tasa_engagement"] = elegibles.groupby("autor_id").tasa.median().reindex(ids, fill_value=0.0)

    hechas = inter.groupby("usuario_id")
    f["interacciones_realizadas"] = hechas.size().reindex(ids, fill_value=0)
    f["actividad_ponderada"] = hechas.peso.sum().reindex(ids, fill_value=0.0)
    esfuerzo = inter[inter.tipo_interaccion != "Me_gusta"].groupby("usuario_id").size().reindex(ids, fill_value=0)
    f["profundidad"] = (esfuerzo / f.interacciones_realizadas.where(f.interacciones_realizadas > 0)).fillna(0.0)
    f["diversidad_autores"] = hechas.autor_id.nunique().reindex(ids, fill_value=0)

    pares = set(zip(inter.usuario_id, inter.autor_id, strict=True))
    reciprocos = pd.Series([a for a, b in pares if (b, a) in pares], dtype=str)
    f["reciprocidad_interaccion"] = reciprocos.value_counts().reindex(ids, fill_value=0)
    aristas = set(zip(rel.seguidor_id, rel.seguido_id, strict=True))
    mutuos = pd.Series([a for a, b in aristas if (b, a) in aristas], dtype=str)
    f["mutuos_seguimiento"] = mutuos.value_counts().reindex(ids, fill_value=0)

    attrs = u.set_index("usuario_id")[["usuario", "nicho", "pais", "verificado"]]
    return attrs.join(f).sort_index()
