# ¿Cuántas personas podrían ser mi audio twin de Spotify?

![Fotogramas del reel](assets/reel_preview.png)

Spotify me dijo que mi *audio twin* (la persona con el gusto musical más parecido al mío) tiene 25 años, es Piscis, escucha por la tarde y está **«cerca de Estocolmo»**. No dice quién es. Este repositorio convierte esa curiosidad en un problema de estimación con **datos públicos de Statistics Sweden (SCB)**:

> ¿Cuántas personas encajan con esas pistas, y cuánto me puedo fiar de ese número?

*English summary: a playful estimation exercise. Using public Statistics Sweden data, I estimate how many 25-year-old Pisces live near Stockholm (≈2,425, 90% interval 2,300–2,550), quantify the uncertainty with a 200,000-draw Monte Carlo simulation, and test two hypotheses about how Spotify could pair users, showing that the "twin" relation need not be mutual.*

## Resultados

| Pregunta | Resultado |
|---|---|
| Personas de 25 años en el condado de Estocolmo (sep-2026) | 28.694 |
| % de Piscis entre los nacidos en Suecia en 2001 | 8,66 % (los nacimientos no se reparten igual a lo largo del año) |
| **Piscis de 25 años en el condado (dic-2026)** | **≈ 2.425 (90 %: 2.296 – 2.554)** |
| Si «cerca» es el municipio / condado / condado + Uppsala | ≈ 1.121 / 2.425 / 2.944 |
| Fuente principal de incertidumbre | el % de Piscis entre los nacidos fuera de Suecia (≈ 47 % de la varianza): no hay datos publicados |
| Parejas mutuas (simulación de vecinos más cercanos) | entre el 17 % y el 67 %, según cómo se agrupen los gustos |

![Histograma Monte Carlo](results/montecarlo_piscis.png)

La conclusión más importante no es estadística: **lo que más cambia el número es qué significa «cerca de Estocolmo»** (casi ×3 entre el municipio y el condado más Uppsala), mucho más que el azar o cualquier supuesto del modelo.

## Método

1. **Definir el estimando** antes de tocar datos: personas residentes en el condado de Estocolmo en diciembre de 2026, nacidas entre el 19 de febrero y el 20 de marzo de 2001. Las otras definiciones de «cerca» se tratan como escenarios.
2. **Datos (SCB):** población mensual por edad, sexo y región; nacimientos por mes de 2001; país de nacimiento; crecimiento histórico de septiembre a diciembre (2012–2024).
3. **% de Piscis:** reparto de los nacimientos dentro de cada mes (uniforme frente a interpolado día a día).
4. **Monte Carlo (200.000 simulaciones):** en cada una se sortean la migración de septiembre a diciembre (bootstrap de los 13 años anteriores), la cuota de nacidos fuera, el % de Piscis en Suecia y el **prior** del % de Piscis entre los nacidos fuera, Uniforme(6,5 %; 8,7 %). Encima va el ruido binomial.
5. **Descomposición de la varianza:** qué incógnita pesa más, para saber dónde merecería la pena conseguir mejores datos.
6. **Hipótesis sobre el emparejamiento** (Spotify no publica el algoritmo):
   - *Vecinos más cercanos* sobre gustos simulados (`src/nn_sim.py`): ser el más parecido de alguien no es una relación simétrica.
   - *Llave de dos artistas* (`src/key_sim.py`): cuanta más gente comparte tu combinación de artistas, menos probable es que la elección sea mutua.

**Lo que más cambió el resultado no fue la estadística, sino los datos.** Con la población de 2024 salían 25.478 personas en la cohorte; con datos de septiembre de 2026, 28.694. Entre los 23 y los 25 años mucha gente se muda a Estocolmo, y usar datos antiguos metía un sesgo de ~10 %, mayor que toda la incertidumbre de la simulación. También hubo que leer bien las definiciones: la SCB entiende por «edad» la que se cumple durante el año, no la de una fecha concreta.

## Supuestos y límites

- La fecha de nacimiento de la cuenta de Spotify es la real (de ahí salen la edad y el signo).
- Las cifras son de residentes registrados, no de usuarios de Spotify.
- El prior de los nacidos fuera es un supuesto razonado, no un dato.
- Las simulaciones del emparejamiento usan datos sintéticos: ilustran mecanismos, no describen el sistema real de Spotify.
- El intervalo mide la incertidumbre **dentro del modelo**: lo que el modelo no incluye no aparece en él.

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python src/montecarlo.py     # usa la instantánea data/scb_snapshot.json → results/
python src/nn_sim.py         # hipótesis de vecinos más cercanos → results/nn_results.json
python src/key_sim.py        # hipótesis de la llave de dos artistas (imprime los resultados)
python src/fetch_data.py     # opcional: vuelve a descargar los datos de la API de la SCB
```

## Estructura

```
data/scb_snapshot.json   datos de la SCB usados en el análisis (descargados en diciembre de 2026)
src/fetch_data.py        descarga desde la API de la SCB
src/montecarlo.py        estimación, escenarios y simulación Monte Carlo
src/nn_sim.py            ¿es mutuo el vecino más cercano?
src/key_sim.py           emparejamiento por llave de dos artistas
results/                 resultados y gráfico
```

## Fuentes y créditos

- Datos: [Statistics Sweden (SCB), Statistikdatabasen](https://www.statistikdatabasen.scb.se/).
- Spotify es una marca de Spotify AB. Este es un ejercicio personal de divulgación, sin relación con Spotify.
- Hecho con ayuda de IA para programar, redactar, animar y poner voz; las preguntas y las decisiones son mías.

Esteban Calle · [LinkedIn](https://www.linkedin.com/in/esteban-calle-fernandez) · licencia MIT para el código.
