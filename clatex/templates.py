"""Templates of the generated files."""


# templates
template_sl = r"""title: TITLE
meeting: MEETING
%% author: Francisco Alonso     (default)
%% institute: UNLP/IFLP         (default)
%% logos: iflp_logo.pdf atlas_logo.pdf   (default, 'none' to remove)

# Introduction

- First item with math $\pt > 25$ GeV
  - Sub item
- Second item
~
Text after a small vertical space ('~', '~~', '~ 1cm', '~ fill')

# Plots

! plot1.pdf plot2.pdf
"""

template_python_fns = r"""
# functions
def bdoc():
    print(r'\documentclass[center,9pt,cm,aspectratio=169]{beamer}')
    print(r'\usetheme{mini}')
    print(r'\begin{document}')
    print(r'\centering')

def edoc():
    print(r"\end{document}")

def bframe(title=''):
    sanitized_title = title.replace('_', r'\_')
    print()
    print(r'\begin{frame}{%s}' % sanitized_title)
    print()

def eframe():
    print()
    print(r'\end{frame}')
    print()

def spc():
    print()

def vspace(arg):
    print(r'\vspace{%s}' % arg)

def text(_text):
    print(_text)

def img(width, path):
    print(r'\includegraphics[width=%s\textwidth]{%s}' % (width, path))

bf = bframe
ef = eframe
# ------
"""

template_python_before = r"""
bdoc()
"""

template_python_after = r"""
edoc()
"""

template_footer = r"""

\end{document}
"""

template_plain_header = r"""\documentclass{article}
\usepackage[utf8]{inputenc}

\begin{document}
"""

template_plots_header = r"""%% Created with clatex
\documentclass[center,10pt,cm,aspectratio=169]{beamer}

% basic style
\renewcommand\familydefault{\rmdefault}
\setbeamercolor*{frametitle}{bg=white,fg=black}
\setbeamertemplate{navigation symbols}{}

\begin{document}
\centering

"""

template_plots_cmp_2 = r"""
\begin{frame}{$title}
    \begin{minipage}{0.5\textwidth}
        \centering

        $label1

        \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{$plot1}

    \end{minipage}%
    \begin{minipage}{0.5\textwidth}
        \centering

        $label2

        \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{$plot2}
    \end{minipage}
\end{frame}
"""

template_plots_cmp_3 = r"""
\begin{frame}{$title}
    \begin{minipage}{0.32\textwidth}
        \centering

        $label1

        \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{$plot1}

    \end{minipage}%
    \begin{minipage}{0.32\textwidth}
        \centering

        $label2

        \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{$plot2}
    \end{minipage}%
    \begin{minipage}{0.32\textwidth}
        \centering

        $label3

        \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{$plot3}
    \end{minipage}

\end{frame}
"""

template_plots_cmp_4 = r"""
\begin{frame}{$title}
    \begin{minipage}{0.24\textwidth}
        \centering

        $label1

        \includegraphics[width=0.48\textwidth,height=0.9\textheight,keepaspectratio]{$plot1}

    \end{minipage}%
    \begin{minipage}{0.24\textwidth}
        \centering

        $label2

        \includegraphics[width=0.48\textwidth,height=0.9\textheight,keepaspectratio]{$plot2}
    \end{minipage}%
    \begin{minipage}{0.24\textwidth}
        \centering

        $label3

        \includegraphics[width=0.48\textwidth,height=0.9\textheight,keepaspectratio]{$plot3}

    \end{minipage}%
    \begin{minipage}{0.24\textwidth}
        \centering

        $label4

        \includegraphics[width=0.48\textwidth,height=0.9\textheight,keepaspectratio]{$plot4}
    \end{minipage}
\end{frame}
"""

template_table_header = r'''\documentclass{article}
\usepackage{graphicx}
\usepackage[landscape]{geometry}
\usepackage{multirow}
\usepackage{booktabs}
\begin{document}
\pagestyle{empty}
'''

template_tikz_header = r"""\documentclass{article}
\usepackage[utf8]{inputenc}
\usepackage{mathptmx}
\usepackage{tikz}
\usetikzlibrary{patterns}
\usepackage{xifthen}

%\usepackage{color}
\usepackage[active,pdftex,tightpage]{preview}
\PreviewEnvironment[]{tikzpicture}
\PreviewEnvironment[]{pgfpicture}
\DeclareSymbolFont{symbolsb}{OMS}{cmsy}{m}{n}
\SetSymbolFont{symbolsb}{bold}{OMS}{cmsy}{b}{n}
\DeclareSymbolFontAlphabet{\mathcal}{symbolsb}
\begin{document}
"""
