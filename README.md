# AI-assisted BI with an LLM Wiki: plan, verify, compare

> **EN —** Can an AI coding agent plan a real BI project, and how do you know whether to trust it?
> I had a fresh Claude Code agent diagnose a social-network dataset and design a BI project using
> Andrej Karpathy's *LLM Wiki* pattern (`AGENTS.md` + a wiki the agent maintains + reusable skills),
> under strict rules: never touch raw data, implement nothing until the plan is approved. Then I
> **independently re-computed every figure** in its diagnosis (all matched), wrote a critical review
> of the plan, and **compared it against Codex** and a controlled re-run to separate tool effects from
> prompt effects.
>
> **Then I built the approved MVP** (4 phases): versioned batch ingestion with SHA-256 manifest and
> schema contracts, immutable as-of runs, influence and follower-value scores, sensitivity analysis,
> an incremental-batch test, and a wiki the code keeps up to date. The influence score was **chosen on
> development windows and tested once out of sample**: it beats a "just count followers" baseline, but
> only by a little (Spearman 0.523 vs 0.495, 95% CI of the difference [0.002, 0.054]). An earlier
> engagement-heavy score did *worse* than the baseline, and that result is published too.
> **Dashboard:** https://dq-datasci.github.io/ProyectoWiki-Influencers/

**ES —** ¿Puede un agente de IA planificar un proyecto de BI, y cómo saber si confiar en él? Este
repositorio documenta la fase de diagnóstico y diseño de un proyecto de BI (influencia en redes
sociales) hecha por un agente de IA, y mi verificación y revisión crítica de ese trabajo.

## Qué contiene

| Ruta | Qué es | Autor |
|---|---|---|
| [`entrega/INFORME.pdf`](entrega/INFORME.pdf) | Revisión crítica del plan: verificación independiente, complejidad, uso de wiki y skills, propuesta de MVP | Yo |
| [`entrega_U3-T4/INFORME.pdf`](entrega_U3-T4/INFORME.pdf) | Contraste Claude Code vs Codex vs re-ejecución controlada | Yo |
| [`AGENTS.md`](AGENTS.md) | Reglas del proyecto para cualquier agente: datos crudos inmutables, reproducibilidad, versionado | Agente |
| [`docs/data_dictionary.md`](docs/data_dictionary.md) | Diccionario de datos con 17 problemas de calidad (Q01–Q17) y huellas SHA-256 | Agente |
| [`wiki/`](wiki/) | Base de conocimiento que mantiene el código y el agente: decisiones D01–D12, calidad Q01–Q17, métricas, lotes, corridas | Agente + código |
| [`src/influencia/`](src/influencia/) · [`tests/`](tests/) | Pipeline del MVP (CLI `influencia`) y pruebas | Yo, con Claude Code |
| [`reports/`](reports/) · [`dashboards/`](dashboards/) | Informe por corrida, selección del score, prueba incremental y tablero estático | Generado |
| [`.claude/skills/`](.claude/skills/) | 4 skills: ingerir-lote, ejecutar-corrida, mantener-wiki, perfilar-csv | Yo, con Claude Code |
| [`entrega/prompt_utilizado.md`](entrega/prompt_utilizado.md) · [`entrega/plan_agente.md`](entrega/plan_agente.md) | Prompt exacto y respuesta literal del agente | — |

## Hallazgos principales

- **El diagnóstico fue correcto.** Recalculé por mi cuenta las 11 afirmaciones numéricas clave
  (650 perfiles, 8 133 relaciones, 35 810 interacciones, problemas de calidad Q01, Q03, Q04, Q07,
  Q12, Q15…). Todas coinciden: no hubo cifras inventadas.
- **El hallazgo más valioso:** solo el **2,3 %** de las interacciones viene de un seguidor del autor.
  Las interacciones están casi desconectadas del grafo de seguidores, lo que obliga a redefinir qué es
  un "seguidor de alto valor".
- **Disciplina con las restricciones:** las huellas de `data/raw/` son idénticas antes y después, y
  no se implementó nada antes de aprobar el plan.
- **El riesgo es la sobreingeniería:** el agente diseñó 8 fases y 8 skills para un problema de unas
  50 000 filas. Propuse aprobarlo como un **MVP de 4 fases**.
- **Claude Code vs Codex:** las mismas cifras base con ambas herramientas. Codex fue más conciso (plan
  en un archivo y un README por carpeta); Claude fue 2–3 veces más extenso y con más decisiones técnicas.
  Parte de la diferencia viene de **cómo se da el prompt**, no solo de la herramienta (ver la re-ejecución
  en la rama `experimento-u3t4`).

## Resultados del MVP

- **P1 (influencia):** score `metricas_v2` = percentiles de seguidores (0,4), PageRank (0,2) y alcance
  mediano (0,4). Elegido entre 4 candidatos declarados antes de la prueba final ([D12](wiki/decisions/D12.md)).
  Mejora a la línea base por poco; las métricas de engagement no anticiparon crecimiento.
- **P2 (seguidores de alto valor):** valor global por actividad ponderada, diversidad, reciprocidad,
  profundidad e influencia propia. Solo ~17 % de los seguidores del top-20 interactúa con la cuenta que
  sigue (Q03), así que el "valor para una cuenta" se publica aparte.
- **P3 (datos nuevos):** lote válido aceptado, lote roto rechazado, registro idempotente, crudos y
  corrida anterior intactos y comparación automática del ranking ([informe](reports/prueba_incremental/informe.md)).
- Con ±25 % en cualquier peso, el top-20 conserva al menos 85 % de sus perfiles.
- Aviso honesto: el 100 % del top-20 está "verificado" frente al 23 % de la población. Es una etiqueta
  ficticia ligada a los seguidores, así que el ranking la reproduce: es circularidad, no validación.

## Reproducir

```bash
uv sync                                   # Python 3.12, entorno aislado
uv run influencia verificar               # huellas SHA-256 de data/raw/ contra el manifiesto
uv run influencia correr --no-vigente     # corrida nueva a 2025-10-01 (no mueve latest.json)
uv run influencia demo-incremental        # prueba P3 en una copia temporal
uv run influencia seleccionar             # rehace la selección del score de P1
uv run pytest -q && uv run influencia lint-wiki
```

## Créditos y licencia

- Datos (`data/raw/`): del repositorio del curso [rubendcl/Influencers](https://github.com/rubendcl/Influencers)
  (Business Intelligence II, Universidad del Valle). Son **sintéticos**: no representan personas reales.
- Guía [`docs/llm-wiki.md`](docs/llm-wiki.md): copia del [gist de Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
- El resto (código, informes, configuración y documentación del proyecto): licencia [MIT](LICENSE).
  La licencia **no** cubre `data/raw/` ni `docs/llm-wiki.md`, que pertenecen a sus autores.

**Autor:** [David Quintela](https://github.com/dq-datasci)
