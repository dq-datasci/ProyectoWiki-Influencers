"""Rutas del proyecto y configuración versionada (AGENTS.md §2 y §4.4)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

RAIZ_POR_DEFECTO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Proyecto:
    raiz: Path = RAIZ_POR_DEFECTO

    @property
    def raw(self) -> Path:
        return self.raiz / "data" / "raw"

    @property
    def lotes(self) -> Path:
        return self.raw / "lotes"

    @property
    def manifiesto(self) -> Path:
        # Versionado en git: es estado de control, no se puede regenerar (D10 ajustada, ver wiki/decisions/D10).
        return self.raiz / "data" / "manifiesto_lotes.csv"

    @property
    def processed(self) -> Path:
        return self.raiz / "data" / "processed"

    @property
    def outputs(self) -> Path:
        return self.raiz / "data" / "outputs"

    @property
    def runs(self) -> Path:
        return self.outputs / "runs"

    @property
    def latest(self) -> Path:
        return self.outputs / "latest.json"

    @property
    def reports(self) -> Path:
        return self.raiz / "reports"

    @property
    def dashboards(self) -> Path:
        return self.raiz / "dashboards"

    @property
    def wiki(self) -> Path:
        return self.raiz / "wiki"

    def config(self, nombre: str = "metricas_v2.yaml") -> dict:
        ruta = self.raiz / "config" / nombre
        cfg = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        cfg["fecha_corte"] = date.fromisoformat(str(cfg["fecha_corte"]))
        cfg["_archivo"] = f"config/{nombre}"
        return cfg
