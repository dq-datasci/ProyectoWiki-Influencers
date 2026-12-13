"""Una corrida completa: huellas → staging → métricas → scores → validaciones → salidas inmutables."""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import subprocess
from dataclasses import dataclass
from datetime import UTC, date, datetime
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from . import metricas, scores, staging
from .lotes import verificar_huellas
from .proyecto import Proyecto

COLUMNAS_PROHIBIDAS = {"nombre", "organizacion", "latitud", "longitud"}  # AGENTS.md §3.7
ARCHIVOS_RESULTADO = (
    "ranking_influencia.csv",
    "valor_seguidor.csv",
    "valor_por_cuenta.csv",
    "sensibilidad_influencia.csv",
    "sensibilidad_valor_seguidor.csv",
    "validacion.json",
)


@dataclass
class Corrida:
    run_id: str
    carpeta: Path
    vigente: bool
    validaciones: dict
    metadata: dict


def _commit(raiz: Path) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(raiz), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        sucio = subprocess.run(
            ["git", "-C", str(raiz), "status", "--porcelain", "--", "src", "config"], capture_output=True, text=True
        )
        return r.stdout.strip() + ("-modificado" if sucio.stdout.strip() else "")
    except (OSError, subprocess.CalledProcessError):
        return "sin commit"


def _huella_resultados(carpeta: Path) -> str:
    h = hashlib.sha256()
    for nombre in ARCHIVOS_RESULTADO:
        h.update(nombre.encode())
        h.update((carpeta / nombre).read_bytes())
    return h.hexdigest()


def leer_vigente(p: Proyecto) -> dict | None:
    return json.loads(p.latest.read_text(encoding="utf-8")) if p.latest.exists() else None


def comparar(p: Proyecto, anterior_id: str, nuevo: pd.DataFrame, n: int) -> dict:
    ant = pd.read_csv(p.runs / anterior_id / "ranking_influencia.csv", index_col="usuario_id")
    comunes = ant.index.intersection(nuevo.index)
    top_ant = set(ant[ant.posicion <= n].index)
    top_nuevo = set(nuevo[nuevo.posicion <= n].index)
    delta = (ant.loc[comunes, "posicion"] - nuevo.loc[comunes, "posicion"]).sort_values()
    return {
        "corrida_anterior": anterior_id,
        "perfiles_comunes": int(len(comunes)),
        "perfiles_nuevos": int(len(nuevo.index.difference(ant.index))),
        f"altas_top{n}": sorted(top_nuevo - top_ant),
        f"bajas_top{n}": sorted(top_ant - top_nuevo),
        "spearman_score": scores.spearman(ant.loc[comunes, "score_influencia"], nuevo.loc[comunes, "score_influencia"]),
        "mayores_subidas": {k: int(v) for k, v in delta.tail(5).iloc[::-1].items() if v > 0},
        "mayores_bajadas": {k: int(v) for k, v in delta.head(5).items() if v < 0},
    }


def ejecutar(
    p: Proyecto,
    *,
    config: str = "metricas_v2.yaml",
    fecha_corte: date | None = None,
    run_id: str | None = None,
    marcar_vigente: bool = True,
) -> Corrida:
    cfg = p.config(config)
    fc = pd.Timestamp(fecha_corte or cfg["fecha_corte"])
    man = verificar_huellas(p)  # se detiene si un crudo cambió (AGENTS.md §3.4)
    st = staging.construir(p)
    staging.guardar(p, st)
    t = staging.a_fecha_corte(st, fc, cfg["censura_dias"])
    f = metricas.calcular(t, cfg["pesos_interaccion"])
    n = cfg["validacion"]["top_n"]
    var = cfg["validacion"]["variacion_pesos"]

    w_inf, w_val = cfg["score_influencia"], cfg["score_valor_seguidor"]
    f_val = f.assign(influencia_propia=f.pagerank)
    infl = scores.tabla_score(f, w_inf, "score_influencia")
    val = scores.tabla_score(f_val, w_val, "valor_seguidor")
    por_cuenta, resumen_v2 = scores.valor_por_cuenta(
        t["relaciones"], t["interacciones"], infl, val, cfg["valor_por_cuenta"], cfg["pesos_interaccion"]
    )

    rel_total = st.tablas["relaciones"]
    futuras = rel_total[rel_total.fecha_seguimiento > fc]
    oos = scores.fuera_de_muestra(f, infl.score_influencia.reindex(f.index), futuras.groupby("seguido_id").size(), n)
    sens_inf = scores.sensibilidad(f, w_inf, var, n, extra={"con calidad_media 0.15 (Q09)": {"calidad_media": 0.15}})
    sens_val = scores.sensibilidad(f_val, w_val, var, n)
    contraste = scores.contraste_verificado(f, infl.score_influencia.reindex(f.index), n)

    # Validaciones: invariantes que deben cumplirse en cualquier lote.
    pesos = t["interacciones"].tipo_interaccion.map(cfg["pesos_interaccion"])
    chequeos = {
        "integridad_referencial": all(st.conteos[e].get("huerfanos", 0) == 0 for e in st.conteos),
        "interacciones_previas_a_publicacion_cero": st.conteos["interacciones"]["previas_a_publicacion"] == 0,
        "suma_grado_entrada_igual_aristas": int(f.seguidores.sum()) == len(t["relaciones"]),
        "engagement_recibido_igual_actividad_realizada": round(f.engagement_ponderado.sum(), 6)
        == round(f.actividad_ponderada.sum(), 6)
        == round(float(pesos.sum()), 6),
        "un_score_por_perfil": len(infl) == len(val) == len(t["usuarios"]),
        "scores_en_0_1_sin_nulos": bool(
            infl.score_influencia.between(0, 1).all() and val.valor_seguidor.between(0, 1).all()
        ),
        "sin_datos_personales_en_salidas": not (COLUMNAS_PROHIBIDAS & (set(infl.columns) | set(val.columns))),
    }
    chequeos = {k: bool(v) for k, v in chequeos.items()}
    validaciones = {"bloqueantes": chequeos, "todas_ok": all(chequeos.values())}

    run_id = run_id or f"{fc.date().isoformat()}_{datetime.now(UTC):%Y%m%dT%H%M%S}"
    final = p.runs / run_id
    if final.exists():
        raise FileExistsError(f"La corrida {run_id} ya existe: las corridas no se sobrescriben")
    # Se escribe en una carpeta temporal y se renombra al final: una corrida que falla no deja restos.
    carpeta = p.runs / f".{run_id}.tmp"
    if carpeta.exists():
        shutil.rmtree(carpeta)
    carpeta.mkdir(parents=True)
    infl.to_csv(carpeta / "ranking_influencia.csv", lineterminator="\n")
    val.to_csv(carpeta / "valor_seguidor.csv", lineterminator="\n")
    por_cuenta.to_csv(carpeta / "valor_por_cuenta.csv", index=False, lineterminator="\n")
    sens_inf.to_csv(carpeta / "sensibilidad_influencia.csv", index=False, lineterminator="\n")
    sens_val.to_csv(carpeta / "sensibilidad_valor_seguidor.csv", index=False, lineterminator="\n")
    resultado = {
        "fuera_de_muestra_p1": oos,
        "contraste_verificado": contraste,
        "valor_por_cuenta": resumen_v2,
        "validaciones": validaciones,
    }
    (carpeta / "validacion.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    vigente_ant = leer_vigente(p)
    comparacion = comparar(p, vigente_ant["run_id"], infl, n) if vigente_ant else None
    if comparacion:
        (carpeta / "comparacion_vs_anterior.json").write_text(
            json.dumps(comparacion, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    aceptados = man[man.estado == "aceptado"]
    metadata = {
        "run_id": run_id,
        "fecha_corte": fc.date().isoformat(),
        "configuracion": {"archivo": cfg["_archivo"], "version": cfg["version"]},
        "lotes": sorted(aceptados.lote.unique().tolist()),
        "entradas": aceptados[["archivo", "sha256", "filas"]].to_dict(orient="records"),
        "commit": _commit(p.raiz),
        "python": platform.python_version(),
        "librerias": {lib: version(lib) for lib in ("pandas", "networkx", "scipy", "pyarrow", "pyyaml")},
        "conteos_staging": st.conteos,
        "conteos_a_fecha_corte": {k: int(len(v)) for k, v in t.items()},
        "publicaciones_censuradas": int(t["publicaciones"].flag_censura.sum()),
        "validaciones_ok": validaciones["todas_ok"],
        "huella_resultados": _huella_resultados(carpeta),
        "comparada_con": vigente_ant["run_id"] if vigente_ant else None,
    }
    (carpeta / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    carpeta.rename(final)
    carpeta = final

    vigente = marcar_vigente and validaciones["todas_ok"]
    if vigente:
        p.latest.write_text(json.dumps({"run_id": run_id, "ruta": f"runs/{run_id}"}, indent=2) + "\n", encoding="utf-8")
    return Corrida(run_id, carpeta, vigente, validaciones, metadata)
