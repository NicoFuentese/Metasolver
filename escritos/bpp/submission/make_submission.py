#!/usr/bin/env python3
r"""Arma los archivos para subir el paper a EJOR (Editorial Manager no acepta subcarpetas):
  out/source/  main.tex aplanado (todos los \input expandidos), references.bib, main.bbl, la figura y highlights.txt
  out/main_source.zip  lo mismo en un zip
  out/main.pdf, out/cover_letter.pdf
Compila el main aplanado para comprobar que da el mismo PDF.
uso: python3 make_submission.py   (desde escritos/bpp/submission)"""
import os, re, shutil, subprocess, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
SRC = os.path.join(OUT, "source")


def expand(path):
    txt = open(path, encoding="utf-8").read()
    out = []
    for line in txt.split("\n"):
        code = re.split(r"(?<!\\)%", line, maxsplit=1)[0]
        m = re.search(r"\\input\{([^}]+)\}", code)
        if m:
            f = m.group(1)
            f = f if f.endswith(".tex") else f + ".tex"
            inner = expand(os.path.join(PAPER, f)).rstrip("\n")
            line = code[:m.start()] + inner + code[m.end():]
        out.append(line)
    return "\n".join(out)


def run(cmd, cwd):
    subprocess.run(cmd, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(SRC)
    tex = expand(os.path.join(PAPER, "main.tex"))
    tex = tex.replace("{figures/croci_pallets}", "{croci_pallets}")
    assert "\\input{" not in tex
    open(os.path.join(SRC, "main.tex"), "w", encoding="utf-8").write(tex)
    for f in ["references.bib", "highlights.txt", "figures/croci_pallets.pdf"]:
        shutil.copy(os.path.join(PAPER, f), SRC)
    for _ in range(1):
        run(["pdflatex", "-interaction=nonstopmode", "main"], SRC)
        run(["bibtex", "main"], SRC)
        run(["pdflatex", "-interaction=nonstopmode", "main"], SRC)
        run(["pdflatex", "-interaction=nonstopmode", "main"], SRC)
    log = open(os.path.join(SRC, "main.log"), encoding="latin-1").read()
    bad = len(re.findall(r"undefined|^!", log, re.M))
    shutil.copy(os.path.join(SRC, "main.pdf"), os.path.join(OUT, "main.pdf"))
    keep = ["main.tex", "references.bib", "main.bbl", "croci_pallets.pdf", "highlights.txt"]
    for f in os.listdir(SRC):
        if f not in keep:
            os.remove(os.path.join(SRC, f))
    with zipfile.ZipFile(os.path.join(OUT, "main_source.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in keep:
            z.write(os.path.join(SRC, f), f)
    run(["pdflatex", "-interaction=nonstopmode", "-output-directory", OUT, "cover_letter.tex"], HERE)
    for f in os.listdir(OUT):
        if f.startswith("cover_letter.") and not f.endswith(".pdf"):
            os.remove(os.path.join(OUT, f))
    print("main aplanado: %d problemas en el log (undefined o errores)" % bad)
    print("listo:", sorted(os.listdir(OUT)), sorted(os.listdir(SRC)))


if __name__ == "__main__":
    main()
