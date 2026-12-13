# Informe de la corrida `2025-10-01_20261213T120253`

Fecha de corte **2025-10-01** · configuración `config/metricas_v2.yaml` · lotes L0000 · commit `f9a4b61-modificado` · validaciones ✅ todas OK.

> Datos **sintéticos** (S1): los rankings demuestran un método, no describen un mercado real.

## P1 · ¿Qué cuentas tienen mayor potencial de influencia?

Score = combinación de percentiles de Seguidores, PageRank, Alcance mediano.

| posicion | usuario_id | usuario | nicho | score_influencia |
|---|---|---|---|---|
| 1 | USR0462 | brittanidicki0462 | Moda | 0.992308 |
| 2 | USR0447 | drgemmazulaufd0447 | Moda | 0.988308 |
| 3 | USR0181 | angellaboyer0181 | Moda | 0.986462 |
| 4 | USR0006 | osbornewuckert0006 | Viajes | 0.985231 |
| 5 | USR0378 | kiyacarroll0378 | Educación | 0.980923 |
| 6 | USR0159 | saveriorenner0159 | Educación | 0.979385 |
| 7 | USR0160 | dewardconnv0160 | Moda | 0.977846 |
| 8 | USR0185 | truestokesiv0185 | Moda | 0.976615 |
| 9 | USR0060 | mrslenoreluett0060 | Gastronomía | 0.973538 |
| 10 | USR0164 | dorthalittleph0164 | Educación | 0.970154 |

**Validación fuera de muestra** (observado): el score a la fecha de corte se compara con los 1573 seguidores que cada cuenta ganó después.

| Medida | Score | Línea base (solo seguidores) |
|---|---:|---:|
| Spearman con seguidores futuros | 0.5232 | 0.4951 |
| Precisión del top-20 | 0.25 | 0.2 |

El score se eligió en desarrollo entre 4 candidatos declarados de antemano (ganó `C3_red_y_alcance`) y se probó una sola vez: diferencia de Spearman contra la línea base, IC 95 % [0.0018, 0.0537]. La mejora es **pequeña**. El score con engagement (metricas_v1) quedó por debajo de la línea base: ver `reports/seleccion_p1/`.

**Líderes por nicho:**

| nicho | usuario_id | usuario | posicion | score_influencia |
|---|---|---|---|---|
| Deportes | USR0233 | ahbayer0233 | 17 | 0.951385 |
| Educación | USR0378 | kiyacarroll0378 | 5 | 0.980923 |
| Gastronomía | USR0060 | mrslenoreluett0060 | 9 | 0.973538 |
| Moda | USR0462 | brittanidicki0462 | 1 | 0.992308 |
| Tecnología | USR0562 | nikkihudson0562 | 20 | 0.944308 |
| Viajes | USR0006 | osbornewuckert0006 | 4 | 0.985231 |

**Contraste con `verificado`** (no entra al score, D05): 100% del top-20 está verificado frente a 23% de la población. El ranking reproduce una etiqueta ficticia muy ligada a los seguidores (Q07): es un aviso de circularidad, no una validación.

## P2 · ¿Qué perfiles son seguidores de alto valor?

Valor global (V1, D03) = percentiles de Actividad ponderada, Diversidad de autores, Reciprocidad de interacción, Profundidad, Influencia propia.

| posicion | usuario_id | usuario | nicho | valor_seguidor |
|---|---|---|---|---|
| 1 | USR0071 | embersteuber0071 | Educación | 0.963423 |
| 2 | USR0005 | juliannschaden0005 | Deportes | 0.904654 |
| 3 | USR0106 | madlynkiehn0106 | Moda | 0.897962 |
| 4 | USR0458 | martezhirthe0458 | Educación | 0.890538 |
| 5 | USR0525 | rodneywalkeriv0525 | Moda | 0.883885 |
| 6 | USR0270 | garnethermisto0270 | Gastronomía | 0.879385 |
| 7 | USR0508 | stevieemarddds0508 | Tecnología | 0.877923 |
| 8 | USR0576 | missjanellefee0576 | Deportes | 0.872231 |
| 9 | USR0483 | matiasgrady0483 | Viajes | 0.871846 |
| 10 | USR0288 | blazeparker0288 | Educación | 0.863808 |

**Valor para una cuenta concreta (V2, secundario):** en el top-20 de influencia se evaluaron 532 seguidores; en promedio solo el 17% interactúa con la cuenta que sigue (Q03). Detalle en `valor_por_cuenta.csv`.

## Sensibilidad de los pesos (±25 % por componente)

Escenarios que más mueven el top-20 de P1:

| escenario | solapamiento_top20 | spearman |
|---|---|---|
| con calidad_media 0.15 (Q09) | 0.9 | 0.9944 |
| seguidores +25% | 0.95 | 0.9991 |
| pagerank +25% | 0.95 | 0.9996 |

Escenarios que más mueven el top-20 de P2:

| escenario | solapamiento_top20 | spearman |
|---|---|---|
| profundidad +25% | 0.85 | 0.9987 |
| influencia_propia −25% | 0.85 | 0.9986 |
| reciprocidad_interaccion −25% | 0.9 | 0.9988 |

## Trazabilidad

- Filas a la fecha de corte: {'usuarios': 650, 'relaciones': 6560, 'publicaciones': 5200, 'interacciones': 35810}
- Publicaciones censuradas (< 14 días, D06): 0
- Huella de resultados: `381d2271472162e0…`
- Archivos: `data/outputs/runs/2025-10-01_20261213T120253/`
