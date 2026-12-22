"""Generated slides: '@for' loops, '@set' lines and '@python' blocks, and the .sl line of each header."""

import os
import re
import glob

from ..output import print_warn
from .figures import sl_natural_key


#
# Generated slides: '@for ... @end' loops and '@python ... @end' blocks are
# expanded to plain .sl lines before the conversion
#
class SlItem(str):
    """ A loop value. For files: {f.stem}, {f.name}, {f.dir}, {f.ext} """
    @property
    def stem(self):
        return os.path.splitext(os.path.basename(self))[0]
    @property
    def name(self):
        return os.path.basename(self)
    @property
    def dir(self):
        return os.path.dirname(self)
    @property
    def ext(self):
        return os.path.splitext(self)[1].lstrip('.')

class SlError(Exception):
    pass

sl_re_for = re.compile(r'^\s*@for\s+(.+?)\s+in\s+(.*)$')
sl_re_set = re.compile(r'^\s*@set\s+(.+)$')

def sl_glob(pattern):
    """ Glob in the current dir, then in images/ and figures/ (natural order) """
    for base in ('', 'images', 'figures'):
        matches = glob.glob(os.path.join(base, pattern))
        if matches:
            matches = [ os.path.relpath(m, base) if base else m for m in matches ]
            return sorted(matches, key=sl_natural_key)
    return []

def sl_subst(line, env, ns=None):
    """ Replace {var}, {f.stem}, {units[var]}: loop variables and names defined
        in @python blocks. Other braces (LaTeX arguments) and the options of a
        slide and of columns ('#{c} Title', ':::{c} 0.6') are kept """
    ns = ns or {}
    def rep(m):
        if line[:m.start()] == '#' or line[:m.start()].lstrip() == ':::':
            return m.group(0)
        expr = m.group(1)
        name = re.match(r'[A-Za-z_]\w*', expr).group(0)
        if name in env:
            pass
        elif name in ns and not name.startswith('__') and not (m.start() > 0 and line[m.start()-1].isalpha()):
            pass  # python name; '\cmd{name}' is a LaTeX argument
        else:
            return m.group(0)
        local = { k: (SlItem(v) if isinstance(v, str) else v) for k, v in env.items() }
        try:
            return str(eval(expr, ns, local))
        except Exception:
            return m.group(0)
    return re.sub(r'\{([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[[^\]{}]*\])*)\}', rep, line)

def sl_block_end(lines, i, lineno):
    """ Index of the '@end' closing the block opened at lines[i] """
    depth = 0
    for j in range(i, len(lines)):
        st = lines[j].strip()
        if sl_re_for.match(lines[j]) or st == '@python':
            depth += 1
        elif st == '@end':
            depth -= 1
            if depth == 0:
                return j
    raise SlError('line %d: "%s" without @end' % (lineno + i, lines[i].strip()))

sl_re_ident = re.compile(r'^[A-Za-z_]\w*$')

def sl_python_values(spec, env, ns):
    """ Values of '@for x in <python expression>': a list, dict, range(...), zip(...),
        a name defined with @set/@python, or the old '{expression}'.
        None: not python (plain words, files, 'a:b' tuples) """
    if spec.startswith('{') and spec.endswith('}'):
        try:
            return eval(spec[1:-1], ns, dict(env))  # old form: '@for x in {xs}'
        except SyntaxError:
            pass  # a dict literal: '{'a': 1, 'b': 2}'
    if sl_re_ident.match(spec):
        if spec not in env and spec not in ns:
            return None  # a word: '@for x in Reta'
    elif not any(ch in spec for ch in '[({\'"'):
        return None
    try:
        code = compile(spec, '@for', 'eval')
    except SyntaxError:
        return None  # e.g. 'a b c', 'plots/*.pdf'
    try:
        values = eval(code, ns, dict(env))
    except Exception:
        if any(ch in spec for ch in '*?[') and all(sl_glob(t) for t in spec.split()):
            return None  # a glob that looks like python: 'sf_[0-9].pdf'
        raise
    if isinstance(values, (str, bytes, int, float)):
        return None
    return values

def sl_loop_items(names, spec, env, ns):
    """ Values of a '@for' line: python expression, words, globs or 'a:b' tuples """
    spec = spec.strip()
    values = sl_python_values(spec, env, ns)
    if values is not None:
        if isinstance(values, dict) and len(names) > 1:
            values = values.items()  # '@for k, v in units'
        values = [ tuple(v) if isinstance(v, (tuple, list)) and len(names) > 1 else (v,) for v in values ]
    else:
        values = []
        for tok in spec.split():
            if len(names) > 1:
                values.append(tuple(tok.split(':')))
            elif any(ch in tok for ch in '*?['):
                found = sl_glob(tok)
                if not found:
                    print_warn('@for: no files found for %s' % tok)
                values.extend((f,) for f in found)
            else:
                values.append((tok,))
    items = []
    for v in values:
        if len(v) != len(names):
            raise SlError('@for %s: value %s does not match the variables' % (', '.join(names), ':'.join(map(str, v))))
        items.append({ n: (SlItem(x) if isinstance(x, str) else x) for n, x in zip(names, v) })
    return items

# Source line of each frame header (and column header ':::'), kept through @for/@python expansion with a
# marker appended to the line. Used to write the .slmap (pdf page -> .sl line)
SL_LINE_MARK = '\x01L'

sl_re_mark = re.compile(r'\s*\x01L(\d+)$')

def sl_is_header(line):
    st = line.strip()
    return line.startswith('#') or st == '@backup' or st.startswith(':::')

def sl_mark_line(line, n):
    if sl_is_header(line) and SL_LINE_MARK not in line:
        return '%s %s%d' % (line, SL_LINE_MARK, n)
    return line

def sl_mark_headers(lines):
    out = []
    in_code = False
    for i, line in enumerate(lines):
        if line.strip().startswith('```'):
            in_code = not in_code
            out.append(line)
        else:
            out.append(line if in_code else sl_mark_line(line, i + 1))
    return out

def sl_pop_mark(line):
    """ (line without marker, source line or None) """
    m = sl_re_mark.search(line)
    if m:
        return line[:m.start()], int(m.group(1))
    return line, None

def sl_expand(lines, env=None, ns=None, lineno=1):
    """ Expand @for/@python blocks and @set lines. env: loop variables, ns: python namespace (shared) """
    import io, contextlib
    env = env or {}
    ns = ns if ns is not None else {'__name__': '__sl__'}
    out = []
    in_code = False
    i = 0
    while i < len(lines):
        line = lines[i]
        st = line.strip()

        if st.startswith('```'):
            in_code = not in_code
        if in_code or st.startswith('```'):
            out.append(line)
            i += 1
            continue

        m = sl_re_for.match(line)
        if m:
            j = sl_block_end(lines, i, lineno)
            names = [ n.strip() for n in m.group(1).split(',') ]
            body = lines[i+1:j]
            spec = m.group(2).strip()
            if not (spec.startswith('{') and spec.endswith('}')):
                spec = sl_subst(spec, env, ns)  # e.g. '@for f in plots/{var}_*.pdf'
            try:
                items = sl_loop_items(names, spec, env, ns)
            except SlError:
                raise
            except Exception as e:
                raise SlError('line %d: %s: %s' % (lineno + i, st, e))
            for item in items:
                out.extend(sl_expand(body, dict(env, **item), ns, lineno + i + 1))
            i = j + 1

        elif sl_re_set.match(line):
            # '@set units = {'Reta': '-'}': a python assignment in one line
            ns.update(env)
            try:
                exec(compile('\n' * (lineno + i - 1) + sl_re_set.match(line).group(1), '@set', 'exec'), ns)
            except Exception as e:
                raise SlError('line %d (@set): %s: %s' % (lineno + i, type(e).__name__, e))
            i += 1

        elif st == '@python':
            j = sl_block_end(lines, i, lineno)
            body = lines[i+1:j]
            # remove the common indentation (block inside an indented context)
            indent = min([ len(l) - len(l.lstrip()) for l in body if l.strip() ] or [0])
            code = '\n'.join(l[indent:] for l in body)
            ns.update(env)
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    exec(compile('\n' * (lineno + i) + code, '@python', 'exec'), ns)
            except Exception as e:
                import traceback
                tb = [ f for f in traceback.extract_tb(e.__traceback__) if f.filename == '@python' ]
                where = tb[-1].lineno if tb else getattr(e, 'lineno', None) or lineno + i
                raise SlError('line %d (@python): %s: %s' % (where, type(e).__name__, e))
            printed = buf.getvalue().split('\n')
            if printed and printed[-1] == '':
                printed.pop()
            printed = [ sl_mark_line(l, lineno + i) for l in printed ]
            out.extend(sl_expand(printed, env, ns, lineno + i))
            i = j + 1

        elif st == '@end':
            raise SlError('line %d: @end without @for/@python' % (lineno + i))

        else:
            out.append(sl_subst(line, env, ns) if (env or len(ns) > 2) else line)
            i += 1

    return out
