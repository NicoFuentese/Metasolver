# Envío del paper a EJOR y registro en Zenodo

Paper: *A single container loader with learned priorities for the three-dimensional bin packing problem*
(Ignacio Araya y Nicolás Fuentes). Revista: **European Journal of Operational Research** (EJOR).
**Autor de correspondencia: Ignacio Araya** (ignacio.araya@pucv.cl).

Orden: primero Zenodo (para tener el DOI), después se pone el DOI en el paper y recién ahí se envía a EJOR.

## 0. Preparar los archivos

Desde la raíz del repositorio, con la rama `nico/bpp-mejoras` al día (`git pull`):

```bash
cd escritos/bpp/submission
python3 make_submission.py   # out/main.pdf, out/cover_letter.pdf, out/main_source.zip (LaTeX aplanado)
bash make_zenodo.sh          # out/BSG_BPP_<commit>.zip, el archivo para Zenodo
```

En Windows se puede correr en Git Bash o WSL (necesita git, python3 y pdflatex con elsarticle).
`main.pdf`, `cover_letter.pdf` y `main_source.zip` ya quedan en el repositorio; el zip de Zenodo (18 MB) no.

**Qué deja fuera el zip de Zenodo** (no se puede redistribuir o no es del paper):
- `escritos/` (borradores), `results/server`, `problems/clp/benchs/ULD` y `BR` (otros proyectos);
- todo lo que permite reconstruir las instancias industriales de Elhedhli et al. (2019): `results/bpp/campaigns/instances/ind_train`
  (cajas remuestreadas) y `results/bpp/ind_single/sol` (soluciones con las medidas de las cajas).

## 1. Zenodo (Nico)

1. Entrar a <https://zenodo.org> (se puede con la cuenta de GitHub o ORCID) → **New upload**.
2. **Reservar el DOI antes de publicar**: en "Digital Object Identifier", responder que no tienes DOI y pulsar **Get a DOI now!**.
   **Mándale ese DOI a Ignacio altiro**: hay que ponerlo en la sección de disponibilidad del paper antes de enviarlo.
3. **Files**: subir `out/BSG_BPP_<commit>.zip`.
4. **Metadatos**:
   - *Resource type*: Software.
   - *Title*: `Code, instances and results for "A single container loader with learned priorities for the three-dimensional bin packing problem"`
   - *Creators*: Araya, Ignacio y Fuentes, Nicolás, los dos con afiliación *Pontificia Universidad Católica de Valparaíso*
     (agregar los ORCID si los tienen).
   - *Description*: el texto de abajo.
   - *Version*: `1.0`. *Publisher*: Zenodo. *Language*: English.
   - *License*: **GNU General Public License v3.0** (la misma del repositorio, `License.md`).
   - *Keywords*: three-dimensional bin packing; container loading; beam search; squeaky wheel optimisation; set covering; load bearing.
   - *Related works*: "Is supplement to" → `https://github.com/NicoFuentese/Metasolver` (tipo: Software).
     Cuando el paper salga publicado, se agrega su DOI con "Is supplement to" (se puede editar sin crear versión nueva).
5. **Publish**. Una vez publicado no se pueden cambiar los archivos (solo crear una versión nueva), así que revisar antes.
6. Avisar a Ignacio el DOI y el enlace del registro.

Texto para *Description*:

> Source code, instances and result files of the paper "A single container loader with learned priorities for the
> three-dimensional bin packing problem" (I. Araya and N. Fuentes). The archive contains the C++ implementation
> (BSG_BPP, built on the Metasolver framework; `problems/clp`), the instance generators and converters (`tools/instances`),
> the experiment runners, the independent solution checker (`problems/clp/validate_bpp.py`), the scripts that build every
> table and figure of the paper (`tools/analysis`), the instances of Martello, Pisinger and Vigo (2000) and the generated
> instances (`problems/clp/benchs/MPV`, `results/bpp/campaigns/instances`), and the result files of all the experiments
> (`results/bpp`). The industrial instances of Elhedhli, Gzara and Yildiz (2019) are not included; they are available from
> those authors on request. The instances of Feng, Moon and Shin (2015) and of Croci et al. (2026) are not included either;
> the converters for all of them are. Build instructions are in `README.md`.

## 2. Poner el DOI en el paper (lo hacemos nosotros)

Con el DOI, se actualiza `escritos/bpp/availability.tex` (el código y los resultados quedan citados por el DOI de Zenodo;
GitHub queda como repositorio de desarrollo), se recompila y se corre otra vez `python3 make_submission.py`.
El zip de Zenodo no cambia, porque no incluye `escritos/`.

## 3. Envío a EJOR

Se envía desde la página de la revista en ScienceDirect (*Submit your article*), en Editorial Manager.
Si lo sube Nico, en la sección de autores **hay que marcar a Ignacio como autor de correspondencia**;
si el sistema no lo permite, conviene que lo envíe Ignacio desde su cuenta.

Datos del formulario:
- **Article type**: research paper (artículo regular).
- **Section / classification**: *Discrete Optimization* o *Production, Manufacturing, Transportation and Logistics*;
  mirar en qué sección salieron Guesser et al. (2026) o Croci et al. (2026) en EJOR y usar la misma.
- **Title** y **Abstract**: copiar de `main.tex`.
- **Keywords** (mismas y en el mismo orden que en el manuscrito; la primera de la lista de EJOR):
  Packing; three-dimensional bin packing; beam search; squeaky wheel optimisation; set covering.
- **Authors**: Ignacio Araya (correspondencia) y Nicolás Fuentes, PUCV, Avenida Brasil 2950, Valparaíso, Chile.
- **CRediT** (lo deciden los autores; sugerencia): Ignacio Araya: Conceptualization, Methodology, Software, Writing – original draft,
  Writing – review & editing, Supervision. Nicolás Fuentes: Software, Investigation, Validation, Data curation, Writing – review & editing.
- **Funding**: el proyecto o beca que corresponda, o "This research did not receive any specific grant…".
- **Declaration of interest**: el formulario de Elsevier genera el documento; no hay conflictos (ya está en el manuscrito).
- **Data availability**: "Data and code are shared at" + el DOI de Zenodo.
- **Generative AI**: ya está la declaración en el manuscrito (sección antes de los apéndices).
- **Suggested reviewers** (opcional; buscar sus correos institucionales): Andreas Bortfeldt (Bortfeldt y Wäscher, 2013),
  Thiago Alves de Queiroz (Guesser et al., 2026), Ramón Álvarez-Valdés (Parreño et al., 2010), Teodor Gabriel Crainic (Crainic et al., 2008, 2009).

Archivos a subir:

| Archivo | Tipo en Editorial Manager |
|---|---|
| `out/cover_letter.pdf` | Cover Letter |
| `highlights.txt` (en `escritos/bpp/`) | Highlights |
| `out/main.pdf` | Manuscript |
| `out/main_source.zip` (o sus archivos sueltos de `out/source/`) | LaTeX source files |
| Declaración de intereses generada por Elsevier | Declaration of Interest Statement |

Antes de aprobar el PDF que genera el sistema, revisar que las tablas, la figura de los pallets y las referencias salgan bien.
