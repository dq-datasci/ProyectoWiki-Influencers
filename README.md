# AI-assisted BI with an LLM Wiki: plan, verify, compare

> **EN —** Can an AI coding agent plan a real BI project, and how do you know whether to trust it?
> I had a fresh Claude Code agent diagnose a social-network dataset and design a BI project using
> Andrej Karpathy's *LLM Wiki* pattern (`AGENTS.md` + a wiki the agent maintains + reusable skills),
> under strict rules: never touch raw data, implement nothing until the plan is approved. Then I
> **independently re-computed every figure** in its diagnosis (all matched), wrote a critical review
> of the plan, and **compared it against Codex** and a controlled re-run to separate tool effects from
> prompt effects.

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
| [`wiki/`](wiki/) | Base de conocimiento que mantiene el agente (objetivos, log, decisiones) | Agente |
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

## Reproducir

```bash
uv sync                       # Python 3.12, entorno aislado
uv run python -c "import pandas as pd; print(pd.read_csv('data/raw/usuarios.csv').shape)"
```

Para verificar que los datos crudos no cambiaron, compara las huellas SHA-256 de `data/raw/` con las
de `docs/data_dictionary.md` §1.

## Créditos y licencia

- Datos (`data/raw/`): del repositorio del curso [rubendcl/Influencers](https://github.com/rubendcl/Influencers)
  (Business Intelligence II, Universidad del Valle). Son **sintéticos**: no representan personas reales.
- Guía [`docs/llm-wiki.md`](docs/llm-wiki.md): copia del [gist de Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
- El resto (informes, configuración y documentación del proyecto): licencia [MIT](LICENSE).
  La licencia **no** cubre `data/raw/` ni `docs/llm-wiki.md`, que pertenecen a sus autores.

**Autor:** [David Quintela](https://github.com/dq-datasci)
