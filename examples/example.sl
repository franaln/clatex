title: Efficiency measurement for photon identification
author: {Francisco Alonso}, Juan Perez
meeting: Group meeting
date: Dec 22, 2026
logos: iflp_logo.pdf atlas_logo.pdf
colours: slate

% font: helvetica      (default; 'noto' for Noto Sans)
% colours: teal        one hue for the whole theme: blue teal forest warm plum lavender
%                      slate red or 0-360, + 'strong' or 'dark'. Without it: lavender band
% Plots in figures/ (made by figures/make_plots.py): '! mass.pdf' finds figures/mass.pdf

#{vc} Overview

:::{vc} 0.6
- Efficiency measured with two independent methods
- Code and instructions: [example repository](https://example.org/efficiency)
- Binning:
  - $|\eta| = [0, 0.8], [0.8, 1.6], [1.6, 2.4]$
  - $\pt = [10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150]$ GeV
- Methods:
  - Method A: tag and probe (10-150 \gev)
  - Method B: template fit (15-150 \gev)
- Combination as a weighted average of both

::: 0.4

| Systematic | A | B | scale=0.9 spec={lcc}
|---|---|---|
| Closure | x | x |
| Background shape | | x |
| Fit range | | x |
| MC statistics | x | x |
| Tag selection | x | |

:::

# Signal peak

! mass.pdf


# Efficiency vs \pt

! eff_bin1.pdf eff_bin2.pdf

~~

- Both methods agree within uncertainties above 20 GeV
- Third $|\eta|$ bin and the scale factor map in the next slides

#{vc} Efficiency in all $|\eta|$ bins

! eff_bin*.pdf

# Inline markup
- `code`, **bold** and ==highlight==, $\epsilon \times A$, units like 25 \gev
- Arrow -> and implies =>, link https://example.org
1. Numbered
2. Second
   - nested bullet

$$ \epsilon = \frac{N_{pass}}{N_{total}} $$

```
python3 run.py --config config.json
```

# Callouts

> A plain remark: the numbers are preliminary.
> Lines without a tone continue the same box.

> note: **Note:** method B is used only above 15 \gev
> good: **Fixed:** closure within 0.3% for $|\eta| < 1.6$
> bad: **The catch:** the background shape dominates below 20 \gev

# The measurement in ==four numbers==

Inputs of the combination.

stat: 2 | methods combined
stat: 3 | $|\eta|$ bins
stat bad: 0.3% | largest closure uncertainty | as of this update
stat good: 0.1% | smallest closure uncertainty | as of this update

~

```
stat: 2 | methods combined
stat: 3 | $|\eta|$ bins
stat bad: 0.3% | largest closure uncertainty | as of this update
stat good: 0.1% | smallest closure uncertainty | as of this update
```

# How the combination is done

One sentence on what goes in and what comes out.

step: Measure | efficiencies with both methods
step: Systematics | per method and bin
step accent: Combine | weighted average per bin
step: Publish | scale factors and uncertainties

~~

```
step: Measure | efficiencies with both methods
step: Systematics | per method and bin
step accent: Combine | weighted average per bin
step: Publish | scale factors and uncertainties
```

~~

> note: Steps are joined by arrows; `step accent:` highlights one.

# Timeline

event: Spring | First samples | both methods set up
event: Summer | First results | method A, full range
event: Autumn | Method B added | above 15 \gev
event now: Today | This update | combination
event next: Next year | Release | recommendations

~ fill

```
event: Spring | First samples | both methods set up
event: Summer | First results | method A, full range
event: Autumn | Method B added | above 15 \gev
event now: Today | This update | combination
event next: Next year | Release | recommendations
```

# Tables, plot grids and spacing

::: 0.45
| Region | $|\eta|$ | SF |
|---|:-:|--:|
| Central | 0.0-0.8 | 0.987 |
| Central | 0.8-1.6 | 0.991 |
| Forward | 1.6-2.4 | 1.004 |

~
Columns: `:-:` centred, `--:` right aligned; `|` inside `$...$` is not a column
~~
Text after 0.6cm of space
::: 0.55

! eff_bin*.pdf cols=2

:::

#
Frame without title: `#` alone

% Generated slides: @for repeats the lines for each value (@set defines python names)
@set regions = {1: 'Central', 2: 'Intermediate', 3: 'Forward'}

@for i, region in regions
# Efficiency. {region} region
! eff_bin{i}.pdf map.pdf
@end

@backup

# Scale factor map
! map.pdf
