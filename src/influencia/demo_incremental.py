"""Prueba incremental (P3) en una copia aislada del proyecto: los crudos reales no se tocan.

Crea dos lotes sintéticos (semilla fija) y comprueba que el proceso:
1. registra el lote válido y rechaza el que rompe el contrato;
2. cuenta duplicados exactos y conflictos sin perder filas;
3. es idempotente (registrar dos veces no cambia nada);
4. no altera los crudos ni la corrida anterior;
5. produce una corrida nueva comparada con la vigente.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .corrida import ejecutar
from .lotes import leer_manifiesto, registrar_lote
from .proyecto import Proyecto

SEMILLA = 20251130
CORTE_NUEVO = date(2025, 11, 30)


def _copia(origen: Proyecto, destino: Path) -> Proyecto:
    if destino.exists():
        shutil.rmtree(destino)
    for rel in ("config", "data/raw", "wiki"):
        shutil.copytree(origen.raiz / rel, destino / rel)
    (destino / "data" / "outputs" / "runs").mkdir(parents=True)
    shutil.copy2(origen.manifiesto, destino / "data" / "manifiesto_lotes.csv")
    vigente = json.loads(origen.latest.read_text(encoding="utf-8"))["run_id"]
    shutil.copytree(origen.runs / vigente, destino / "data" / "outputs" / "runs" / vigente)
    shutil.copy2(origen.latest, destino / "data" / "outputs" / "latest.json")
    return Proyecto(destino)


def _huella_carpeta(carpeta: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(carpeta.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(carpeta).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def crear_lotes(p: Proyecto) -> tuple[Path, Path]:
    rng = np.random.default_rng(SEMILLA)
    usuarios = pd.read_csv(p.raw / "usuarios.csv", dtype=str, keep_default_na=False)
    inter = pd.read_csv(p.raw / "interacciones.csv", dtype=str, keep_default_na=False)
    rel = pd.read_csv(p.raw / "relaciones.csv", dtype=str, keep_default_na=False)
    ids = usuarios.usuario_id.tolist()
    valido = p.lotes / "20251130_01"
    roto = p.lotes / "20251130_02"
    valido.mkdir(parents=True)
    roto.mkdir(parents=True)

    # Usuarios: uno nuevo y uno existente con nicho cambiado (conflicto: gana el lote nuevo).
    nuevo = usuarios.iloc[[0]].copy()
    nuevo[["usuario_id", "usuario", "fecha_registro", "nicho"]] = ["USR0651", "nuevoperfil0651", "2025-10-15", "Viajes"]
    cambiado = usuarios.iloc[[1]].copy()
    cambiado["nicho"] = "Tecnología" if cambiado.nicho.iloc[0] != "Tecnología" else "Moda"
    pd.concat([cambiado, nuevo]).to_csv(valido / "usuarios.csv", index=False)
    ids.append("USR0651")

    # Publicaciones nuevas de octubre-noviembre 2025.
    n_pub = 150
    fechas = pd.Timestamp("2025-10-02") + pd.to_timedelta(rng.integers(0, 45, n_pub), unit="D")
    pubs = pd.DataFrame(
        {
            "publicacion_id": [f"PUB{5201 + i:06d}" for i in range(n_pub)],
            "autor_id": rng.choice(ids, n_pub),
            "fecha_publicacion": fechas.strftime("%Y-%m-%d"),
            "tipo_contenido": rng.choice(["Video", "Imagen", "Carrusel", "Historia"], n_pub),
            "tema": rng.choice(["Educación", "Moda", "Viajes", "Tecnología", "Deportes", "Gastronomía"], n_pub),
            "calidad_contenido": rng.uniform(0.2, 0.95, n_pub).round(3),
            "impresiones": rng.integers(80, 2500, n_pub),
        }
    )
    pubs.to_csv(valido / "publicaciones.csv", index=False)

    # Interacciones nuevas (0–14 días después de publicar), más un duplicado exacto y un conflicto.
    n_int = 1200
    idx = rng.integers(0, n_pub, n_int)
    autores = pubs.autor_id.to_numpy()[idx]
    usuarios_int = rng.choice(ids, n_int)
    usuarios_int = np.where(usuarios_int == autores, "USR0651", usuarios_int)
    fi = pd.to_datetime(pubs.fecha_publicacion.to_numpy()[idx]) + pd.to_timedelta(rng.integers(0, 15, n_int), unit="D")
    nuevas = pd.DataFrame(
        {
            "interaccion_id": [f"INT{35811 + i:07d}" for i in range(n_int)],
            "usuario_id": usuarios_int,
            "publicacion_id": pubs.publicacion_id.to_numpy()[idx],
            "tipo_interaccion": rng.choice(
                ["Me_gusta", "Guardado", "Comentario", "Compartido"], n_int, p=[0.55, 0.15, 0.2, 0.1]
            ),
            "fecha_interaccion": fi.strftime("%Y-%m-%d"),
        }
    )
    nuevas = nuevas[
        nuevas.usuario_id != pubs.set_index("publicacion_id").loc[nuevas.publicacion_id, "autor_id"].to_numpy()
    ]
    duplicado = inter.iloc[[0]]
    conflicto = inter.iloc[[1]].copy()
    conflicto["tipo_interaccion"] = "Compartido" if conflicto.tipo_interaccion.iloc[0] != "Compartido" else "Me_gusta"
    pd.concat([nuevas, duplicado, conflicto]).to_csv(valido / "interacciones.csv", index=False)

    # Relaciones nuevas más 5 pares que ya existían (se conservan con su fecha original).
    n_rel = 200
    a, b = rng.choice(ids, n_rel), rng.choice(ids, n_rel)
    fr = pd.Timestamp("2025-10-02") + pd.to_timedelta(rng.integers(0, 59, n_rel), unit="D")
    nuevas_rel = pd.DataFrame({"seguidor_id": a, "seguido_id": b, "fecha_seguimiento": fr.strftime("%Y-%m-%d")})
    nuevas_rel = nuevas_rel[nuevas_rel.seguidor_id != nuevas_rel.seguido_id].drop_duplicates(
        ["seguidor_id", "seguido_id"]
    )
    pd.concat([nuevas_rel, rel.iloc[:5]]).to_csv(valido / "relaciones.csv", index=False)

    # Lote roto: le falta una columna obligatoria.
    nuevas.drop(columns=["tipo_interaccion"]).head(50).to_csv(roto / "interacciones.csv", index=False)
    return valido, roto


def ejecutar_demo(origen: Proyecto, destino: Path) -> dict:
    p = _copia(origen, destino)
    huella_raw_l0000 = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.raw.glob("*.csv"))}
    anterior = json.loads(p.latest.read_text(encoding="utf-8"))["run_id"]
    huella_anterior = _huella_carpeta(p.runs / anterior)

    valido, roto = crear_lotes(p)
    r1 = registrar_lote(p, valido, valido.name, hoy=CORTE_NUEVO)
    r2 = registrar_lote(p, roto, roto.name, hoy=CORTE_NUEVO)
    filas_manifiesto = len(leer_manifiesto(p))
    r1_otra_vez = registrar_lote(p, valido, valido.name, hoy=CORTE_NUEVO)

    cor = ejecutar(p, fecha_corte=CORTE_NUEVO, run_id=f"{CORTE_NUEVO.isoformat()}_demo_incremental")
    comp = json.loads((cor.carpeta / "comparacion_vs_anterior.json").read_text(encoding="utf-8"))
    resultado = {
        "lote_valido": {"aceptados": r1.aceptados, "rechazados": r1.rechazados},
        "lote_roto": {"aceptados": r2.aceptados, "rechazados": r2.rechazados},
        "idempotencia": {
            "ya_registrados_al_repetir": len(r1_otra_vez.ya_registrados),
            "manifiesto_sin_cambios": len(leer_manifiesto(p)) == filas_manifiesto,
        },
        "conteos_staging": cor.metadata["conteos_staging"],
        "crudos_l0000_intactos": huella_raw_l0000
        == {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.raw.glob("*.csv"))},
        "corrida_anterior_intacta": _huella_carpeta(p.runs / anterior) == huella_anterior,
        "corrida_nueva": cor.run_id,
        "vigente": cor.vigente,
        "validaciones_ok": cor.validaciones["todas_ok"],
        "comparacion": comp,
    }
    return resultado


def informe_demo(p: Proyecto, r: dict) -> Path:
    destino = p.reports / "prueba_incremental"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "resultado.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    c, st = r["comparacion"], r["conteos_staging"]
    ok = "✅" if r["crudos_l0000_intactos"] and r["corrida_anterior_intacta"] else "❌"
    filas = "\n".join(
        f"| {e} | {v['filas_leidas']} | {v['duplicados_exactos']} | {v['conflictos']} | {v['filas_finales']} |"
        for e, v in st.items()
    )
    md = f"""# Prueba incremental (P3)

Reproducible con `uv run influencia demo-incremental`: trabaja en una **copia temporal** del proyecto,
con dos lotes sintéticos (semilla {SEMILLA}); los crudos reales no se tocan.

| Comprobación | Resultado |
|---|---|
| Lote válido `20251130_01` | {len(r["lote_valido"]["aceptados"])} archivos aceptados |
| Lote roto `20251130_02` (le falta `tipo_interaccion`) | rechazado: {"; ".join(sum(r["lote_roto"]["rechazados"].values(), []))} |
| Registrar otra vez el mismo lote | {r["idempotencia"]["ya_registrados_al_repetir"]} archivos ignorados; manifiesto sin cambios: {r["idempotencia"]["manifiesto_sin_cambios"]} |
| Crudos de L0000 y corrida anterior intactos | {ok} |
| Corrida nueva `{r["corrida_nueva"]}` (corte {CORTE_NUEVO.isoformat()}) | validaciones {"OK" if r["validaciones_ok"] else "con fallos"}; vigente: {r["vigente"]} |

**Fusión sin pérdida de filas** (leídas = duplicados exactos + conflictos + finales):

| Entidad | Leídas | Duplicados exactos | Conflictos | Finales |
|---|---:|---:|---:|---:|
{filas}

**Cambios en el ranking de influencia** frente a `{c["corrida_anterior"]}`: Spearman {c["spearman_score"]},
{c["perfiles_nuevos"]} perfil nuevo, altas en el top-20 {", ".join(c["altas_top20"]) or "ninguna"},
bajas {", ".join(c["bajas_top20"]) or "ninguna"}.
"""
    ruta = destino / "informe.md"
    ruta.write_text(md, encoding="utf-8")
    return ruta
