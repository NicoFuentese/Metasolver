#!/usr/bin/env python3
"""Genera main_kindle.tex desde main.tex: pagina de 11x15 cm, tablas y figuras ajustadas al ancho y flotantes en su
lugar. Ejecutar despues de cada cambio de main.tex: python3 make_kindle.py"""
import os, re
d = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(d, "main.tex"), encoding="utf-8").read()
s = s.replace("\\documentclass[11pt]{article}", "\\documentclass[10pt]{article}", 1)
pre = r"""\usepackage[paperwidth=11cm,paperheight=15cm,margin=4mm,includeheadfoot,headheight=0pt,footskip=4mm]{geometry}
% version Kindle: tablas y figuras se reducen al ancho de la pagina
\usepackage{etoolbox}
\usepackage{adjustbox}
\BeforeBeginEnvironment{tabular}{\begin{adjustbox}{max width=\linewidth}}
\AfterEndEnvironment{tabular}{\end{adjustbox}}
\BeforeBeginEnvironment{tikzpicture}{\begin{adjustbox}{max width=\linewidth}}
\AfterEndEnvironment{tikzpicture}{\end{adjustbox}}
\setlength{\parindent}{1em}\sloppy
% flotantes donde se declaran (en paginas chicas se acumulan al final)
\usepackage{float}
\AtBeginDocument{%
  \let\origtable\table\let\endorigtable\endtable
  \renewenvironment{table}[1][]{\origtable[H]}{\endorigtable}%
  \let\origfigure\figure\let\endorigfigure\endfigure
  \renewenvironment{figure}[1][]{\origfigure[H]}{\endorigfigure}%
  \let\origalgorithm\algorithm\let\endorigalgorithm\endalgorithm
  \renewenvironment{algorithm}[1][]{\origalgorithm[H]}{\endorigalgorithm}}"""
s, k = re.subn(r"\\usepackage\[margin=2\.5cm\]\{geometry\}", lambda m: pre, s, count=1)
assert k == 1, "geometry line not found in main.tex"
s = "% VERSION KINDLE generada por make_kindle.py desde main.tex; no editar a mano.\n" + s
open(os.path.join(d, "main_kindle.tex"), "w", encoding="utf-8").write(s)
