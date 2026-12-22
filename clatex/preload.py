"""Preloaded latex: a latex run that has already read the preamble and waits for the slides.

Most of a slides compilation is the preamble (beamer, the mini theme, fonts,
unicode-math, tikz): ~1.3 s of ~1.8 s. It almost never changes, and XeTeX
cannot dump it in a format (.fmt) because of the native fonts. So after each
compilation clatex starts the next latex run in the background: it reads the
preamble and then blocks reading a FIFO in the build dir. The next compilation
writes the new document body, writes a line to the FIFO, and latex goes on
with \\begin{document}: only the slides are left to typeset.

The run is used only when its key matches: preamble text, latex command,
TEXINPUTS, and the mtimes of the theme files and of the local files the
preamble loads. Otherwise it is stopped and latex runs as usual.

Each preloaded run is watched by a small helper process (this file run as a
script) that stops latex after PRELOAD_TIMEOUT seconds without use, so nothing
is left behind after the editing session.

This module only uses the standard library: it is also run as a script.
"""

import os
import re
import sys
import json
import time
import errno
import signal
import hashlib
import subprocess

PRELOAD_TIMEOUT = 30 * 60   # seconds a preloaded run waits before it is stopped
TRIGGER_TIMEOUT = 30        # seconds to wait for a run that is still reading the preamble

# paths latex reads (\input, \openin): no spaces or characters special to TeX
_SAFE_PATH = re.compile(r'^[A-Za-z0-9._/+=,@:-]+$')

# why the last run() did not use a preloaded run (shown with clatex -g)
last_reason = ''

# processes started by this process (clatex -w): wait() on them, they are not reaped by init
_children = {}


def _paths(build_dir, name):
    return {
        'state':   os.path.join(build_dir, '%s.preload' % name),
        'fifo':    os.path.join(build_dir, '%s.preload.fifo' % name),
        'wrapper': os.path.join(build_dir, '%s.preload.tex' % name),
        # same base name as the real tex: latex errors map back to the .sl lines
        'body':    os.path.join(build_dir, 'preload', '%s.tex' % name),
    }


def split_preamble(lines):
    """ Index of the \\begin{document} line, or None """
    for i, line in enumerate(lines):
        if line.strip().startswith(r'\begin{document}'):
            return i
    return None


def _local_deps(preamble):
    """ Local files loaded in the preamble (e.g. \\input{macros} in the .sl header) """
    deps = []
    for cmd, arg in re.findall(r'\\(input|include|usepackage|usetheme)\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}', preamble):
        for name in arg.split(','):
            name = name.strip()
            for cand in (name, name + '.tex', name + '.sty', 'beamertheme%s.sty' % name):
                if os.path.isfile(cand):
                    deps.append(cand)
    return deps


def make_key(preamble, argv, extra_dirs=()):
    h = hashlib.sha1()
    h.update(preamble.encode('utf-8', 'surrogateescape'))
    h.update(repr(argv).encode())
    h.update(os.getcwd().encode('utf-8', 'surrogateescape'))
    for var in ('TEXINPUTS', 'max_print_line'):
        h.update(('%s=%s' % (var, os.environ.get(var, ''))).encode('utf-8', 'surrogateescape'))
    files = list(_local_deps(preamble))
    for d in extra_dirs:
        if os.path.isdir(d):
            files += [os.path.join(d, f) for f in sorted(os.listdir(d))]
    for f in files:
        try:
            h.update(('%s:%r' % (f, os.path.getmtime(f))).encode('utf-8', 'surrogateescape'))
        except OSError:
            pass
    return h.hexdigest()


def usable_paths(build_dir, name):
    return all(_SAFE_PATH.match(p) for p in _paths(os.path.abspath(build_dir), name).values())


#
# processes
#
def _alive(pid):
    proc = _children.get(pid)
    if proc is not None:
        if proc.poll() is None:
            return True
        del _children[pid]
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _wait(pid, timeout=None):
    t0 = time.time()
    while _alive(pid):
        if timeout is not None and time.time() - t0 > timeout:
            return False
        time.sleep(0.01)
    return True


def _read_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _remove(*paths):
    for p in paths:
        try:
            os.remove(p)
        except OSError:
            pass


def stop(build_dir, name):
    """ Stop the preloaded run of this document, if any """
    p = _paths(build_dir, name)
    state = _read_state(p['state'])
    _remove(p['state'])
    if state:
        _kill(state.get('helper'))
    _remove(p['fifo'])


def stop_all(build_dir):
    """ Stop every preloaded run in the build dir (before removing it) """
    if not os.path.isdir(build_dir):
        return
    for f in os.listdir(build_dir):
        if f.endswith('.preload'):
            stop(build_dir, f[:-len('.preload')])


def _kill(pid):
    if not pid:
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return
    if not _wait(pid, timeout=2):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        _wait(pid, timeout=2)


def start(build_dir, name, lines, argv, key):
    """ Start latex in the background on the preamble of lines (the generated tex).
    argv: latex command without the file name """
    build_dir = os.path.abspath(build_dir)
    p = _paths(build_dir, name)
    stop(build_dir, name)

    n = split_preamble(lines)
    if n is None:
        return False

    wrapper = lines[:n] + [
        r'\newread\clatexpreload',
        r'\openin\clatexpreload=%s' % p['fifo'],
        r'\read\clatexpreload to \clatexpreloadline',
        r'\closein\clatexpreload',
        r'\input{%s}' % p['body'],
    ]
    with open(p['wrapper'], 'w') as f:
        f.write('\n'.join(wrapper) + '\n')

    os.mkfifo(p['fifo'])

    # -I: don't put this package dir (config.py, util.py, ...) in front of the standard library
    cmd = [sys.executable, '-I', os.path.abspath(__file__), p['state'], str(PRELOAD_TIMEOUT), '--'] + argv + [p['wrapper']]
    # no pipes shared with clatex: whoever reads clatex's output (VS Code)
    # must not wait for this process to finish
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, close_fds=True, start_new_session=True)
    _children[proc.pid] = proc

    with open(p['state'] + '.tmp', 'w') as f:
        json.dump({'helper': proc.pid, 'key': key}, f)
    os.replace(p['state'] + '.tmp', p['state'])
    return True


def run(build_dir, name, lines, key):
    """ Typeset lines (the generated tex) with the preloaded latex run.
    Returns True if it ran; False if there is none for this key (it is stopped) """
    global last_reason
    build_dir = os.path.abspath(build_dir)
    p = _paths(build_dir, name)

    # claim it: nobody else can use it now
    claimed = p['state'] + '.%d' % os.getpid()
    try:
        os.rename(p['state'], claimed)
    except OSError:
        last_reason = 'no latex waiting'
        return False
    state = _read_state(claimed)
    _remove(claimed)
    helper = state.get('helper') if state else None

    if not state or state.get('key') != key or not helper or not _alive(helper):
        last_reason = 'the preamble changed' if state and state.get('key') != key else 'the waiting latex stopped'
        _kill(helper)
        _remove(p['fifo'])
        return False

    n = split_preamble(lines)
    if n is None:
        last_reason = 'no \\begin{document}'
        _kill(helper)
        return False

    # the body keeps the line numbers of the generated tex
    os.makedirs(os.path.dirname(p['body']), exist_ok=True)
    with open(p['body'], 'w') as f:
        f.write('\n'.join(['%'] * n + lines[n:]) + '\n')

    # opening the FIFO fails until latex opens it (it may still be reading the preamble)
    t0 = time.time()
    fd = None
    while fd is None:
        try:
            fd = os.open(p['fifo'], os.O_WRONLY | os.O_NONBLOCK)
        except OSError as e:
            if e.errno not in (errno.ENXIO, errno.EAGAIN) or not _alive(helper) or time.time() - t0 > TRIGGER_TIMEOUT:
                last_reason = 'the waiting latex did not answer'
                _kill(helper)
                _remove(p['fifo'])
                return False
            time.sleep(0.005)
    os.write(fd, b'go\n')
    os.close(fd)
    _remove(p['fifo'])

    _wait(helper)
    return True


#
# helper: runs latex, stops it if it is not used in time
#
def _helper(state_path, timeout, argv):
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def on_term(signum, frame):
        proc.kill()
        proc.wait()
        sys.exit(1)
    signal.signal(signal.SIGTERM, on_term)

    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        # still waiting: nobody claimed it
        state = _read_state(state_path)
        if state and state.get('helper') == os.getpid():
            _remove(state_path, state_path + '.fifo')
        return 1


if __name__ == '__main__':
    sys.exit(_helper(sys.argv[1], float(sys.argv[2]), sys.argv[4:]))
