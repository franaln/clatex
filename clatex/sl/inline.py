"""Inline markup of .sl text: math, **bold**, ==highlight==, `code`, links, escaping."""

import re


SL_PATH_CMDS = ('img', 'includegraphics', 'overimg', 'llink', 'href', 'url', 'input',
                'include', 'label', 'ref', 'cite', 'eqref')

SL_DEFAULT_LOGOS = 'iflp_logo.pdf atlas_logo.pdf'

sl_re_bullet = re.compile(r'^(\s*)([-*+]|\d+[.)])\s+(.*)$')

sl_re_url    = re.compile(r'https?://[^\s<>\]\)]+')

def sl_escape_verb(s):
    """ Escape text to be shown literally (code, urls) """
    rep = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '_': r'\_', '&': r'\&',
           '%': r'\%', '#': r'\#', '$': r'\$', '^': r'\^{}', '~': r'\~{}'}
    return ''.join(rep.get(c, c) for c in s)

def sl_read_group(s, i):
    """ s[i] == '{' : return index after the matching '}' """
    depth = 0
    while i < len(s):
        c = s[i]
        if c == '\\':
            i += 2
            continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return i

def sl_inline(s):
    """ Convert inline markup of a line of text to latex """
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]

        # math: copy raw
        if c == '$':
            j = i + 1
            if s.startswith('$$', i):
                k = s.find('$$', i + 2)
                k = n if k < 0 else k + 2
            else:
                k = j
                while k < n and s[k] != '$':
                    k += 2 if s[k] == '\\' else 1
                k = min(k + 1, n)
            out.append(s[i:k])
            i = k
            continue

        # latex command
        if c == '\\':
            if i + 1 < n and not s[i+1].isalpha():
                out.append(s[i:i+2])
                i += 2
                continue
            j = i + 1
            while j < n and s[j].isalpha():
                j += 1
            name = s[i+1:j]
            out.append(s[i:j])
            i = j
            if name in SL_PATH_CMDS:
                # copy optional and mandatory arguments raw
                nargs = 1 if name in ('llink', 'href') else 9
                while i < n and s[i] in '[{' and nargs > 0:
                    if s[i] == '[':
                        k = s.find(']', i)
                        k = n if k < 0 else k + 1
                        out.append(s[i:k])
                    else:
                        k = sl_read_group(s, i)
                        out.append(s[i:k])
                        nargs -= 1
                    i = k
            elif i < n and s[i] == ' ' and s[i:].strip()[:1] not in ('{', '[', ''):
                # '\gam signal': keep the space (LaTeX would eat it)
                out.append('{}')
            continue

        # inline code
        if c == '`':
            k = s.find('`', i + 1)
            if k > 0:
                out.append(r'\code{%s}' % sl_escape_verb(s[i+1:k]))
                i = k + 1
                continue

        # bold / highlight
        for mark, cmd in (('**', 'textbf'), ('==', 'cemph')):
            if s.startswith(mark, i):
                k = s.find(mark, i + 2)
                if k > i + 2:
                    out.append(r'\%s{%s}' % (cmd, sl_inline(s[i+2:k])))
                    i = k + 2
                    break
        else:
            # link [text](url)
            m = re.match(r'\[([^\]]*)\]\(([^)\s]+)\)', s[i:]) if c == '[' else None
            if m:
                text = sl_inline(m.group(1)) if m.group(1) else sl_escape_verb(m.group(2))
                out.append(r'\llink{%s}{%s}' % (m.group(2), text))
                i += m.end()
                continue

            # bare url
            m = sl_re_url.match(s, i) if c == 'h' else None
            if m and (i == 0 or not s[i-1].isalnum()):
                url = m.group(0).rstrip('.,;:')
                out.append(r'\llink{%s}{%s}' % (url, sl_escape_verb(url)))
                i += len(url)
                continue

            if s.startswith('->', i):
                out.append(r'$\to$')
                i += 2
            elif s.startswith('=>', i):
                out.append(r'$\Rightarrow$')
                i += 2
            elif c in '_&%#':
                out.append('\\' + c)
                i += 1
            elif c == '^':
                out.append(r'\^{}')
                i += 1
            else:
                out.append(c)
                i += 1
            continue

    return ''.join(out)
