"""The .sl simplified slides syntax."""

#
# Simplified slides syntax (.sl files)
#
# See README.md for the full syntax. Summary:
#
#   title: ...            header (before the first frame): title, author,
#   author: ...           institute, meeting, date, logos. Header lines starting
#   meeting: ...          with '\' go to the preamble (\usepackage, \newcommand)
#   date: ...             author: A. One, {B. Two} underlines the author in braces
#
#   # Frame title         new frame ('#' alone: frame without title)
#   #{c} Title            centre the content of the frame ('#{vc}': only vertically)
#   #! Big text           section frame
#   @backup               start backup slides
#   - item / 1. item      lists, nested by indentation
#   ! a.pdf b.pdf         row of plots (globs allowed; w=0.3 h=0.4 cols=3)
#   | a | b |             markdown table (w=0.8 h=0.5 scale=0.6 spec=lp{5cm} after the last '|' of the header)
#   ::: 0.6               columns (':::' alone closes them)
#   :::{c} 0.6            centre the column (like '#{c}'); {vc}: only vertically, {b}: bottom
#   ~  ~~  ~ 1cm  ~ fill  vertical space (0.3cm per '~', explicit size, or \vfill)
#   ```                   verbatim code block
#   $$ ... $$, \begin{..} raw LaTeX
#   % comment             full-line comment
#
#   @for var in a b c     repeat the lines until '@end', replacing {var}
#   @for f in plots/*.pdf   files: {f}, {f.stem}, {f.name}, {f.dir}, {f.ext}
#   @for v, u in a:x b:y    several variables
#   @for v in ['a', 'b']    a python expression: list, range(3), zip(..), dict, a name
#   @for k, v in units      a dict with two variables: (key, value)
#   @set units = {..}     python assignment in one line (for @for and {units[v]})
#   @python ... @end      run python: what it prints is inserted as .sl lines;
#                         names defined there can be used as {name}, {d[var]}
#
#   inline: $math$, **bold**, ==highlight==, `code`, [text](url), bare urls, ->, =>
#   '_', '&', '%', '#', '^' outside math/commands are escaped automatically
