---
name: sl-slides
description: Write or edit slides in clatex's simplified ".sl" syntax (plain text converted to beamer with the mini theme and compiled to PDF by clatex). Use when the user asks for slides, a talk, a presentation or a meeting update in .sl format or with clatex, edits a .sl file, or wants plots/tables/results turned into work slides.
---

# Writing slides in the `.sl` syntax (clatex)

A `.sl` file is plain text: a header, then frames that start with `#`. `clatex` turns it
into beamer (mini theme, 16:9, 9pt) and compiles it. **Anything it does not recognise is
passed to LaTeX unchanged**, so any LaTeX command or macro can be used inline.

## Workflow

0. If `clatex` is not in the `PATH`, tell the user and offer to install it (never install it
   without asking): `pipx install "clatex[watch] @ git+https://github.com/franaln/clatex"`.
   It also needs LaTeX with `xelatex`. Without them the `.sl` can be written but not compiled: say so.
1. Look for an existing `.sl` in the directory and copy its style (header, how plots are
   laid out). For a new talk run `clatex --new talk` (makes `talk.sl`) or write it by hand.
2. List the plots that exist (`ls`, `find ... -name '*.pdf'`) before writing `!` lines:
   use real paths or globs that match. Globs and `@for` also search `images/` and `figures/`.
3. Compile and check that it works:
   ```bash
   clatex talk.sl            # -> talk.pdf (just `clatex` if it is the only .sl here)
   ```
   `clatex -w talk.sl` recompiles on every save. To inspect the generated LaTeX:
   `clatex talk.sl --onlytex -t talk.tex -k`. `-f` forces a clean build.
4. If it fails, read the clatex error (it reports the `.sl` line for `@for`/`@python`
   problems), fix the `.sl`, compile again. Never edit the generated `.tex`.
5. Read the `Check:` lines after a successful build: LaTeX errors and what does not fit,
   as `talk.sl:LINE: p.N "Title": problem` (content too tall, figure/table/line too wide,
   title shrunk to two lines). Fix each one (fewer items, smaller `w=`/`h=`, split the
   slide, shorter title) until there are none. Code blocks that are too wide are not
   detected: keep code lines short.

## Header (before the first `#`)

```
title: Photon ID Combination\\update
author: A. One, {B. Two}
meeting: Photon ID meeting
% optional, with their defaults:
% date: \today               logos: iflp_logo.pdf atlas_logo.pdf ('none' to remove)
% fontsize: 9pt              aspect: 169
% font: helvetica (Helvetica Neue + Fira Math + JetBrains Mono; Noto where missing) or noto
% colours: teal              one hue for the whole theme: blue teal forest warm plum lavender
%                            slate red, or 0-360; + 'strong' (filled band) or 'dark'.
%                            Without it: lavender band, red highlight
\usepackage{xyz}
\newcommand{\sig}{\ensuremath{S/\sqrt{B}}}
```

`\\` in the title is a line break; `meeting` is shown with the date; lines starting with `\` go
to the preamble. Comments only work on their own line: never put `% ...` after a header value.

**Always write `author:`**: without it clatex puts its own default name (Francisco Alonso) on the
title page. Take the name from the user's other `.sl` files or `git config user.name`; if neither
gives it, ask. With several authors, braces underline one (e.g. the speaker).

A `title:` produces the title page. Without it there is no title page.

## Frames

| Line | Meaning |
|---|---|
| `# Title` | new frame (`#` alone: frame without title) |
| `#{c} Title` | frame with its content centred, vertically and horizontally |
| `#{vc} Title` | centred only vertically (lists stay left aligned); good for slides with little text |
| `#! Big text` | section/divider slide (large text, left aligned, on the full band colour) |
| `@backup` | start of the backup slides (numbering stops) |
| `% comment` | full-line comment (dropped) |

The frame title goes through the same inline markup as the text (`$\pt$`, `**bold**`...).

An option other than `c`/`vc` is an error. The old `@center`/`@vcenter` lines no longer exist.

## Body content

(The explanations on the right are notes for you, not part of the syntax: don't copy them.)

```
- Item with $\pt > 25$ \gev, **bold**, ==highlight==, `code_x`, -> and =>
  - nested by indentation
1. numbered item
- [link text](https://...) or a bare https://... url

! plot1.pdf plot2.pdf                 one row of plots, sized automatically
! plots/sf_vs_pt__c_etabin*.pdf cols=3   glob (natural sort), grid with 3 columns
! plot w=0.5                          width as fraction of \textwidth (height follows)
! plot h=0.4                          height as fraction of \textheight
! plot w=0.5 h=0.4                    fit inside both, aspect ratio kept
                                      (consecutive '!' lines = several rows; extension optional)
                                      Plots without w=/h= fill the height the text leaves (in
                                      columns: the column height), with the spare space between
                                      text and plots: don't add '~' around them or set h= to fit.

| Systematic | MM | EE | scale=0.6    markdown table; options after the last '|' of the header:
|---|:-:|--:|                         w=0.8 / h=0.5 (fraction, or w=10cm), scale=0.6, spec=lp{6cm}
| Closure | x | x |                   ('|' inside $...$ or `...` is not a column: $|\eta|$ is safe)

::: 0.6                               columns (width = fraction of the text width;
- text on the left                    omitted widths share what is left equally)
::: 0.4
! plot.pdf
:::                                   ':::' alone closes the columns
:::{vc} 0.4                           column option, before the width: {vc} centred vertically,
                                      {c} also horizontally, {b} at the bottom (default: top,
                                      left). Each column has its own; the row is as high as its
                                      tallest column (or the height its plots take)

~        0.3cm vertical space ('~~' = 0.6cm)
~ 1cm    explicit size (~ 0.5 = 0.5cm, ~ -0.2 to tighten)
~ fill   push what follows to the bottom (\vfill)

$$ \epsilon = N_{pass}/N_{total} $$   display math (may span lines; \[ ... \] too)
\begin{tikzpicture} ... \end{tikzpicture}   any environment is passed raw
plain text line                       a paragraph (inline markup applies)

> plain remark                         callout: soft box with a bar on the left
> bad: **The catch:** text            tones: note (accent), good (ok), bad (warn);
> good: **Fixed:** text               bold text takes the tone colour; a line with a
                                      tone starts a new box, other '>' lines continue it

stat: 19,742 | results with abstract | as of Dec 2026    key numbers in a row (max 4 per row)
stat: ==87,654== | figures linked     ==value== (or 'stat accent:', 'stat good:') highlights one

step: Collect | every public figure    numbered boxes joined by arrows (max 5 per row)
step accent: Link | each figure        'step accent:' highlights one

event: Oct 2026 | Problem raised | why  horizontal timeline, one line per event
event now: Today | This discussion     'now' highlighted, 'next' hollow (planned)
event next: 2027 | Shared benchmark
```

Fields of `stat:`, `step:` and `event:` are separated by ` | ` **with spaces**, so
`$|\eta|$` inside a field is safe. Consecutive lines of the same kind form one block.

Code block (the frame becomes fragile automatically):

````
```
egmce_ntuple -w grid -c config_ntuple.json
```
````

### Escaping rules

- `_ & % # ^` are escaped automatically outside `$...$` and outside LaTeX commands, so
  write `Eadded_Lr2` or `50%` directly in text. Inside math write normal LaTeX.
- `%` at the **start of a line** is a comment; in the middle of text it is a literal `%`.
- Paths inside `\img`, `\includegraphics`, `\href`, `\llink`, `\input`, `\ref`, `\cite`
  are copied raw (underscores are not escaped).
- A command followed by a space keeps the space: `\gam signal` works.

### Available macros (mini theme / `physics.tex`)

Units and kinematics: `\pt \pT \et \ET \met \MET \HT \abseta \TeV \GeV \MeV \gev \tev \rts`.
Particles: `\gam \gjet \vgam \wgam \zgam \ttgam \zee \zmm \wenu \wjets \zjets` and SUSY
(`\ninoone \chinoonepm \gravino \ggino`). Stats: `\cls \clsb \clb \pvalue`.
Layout helpers: `\img{0.4}{file}` (width fraction), `\cemph{text}` (accent colour, same as `==text==`),
`\llink{url}{text}`, `\centered{...}`, `\vsp`/`\ivsp` (±0.1cm) ... `\vsP`/`\ivsP` (±1cm).
Before inventing a macro check `physics.tex`; if it is missing there, define it in the header with
`\newcommand`.

### Reference files

This skill lives in the clatex repo, two levels above the skill's directory. Read them from the shell
(`cat <skill dir>/../../README.md`: the skill's directory may be a symlink):

- `README.md`: full syntax; `examples/example.sl`: every feature in use
- `clatex/minitheme/physics.tex`: physics macros

If they are not there, use https://github.com/franaln/clatex.

## Generated slides: `@for`, `@set` and `@python`

Expanded to plain `.sl` lines before the conversion (they can be nested).

```
@for var in Reta Rphi weta2          one copy per value; {var} is replaced
# Closure: {var}
! plots/closure_{var}_*.pdf
@end

@for f in plots/sf_*.pdf             files: {f} path, {f.stem} {f.name} {f.dir} {f.ext}
# {f.stem}
! {f}
@end

@for var, unit in Reta:- Rphi:%      several variables, values joined with ':'

@set units = {'Reta': '-', 'Rphi': '%'}      python assignment in one line

@for var, unit in units              a dict with two variables: key, value
@for var in units                    a name from @set/@python (no braces needed)
@for i in range(3)                   any python expression: list, range(..), zip(..), dict
@for name in ['Barrel region', 'Endcap']     a list: for values with spaces

@python                              what it prints is inserted as .sl lines
variables = ['Reta', 'Rphi']
units = {'Reta': '-', 'Rphi': '%'}
for eta in ['0.0-0.6', '0.6-1.37']:
    print(f'# SF, |eta| in [{eta}]')
    print(f'! plots/sf_*_eta{eta}.pdf cols=4')
@end
```

- `{name}` is replaced only for loop variables and names from `@set`/`@python` (also
  expressions like `{units[var]}`); other braces (LaTeX) are left alone.
- Every `@for` and `@python` needs its `@end`; `@set` has none.
- Prefer `@set` + `@for` over `@python` when only data is needed; use `@python` for computed text.
- Python names are shared by all blocks of the file. Lines inside ```` ``` ```` blocks are not expanded.
- `{f.stem}` of files often contains `_`: fine in titles/text (escaped automatically).

## Style guidelines for good work slides

- One message per slide; the title states it ("SFs agree with R21 within 1%" beats "Comparison").
- Short bullets (≤ ~2 lines), at most ~6 per slide, two nesting levels.
- Plots: let clatex size them. Use `cols=` for grids and `w=`/`h=` only when text shares the
  slide. Text + plot side by side: columns `:::{vc} 0.45` / `::: 0.55` (text centred on the plot).
- Slides with little content: `#{vc}` instead of `~` lines.
- Big tables: `scale=0.6` or `w=0.9`; long text cells: `spec=lp{6cm}`.
- Use `$...$` and the physics macros for physics quantities (`$\pt > 25$ \gev`, `$|\eta| < 2.37$`).
- Repetitive plot slides (per variable, per bin, per file) go in `@for` loops, not copy-paste.
- Supporting detail goes after `@backup`; use `#!` to divide long talks into parts.
- Keep `~` adjustments to a minimum; fix layout with columns and plot sizes first.

## Example

````
title: Photon ID efficiency\\status update
author: A. One
meeting: Photon ID meeting

# Overview

:::{vc} 0.6
- Run-2 data, release 22
- Methods:
  - Matrix method (50-1500 \gev)
  - Electron extrapolation (25-250 \gev)
- Combination with BLUE, no correlation between regions
::: 0.4
| Syst. | MM | EE | scale=0.7
|---|:-:|:-:|
| Closure | x | x |
| MC stat | x | |
:::

~ fill
==Main change:== MM used only for $\pt > 50$ \gev

#! Results

@set conversions = {'c': 'Converted', 'u': 'Unconverted'}

@for conv, name in conversions
# Efficiencies and SFs. {name}
! plots/fig_SF_vs_pt__{conv}_etabin*.pdf cols=3
@end

@backup

# Command used
```
egmce_ntuple -w grid -c config_ntuple.json
```
````
