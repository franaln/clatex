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
- Builds outside the project: aux files, logs and generated `.tex` go to a per-directory folder
  in the user cache, `~/.cache/clatex/<dir>-<hash>` (`$XDG_CACHE_HOME`; `~/Library/Caches/clatex`
  on macOS). Only the pdf (and the `.slmap` of `.sl` slides) is written next to the input, so
  nothing extra is synced (CERNBox, Dropbox, ...). `clatex --build-dir` prints the folder,
  `--local` builds in `./.clatex` instead, `--nodir` next to the input (`--atlas` too).
- Incremental: the build dir is kept between compilations, and latex is run
  again only while the aux files change (like latexmk). Usually a single pass, ~3x faster.
  `-f` starts from a clean build dir, `-c` removes it, `--rm-tmp` removes it after compiling,
  `-a` forces a single pass.
- Preloaded latex (`.sl` slides): after each compilation the next latex run starts in the
  background, reads the preamble (beamer, theme, fonts: most of the time) and waits. The next
  compilation (`-w`, VS Code, or plain `clatex`) only typesets the slides: ~0.6 s instead of
  ~1.8 s. It is used only if the preamble, the latex command and the theme files did not change,
  and it stops by itself after 30 minutes unused. `--no-preload` turns it off.


## Install

clatex is a python package (no dependencies; `watchdog` only for `-w`) with the `mini` beamer
theme inside. Install it with [pipx](https://pipx.pypa.io) or [uv](https://docs.astral.sh/uv/),
which put the `clatex` command in the `PATH` in its own environment:

```bash
pipx install "clatex[watch] @ git+https://github.com/franaln/clatex"
uv tool install "clatex[watch] @ git+https://github.com/franaln/clatex"    # same, with uv
pipx install -e "./clatex[watch]"                 # from a checkout, editable (theme/code edits used directly)
```

Update with `pipx upgrade clatex` (`uv tool upgrade clatex`). From a checkout, a symlink to
`bin/clatex` in the `PATH` also works without installing.

It also needs LaTeX with `xelatex` (TeX Live), and for the theme the fonts below.

On macOS:

```bash
brew install pipx && pipx ensurepath
brew install --cask mactex                 # TeX Live: xelatex, beamer, unicode-math, Fira Math, Noto, pdfcrop
brew install --cask font-jetbrains-mono    # code font (optional: without it the default mono font)
```

Helvetica Neue comes with macOS. With BasicTeX instead of MacTeX, add the packages with
`sudo tlmgr install firamath noto fontspec unicode-math ...`. Homebrew's python refuses a global
`pip install` ("externally-managed-environment"): use pipx or uv.

Bash completion: add `eval "$(clatex --completion bash)"` to `~/.bashrc` (in zsh, to `~/.zshrc` after
`autoload bashcompinit && bashcompinit`).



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
%           author: A. One, {B. Two}     underlines the author in braces (e.g. the speaker)
%           logos: iflp_logo.pdf atlas_logo.pdf  ('none' to remove)
%           font: helvetica  (Helvetica Neue, Fira Math, JetBrains Mono; Noto Sans
%                 where Helvetica Neue is not installed) or noto
%           colours: teal  (see below; without it: the lavender band)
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
                                            Plots without w=/h= take all the height the text leaves
                                            (in a column: the height of the column); if they are
                                            limited by their width, the space left goes between
                                            the text and the plots

| Systematic | MM | EE | w=0.8               markdown table, options after the last '|':
                                            ('|' inside $...$ or `...` is not a column: $|\eta|$ works)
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
:::{c} 0.4                                  centre the column, vertically and horizontally (like
                                            '#{c}'); :::{vc} only vertically, :::{b} at the bottom
                                            (default: top, left aligned); all columns of the row
                                            get the height of the tallest (or what the plots take)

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
#{c} Title                                  centre the content of the slide, vertically and
                                            horizontally ('#{c}' alone: without title)
#{vc} Title                                 only vertically (lists stay left aligned)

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

#### Colours

`colours:` in the header sets every colour of the theme from one hue (computed in oklch,
so the band, table lines, code blocks and the accent of `==highlight==` and links are
steps of the same colour):

```
colours: teal            # blue, teal, forest, warm, plum, lavender, slate, red, or a hue 0-360
colours: forest strong   # band, title and section slides filled with the colour, white titles
colours: plum dark       # light text on dark slides
```

Without `colours:` the theme keeps its own colours (lavender band, red highlight).

![colours: palettes in light, strong and dark mode](docs/colours.svg)

(drawn by `docs/make_colours_svg.py` from `clatex/sl/colours.py` and, for `default`, the theme's
`.sty`: run it again after changing the colours)

#### Callouts, key numbers, steps and timeline

```
> plain remark                          soft box with a bar on the left
> bad: **The catch:** text             tones: note, good (ok), bad (warn); bold text in the
> good: **Fixed:** text                tone colour. A line with a tone starts a new box

stat: 19,742 | results with abstract | as of Dec 2026     key numbers in a row
stat: ==87,654== | figures linked                         highlighted (also 'stat accent:')

step: Collect | every public figure     numbered boxes joined by arrows
step accent: Link | each figure to its numbers

event: Oct 2026 | Problem raised | who raised it          horizontal timeline
event now: Today | This discussion                        highlighted
event next: 2027 | Shared benchmark                       hollow: planned
```

Fields are separated by ` | ` with spaces (so `$|\eta|$` is safe); consecutive lines of the
same kind form one block. Their colours follow `colours:`.

#### Check

After compiling, LaTeX errors and what does not fit are reported at the `.sl` line of the
slide (`file:line`, so the terminal or editor opens it), with the pdf page and the title:

```
Check: 3 problem(s)
  talk.sl:7: p.3 "Too many bullets": content too tall by 38pt (+17%): it goes off the bottom of the slide
  talk.sl:52: p.5 "Systematics": figure, table or column too wide by 24pt (+6%)
  talk.sl:57: p.6 "A very long title ...": title too long: shrunk to the smallest size, on two lines
```

It also finds lines that are too wide (with their text). Overflows under 1pt are not reported.
`--no-check` turns it off.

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
- templates of the syntax (plot, columns, table, callout, timeline, `@for`...): the `+` button,
  `Ctrl+Alt+A` or "clatex: Insert template" show the list; or type the name at the start of a line
  (`plot`, `columns`, `table`...) and accept the suggestion. Tab goes to the next field.
  They are in `vscode/templates.json`. The extension turns on `editor.quickSuggestions` for `.sl`
  files only (without word suggestions); change it in `"[clatex-sl]": {...}` of your settings;
- figure paths are updated when figures or `.sl` files are renamed/moved inside VS Code
  (`clatex.updateFiguresOnFileMove`: `prompt`, `always`, `never`). Globs are not changed.

For the sync clatex writes `.<name>.slmap` (pdf page → `.sl` line) next to the pdf.
Buttons in the editor title: insert a template, compile (`Ctrl+Alt+B`, forced) and preview (`Ctrl+Alt+V`).
Install or update it with (the first build downloads pdf.js into `vscode/media/pdfjs`):

```
python3 vscode/build_vsix.py
code --install-extension vscode/clatex-sl.vsix
```

After editing it, rebuild and reinstall, then run "Developer: Reload Window" in VS Code
(if VS Code keeps the old version: Extensions → ⋯ → Install from VSIX...).

## Beamer theme (minitheme)

The `mini` beamer theme (`clatex/minitheme/`: `beamerthememini.sty`, `physics.tex`, logos) is part of
the package. clatex adds it to `TEXINPUTS`, so edits to the theme are used directly (from a checkout or
an editable install).
Style: lavender title band, like the Marp theme `iflp-hep.css` (title slide, `#!` dividers and
Backup slide on full lavender, fixed-height title band, light table lines, dark code blocks).

Fonts: Helvetica Neue (text), Fira Math (math, via `unicode-math`) and JetBrains Mono (code);
with `font=noto` (or where Helvetica Neue is not installed) Noto Sans, Noto Sans Math and Noto Sans Mono.
To use it also with plain `xelatex`, install a copy in `~/texmf`:

```
cd clatex/minitheme && make install
```

## Code and tests

The code is the `clatex` package; the `clatex` command (`pyproject.toml`), or `bin/clatex` in a
checkout (also through a symlink in the `PATH`), only starts `clatex.cli.main`:

```
clatex/
  cli.py          command line, input types, watcher (-w)
  config.py       parsed arguments and paths shared by the modules
  latex.py        latex runs: passes until the aux files are stable, the log, errors
  inputs.py       generated tex for --plain, --tikz, --table, --plots, python scripts
  templates.py    templates of the generated files
  output.py, util.py
  sl/             .sl slides
    expand.py     @for and @python, .sl line of each frame
    inline.py     **bold**, ==highlight==, `code`, links, escaping
    blocks.py     lists, code, math, callouts, stat/step/event
    tables.py     markdown tables
    figures.py    plot grids
    layout.py     plots that take the height the text leaves
    colours.py    colours: palettes (oklch)
    convert.py    .sl -> beamer tex
    check.py      overflows and errors at their .sl line
  minitheme/      the mini beamer theme (package data)
```

Tests (standard library only, no latex needed), from the repo root:

```
python3 -m unittest discover -s tests -t .
```
