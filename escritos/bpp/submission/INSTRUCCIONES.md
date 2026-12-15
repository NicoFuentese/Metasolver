# Envío del paper a EJOR y registro en Zenodo

Paper: *A single container loader with learned priorities for the three-dimensional bin packing problem*
(Ignacio Araya, Nicolás Fuentes y Gonzalo Tello). Revista: **European Journal of Operational Research** (EJOR).
**Autor de correspondencia: Ignacio Araya** (ignacio.araya@pucv.cl).

Orden: Ignacio hace público el repositorio, Nico arma Zenodo (para tener el DOI), se pone el DOI en el paper y recién ahí se envía a EJOR.

## 0. Repositorio público del paper

El código, las instancias que podemos redistribuir y los resultados del paper están en un repositorio limpio:
<https://github.com/rilianx/bsg-bpp> (rama `main`). Tiene solo BSG_BPP (incluido el código de ULD que comparte), las instancias de Martello,
las generadas (entre ellas las 160 industriales que Ignacio generó con el generador de Elhedhli et al.) y las de Feng et al. (convertidas), los scripts y los resultados que usa el paper; se comprobó que compila y que los scripts regeneran todas las tablas del paper
idénticas. No incluye las de Croci et al. (públicas en su repositorio).

**Antes de seguir, Ignacio tiene que hacerlo público** (Settings → General → Danger Zone → Change visibility → Public).

Para el envío a EJOR, desde la raíz de Metasolver con la rama `nico/bpp-mejoras` al día (`git pull`):

```bash
cd escritos/bpp/submission
python3 make_submission.py   # out/main.pdf, out/cover_letter.pdf, out/main_source.zip (LaTeX aplanado)
```

En Windows se puede correr en Git Bash o WSL (necesita python3 y pdflatex con elsarticle). Los tres archivos ya quedan en el repositorio.

## 1. Zenodo (Nico)

1. En <https://github.com/rilianx/bsg-bpp>, botón **Code → Download ZIP** (baja `bsg-bpp-main.zip`). Anota el commit que aparece arriba de la lista de archivos.
2. Entrar a <https://zenodo.org> (se puede con la cuenta de GitHub o ORCID) → **New upload**.
   No uses la integración automática con GitHub: el repositorio es de la cuenta de Ignacio y la subida manual permite reservar el DOI antes.
3. **Reservar el DOI antes de publicar**: en "Digital Object Identifier", responder que no tienes DOI y pulsar **Get a DOI now!**.
   **Mándale ese DOI a Ignacio altiro**: hay que ponerlo en la sección de disponibilidad del paper antes de enviarlo.
4. **Files**: subir `bsg-bpp-main.zip`.
5. **Metadatos**:
   - *Resource type*: Software.
   - *Title*: `Code, instances and results for "A single container loader with learned priorities for the three-dimensional bin packing problem"`
   - *Creators*: Araya, Ignacio; Fuentes, Nicolás y Tello, Gonzalo, los tres con afiliación *Pontificia Universidad Católica de Valparaíso*
     (agregar los ORCID si los tienen).
   - *Description*: el texto de abajo, con el commit que anotaste.
   - *Version*: `1.0`. *Publisher*: Zenodo. *Language*: English.
   - *License*: **GNU General Public License v3.0** (la del repositorio).
   - *Keywords*: three-dimensional bin packing; container loading; beam search; squeaky wheel optimisation; set covering; load bearing.
   - *Related works*: "Is identical to" → `https://github.com/rilianx/bsg-bpp` (tipo: Software).
     Cuando el paper salga publicado, se agrega su DOI con "Is supplement to" (se puede editar sin crear versión nueva).
6. **Publish**. Una vez publicado no se pueden cambiar los archivos (solo crear una versión nueva), así que revisar antes.
7. Avisar a Ignacio el DOI y el enlace del registro.

Texto para *Description*:

> Source code, instances and result files of the paper "A single container loader with learned priorities for the
> three-dimensional bin packing problem" (I. Araya, N. Fuentes and G. Tello), archived from https://github.com/rilianx/bsg-bpp
> (commit COMMIT). It contains the C++ implementation (BSG_BPP), the instance generators and converters, the experiment
> runner, the independent solution checker, the scripts that build every table and figure of the paper, the instances of
> Martello, Pisinger and Vigo (2000), the generated instances (among them the industrial instances made with the generator
> of Elhedhli, Gzara and Yildiz, 2019), the large instances of Feng, Moon and Shin (2015), and the result files of all the
> experiments. The instances of Croci et al. (2026) are not included; their converter is. Build and reproduction
> instructions are in README.md.

## 2. Poner el DOI en el paper (lo hacemos nosotros)

Con el DOI, se agrega a `escritos/bpp/availability.tex` y al README de `rilianx/bsg-bpp`, se recompila y se corre otra vez
`python3 make_submission.py`. El registro de Zenodo no cambia.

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
- **Authors**: Ignacio Araya (correspondencia), Nicolás Fuentes y Gonzalo Tello, PUCV, Avenida Brasil 2950, Valparaíso, Chile.
- **CRediT** (lo deciden los autores; sugerencia): Ignacio Araya: Conceptualization, Methodology, Software, Writing – original draft,
  Writing – review & editing, Supervision. Nicolás Fuentes: Software, Investigation, Validation, Data curation, Writing – review & editing.
  Gonzalo Tello: Software, Investigation, Writing – original draft.
- **Gonzalo Tello**: Editorial Manager pide el correo de cada coautor; hay que pedirle a Gonzalo su correo actual y confirmar su afiliación
  (en el paper figura como PUCV). Él recibirá un correo de EJOR para confirmar su autoría.
- **Funding**: ANID, FONDECYT Regular 1260159 (ya está en los agradecimientos del manuscrito).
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
