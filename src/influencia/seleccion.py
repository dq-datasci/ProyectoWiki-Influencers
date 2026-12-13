"""Selección del score de P1 sin sobreajuste: se elige en desarrollo y se prueba una sola vez.

Los candidatos están en `config/candidatos_p1.yaml`, versionados antes de evaluar la prueba final.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from . import metricas, scores, staging
from .proyecto import Proyecto


def _objetivo(rel: pd.DataFrame, corte: pd.Timestamp, hasta: pd.Timestamp | None, ids: pd.Index) -> pd.Series:
    nuevas = rel[(rel.fecha_seguimiento > corte) & ((rel.fecha_seguimiento <= hasta) if hasta is not None else True)]
    return nuevas.groupby("seguido_id").size().reindex(ids, fill_value=0)


def _bootstrap_diferencia(
    a: pd.Series, b: pd.Series, y: pd.Series, n: int = 2000, semilla: int = 20251001
) -> list[float]:
    """IC 95 % de Spearman(a, y) − Spearman(b, y) remuestreando perfiles (pareado, semilla fija)."""
    rng = np.random.default_rng(semilla)
    ra, rb, ry = a.rank().to_numpy(), b.rank().to_numpy(), y.rank().to_numpy()
    difs = []
    for _ in range(n):
        i = rng.integers(0, len(ry), len(ry))
        difs.append(np.corrcoef(ra[i], ry[i])[0, 1] - np.corrcoef(rb[i], ry[i])[0, 1])
    return [round(float(q), 4) for q in np.quantile(difs, [0.025, 0.975])]


def seleccionar(p: Proyecto, top_n: int = 20) -> dict:
    cand_cfg = yaml.safe_load((p.raiz / "config" / "candidatos_p1.yaml").read_text(encoding="utf-8"))
    cfg = p.config()
    st = staging.construir(p)
    rel = st.tablas["relaciones"]
    candidatos = cand_cfg["candidatos"]

    filas = []
    for v in cand_cfg["desarrollo"]:
        corte, hasta = pd.Timestamp(v["corte"]), pd.Timestamp(v["hasta"])
        f = metricas.calcular(staging.a_fecha_corte(st, corte, cfg["censura_dias"]), cfg["pesos_interaccion"])
        y = _objetivo(rel, corte, hasta, f.index)
        for nombre, pesos in candidatos.items():
            filas.append(
                {"ventana": v["corte"], "candidato": nombre, "spearman": scores.spearman(scores.combinar(f, pesos), y)}
            )
    dev = pd.DataFrame(filas)
    media = dev.groupby("candidato").spearman.mean().round(4).sort_values(ascending=False)
    ganador = media.index[0]

    corte = pd.Timestamp(cand_cfg["prueba_final"]["corte"])
    f = metricas.calcular(staging.a_fecha_corte(st, corte, cfg["censura_dias"]), cfg["pesos_interaccion"])
    y = _objetivo(rel, corte, None, f.index)
    s_gan = scores.combinar(f, candidatos[ganador])
    base = f.seguidores.astype(float)
    final = {
        "candidato": ganador,
        "spearman": scores.spearman(s_gan, y),
        f"precision_top{top_n}": scores.solapamiento(s_gan, y, top_n),
        "linea_base_spearman": scores.spearman(base, y),
        f"linea_base_precision_top{top_n}": scores.solapamiento(base, y, top_n),
        "aristas_futuras": int(y.sum()),
        "diferencia_spearman_ic95": _bootstrap_diferencia(s_gan, base, y),
    }
    resultado = {
        "desarrollo": dev.pivot(index="candidato", columns="ventana", values="spearman")
        .assign(media=media)
        .to_dict(orient="index"),
        "ganador": ganador,
        "pesos_ganador": candidatos[ganador],
        "prueba_final": final,
    }
    destino = p.reports / "seleccion_p1"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "seleccion_p1.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return resultado
