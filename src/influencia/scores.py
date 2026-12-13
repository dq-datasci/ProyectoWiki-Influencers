"""Scores P1/P2, valor por cuenta (V2) y validaciones: fuera de muestra, línea base y sensibilidad."""

from __future__ import annotations

import pandas as pd


def percentil(s: pd.Series) -> pd.Series:
    """Rango percentil en (0, 1]; los empates reciben el promedio (distribuciones muy asimétricas)."""
    return s.rank(pct=True, method="average")


def combinar(f: pd.DataFrame, pesos: dict[str, float]) -> pd.Series:
    activos = {c: w for c, w in pesos.items() if w > 0}
    total = sum(activos.values())
    return sum(percentil(f[c]) * (w / total) for c, w in activos.items())


def ranking(score: pd.Series) -> pd.Series:
    """Posición 1..n; desempate estable por usuario_id (AGENTS.md §4.3)."""
    orden = score.rename("s").to_frame().assign(id=score.index).sort_values(["s", "id"], ascending=[False, True])
    return pd.Series(range(1, len(orden) + 1), index=orden.index).reindex(score.index)


def tabla_score(f: pd.DataFrame, pesos: dict[str, float], nombre: str) -> pd.DataFrame:
    out = f[["usuario", "nicho", "pais"]].copy()
    for c, w in pesos.items():
        if w > 0:
            out[c] = f[c]
            out[f"pct_{c}"] = percentil(f[c]).round(6)
    out[nombre] = combinar(f, pesos).round(6)
    out["posicion"] = ranking(out[nombre])
    out["posicion_nicho"] = out.groupby("nicho")[nombre].rank(ascending=False, method="first").astype(int)
    return out.sort_values("posicion")


def valor_por_cuenta(
    rel: pd.DataFrame, inter: pd.DataFrame, influencia: pd.DataFrame, valor: pd.DataFrame, cfg: dict, pesos_int: dict
) -> tuple[pd.DataFrame, dict]:
    """V2: para cada cuenta del top-N de influencia, qué seguidores valen más *para esa cuenta*."""
    top = influencia.index[: cfg["top_n_cuentas"]]
    w = cfg["pesos"]
    aristas = set(zip(rel.seguidor_id, rel.seguido_id, strict=True))
    inter = inter.assign(peso=inter.tipo_interaccion.map(pesos_int))
    con_cuenta = inter.groupby(["autor_id", "usuario_id"]).peso.sum()
    filas, cobertura = [], []
    for cuenta in top:
        seg = rel[rel.seguido_id == cuenta].seguidor_id
        if seg.empty:
            continue
        d = pd.DataFrame(index=pd.Index(sorted(seg), name="seguidor_id"))
        d["interaccion_con_cuenta"] = [con_cuenta.get((cuenta, s), 0.0) for s in d.index]
        d["seguimiento_mutuo"] = [(cuenta, s) in aristas for s in d.index]
        d["valor_global"] = valor.loc[d.index, "valor_seguidor"]
        d["valor_para_cuenta"] = (
            w["interaccion_con_cuenta"] * percentil(d.interaccion_con_cuenta)
            + w["seguimiento_mutuo"] * d.seguimiento_mutuo.astype(float)
            + w["valor_global"] * d.valor_global
        ).round(6)
        d["cuenta_id"] = cuenta
        d["posicion"] = ranking(d.valor_para_cuenta)
        filas.append(d.reset_index())
        cobertura.append((d.interaccion_con_cuenta > 0).mean())
    tabla = pd.concat(filas).sort_values(["cuenta_id", "posicion"]) if filas else pd.DataFrame()
    resumen = {
        "cuentas": len(filas),
        "seguidores_evaluados": int(len(tabla)),
        "proporcion_media_seguidores_que_interactuan": round(float(pd.Series(cobertura).mean()), 4) if cobertura else 0,
    }
    return tabla, resumen


def solapamiento(a: pd.Series, b: pd.Series, n: int) -> float:
    return len(set(a.nlargest(n).index) & set(b.nlargest(n).index)) / n


def spearman(a: pd.Series, b: pd.Series) -> float:
    return round(float(a.corr(b, method="spearman")), 4)


def fuera_de_muestra(f: pd.DataFrame, score: pd.Series, futuros: pd.Series, n: int) -> dict:
    """¿El score a la fecha de corte anticipa los seguidores que la cuenta gana después?"""
    objetivo = futuros.reindex(f.index, fill_value=0)
    comps = ["seguidores", "pagerank", "audiencia_unica", "engagement_ponderado", "alcance_mediano", "tasa_engagement"]
    return {
        "aristas_futuras": int(objetivo.sum()),
        "perfiles_que_ganan_seguidores": int((objetivo > 0).sum()),
        "spearman_score": spearman(score, objetivo),
        "spearman_linea_base_seguidores": spearman(f.seguidores, objetivo),
        f"precision_top{n}_score": solapamiento(score, objetivo, n),
        f"precision_top{n}_linea_base": solapamiento(f.seguidores.astype(float), objetivo, n),
        "spearman_por_componente": {c: spearman(f[c], objetivo) for c in comps},
    }


def sensibilidad(
    f: pd.DataFrame, pesos: dict[str, float], variacion: float, n: int, extra: dict | None = None
) -> pd.DataFrame:
    base = combinar(f, pesos)
    escenarios: dict[str, dict[str, float]] = {}
    for c, w in pesos.items():
        if w <= 0:
            continue
        for signo, etiqueta in ((1, "+"), (-1, "−")):
            escenarios[f"{c} {etiqueta}{int(variacion * 100)}%"] = {**pesos, c: w * (1 + signo * variacion)}
    for nombre, cambios in (extra or {}).items():
        escenarios[nombre] = {**pesos, **cambios}
    filas = []
    for nombre, p in escenarios.items():
        s = combinar(f, p)
        filas.append(
            {"escenario": nombre, f"solapamiento_top{n}": solapamiento(base, s, n), "spearman": spearman(base, s)}
        )
    return pd.DataFrame(filas)


def contraste_verificado(f: pd.DataFrame, score: pd.Series, n: int) -> dict:
    """D05: `verificado` no entra al score; solo se usa para ver si el ranking lo reproduce."""
    top = score.nlargest(n).index
    return {
        "verificados_en_poblacion": round(float(f.verificado.mean()), 4),
        f"verificados_en_top{n}": round(float(f.loc[top, "verificado"].mean()), 4),
        "percentil_medio_verificados": round(float(percentil(score)[f.verificado].mean()), 4),
        "percentil_medio_no_verificados": round(float(percentil(score)[~f.verificado].mean()), 4),
    }
