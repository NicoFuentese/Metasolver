# Prompt de revisión del paper (3D-BPP)

Revisa el paper que está en `escritos/bpp` del repositorio (rama `nico/bpp-mejoras`). El documento principal es `main.tex`. Incluye `introduction.tex`, `related.tex`, `problem.tex`, `method.tex`, `experiments_bpp.tex`, `conclusions.tex`, `availability.tex`, `appendix_bpp.tex` y `appendix_tables.tex`. Las tablas de `tables/*.tex` las generan los scripts de `tools/analysis` (`make_tables_v2.py`, `an_v3.py`, `an_data_large.py`) a partir de `results/bpp`. Compila con `pdflatex main`, `bibtex main` y dos veces más `pdflatex main`, y lee también el PDF.

El objetivo es que el paper quede **consistente, sin redundancias y bien escrito**. No agregues resultados ni experimentos nuevos.

## 1. Consistencia de los números

- Cada número del resumen, la introducción, el texto de la Sección 5 y las conclusiones debe coincidir con la tabla o el archivo de resultados del que sale. Haz una lista de cada número que se repite en más de un lugar y comprueba que es el mismo en todos.
- Revisa en particular:
  - los totales de A en el benchmark de Martello, con y sin rotación;
  - los de B frente a LCGA (5.9%, la prueba pareada en 151 instancias);
  - el soporte (Tabla 6);
  - las instancias de Feng (26%, 7.1% sobre la cota);
  - los tiempos escalados (PassMark, el rango 107–137 s de Mahvash, 463 s de HGA-L).
- Un mismo dato debe tener el mismo redondeo y las mismas unidades en todas partes.
- Cada configuración debe aparecer con las mismas corridas en todas las tablas: A con T=14 s debe tener el mismo total en las Tablas 2 y 3, y B lo mismo en las Tablas 4, 5 y 6.
- Si un número del texto no coincide con su fuente, indica cuál es el correcto según `results/` o la tabla generada. No corrijas a mano un archivo de `tables/`: indica qué script habría que cambiar.

## 2. Consistencia de términos y notación

- Nombres: configuraciones A y B, BSG, el bucle *squeaky wheel*, la recombinación (*covering* y *partitioning*), el *harvest*, LCGA, HGA-L, BRKGA, GVND, SD, CG. Deben escribirse siempre igual y definirse una sola vez, antes de su primer uso.
- Símbolos: κ, τ, K, θ, T, α, β, γ, q, f_min, N_max. Tienen que significar lo mismo en el método, en la Tabla 1 y en los experimentos.
- Conjuntos de instancias: clases 1 y 4–8, clases 2 y 3, el *blind set*, el conjunto de desarrollo, las instancias industriales y las de Feng. Usa un solo nombre para cada uno.
- *Bins*, *containers* y *pallets*: el uso debe ser coherente, y cuando cambie según el benchmark, debe quedar explicado.
- No deben quedar referencias a una "versión anterior" o "earlier version" del método ni a intentos fallidos.

## 3. Redundancias

- Señala cada idea que se explica dos veces. Indica dónde conviene dejarla y qué frase se elimina en el otro lugar. Mira en especial:
  - la descripción de las instancias en la Sección 3 frente a la 5.1;
  - el criterio de soporte en la Sección 3 frente a 5.3;
  - el escalado de tiempos, en 5.1, la Tabla 2, la tabla de procesadores del apéndice y el pie de la Figura;
  - el reparto 0.8 T del presupuesto;
  - las contribuciones de la introducción frente a las conclusiones y el resumen.
- Las tablas del apéndice solo se citan para ver el detalle; el texto principal no debe analizar resultados que solo están en el apéndice.
- Los pies de tabla deben describir la tabla, no repetir el análisis del texto.

## 4. Referencias cruzadas y estructura

- Todas las `\ref` y `\citet` deben apuntar a lo que dicen, sin referencias indefinidas ni secciones que ya no existen. La Sección 5 tiene ahora 5.1 Setup, 5.2 Martello, 5.3 Industrial y 5.4 Feng.
- Cada tabla y figura debe citarse en el texto antes de aparecer, o cerca de donde aparece.
- Las tablas deben tener un formato homogéneo: encabezados agrupados por método, la mejor celda en negrita cuando corresponda, filas de sumas y tiempos separadas, y notas con †, ‡ y \* usadas igual en todas.
- La bibliografía no debe tener entradas sin citar, ni citas sin entrada, ni datos incompletos (volumen, páginas, DOI).

## 5. Redacción

- Inglés claro y directo: frases cortas, voz activa cuando ayude, un párrafo por idea.
- Nada de adjetivos promocionales ("novel", "powerful", "significantly" sin prueba estadística).
- Las afirmaciones de novedad deben ser prudentes y precisas: "to our knowledge", y solo sobre lo que se verificó.
- Revisa gramática, artículos, concordancia, tiempos verbales (presente para lo que el paper muestra, pasado para lo que se hizo), guiones y rangos (`--`), espacios antes de unidades y `\%`.
- Señala las frases demasiado largas o con varias subordinadas y propón una versión más corta.
- El resumen debe poder leerse solo, sin símbolos sin definir.

## Formato de la respuesta

Entrega una lista ordenada por severidad: primero los errores de números o de hechos, luego las inconsistencias, las redundancias y por último la redacción. Cada hallazgo debe tener:

1. archivo y línea (`archivo.tex:línea`);
2. el texto actual, citado de forma breve;
3. el problema, en una frase;
4. el reemplazo propuesto, listo para pegar, o la fuente correcta del número.

No reescribas el paper completo ni cambies el contenido técnico, los resultados o la estructura de secciones sin señalarlo explícitamente como propuesta. Al final, da un resumen de una línea por sección con su estado.
