"""Running latex: dependencies, passes until the aux files are stable, the log."""

import os
import re
import shlex
import hashlib
import subprocess

from . import config
from . import preload
from .config import minitheme_dir, texinputs_orig
from .output import print_err, print_info, print_warn
from .sl.check import SlFrames, sl_sources


#
# find text and deps
#
def find_tex_file():
    # simplified slides have priority
    sl_files = [ f for f in os.listdir('.') if f.endswith('.sl') and not f.startswith('.') ]
    if len(sl_files) == 1:
        return sl_files[0]
    elif len(sl_files) > 1:
        print_err('More than one .sl file was found')
        return None

    tex_files = []
    for f in os.listdir('.'):
        if f.startswith('.'):
            continue
        if f.endswith('.tex'):
            tex_files.append(f)

    main = []
    if len(tex_files) == 1:
        return tex_files[0]
    else:
        for f in tex_files:
            try:
                tex = open(f).read()
                if r'\documentclass' in tex:
                    main.append(f)
            except:
                continue

    if not main:
        return None

    if len(main) > 1:
        print_err('More than one main file was found')
        return None
    else:
        return main[0]

def get_tex_dependencies(fname):

    dependencies = []
    for line in open(fname):
        line = line.replace('\n', '')

        dep = re.match(r'\\input{(.*)}', line)
        if dep is not None:
            dep = dep.groups()[0]
            if not '.' in dep:
                dep += '.tex'
            if os.path.isfile(dep):
                dependencies.append(dep)
            continue

        dep = re.match(r'\\include{(.*)}', line)
        if dep is not None:
            dep = dep.groups()[0]
            if not '.' in dep:
                dep += '.tex'
            if os.path.isfile(dep):
                dependencies.append(dep)
            continue

    return dependencies

def get_bibtex_style(main_tex):

    for line in open(main_tex):
        line = line.replace('\n', '')

        style = re.match(r'\\bibliographystyle{(.*)}', line)
        if style is not None:
            style = style.groups()[0]

            if os.path.isfile(style+'.bst'):
                return style
            continue

    return None

#
# Colorize LaTeX output.
#
def colorize_latex_output(logfile, show=True, frames=None):
    """ frames: SlFrames of a tex generated from a .sl, to show errors at their .sl line """

    try:
        enc = 'iso-8859-15'
        log = open(logfile, 'r', encoding=enc).read().split('\n')
    except UnicodeDecodeError:
        raise

    # ./file.tex:12: msg  (also ./.clatex/file.tex:12: msg)
    line_error = re.compile(r'^(?:\./)?(\S+?\.tex):(\d+): (.*)')

    n_warning = 0
    n_error = 0

    show_warnings = config.args.debug
    shown_errors = set()
    compile_ok = True
    compile_info = (0, 0, 0, 0)

    for i, line in enumerate(log):

        if 'Output written' in line:
            # Output written on file.pdf (17 pages, 1234 bytes).  (may be wrapped)
            m = re.search(r'\((\d+)\s+pages?', line + ' ' + (log[i+1] if i+1 < len(log) else ''))
            if m:
                compile_info = (m.group(1), n_warning, n_error)

        elif 'No pages of output' in line:
            compile_ok = False
            if show:
                print_err(line)

        elif 'no output PDF file produced!' in line:
            compile_ok = False
            if show:
                print_err(line)

        if 'Underfull' in line or 'Overfull' in line or 'Warning:' in line:
            n_warning += 1
            if show and show_warnings:
                print_warn(line)

        if r'*** (job aborted, no legal \end found)' in line:
            compile_ok = False
            if show:
                print_err(line)
            n_error += 1

        le = line_error.match(line)
        if le:
            if show:
                fname, texline, msg = le.groups()
                # latex wraps the log at 79 characters: join the rest of a quoted name
                j = i + 1
                while msg.count("'") % 2 and j < len(log) and log[j].strip() and j < i + 5:
                    msg += log[j]
                    j += 1
                where = None
                if frames is not None and os.path.basename(fname) == os.path.basename(frames.tex_path):
                    where = frames.where(frames.at_tex_line(int(texline)))
                if where:
                    # once per slide; 'Division by 0' only follows an image that failed to load
                    if (where, msg) not in shown_errors and 'Division by 0' not in msg:
                        print_err('%s: %s' % (where, msg))
                    shown_errors.add((where, msg))
                else:
                    print_err('%s (in %s, line %s)' % (msg, fname, texline))
            n_error += 1

    return compile_ok, compile_info

def colorize_bibtex_output(logfile):

    re_error = re.compile (".*Utils.pm:[0-9]+> (?P<kind>(WARN|ERROR)) .* line (?P<line>[0-9]+), (?P<text>.*)")

    try:
        log = open(logfile, "r")
    except:
        print_warn("cannot open bibtex logfile: %s" % logfile)
        return

    for line in log:
        m = re_error.match (line)
        if m:
            print_info('%s %s %s' % (m.group("kind"), int(m.group("line")),  m.group("text")))

#
# Compile tex
#
def get_clatex_path(fname):
    return os.path.join(config.clatex_dir, fname) if config.clatex_dir is not None else fname

# files written by latex and read again in the next pass
AUX_EXTS = ('.aux', '.toc', '.nav', '.snm', '.out', '.lof', '.lot', '.bbl')

MAX_PASSES = 5

def aux_state(name):
    state = {}
    for ext in AUX_EXTS:
        try:
            with open(get_clatex_path(name + ext), 'rb') as f:
                state[ext] = hashlib.md5(f.read()).hexdigest()
        except OSError:
            pass
    return state

def log_asks_rerun(logfile):
    try:
        text = open(logfile, errors='replace').read()
    except OSError:
        return False
    return re.search(r'Rerun to get|Label\(s\) may have changed|Please rerun|has changed\.\s*Rerun', text) is not None

def remove_aux(name):
    """ After a failed compilation: a truncated .aux can break the next one """
    for ext in AUX_EXTS:
        try:
            os.remove(get_clatex_path(name + ext))
        except OSError:
            pass

def _preload_args(input_path):
    """ (build dir, name, tex lines, latex argv, key) to typeset input_path with a
    preloaded latex run (see preload.py), or None if it can't be used """
    a = config.args
    if (config.clatex_dir is None or input_path not in sl_sources or getattr(a, 'no_preload', False)
            or a.verbose or a.only or a.bibtex or getattr(a, 'rm_tmp', False)):
        return None
    build_dir = os.path.abspath(config.clatex_dir)
    name = os.path.basename(input_path)[:-4]
    if not preload.usable_paths(build_dir, name):
        return None
    try:
        lines = open(input_path).read().split('\n')
    except OSError:
        return None
    n = preload.split_preamble(lines)
    if n is None:
        return None
    argv = [a.engine, '-output-directory=%s' % build_dir, '-interaction=batchmode',
            '-file-line-error', '--shell-escape', '-jobname=%s' % name]
    key = preload.make_key('\n'.join(lines[:n]), argv, extra_dirs=[minitheme_dir])
    return build_dir, name, lines, argv, key

def start_preload(input_path):
    """ After a compilation (and after reading its log: latex rewrites it):
    start the next latex run, that waits with the preamble already read """
    args = _preload_args(input_path)
    if args is None:
        return
    build_dir, name, lines, argv, key = args
    try:
        preload.start(build_dir, name, lines, argv, key)
    except OSError as e:
        print_warn('Cannot preload latex: %s' % e)

def compile_tex(input_path, output_path):

    if config.clatex_dir is not None:
        os.makedirs(config.clatex_dir, exist_ok=True)

    name = os.path.basename(input_path)[:-4]

    tmp_pdf_file = get_clatex_path('%s.pdf' % name)

    compile_ok = False
    compile_info = None

    if config.args.only:
        filecmd = r'"\includeonly{%s}\input{%s}"' % (config.args.only, input_path)
    else:
        filecmd = input_path

    if config.args.verbose:
        if config.clatex_dir is None:
            pdflatex_cmd = '%s -file-line-error %s' % (config.args.engine, filecmd)
        else:
            pdflatex_cmd = '%s -output-directory=%s -file-line-error %s' % (config.args.engine, shlex.quote(config.clatex_dir), filecmd)
    else:
        if config.clatex_dir is None:
            pdflatex_cmd = '%s -interaction=batchmode -file-line-error --shell-escape %s > /dev/null' % (config.args.engine, filecmd)
        else:
            pdflatex_cmd = '%s -output-directory=%s -interaction=batchmode -file-line-error --shell-escape %s > /dev/null' % (config.args.engine, shlex.quote(config.clatex_dir), filecmd)

    # search paths: images/figures dirs and the mini theme shipped with clatex
    # (before the installed texmf copy, so theme edits are used directly).
    # The trailing ':' keeps the default latex search paths.
    texinputs = []
    for d in ('images', 'figures'):
        if os.path.isdir(d):
            texinputs += ['.//', './%s//' % d]
    if os.path.isdir(minitheme_dir):
        texinputs.append(minitheme_dir)
    if texinputs_orig:
        texinputs.append(texinputs_orig)
    os.environ['TEXINPUTS'] = ':'.join(texinputs) + ':'
    # long lines in the log (the build dir is an absolute path): errors and
    # 'Output written' are not wrapped at 79 characters
    os.environ.setdefault('max_print_line', '10000')


    # aux files are kept between compilations (.clatex): run latex again only
    # while the files it reads back change, like latexmk
    state = aux_state(name)
    # first pass with the latex run that already read the preamble, if there is one
    preloaded = False
    pre = _preload_args(input_path)
    if pre is not None:
        build_dir, _, lines, _, key = pre
        preloaded = preload.run(build_dir, name, lines, key)
        if not preloaded and config.args.debug:
            print_info('preloaded latex not used: %s' % preload.last_reason)
    elif config.clatex_dir is not None:
        preload.stop(config.clatex_dir, name)   # it would write the same log, aux, pdf
    if not preloaded:
        subprocess.call(pdflatex_cmd, shell=True)
    frames = SlFrames(input_path, sl_sources[input_path]) if input_path in sl_sources else None
    passes = 1

    logfile = get_clatex_path('%s.log' % name)

    if os.path.isfile(logfile):
        compile_ok, compile_info = colorize_latex_output(logfile, False)

    if not os.path.isfile(tmp_pdf_file):
        compile_ok = False

    if compile_ok and config.args.bibtex:

        print_info('Running bibtex')
        pwd = os.getcwd()

        os.environ['TEXMFOUTPUT'] = config.clatex_dir+':'
        os.environ['BIBINPUTS'] = pwd + ':'
        os.environ['BSTINPUT'] = config.clatex_dir + ':' + pwd + ':'

        style = get_bibtex_style(input_path)

        if style is not None:
            os.system('cp %s.bst %s/%s' % (style, config.clatex_dir, style))

        os.chdir(config.clatex_dir)
        bibtex_cmd = 'bibtex %s.aux' % name
        os.system(bibtex_cmd)
        os.chdir(pwd)

        colorize_bibtex_output(config.clatex_dir + '/' + name+'.blg')

    while compile_ok and not config.args.fast and passes < MAX_PASSES:
        new_state = aux_state(name)
        if new_state == state and not log_asks_rerun(logfile):
            break
        state = new_state
        subprocess.call(pdflatex_cmd, shell=True)
        passes += 1
        if os.path.isfile(logfile):
            compile_ok, compile_info = colorize_latex_output(logfile, False)

    if config.args.debug:
        print_info('latex passes: %d%s' % (passes, ' (first one preloaded)' if preloaded else ''))

    if os.path.isfile(logfile):
        compile_ok, compile_info = colorize_latex_output(logfile, frames=frames)

    if not os.path.isfile(tmp_pdf_file):
        compile_ok = False

    if not compile_ok:
        remove_aux(name)

    return compile_ok, compile_info, tmp_pdf_file
