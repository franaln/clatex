import os
import re
import sys

args = None          # argparse namespace (cli.main)
clatex_dir = None    # where latex writes its files (see build_dir; None: next to the input)

# 'clatex -s': open the pdf with the default viewer
PDF_VIEWER = 'open' if sys.platform == 'darwin' else 'xdg-open'

# mini beamer theme, shipped inside this package (also when installed with pip/pipx/uv)
minitheme_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'minitheme')
texinputs_orig = os.environ.get('TEXINPUTS', '').strip(':')


def cache_root():
    """ per-user cache: $XDG_CACHE_HOME/clatex, ~/.cache/clatex (~/Library/Caches/clatex on macOS) """
    if sys.platform == 'darwin':
        base = os.path.expanduser('~/Library/Caches')
    else:
        base = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    return os.path.join(base, 'clatex')


def build_dir(cwd=None):
    """ build dir of the documents compiled from cwd: <cache>/<dir name>-<hash of its path>.
    Kept between compilations (incremental), outside the project (nothing to sync),
    and different for every directory (talks with the same file name don't collide) """
    import hashlib
    cwd = os.path.realpath(cwd or os.getcwd())
    h = hashlib.sha1(cwd.encode('utf-8', 'surrogateescape')).hexdigest()[:10]
    name = re.sub(r'[^A-Za-z0-9._-]', '_', os.path.basename(cwd)) or 'root'
    return os.path.join(cache_root(), '%s-%s' % (name, h))
