clatex
======

- Compile latex using pdflatex/xelatex
- Simplified and coloured output
- Compile tikz/tables directly to pdf (without preamble and cropping output)
- Add plots/pdfs together in a single slide set
- Create slides templates
- Simplified syntax for work slides (`.sl` files, see below)
- Create and compile slides from python script (very useful for plots and use loops)
- Watch for file changes and recompile
- Incremental: the build dir `.clatex` is kept between compilations, and latex is run
  again only while the aux files change (like latexmk). Usually a single pass, ~3x faster.
  `-f` starts from a clean `.clatex`, `-c` removes it, `--rm-tmp` removes it after compiling,
  `-a` forces a single pass.

To do:
- Improve documentation and examples


## Example of slides from python script

* slides.py:
```
bframe()
print('This is some text ...')
eframe()

bframe('Plots')
img(0.45, 'plot1.png')
img(0.45, 'plot2.png')
eframe()

for i in range(2):
    bframe(f'This is plot {i}')
    img(0.8, f'plot{i}.png')
    eframe()
```

* To compile
```
clatex slides.py
```


## Simplified slides (.sl)

Plain text file converted to beamer (mini theme) and compiled. Unknown things are
passed to LaTeX as they are, so any LaTeX command/macro can be used.

```
clatex --new talk      # creates talk.sl template
clatex talk.sl         # -> talk.pdf  (or just `clatex` if there is a single .sl in the dir)
clatex -w talk.sl      # recompile on every save
clatex talk.sl --onlytex -t talk.tex -k   # get the generated .tex (to tune it by hand)
```

````
title: Photon ID Combination\\update
meeting: Photon ID meeting
% defaults: author: Francisco Alonso, institute: UNLP/IFLP, date: \today
%           logos: iflp_logo.pdf atlas_logo.pdf  ('none' to remove)
\usepackage{xyz}           % header lines starting with '\' go to the preamble

# Frame title

- Item with math $\pt > 25$ GeV, **bold**, ==highlight==, `code_x`, -> and =>
  - nested by indentation (any extra spaces)
1. enumerate
- [link text](https://...) or a bare https://... url
- `_ & % # ^` are escaped automatically outside math and outside LaTeX commands

! plot1.pdf plot2.pdf                       row of plots (fit automatically)
! plots/sf_vs_pt__c_etabin*.pdf cols=3      globs, sorted naturally (6 plots -> 2x3)
! plot w=0.5                                only width (frac. of \textwidth), height follows the aspect ratio
! plot h=0.4                                only height (frac. of \textheight)
! plot w=0.5 h=0.4                          fit inside both (keeps the aspect ratio)

| Systematic | MM | EE | w=0.8               markdown table, options after the last '|':
                                            w=0.8 / h=0.5 resize to a fraction of the text width/height
                                            (like \resizebox; also w=10cm), scale=0.6 fixed scale
                                            (spec=lp{6cm} sets the column spec, for long text)
|---|:-:|--:|
| Closure | x | x |

::: 0.6                                     columns (width optional: split equally)
- text on the left
::: 0.4
! plot.pdf
:::                                         end of columns

~                                           vertical space between anything (0.3cm per '~': ~~ = 0.6cm)
~ 1cm                                       explicit size (~ 0.5 = 0.5cm, ~ -0.2 to tighten)
~ fill                                      push what follows to the bottom (\vfill)

$$ \epsilon = N_{pass}/N_{total} $$
\begin{tikzpicture} ... \end{tikzpicture}   environments are passed raw (also tabular, etc.)

```                                         verbatim code block (frame made fragile)
some command
```

% full-line comment

#! Big centered text                        section slide
#                                           frame without title

@backup                                     backup slides (numbering stops)
````

#### Generated slides: `@for` and `@python`

Before the conversion, loops and python blocks are expanded to plain `.sl` lines,
so the generated slides use the same syntax (plots, tables, lists, ...).

````
@for var in Reta Rphi weta2                 one slide per value; {var} is replaced
# Closure: {var}
! plots/closure_{var}_*.pdf
@end

@for f in plots/sf_*.pdf                    loop over files (natural order; also images/, figures/)
# {f.stem}                                  {f} path, {f.stem} {f.name} {f.dir} {f.ext}
! {f}
@end

@for var, unit in Reta:- Rphi:%             several variables, values joined with ':'
@for var in {variables}                     a python list (defined in a @python block)

@python                                     python code: what it prints is inserted as .sl
variables = ['Reta', 'Rphi']
units = {'Reta': '-', 'Rphi': '%'}
for eta in ['0.0-0.6', '0.6-1.37']:
    print(f'# SF, |eta| in [{eta}]')
    print(f'! plots/sf_*_eta{eta}.pdf cols=4')
@end
````

- Loops can be nested. `{name}` is replaced only for loop variables and names defined
  in `@python` blocks (also expressions like `{units[var]}`); other braces are left alone.
- Python names are shared by all the blocks of the file.
- Lines inside ```` ``` ```` code blocks are not expanded.
- Errors (missing `@end`, python exceptions) are reported with the line of the `.sl` file.

### VS Code extension

The `vscode/` directory has a small extension for `.sl` files:

- syntax colours and compile with clatex on save (`clatex.compileOnSave`);
- PDF preview beside the editor (pdf.js), reloaded after each compilation and
  synchronized with the editor (`clatex.previewSync`): the cursor shows its slide,
  scrolling the preview scrolls the editor, double click on a slide moves the cursor
  to its `#` line. `+`/`-`/`0` or Ctrl+wheel zoom, ←/→ change slide. Set
  `clatex.previewViewer` to `pdf.preview` to use the `vscode-pdf` extension instead (no sync);
- figure paths in `!` and `@for ... in` lines: completions (folders, `images/`, `figures/`),
  Ctrl+click to open, hover (png/jpg previews), warnings for missing files or globs without matches;
- figure paths are updated when figures or `.sl` files are renamed/moved inside VS Code
  (`clatex.updateFiguresOnFileMove`: `prompt`, `always`, `never`). Globs are not changed.

For the sync clatex writes `.<name>.slmap` (pdf page → `.sl` line) next to the pdf.
Buttons in the editor title: compile (`Ctrl+Alt+B`, forced) and preview (`Ctrl+Alt+V`).
Install or update it with (the first build downloads pdf.js into `vscode/media/pdfjs`):

```
python3 vscode/build_vsix.py
code --install-extension vscode/clatex-sl.vsix
```

After editing it, rebuild and reinstall, then run "Developer: Reload Window" in VS Code
(if VS Code keeps the old version: Extensions → ⋯ → Install from VSIX...).

## Beamer theme (minitheme)

The `mini` beamer theme (`minitheme/`: `beamerthememini.sty`, `physics.tex`, logos) lives in this repo.
clatex adds `minitheme/` to `TEXINPUTS`, so edits to the theme are used directly.
Style: lavender title band, like the Marp theme `iflp-hep.css` (title slide, `#!` dividers and
Backup slide on full lavender, fixed-height title band, light table lines, dark code blocks). The previous look is
available with `\usetheme[classic]{mini}`.

Fonts: Noto Sans (text), Noto Sans Math (math, via `unicode-math`) and Noto Sans Mono (code).
To use it also with plain `xelatex`, install a copy in `~/texmf`:

```
cd minitheme && make install
```

