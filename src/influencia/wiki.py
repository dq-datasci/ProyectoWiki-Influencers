"""Mantenimiento de la wiki (AGENTS.md §7): páginas generadas, índice, log de solo anexión y lint."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import yaml

from .metricas import METRICAS
from .proyecto import Proyecto

SECCIONES = {
    "sources": "Fuentes (lotes)",
    "metrics": "Métricas",
    "quality": "Calidad",
    "decisions": "Decisiones",
    "runs": "Corridas",
    "entities": "Entidades",
}
CAMPOS_FRONTMATTER = ("titulo", "tipo", "actualizado", "estado")
ENLACE_MD = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
ENLACE_OBS = re.compile(r"\[\[([^\]|#]+)")


def frontmatter(texto: str) -> dict:
    if not texto.startswith("---\n"):
        return {}
    fin = texto.find("\n---", 4)
    return yaml.safe_load(texto[4:fin]) or {} if fin > 0 else {}


def _pagina(meta: dict, cuerpo: str) -> str:
    return "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n\n" + cuerpo.strip() + "\n"


def anexar_log(p: Proyecto, operacion: str, titulo: str, lineas: list[str], dia: date | None = None) -> None:
    """El log es de solo anexión: nunca se reescriben entradas previas."""
    dia = dia or date.today()
    entrada = f"\n## [{dia.isoformat()}] {operacion} | {titulo}\n\n" + "\n".join(f"- {x}" for x in lineas) + "\n"
    with (p.wiki / "log.md").open("a", encoding="utf-8") as fh:
        fh.write(entrada)


def paginas_metricas(p: Proyecto) -> None:
    carpeta = p.wiki / "metrics"
    carpeta.mkdir(parents=True, exist_ok=True)
    for m in METRICAS:
        meta = {
            "titulo": f"{m.id} · {m.nombre}",
            "tipo": "metrica",
            "actualizado": date.today().isoformat(),
            "fuentes": ["src/influencia/metricas.py", "config/metricas_v2.yaml"],
            "estado": "vigente",
            "resumen": f"{m.pregunta}: {m.definicion}",
        }
        cuerpo = f"""# {m.id} · {m.nombre}

| Campo | Valor |
|---|---|
| Pregunta | {m.pregunta} |
| Columna en las salidas | `{m.columna}` |
| Definición | {m.definicion} |
| Insumos | {m.insumos} |
| ¿Calculable? | {m.calculable} |
| Limitaciones | {m.limitaciones} |

Generada desde el registro `METRICAS` en `src/influencia/metricas.py` (única fuente de verdad de las
definiciones). Si cambia una definición, sube la versión de la configuración (AGENTS.md §5.4).
Ver [índice](../index.md).
"""
        (carpeta / f"{m.id}.md").write_text(_pagina(meta, cuerpo), encoding="utf-8")


def pagina_lote(p: Proyecto, res) -> None:
    from .lotes import leer_manifiesto

    man = leer_manifiesto(p)
    filas = man[man.lote == res.lote]
    if filas.empty:
        return
    tabla = "\n".join(
        f"| `{r.archivo}` | {r.entidad} | {r.filas} | {r.estado} | `{r.sha256[:12]}…` | {r.motivo or '—'} |"
        for r in filas.itertuples()
    )
    meta = {
        "titulo": f"Lote {res.lote}",
        "tipo": "fuente",
        "actualizado": date.today().isoformat(),
        "fuentes": ["data/manifiesto_lotes.csv"],
        "estado": "rechazado" if res.rechazados and not res.aceptados else "registrado",
        "resumen": f"{len(filas)} archivos registrados ({(filas.estado == 'aceptado').sum()} aceptados).",
    }
    cuerpo = f"""# Lote {res.lote}

Registrado con `uv run influencia registrar-lote`. Las huellas completas están en
`data/manifiesto_lotes.csv`. Un archivo rechazado no se procesa hasta corregirlo en un lote nuevo.

| Archivo | Entidad | Filas | Estado | SHA-256 | Motivo |
|---|---|---:|---|---|---|
{tabla}

Reglas de fusión con lotes anteriores: [D10](../decisions/D10.md). Ver [índice](../index.md).
"""
    p.wiki.joinpath("sources").mkdir(parents=True, exist_ok=True)
    (p.wiki / "sources" / f"{res.lote}.md").write_text(_pagina(meta, cuerpo), encoding="utf-8")
    lineas = [
        f"Aceptados: {len(res.aceptados)}; rechazados: {len(res.rechazados)}; ya registrados: {len(res.ya_registrados)}."
    ]
    lineas += [f"Rechazado `{a}`: {'; '.join(e)}" for a, e in res.rechazados.items()]
    if res.aceptados or res.rechazados:
        anexar_log(p, "ingesta", f"Lote {res.lote}", lineas)
    actualizar_indice(p)


def pagina_corrida(p: Proyecto, run_id: str) -> None:
    d = p.runs / run_id
    meta = json.loads((d / "metadata.json").read_text(encoding="utf-8"))
    vj = json.loads((d / "validacion.json").read_text(encoding="utf-8"))
    oos = vj["fuera_de_muestra_p1"]
    comp_ruta = d / "comparacion_vs_anterior.json"
    comp = json.loads(comp_ruta.read_text(encoding="utf-8")) if comp_ruta.exists() else None
    vigente = json.loads(p.latest.read_text(encoding="utf-8"))["run_id"] == run_id if p.latest.exists() else False
    bloque_comp = (
        f"""## Comparación con `{comp["corrida_anterior"]}`

- Spearman entre scores de influencia: {comp["spearman_score"]}; perfiles nuevos: {comp["perfiles_nuevos"]}.
- Altas en el top-20: {", ".join(comp["altas_top20"]) or "ninguna"}.
- Bajas del top-20: {", ".join(comp["bajas_top20"]) or "ninguna"}.
"""
        if comp
        else "Primera corrida vigente: no hay corrida anterior con la que comparar.\n"
    )
    cuerpo = f"""# Corrida `{run_id}`

- **Observado.** Fecha de corte {meta["fecha_corte"]}, configuración `{meta["configuracion"]["archivo"]}`,
  lotes {", ".join(meta["lotes"])}, commit `{meta["commit"]}`.
- Validaciones bloqueantes: {"todas OK" if meta["validaciones_ok"] else "con fallos (no vigente)"}.
- Fuera de muestra (P1): Spearman {oos["spearman_score"]} frente a {oos["spearman_linea_base_seguidores"]}
  de la línea base, con {oos["aristas_futuras"]} seguidores ganados después del corte.
- V2: el {vj["valor_por_cuenta"]["proporcion_media_seguidores_que_interactuan"]:.0%} de los seguidores del
  top-20 interactúa con la cuenta que sigue (Q03).

{bloque_comp}
Informe: `reports/{run_id}/informe.md`. Salidas: `data/outputs/runs/{run_id}/`. Ver [índice](../index.md).
"""
    pm = {
        "titulo": f"Corrida {run_id}",
        "tipo": "corrida",
        "actualizado": date.today().isoformat(),
        "fuentes": [f"data/outputs/runs/{run_id}/metadata.json", f"data/outputs/runs/{run_id}/validacion.json"],
        "estado": "vigente" if vigente else "histórica",
        "resumen": f"Corte {meta['fecha_corte']}, {meta['configuracion']['version']}, lotes {', '.join(meta['lotes'])}.",
    }
    p.wiki.joinpath("runs").mkdir(parents=True, exist_ok=True)
    ruta = p.wiki / "runs" / f"{run_id}.md"
    nueva = not ruta.exists()
    ruta.write_text(_pagina(pm, cuerpo), encoding="utf-8")
    # Las demás páginas de corrida dejan de ser vigentes (solo cambia el estado).
    for otra in (p.wiki / "runs").glob("*.md"):
        if otra != ruta and vigente:
            t = otra.read_text(encoding="utf-8")
            otra.write_text(t.replace("estado: vigente", "estado: histórica", 1), encoding="utf-8")
    if nueva:
        anexar_log(
            p,
            "corrida",
            run_id,
            [
                f"Corte {meta['fecha_corte']}, {meta['configuracion']['version']}, lotes {', '.join(meta['lotes'])}.",
                f"Validaciones {'OK' if meta['validaciones_ok'] else 'con fallos'}; {'vigente' if vigente else 'no vigente'}.",
                f"Spearman fuera de muestra {oos['spearman_score']} (línea base {oos['spearman_linea_base_seguidores']}).",
            ],
        )
    actualizar_indice(p)


def actualizar_indice(p: Proyecto) -> None:
    """Regenera las secciones del índice a partir del frontmatter de cada página."""
    ruta = p.wiki / "index.md"
    texto = ruta.read_text(encoding="utf-8")
    corte = texto.find("\n## Secciones")
    base = texto[:corte] if corte > 0 else texto.rstrip()
    base = re.sub(r"actualizado: \S+", f"actualizado: {date.today().isoformat()}", base, count=1)
    partes = [base.rstrip(), ""]
    for carpeta, nombre in SECCIONES.items():
        paginas = sorted((p.wiki / carpeta).glob("*.md"))
        partes.append(f"## Secciones · {nombre}")
        partes.append("")
        if not paginas:
            partes += ["Sin páginas todavía.", ""]
            continue
        partes += ["| Página | Resumen |", "|---|---|"]
        for pg in paginas:
            fm = frontmatter(pg.read_text(encoding="utf-8"))
            resumen = str(fm.get("resumen", "")).replace("|", "/")
            partes.append(f"| [{fm.get('titulo', pg.stem)}]({carpeta}/{pg.name}) | {resumen} |")
        partes.append("")
    ruta.write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")


def lint(p: Proyecto) -> list[str]:
    problemas: list[str] = []
    paginas = sorted(p.wiki.rglob("*.md"))
    enlazadas: set[Path] = set()
    for pg in paginas:
        texto = pg.read_text(encoding="utf-8")
        fm = frontmatter(texto)
        faltan = [c for c in CAMPOS_FRONTMATTER if c not in fm]
        if faltan:
            problemas.append(f"{pg.relative_to(p.raiz)}: frontmatter sin {', '.join(faltan)}")
        for destino in ENLACE_MD.findall(texto):
            if destino.startswith(("http://", "https://", "mailto:")):
                continue
            objetivo = (pg.parent / destino).resolve()
            if not objetivo.exists():
                problemas.append(f"{pg.relative_to(p.raiz)}: enlace roto → {destino}")
            enlazadas.add(objetivo)
        for destino in ENLACE_OBS.findall(texto):
            objetivo = (p.wiki / f"{destino}.md").resolve()
            if not objetivo.exists():
                problemas.append(f"{pg.relative_to(p.raiz)}: enlace roto → [[{destino}]]")
            enlazadas.add(objetivo)
        for d in sorted(set(re.findall(r"\bD(\d{2})\b", texto))):
            if not (p.wiki / "decisions" / f"D{d}.md").exists():
                problemas.append(f"{pg.relative_to(p.raiz)}: cita D{d} sin página de decisión")
    calidad = p.wiki / "quality" / "problemas.md"
    texto_calidad = calidad.read_text(encoding="utf-8") if calidad.exists() else ""
    for pg in paginas:
        for q in sorted(set(re.findall(r"\bQ(\d{2})\b", pg.read_text(encoding="utf-8")))):
            if f"| Q{q} |" not in texto_calidad:
                problemas.append(f"{pg.relative_to(p.raiz)}: cita Q{q} sin entrada en quality/problemas.md")
    for pg in paginas:
        if pg.name != "index.md" and pg.resolve() not in enlazadas:
            problemas.append(f"{pg.relative_to(p.raiz)}: página huérfana (nadie la enlaza)")
    for m in METRICAS:
        if not (p.wiki / "metrics" / f"{m.id}.md").exists():
            problemas.append(f"métrica {m.id} sin página en wiki/metrics/")
    return problemas
