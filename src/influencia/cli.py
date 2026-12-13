"""CLI del pipeline: `uv run influencia <comando>`."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from .proyecto import RAIZ_POR_DEFECTO, Proyecto


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="influencia", description=__doc__)
    ap.add_argument("--raiz", type=Path, default=RAIZ_POR_DEFECTO, help="Raíz del proyecto (por defecto, este repo)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("verificar", help="Comprueba las huellas SHA-256 de todos los lotes registrados")

    r = sub.add_parser(
        "registrar-lote", help="Registra un lote: L0000 (data/raw) o una carpeta data/raw/lotes/<AAAAMMDD>_<nn>"
    )
    r.add_argument("carpeta", type=Path)
    r.add_argument("--lote", help="Id del lote (por defecto, el nombre de la carpeta; L0000 para data/raw)")

    c = sub.add_parser("correr", help="Ejecuta una corrida completa y actualiza latest.json si todo valida")
    c.add_argument("--config", default="metricas_v2.yaml")
    c.add_argument("--fecha-corte", type=date.fromisoformat)
    c.add_argument("--run-id")
    c.add_argument("--no-vigente", action="store_true", help="No mover latest.json (corridas de prueba)")

    sub.add_parser(
        "seleccionar", help="Elige el score de P1 en desarrollo y lo prueba una vez (config/candidatos_p1.yaml)"
    )
    sub.add_parser("demo-incremental", help="Prueba P3 en una copia aislada; escribe reports/prueba_incremental/")
    sub.add_parser("informe", help="Regenera informe, dashboard y páginas de wiki de la corrida vigente")
    sub.add_parser("lint-wiki", help="Revisa enlaces rotos, páginas huérfanas y métricas sin página")

    a = ap.parse_args(argv)
    p = Proyecto(a.raiz.resolve())

    if a.cmd == "verificar":
        from .lotes import verificar_huellas

        man = verificar_huellas(p)
        print(f"OK: {len(man)} archivos registrados sin cambios")
    elif a.cmd == "registrar-lote":
        from .lotes import registrar_lote
        from .wiki import pagina_lote

        carpeta = a.carpeta.resolve()
        lote = a.lote or ("L0000" if carpeta == p.raw.resolve() else carpeta.name)
        res = registrar_lote(p, carpeta, lote)
        pagina_lote(p, res)
        print(json.dumps(res.__dict__, indent=2, ensure_ascii=False))
        return 1 if res.rechazados else 0
    elif a.cmd == "correr":
        from .corrida import ejecutar
        from .informe import publicar

        cor = ejecutar(p, config=a.config, fecha_corte=a.fecha_corte, run_id=a.run_id, marcar_vigente=not a.no_vigente)
        publicar(p, cor.run_id, actualizar_dashboard=cor.vigente)
        estado = "vigente" if cor.vigente else "NO vigente"
        print(f"Corrida {cor.run_id} ({estado}). Validaciones: {cor.validaciones}")
        return 0 if cor.validaciones["todas_ok"] else 2
    elif a.cmd == "seleccionar":
        from .seleccion import seleccionar

        print(json.dumps(seleccionar(p), indent=2, ensure_ascii=False))
    elif a.cmd == "demo-incremental":
        import tempfile

        from .demo_incremental import ejecutar_demo, informe_demo

        with tempfile.TemporaryDirectory() as tmp:
            r = ejecutar_demo(p, Path(tmp) / "copia")
        ruta = informe_demo(p, r)
        print(f"Informe: {ruta}")
        ok = r["crudos_l0000_intactos"] and r["corrida_anterior_intacta"] and r["validaciones_ok"]
        return 0 if ok and r["lote_roto"]["rechazados"] else 1
    elif a.cmd == "informe":
        from .corrida import leer_vigente
        from .informe import publicar

        publicar(p, leer_vigente(p)["run_id"], actualizar_dashboard=True)
    elif a.cmd == "lint-wiki":
        from .wiki import lint

        problemas = lint(p)
        for x in problemas:
            print("-", x)
        print(f"{len(problemas)} problemas")
        return 1 if problemas else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
