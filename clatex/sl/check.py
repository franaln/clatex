"""Check of the compiled slides: what does not fit, reported at its .sl line."""

import os
import re


#
# Check of the compiled slides: what does not fit, reported at its .sl line.
# The latex log gives the lines of the generated tex; each frame there comes
# after a \slline{N} with the line of its '#' header in the .sl.
#
sl_sources = {}   # generated tex -> .sl source

class SlFrames:
    """ Frames of a tex generated from a .sl: tex lines -> page, .sl line, title """

    def __init__(self, tex_path, sl_path):
        self.tex_path = tex_path
        self.sl_name = os.path.relpath(sl_path)
        self.frames = []   # dicts: start, end (tex lines), page, src (.sl line), title
        re_frame = re.compile(r'^\\begin\{frame\}(\[[^\]]*\])?(?:\{(.*)\})?\s*$')
        re_section = re.compile(r'^\\sectionframe\{(.*)\}\s*$')
        src = None
        cur = None
        with open(tex_path, encoding='utf-8', errors='replace') as f:
            for n, line in enumerate(f, 1):
                m = re.match(r'^\\slline\{(\d+)\}', line)
                if m:
                    src = int(m.group(1))
                    continue
                mf = re_frame.match(line)
                ms = re_section.match(line)
                if mf or ms:
                    plain = mf is not None and 'plain' in (mf.group(1) or '')
                    title = (mf.group(2) if mf else ms.group(1)) or ''
                    cur = {'start': n, 'end': n, 'page': len(self.frames) + 1,
                           'src': None if plain else src, 'title': title}
                    self.frames.append(cur)
                    if ms:
                        cur = None
                elif cur is not None and line.startswith(r'\end{frame}'):
                    cur['end'] = n
                    cur = None

    def at_tex_line(self, n):
        for f in self.frames:
            if f['start'] <= n <= f['end']:
                return f
        return None

    def at_src_line(self, n):
        for f in self.frames:
            if f['src'] == n:
                return f
        return None

    def where(self, f):
        """ 'file.sl:12: p.3 "Title"' (file:line, so terminals and editors can open it) """
        if f is None:
            return None
        title = f['title'] if len(f['title']) <= 50 else f['title'][:47] + '...'
        if f['src'] is None:
            return '%s: p.%d (title page)' % (self.sl_name, f['page'])
        return '%s:%d: p.%d "%s"' % (self.sl_name, f['src'], f['page'], title)

# overflows smaller than this are invisible: not reported
SL_CHECK_MIN_PT = 1.0

def sl_log_snippet(log, i):
    """ What latex printed after an 'Overfull \\hbox' message: the text of the line, or '' for boxes """
    text = []
    for line in log[i + 1:i + 4]:
        if not line.strip():
            break
        text.append(line)
    s = ''.join(text)
    s = re.sub(r'\\[A-Z]+\d*/\S+', ' ', s)   # font selections: \TU/NotoSans(0)/m/n/8
    s = s.replace('[]', ' ')
    s = ' '.join(s.split())
    return s if len(s) > 3 else ''

def sl_check(logfile, frames):
    """ Problems of the compiled slides, from the latex log. Returns the messages """

    try:
        with open(logfile, encoding='utf-8', errors='replace') as f:
            log = f.read().split('\n')
    except OSError:
        return []

    re_over = re.compile(r'^Overfull \\(h|v)box \(([\d.]+)pt too (?:wide|high)\) '
                         r'(?:in \w+ at lines (\d+)--\d+|detected at line (\d+))')
    re_size = re.compile(r'^SLCHECK size ([\d.]+)pt ([\d.]+)pt')
    re_title = re.compile(r'^SLCHECK title (\d+)')

    width = height = None
    found = {}   # (page, kind) -> [frame, pt, snippet]

    def add(f, kind, pt=0.0, snippet=''):
        key = (f['page'], kind)
        if key not in found:
            found[key] = [f, pt, snippet]
        elif pt > found[key][1]:
            found[key][1] = pt
            found[key][2] = snippet or found[key][2]

    for i, line in enumerate(log):
        m = re_size.match(line)
        if m:
            width, height = float(m.group(1)), float(m.group(2))
            continue
        m = re_title.match(line)
        if m:
            f = frames.at_src_line(int(m.group(1)))
            if f is not None:
                add(f, 'title')
            continue
        m = re_over.match(line)
        if m:
            box, pt = m.group(1), float(m.group(2))
            texline = int(m.group(3) or m.group(4))
            f = frames.at_tex_line(texline)
            if f is None or pt < SL_CHECK_MIN_PT:
                continue
            if box == 'v':
                add(f, 'tall', pt)
            else:
                snippet = sl_log_snippet(log, i)
                add(f, 'line' if snippet else 'wide', pt, snippet)

    def pct(pt, ref):
        return ' (+%d%%)' % round(100 * pt / ref) if ref else ''

    msgs = []
    for (page, kind) in sorted(found):
        f, pt, snippet = found[(page, kind)]
        if kind == 'tall':
            what = 'content too tall by %.0fpt%s: it goes off the bottom of the slide' % (pt, pct(pt, height))
        elif kind == 'wide':
            what = 'figure, table or column too wide by %.0fpt%s' % (pt, pct(pt, width))
        elif kind == 'line':
            if len(snippet) > 40:
                snippet = snippet[:37] + '...'
            what = 'line too wide by %.0fpt: "%s"' % (pt, snippet)
        else:
            what = 'title too long: shrunk to the smallest size, on two lines'
        msgs.append('%s: %s' % (frames.where(f), what))
    return msgs
