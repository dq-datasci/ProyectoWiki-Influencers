import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from influencia import metricas, staging
from influencia.corrida import COLUMNAS_PROHIBIDAS, ejecutar
from influencia.demo_incremental import ejecutar_demo
from influencia.lotes import HuellaAlterada, registrar_lote, validar_contrato, verificar_huellas
from influencia.proyecto import Proyecto
from influencia.wiki import lint

REPO = Proyecto()


@pytest.fixture
def copia(tmp_path: Path) -> Proyecto:
    """Copia mínima del proyecto con L0000 registrado y sin corridas."""
    for rel in ("config", "data/raw", "wiki"):
        shutil.copytree(REPO.raiz / rel, tmp_path / rel)
    shutil.copy2(REPO.manifiesto, tmp_path / "data" / "manifiesto_lotes.csv")
    return Proyecto(tmp_path)


def test_l0000_cumple_contratos_y_huellas_del_diccionario():
    man = verificar_huellas(REPO)
    l0 = man[man.lote == "L0000"].set_index("archivo")
    assert l0.loc["data/raw/usuarios.csv", "sha256"].startswith("8fc432955f43")
    assert (l0.estado == "aceptado").all()
    assert l0.filas.astype(int).to_dict() == {
        "data/raw/diccionario_datos.csv": 7,
        "data/raw/usuarios.csv": 650,
        "data/raw/relaciones.csv": 8133,
        "data/raw/publicaciones.csv": 5200,
        "data/raw/interacciones.csv": 35810,
    }


def test_contrato_detecta_errores():
    df = pd.read_csv(REPO.raw / "interacciones.csv", dtype=str, keep_default_na=False).head(20)
    assert validar_contrato("interacciones", df) == []
    malo = df.copy()
    malo.loc[0, "tipo_interaccion"] = "Retuit"
    malo.loc[1, "fecha_interaccion"] = "2025-13-40"
    errores = validar_contrato("interacciones", malo)
    assert any("tipo_interaccion" in e for e in errores) and any("fecha_interaccion" in e for e in errores)
    assert validar_contrato("interacciones", df.drop(columns=["tipo_interaccion"]))


def test_huella_alterada_detiene_todo(copia):
    ruta = copia.raw / "usuarios.csv"
    ruta.write_text(ruta.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(HuellaAlterada):
        verificar_huellas(copia)
    with pytest.raises(HuellaAlterada):
        ejecutar(copia, run_id="no-deberia-existir")
    assert not (copia.runs / "no-deberia-existir").exists()


def test_registro_idempotente(copia):
    r = registrar_lote(copia, copia.raw, "L0000", hoy=date(2026, 12, 13))
    assert r.aceptados == [] and len(r.ya_registrados) == 5


def test_banderas_y_conteos_coinciden_con_el_diagnostico():
    st = staging.construir(REPO)
    c = st.conteos
    assert [c[e]["filas_finales"] for e in ("usuarios", "relaciones", "publicaciones", "interacciones")] == [
        650,
        8133,
        5200,
        35810,
    ]
    assert c["relaciones"]["flag_previo_registro"] == 3687  # Q01
    assert c["publicaciones"]["flag_previo_registro"] == 1098
    assert c["interacciones"]["flag_previo_registro"] == 7359
    todo = staging.a_fecha_corte(st, pd.Timestamp("2026-12-31"), 14)
    f = metricas.calcular(todo, {"Me_gusta": 1, "Guardado": 2, "Comentario": 3, "Compartido": 4})
    assert f.mutuos_seguimiento.sum() == 2 * 106  # Q04: 106 pares mutuos
    assert f.seguidores.sum() == 8133


def test_corrida_determinista_y_sin_datos_personales(copia):
    a = ejecutar(copia, run_id="a", marcar_vigente=False)
    b = ejecutar(copia, run_id="b", marcar_vigente=False)
    assert a.validaciones["todas_ok"]
    assert a.metadata["huella_resultados"] == b.metadata["huella_resultados"]
    for archivo in ("ranking_influencia.csv", "valor_seguidor.csv"):
        cols = set(pd.read_csv(a.carpeta / archivo, nrows=1).columns)
        assert not (cols & COLUMNAS_PROHIBIDAS)
    with pytest.raises(FileExistsError):
        ejecutar(copia, run_id="a")


def test_solo_la_corrida_valida_queda_vigente(copia):
    c = ejecutar(copia, run_id="v1")
    assert c.vigente and json.loads(copia.latest.read_text())["run_id"] == "v1"
    otra = ejecutar(copia, run_id="v2", marcar_vigente=False)
    assert not otra.vigente and json.loads(copia.latest.read_text())["run_id"] == "v1"


def test_incremental_p3(tmp_path):
    r = ejecutar_demo(REPO, tmp_path / "copia")
    assert len(r["lote_valido"]["aceptados"]) == 4 and r["lote_valido"]["rechazados"] == {}
    assert r["lote_roto"]["aceptados"] == [] and r["lote_roto"]["rechazados"]
    assert r["idempotencia"] == {"ya_registrados_al_repetir": 4, "manifiesto_sin_cambios": True}
    assert r["crudos_l0000_intactos"] and r["corrida_anterior_intacta"]
    assert r["validaciones_ok"] and r["vigente"]
    for e in r["conteos_staging"].values():
        assert e["filas_leidas"] == e["duplicados_exactos"] + e["conflictos"] + e["filas_finales"]
    assert r["conteos_staging"]["interacciones"]["duplicados_exactos"] == 1
    assert r["conteos_staging"]["interacciones"]["conflictos"] == 1
    assert r["comparacion"]["perfiles_nuevos"] == 1


def test_wiki_sin_problemas():
    assert lint(REPO) == []
