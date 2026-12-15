"""Body of a frame as blocks: lists, code, math, figures, tables, callouts, stat/step/event."""

import re

from ..output import print_warn
from .figures import sl_parse_figure, sl_render_figures
from .inline import sl_inline, sl_re_bullet
from .tables import sl_render_table


def sl_render_list(lines):
    """ lines: list lines (bullets, continuations and blank lines) """
    out = []
    stack = []  # (indent, env)

    def close_to(indent):
        while stack and stack[-1][0] > indent:
            _, env = stack.pop()
            out.append('  ' * len(stack) + r'\end{%s}' % env)

    for line in lines:
        if not line.strip():
            continue
        vs = sl_vspace(line)
        if vs is not None:
            out.append('  ' * len(stack) + vs)
            continue
        m = sl_re_bullet.match(line)
        if m:
            indent = len(m.group(1).expandtabs(4))
            env = 'itemize' if m.group(2) in '-*+' else 'enumerate'
            close_to(indent)
            if stack and stack[-1][0] == indent and stack[-1][1] != env:
                close_to(indent - 1)
            if not stack or stack[-1][0] < indent:
                sep = '0.12cm' if not stack else '0.06cm'
                out.append('  ' * len(stack) + r'\begin{%s}\itemsep%s' % (env, sep))
                stack.append((indent, env))
            out.append('  ' * len(stack) + r'\item ' + sl_inline(m.group(3)))
        else:
            # continuation of the previous item
            out.append('  ' * len(stack) + '  ' + sl_inline(line.strip()))

    close_to(-1)
    return '\n'.join(out)

def sl_is_list_line(line):
    return sl_re_bullet.match(line) is not None

sl_re_vspace = re.compile(r'^(~+)(?:\s+(\S+))?$')

def sl_vspace(st):
    """ '~' -> 0.3cm, '~~' -> 0.6cm, '~ 1cm' / '~ -0.2' (cm) / '~ fill'. None if not a space line """
    m = sl_re_vspace.match(st.strip())
    if not m:
        return None
    arg = m.group(2)
    if arg is None:
        return r'\par\vspace{%.1fcm}' % (0.3 * len(m.group(1)))
    if arg == 'fill':
        return r'\par\vfill'
    if re.match(r'^-?[0-9.]+$', arg):
        arg += 'cm'
    return r'\par\vspace{%s}' % arg

#
# Callouts ('> bad: text') and story blocks: consecutive 'stat:', 'event:' or
# 'step:' lines, fields separated by ' | ', an optional modifier before ':'
#
SL_CALLOUT_TONES = {'note': 'note', 'good': 'good', 'ok': 'good', 'bad': 'bad', 'warn': 'bad'}

sl_re_story = re.compile(r'^(stat|event|step)(?:\s+(\w+))?\s*:\s*(.*)$')

sl_re_hl = re.compile(r'^==(.*)==$')

def sl_callout_tone(line):
    m = re.match(r'^>\s*(\w+):', line.strip())
    return SL_CALLOUT_TONES.get(m.group(1).lower()) if m else None

def sl_render_callout(lines):
    """ '> text' lines: one box. '> good:', '> bad:' (or warn:), '> note:' set the tone """
    tone = 'muted'
    paras = [[]]
    for k, line in enumerate(lines):
        t = line.strip()[1:].strip()
        m = re.match(r'^(\w+):\s*(.*)$', t)
        if k == 0 and m and m.group(1).lower() in SL_CALLOUT_TONES:
            tone = SL_CALLOUT_TONES[m.group(1).lower()]
            t = m.group(2)
        if t:
            paras[-1].append(sl_inline(t))
        elif paras[-1]:
            paras.append([])
    body = '\n\n'.join('\\\\\n'.join(p) for p in paras if p)
    return '\\begin{slcallout}{%s}\n%s\n\\end{slcallout}' % (tone, body)

def sl_story_fields(text, n):
    fields = [f.strip() for f in re.split(r'\s+\|\s+', text.strip())]
    return (fields + [''] * n)[:n]

def sl_render_story(kind, items):
    """ items: (modifier, text) of consecutive lines of one kind """
    n = len(items)
    out = []
    if kind == 'stat':
        cols = min(n, 4)
        out.append(r'\begin{slstats}{%d}' % cols)
        for mod, text in items:
            value, label, sub = sl_story_fields(text, 3)
            m = sl_re_hl.match(value)
            if m:
                value, mod = m.group(1), mod or 'accent'
            tone = {'accent': 'note', 'note': 'note', 'good': 'good', 'bad': 'bad'}.get(mod or '', None)
            if mod and tone is None:
                print_warn('stat %s: unknown (use accent, good or bad)' % mod)
            bg, fg = ('mini-%ssoft' % tone, 'mini-%s' % tone) if tone else ('mini-mutedsoft', 'mini-ink')
            out.append(r'\slstat{%s}{%s}{%s}{%s}{%s}' % (bg, fg, sl_inline(value), sl_inline(label), sl_inline(sub)))
        out.append(r'\end{slstats}')

    elif kind == 'step':
        cols = min(n, 5)
        out.append(r'\begin{slsteps}{%d}' % cols)
        for i, (mod, text) in enumerate(items):
            title, detail = sl_story_fields(text, 2)
            if mod not in (None, 'accent'):
                print_warn('step %s: unknown (use accent)' % mod)
            bg, frame = ('mini-notesoft', 'mini-notesoft') if mod == 'accent' else ('mini-paper', 'mini-rowline')
            arrow = 1 if (i + 1) % cols and i + 1 < n else 0
            out.append(r'\slstep{%s}{%s}{%d}{%s}{%s}{%d}' % (bg, frame, i + 1, sl_inline(title), sl_inline(detail), arrow))
        out.append(r'\end{slsteps}')

    else:  # event
        out.append(r'\begin{sltimeline}{%d}' % n)
        for i, (mod, text) in enumerate(items):
            date, title, detail = sl_story_fields(text, 3)
            state = mod or 'done'
            if state not in ('done', 'now', 'next'):
                print_warn('event %s: unknown (use now or next)' % state)
                state = 'done'
            out.append(r'\slevent{%d}{%s}{%s}{%s}{%s}' % (i, state, sl_inline(date), sl_inline(title), sl_inline(detail)))
        out.append(r'\end{sltimeline}')
    return '\n'.join(out)

def sl_blocks(lines):
    """ Body as a list of: tex strings, ('figs', [(files, opts)]) for plots that
    take the available height """

    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        st = line.strip()

        if not st:
            out.append('')
            i += 1

        elif st.startswith('%'):
            i += 1

        # vertical space
        elif sl_vspace(st) is not None:
            out.append(sl_vspace(st))
            i += 1

        # code block
        elif st.startswith('```'):
            j = i + 1
            code = []
            while j < n and not lines[j].strip().startswith('```'):
                code.append(lines[j])
                j += 1
            out.append(r'\begin{slcode}')
            out.append(r'\begin{Verbatim}[fontsize=\small]')
            out.extend(code)
            out.append(r'\end{Verbatim}')
            out.append(r'\end{slcode}')
            i = j + 1

        # raw latex environment
        elif re.match(r'^\\begin\{([^}]*)\}', st):
            env = re.match(r'^\\begin\{([^}]*)\}', st).group(1)
            depth = 0
            j = i
            while j < n:
                depth += lines[j].count(r'\begin{%s}' % env)
                depth -= lines[j].count(r'\end{%s}' % env)
                out.append(lines[j])
                j += 1
                if depth <= 0:
                    break
            i = j

        # display math
        elif st.startswith('$$') or st.startswith(r'\['):
            close = '$$' if st.startswith('$$') else r'\]'
            j = i
            block = [st[2:]]
            if close in st[2:]:
                block = [st[2:st.rfind(close)]]
            else:
                j += 1
                while j < n and close not in lines[j]:
                    block.append(lines[j])
                    j += 1
                if j < n:
                    block.append(lines[j][:lines[j].rfind(close)])
            out.append(r'\[' + '\n'.join(block).strip() + r'\]')
            i = j + 1

        # figures: lines without w= or h= take the available height
        elif st.startswith('!') and len(st) > 1:
            while i < n and lines[i].strip().startswith('!'):
                files, opts = sl_parse_figure(lines[i].strip())
                i += 1
                if not files:
                    continue
                if 'w' in opts or 'h' in opts:
                    out.append(sl_render_figures([(files, opts)], 1, True))
                elif out and isinstance(out[-1], tuple):
                    out[-1][1].append((files, opts))
                else:
                    out.append(('figs', [(files, opts)]))

        # table
        elif st.startswith('|'):
            tab = []
            while i < n and lines[i].strip().startswith('|'):
                tab.append(lines[i])
                i += 1
            out.append(sl_render_table(tab))

        # list
        elif sl_is_list_line(line):
            block = []
            while i < n:
                l = lines[i]
                if sl_is_list_line(l):
                    block.append(l)
                elif sl_vspace(l) is not None:
                    # space between items: keep it inside the list only if the list goes on
                    k = i + 1
                    while k < n and not lines[k].strip():
                        k += 1
                    if k < n and sl_is_list_line(lines[k]):
                        block.append(l)
                    else:
                        break
                elif l.strip() and l[0] in ' \t' and not l.strip().startswith(('!', '|', '```', '%')):
                    block.append(l)  # continuation
                elif not l.strip():
                    # keep the list open if it continues after the blank line
                    k = i
                    while k < n and not lines[k].strip():
                        k += 1
                    if k < n and (sl_is_list_line(lines[k]) or lines[k][0] in ' \t' or sl_vspace(lines[k]) is not None):
                        i = k
                        continue
                    break
                else:
                    break
                i += 1
            out.append(sl_render_list(block))

        # callout: consecutive '>' lines, a new box at each line with a tone
        elif st.startswith('>'):
            block = []
            while i < n and lines[i].strip().startswith('>'):
                if block and sl_callout_tone(lines[i]):
                    out.append(sl_render_callout(block))
                    block = []
                block.append(lines[i])
                i += 1
            out.append(sl_render_callout(block))

        # key numbers, timeline, process steps
        elif sl_re_story.match(st):
            kind = sl_re_story.match(st).group(1)
            items = []
            while i < n:
                m = sl_re_story.match(lines[i].strip())
                if not m or m.group(1) != kind:
                    break
                items.append((m.group(2).lower() if m.group(2) else None, m.group(3)))
                i += 1
            out.append(sl_render_story(kind, items))

        # plain text
        else:
            out.append(sl_inline(st))
            i += 1

    return out
