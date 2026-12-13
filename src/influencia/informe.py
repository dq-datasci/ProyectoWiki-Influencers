"""Informe por corrida (markdown), dashboard HTML estático (Plotly) y página de la corrida en la wiki."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from .proyecto import Proyecto

ETIQUETAS = {
    "seguidores": "Seguidores",
    "pagerank": "PageRank",
    "alcance_mediano": "Alcance mediano",
    "audiencia_unica": "Audiencia única",
    "engagement_ponderado": "Engagement ponderado",
    "tasa_engagement": "Tasa de engagement",
    "actividad_ponderada": "Actividad ponderada",
    "diversidad_autores": "Diversidad de autores",
    "reciprocidad_interaccion": "Reciprocidad de interacción",
    "profundidad": "Profundidad",
    "influencia_propia": "Influencia propia",
}


def _cargar(p: Proyecto, run_id: str) -> dict:
    d = p.runs / run_id
    out = {
        "infl": pd.read_csv(d / "ranking_influencia.csv", index_col="usuario_id"),
        "val": pd.read_csv(d / "valor_seguidor.csv", index_col="usuario_id"),
        "cuenta": pd.read_csv(d / "valor_por_cuenta.csv"),
        "sens_i": pd.read_csv(d / "sensibilidad_influencia.csv"),
        "sens_v": pd.read_csv(d / "sensibilidad_valor_seguidor.csv"),
        "val_json": json.loads((d / "validacion.json").read_text(encoding="utf-8")),
        "meta": json.loads((d / "metadata.json").read_text(encoding="utf-8")),
    }
    comp = d / "comparacion_vs_anterior.json"
    out["comp"] = json.loads(comp.read_text(encoding="utf-8")) if comp.exists() else None
    sel = p.reports / "seleccion_p1" / "seleccion_p1.json"
    out["sel"] = json.loads(sel.read_text(encoding="utf-8")) if sel.exists() else None
    return out


def _md_tabla(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    filas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        filas.append("| " + " | ".join(str(v) for v in r.values) + " |")
    return "\n".join(filas)


def _componentes(df: pd.DataFrame) -> list[str]:
    return [c[4:] for c in df.columns if c.startswith("pct_")]


def informe_md(p: Proyecto, run_id: str) -> Path:
    d = _cargar(p, run_id)
    infl, val, vj, meta = d["infl"], d["val"], d["val_json"], d["meta"]
    oos, ctr, v2 = vj["fuera_de_muestra_p1"], vj["contraste_verificado"], vj["valor_por_cuenta"]
    top_i = infl.head(10).reset_index()[["posicion", "usuario_id", "usuario", "nicho", "score_influencia"]]
    top_v = val.head(10).reset_index()[["posicion", "usuario_id", "usuario", "nicho", "valor_seguidor"]]
    lideres = (
        infl[infl.posicion_nicho == 1]
        .reset_index()[["nicho", "usuario_id", "usuario", "posicion", "score_influencia"]]
        .sort_values("nicho")
    )
    peor_i = d["sens_i"].sort_values(d["sens_i"].columns[1]).head(3)
    peor_v = d["sens_v"].sort_values(d["sens_v"].columns[1]).head(3)
    sel = d["sel"]
    texto = [
        f"# Informe de la corrida `{run_id}`",
        "",
        f"Fecha de corte **{meta['fecha_corte']}** · configuración `{meta['configuracion']['archivo']}` · "
        f"lotes {', '.join(meta['lotes'])} · commit `{meta['commit']}` · validaciones "
        f"{'✅ todas OK' if meta['validaciones_ok'] else '❌ con fallos'}.",
        "",
        "> Datos **sintéticos** (S1): los rankings demuestran un método, no describen un mercado real.",
        "",
        "## P1 · ¿Qué cuentas tienen mayor potencial de influencia?",
        "",
        f"Score = combinación de percentiles de {', '.join(ETIQUETAS.get(c, c) for c in _componentes(infl))}.",
        "",
        _md_tabla(top_i),
        "",
        "**Validación fuera de muestra** (observado): el score a la fecha de corte se compara con los "
        f"{oos['aristas_futuras']} seguidores que cada cuenta ganó después.",
        "",
        "| Medida | Score | Línea base (solo seguidores) |",
        "|---|---:|---:|",
        f"| Spearman con seguidores futuros | {oos['spearman_score']} | {oos['spearman_linea_base_seguidores']} |",
        f"| Precisión del top-20 | {oos['precision_top20_score']} | {oos['precision_top20_linea_base']} |",
        "",
    ]
    if sel:
        texto += [
            f"El score se eligió en desarrollo entre {len(sel['desarrollo'])} candidatos declarados de antemano "
            f"(ganó `{sel['ganador']}`) y se probó una sola vez: diferencia de Spearman contra la línea base, "
            f"IC 95 % {sel['prueba_final']['diferencia_spearman_ic95']}. La mejora es **pequeña**. El score con "
            "engagement (metricas_v1) quedó por debajo de la línea base: ver `reports/seleccion_p1/`.",
            "",
        ]
    texto += [
        "**Líderes por nicho:**",
        "",
        _md_tabla(lideres),
        "",
        f"**Contraste con `verificado`** (no entra al score, D05): {ctr['verificados_en_top20']:.0%} del top-20 "
        f"está verificado frente a {ctr['verificados_en_poblacion']:.0%} de la población. El ranking reproduce "
        "una etiqueta ficticia muy ligada a los seguidores (Q07): es un aviso de circularidad, no una validación.",
        "",
        "## P2 · ¿Qué perfiles son seguidores de alto valor?",
        "",
        f"Valor global (V1, D03) = percentiles de {', '.join(ETIQUETAS.get(c, c) for c in _componentes(val))}.",
        "",
        _md_tabla(top_v),
        "",
        f"**Valor para una cuenta concreta (V2, secundario):** en el top-{v2['cuentas']} de influencia se "
        f"evaluaron {v2['seguidores_evaluados']} seguidores; en promedio solo el "
        f"{v2['proporcion_media_seguidores_que_interactuan']:.0%} interactúa con la cuenta que sigue (Q03). "
        "Detalle en `valor_por_cuenta.csv`.",
        "",
        "## Sensibilidad de los pesos (±25 % por componente)",
        "",
        "Escenarios que más mueven el top-20 de P1:",
        "",
        _md_tabla(peor_i),
        "",
        "Escenarios que más mueven el top-20 de P2:",
        "",
        _md_tabla(peor_v),
        "",
    ]
    if d["comp"]:
        c = d["comp"]
        texto += [
            f"## Cambios frente a la corrida anterior (`{c['corrida_anterior']}`)",
            "",
            f"- Spearman entre scores: {c['spearman_score']} · perfiles nuevos: {c['perfiles_nuevos']}",
            f"- Altas en el top-20: {', '.join(c['altas_top20']) or 'ninguna'}",
            f"- Bajas del top-20: {', '.join(c['bajas_top20']) or 'ninguna'}",
            "",
        ]
    texto += [
        "## Trazabilidad",
        "",
        f"- Filas a la fecha de corte: {meta['conteos_a_fecha_corte']}",
        f"- Publicaciones censuradas (< 14 días, D06): {meta['publicaciones_censuradas']}",
        f"- Huella de resultados: `{meta['huella_resultados'][:16]}…`",
        f"- Archivos: `data/outputs/runs/{run_id}/`",
    ]
    destino = p.reports / run_id
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "informe.md"
    ruta.write_text("\n".join(texto) + "\n", encoding="utf-8")
    return ruta


def _pesos(cfg: dict, clave: str) -> dict[str, float]:
    activos = {c: w for c, w in cfg[clave].items() if w > 0}
    total = sum(activos.values())
    return {c: w / total for c, w in activos.items()}


def _barras_componentes(df: pd.DataFrame, pesos: dict[str, float], titulo: str) -> go.Figure:
    """Aporte de cada componente al score: percentil × peso normalizado (suman el score)."""
    top = df.head(20).iloc[::-1]
    fig = go.Figure()
    for c, w in pesos.items():
        fig.add_bar(
            y=top.usuario,
            x=top[f"pct_{c}"] * w,
            name=ETIQUETAS.get(c, c),
            orientation="h",
            hovertemplate="%{y}: %{x:.3f}<extra>" + ETIQUETAS.get(c, c) + "</extra>",
        )
    fig.update_layout(
        barmode="stack",
        title=titulo,
        height=620,
        margin=dict(l=170, r=20, t=60, b=40),
        legend=dict(orientation="h", y=-0.08),
        xaxis_title="aporte al score (0–1)",
    )
    return fig


def dashboard(p: Proyecto, run_id: str) -> Path:
    d = _cargar(p, run_id)
    infl, val, vj, meta = d["infl"], d["val"], d["val_json"], d["meta"]
    oos = vj["fuera_de_muestra_p1"]
    cfg = p.config(Path(meta["configuracion"]["archivo"]).name)
    figs = [
        _barras_componentes(infl, _pesos(cfg, "score_influencia"), "P1 · Top-20 por potencial de influencia"),
        _barras_componentes(val, _pesos(cfg, "score_valor_seguidor"), "P2 · Top-20 seguidores de alto valor (global)"),
    ]
    sel = d["sel"]
    if sel:
        nombres = list(sel["desarrollo"])
        f = go.Figure(
            go.Bar(
                x=nombres,
                y=[sel["desarrollo"][n]["media"] for n in nombres],
                marker_color=["#2a9d8f" if n == sel["ganador"] else "#9aa5b1" for n in nombres],
            )
        )
        f.update_layout(
            title="Selección del score P1 en desarrollo (Spearman medio con seguidores futuros)",
            height=380,
            yaxis_title="Spearman",
            margin=dict(t=60, b=40),
        )
        figs.append(f)
    for sens, titulo in ((d["sens_i"], "P1"), (d["sens_v"], "P2")):
        col = sens.columns[1]
        f = go.Figure(go.Bar(x=sens[col], y=sens.escenario, orientation="h", marker_color="#457b9d"))
        f.update_layout(
            title=f"Sensibilidad {titulo}: solapamiento del top-20 con el escenario base",
            height=40 + 26 * len(sens),
            xaxis=dict(range=[0, 1]),
            margin=dict(l=260, t=60, b=40),
        )
        figs.append(f)
    cuerpo = "\n".join(
        f.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False) for i, f in enumerate(figs)
    )
    lideres = infl[infl.posicion_nicho == 1].sort_values("nicho")
    filas_lid = "".join(
        f"<tr><td>{n}</td><td>{u}</td><td>{int(pos)}</td></tr>"
        for n, u, pos in zip(lideres.nicho, lideres.usuario, lideres.posicion, strict=True)
    )
    html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BI de influencia · corrida {run_id}</title>
<style>
 body{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1d2733;line-height:1.5}}
 .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.8rem;margin:1rem 0}}
 .kpi{{background:#f3f6f9;border-radius:10px;padding:.8rem 1rem}} .kpi b{{font-size:1.5rem;display:block}}
 table{{border-collapse:collapse}} td,th{{padding:.25rem .8rem;border-bottom:1px solid #e3e8ee;text-align:left}}
 .nota{{background:#fff7e6;border-left:4px solid #f4a261;padding:.6rem 1rem}}
</style></head><body>
<h1>BI de influencia y valor de seguidor</h1>
<p>Corrida <code>{run_id}</code> · fecha de corte {meta["fecha_corte"]} · {meta["configuracion"]["version"]} ·
lotes {", ".join(meta["lotes"])} · validaciones {"OK" if meta["validaciones_ok"] else "con fallos"}</p>
<p class="nota">Datos sintéticos: el valor está en el método (corridas versionadas, validación fuera de muestra,
sensibilidad), no en los nombres del ranking.</p>
<div class="kpis">
 <div class="kpi"><b>{oos["spearman_score"]}</b>Spearman del score con seguidores futuros</div>
 <div class="kpi"><b>{oos["spearman_linea_base_seguidores"]}</b>Línea base: solo seguidores</div>
 <div class="kpi"><b>{oos["aristas_futuras"]:,}</b>seguidores ganados después del corte</div>
 <div class="kpi"><b>{vj["valor_por_cuenta"]["proporcion_media_seguidores_que_interactuan"]:.0%}</b>de los seguidores del top-20 interactúa con la cuenta</div>
</div>
{cuerpo}
<h2>Líderes por nicho</h2><table><tr><th>Nicho</th><th>Cuenta</th><th>Posición global</th></tr>{filas_lid}</table>
<p>Código, wiki y metodología: <a href="https://github.com/dq-datasci/ProyectoWiki-Influencers">github.com/dq-datasci/ProyectoWiki-Influencers</a></p>
</body></html>
"""
    p.dashboards.mkdir(parents=True, exist_ok=True)
    ruta = p.dashboards / "index.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta


def publicar(p: Proyecto, run_id: str, *, actualizar_dashboard: bool) -> None:
    from .wiki import pagina_corrida

    informe_md(p, run_id)
    if actualizar_dashboard:
        dashboard(p, run_id)
    pagina_corrida(p, run_id)
