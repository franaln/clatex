"""Command line: input type, compilation, watcher."""

import os
import time
import shutil
import argparse
import subprocess
from datetime import datetime

from . import config
from .inputs import create_cmp_plots_tex, create_plain_tex, create_plots_tex, create_table_tex, create_tikz_tex
from .latex import compile_tex, find_tex_file, start_preload, get_clatex_path, get_tex_dependencies
from .output import print_err, print_good, print_info, print_warn
from .sl.check import SlFrames, sl_check, sl_sources
from .sl.convert import create_slides_tex
from .templates import template_sl
from .util import bytes_to_human, clean, crop_pdf, get_mtime, move_file


watchdog_available = True

try:

    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    class Handler(FileSystemEventHandler):

        def __init__(self, main_tex, tmp_tex, main_pdf, input_type, dependencies=[]):
            super().__init__()

            self._main_tex = main_tex
            self._tmp_tex  = tmp_tex
            self._main_pdf = main_pdf
            self.input_type = input_type

            self._compiling = False
            self._watch_files = [ os.path.realpath(main_tex), ] + [ os.path.realpath(dep) for dep in dependencies ]

        def recompile(self, event):
            self._compiling = True
            print_info('File %s changed. Compiling again ...' % event.src_path)
            if self.input_type != 'main':
                _, _, _ = _prepare_tex(self._main_tex, self._tmp_tex)
                _compile_tex(self._tmp_tex, self._main_pdf, self.input_type)
            else:
                _compile_tex(self._main_tex, self._main_pdf, self.input_type)
            self._compiling = False

        def on_any_event(self, event):
            if event.is_directory or self._compiling:
                return None
            # editors may save by writing a tmp file and renaming it (moved/created)
            if event.event_type in ('modified', 'created', 'moved'):
                path = getattr(event, 'dest_path', '') or event.src_path
                if os.path.realpath(path) in self._watch_files:
                    self.recompile(event)


    class TexWatcher:
        def __init__(self):
            self.observer = Observer()

        def run(self, main_tex, tmp_tex, main_pdf, input_type, dependencies=[]):

            main_dir = os.path.dirname(os.path.realpath(main_tex))

            event_handler = Handler(main_tex, tmp_tex, main_pdf, input_type, dependencies=dependencies)

            self.observer.schedule(event_handler, main_dir, recursive=True)
            self.observer.start()
            try:
                while True:
                    time.sleep(5)
            except:
                self.observer.stop()
                print("Observer Stopped")

            self.observer.join()
except:
    watchdog_available = False
    pass

def _prepare_plots(inputs):

    # Get plot files from inputs. If input is None use all .pdf from current directory
    plots = []
    if not inputs:
        plots = [ i for i in os.listdir('.') if i[-3:] in ('pdf', 'png') and i != 'plots.pdf' ]

    elif isinstance(inputs, list):
        for inp in inputs:
            if os.path.isdir(inp):
                plots.extend([ os.path.join(inp, i) for i in os.listdir(inp) if i[-3:] in ('pdf', 'png') ])
            else:
                if inp[-3:] in ('pdf', 'png'):
                    plots.append(inp)
    else:
        if os.path.isdir(inputs):
            plots = [ os.path.join(inputs, i) for i in os.listdir(inputs) if i[-3:] in ('pdf', 'png') ]
        else:
            if inputs[-3:] in ('pdf', 'png'):
                plots.append(inputs)

    # Filter pdfs
    if config.args.filter is not None:
        new_plots = []

        if '&&' in config.args.filter:
            filters = config.args.filter.split('&&')
            for plot in plots:
                if all([ft in plot for ft in filters]):
                    new_plots.append(plot)

        elif '||' in config.args.filter:
            filters = config.args.filter.split('||')
            for plot in plots:
                if any([ft in plot for ft in filters]):
                    new_plots.append(plot)
        else:
            for plot in plots:
                if config.args.filter in plot:
                    new_plots.append(plot)

        plots = new_plots

    # Sort pdfs
    if config.args.sort is not None:
        plots.sort(key = lambda x: x.split(config.args.sort_sep)[config.args.sort-1])
    else:
        plots.sort()

    return plots

def _prepare_tex(main_tex, tmp_tex):

    # the output dir may have been removed meanwhile (e.g. 'clatex -c' while 'clatex -w' runs)
    if config.clatex_dir is not None:
        os.makedirs(config.clatex_dir, exist_ok=True)

    main_name = os.path.splitext(os.path.basename(main_tex))[0]
    main_pdf = '%s.pdf' % main_name if config.args.output is None else config.args.output

    # Check if tmp tex file is needed
    input_type = None
    if config.args.plain:
        input_type = 'plain'
    elif config.args.tikz:
        input_type = 'tikz'
    elif config.args.table:
        input_type = 'table'
    elif main_tex.endswith('.py'):
        print_err('Slides from python scripts were removed: use @python / @for in a .sl file')
        return None, None, None
    elif main_tex.endswith('.sl'):
        input_type = 'slides'

    # check tikz/table/plain
    if input_type is None:

        text = open(main_tex).read()
        if r'\documentclass' not in text:
            if r'\begin{tikzpicture}' in text:
                input_type = 'tikz'
            elif r'\begin{tabular}' in text:
                input_type = 'table'
            else:
                input_type = 'plain'

    if input_type is None:
        input_type = 'main'

    tmp_tex = None

    if input_type == 'plain':
        tmp_tex = get_clatex_path('%s.tex' % main_name) if config.args.tex is None else config.args.tex

        print_info('Creating tex %s --> %s' % (main_tex, tmp_tex))
        create_plain_tex(main_tex, tmp_tex)

    elif input_type == 'slides':
        tmp_tex = get_clatex_path('%s.tex' % main_name) if config.args.tex is None else config.args.tex

        print_info('Creating tex %s --> %s' % (main_tex, tmp_tex))
        create_slides_tex(main_tex, tmp_tex)

    elif input_type == 'tikz':
        tmp_tex = get_clatex_path('%s.tex' % main_name) if config.args.tex is None else config.args.tex
        config.args.engine = 'pdflatex'

        print_info('Creating tex %s --> %s' % (main_tex, tmp_tex))
        create_tikz_tex(main_tex, tmp_tex)

    elif input_type == 'table':
        tmp_tex = get_clatex_path('%s.tex' % main_name) if config.args.tex is None else config.args.tex
        config.args.engine = 'pdflatex'

        print_info('Creating tex %s --> %s' % (main_tex, tmp_tex))
        create_table_tex(main_tex, tmp_tex, config.args.scale)

    return main_pdf, tmp_tex, input_type

def _compile_tex(main_tex, main_pdf, input_type, force=False):

    print_info('Compiling tex %s --> %s' % (main_tex, main_pdf))

    need_compile = False
    if need_compile or force or not os.path.isfile(main_pdf):
        need_compile = True
    else:
        main_pdf_time = datetime.fromtimestamp(get_mtime(main_pdf))
        main_tex_time = datetime.fromtimestamp(get_mtime(main_tex))

        diff = (main_tex_time - main_pdf_time).total_seconds()
        if diff > 0:
            need_compile = True
        else:
            for dep in get_tex_dependencies(main_tex):
                dep_time = datetime.fromtimestamp(get_mtime(dep))
                if (dep_time - main_pdf_time).total_seconds() > 0:
                    need_compile = True
                    break

    need_crop = input_type in ('table', 'tikz') and not config.args.nocrop

    if need_compile:
        t0 = time.time()
        compile_ok, compile_info, tmp_pdf_file = compile_tex(main_tex, main_pdf)

        if not compile_ok:
            if input_type == 'slides':
                start_preload(main_tex)
            return 1

        if need_crop:
            crop_pdf(tmp_pdf_file, main_pdf)
        else:
            move_file(tmp_pdf_file, main_pdf)

        if input_type == 'slides':
            tmp_map = os.path.splitext(tmp_pdf_file)[0] + '.slmap'
            if os.path.isfile(tmp_map):
                pdf_dir, pdf_name = os.path.split(main_pdf)
                shutil.copy(tmp_map, os.path.join(pdf_dir, '.%s.slmap' % os.path.splitext(pdf_name)[0]))

        pages, n_warning, n_error = compile_info

        size = bytes_to_human(os.stat(main_pdf).st_size)

        msg = 'Output written on %s, %s page(s), %s, %s warning(s), %s error(s), in %.1f s.' % (main_pdf, pages, size, n_warning, n_error, time.time() - t0)
        print_good(msg)

        if input_type == 'slides' and main_tex in sl_sources and not config.args.no_check:
            logfile = os.path.splitext(tmp_pdf_file)[0] + '.log'
            problems = sl_check(logfile, SlFrames(main_tex, sl_sources[main_tex]))
            if problems:
                print_warn('Check: %d problem(s)' % len(problems))
                for p in problems:
                    print_warn('  ' + p)

        # the log was read: the next latex run can start (it rewrites the log)
        if input_type == 'slides':
            start_preload(main_tex)

    else:
        print_info('Nothing to be done')

COMPLETION_BASH = """\
# bash completion for clatex (generated by 'clatex --completion bash')
_clatex()
{
  local cur="${COMP_WORDS[COMP_CWORD]}"
  local opts="%s"
  if [[ "$cur" == -* ]]; then
    COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
  elif declare -F _filedir > /dev/null; then
    _filedir '@(tex|sl|txt)'
  else
    COMPREPLY=( $(compgen -f -- "$cur") )
  fi
}
complete -o filenames -F _clatex clatex"""


def completion_bash(parser):
    """ the options come from the parser, so the completion is never out of date """
    opts = [o for a in parser._actions if a.help != argparse.SUPPRESS for o in a.option_strings]
    return COMPLETION_BASH % ' '.join(opts)


def main():

    parser = argparse.ArgumentParser(description='Compile latex')

    parser.add_argument('inputs', nargs='*', help='Input file(s): .tex, .sl, tikz/table/plain text, or plots with --plots/--cmp')
    parser.add_argument('-f', dest='force', action='store_true', help='Force compilation')
    parser.add_argument('-c', dest='clean', action='store_true', help='Clean all')
    parser.add_argument('-g', dest='debug', action='store_true', help='Show warnings')
    parser.add_argument('-q', dest='quiet', action='store_true', help='No prints to std out')
    parser.add_argument('-o', dest='output',  help='Output pdf name')
    parser.add_argument('-s', dest='open_pdf', action='store_true', help='Open final pdf')
    parser.add_argument('-v', dest='verbose', action='store_true', help='Show latex output')
    parser.add_argument('-b', dest='bibtex', action='store_true', help='Compile bibliography using bibtex')
    parser.add_argument('-a', dest='fast', action='store_true', help='Compile only once')
    parser.add_argument('-j', dest='only', default='', help='Include only')
    parser.add_argument('-t', '--tex', help='Intermediate tex output name')
    parser.add_argument('--onlytex', action='store_true', help='Only create tex, don\'t compile')
    parser.add_argument('--local', action='store_true', help='Build in ./.clatex instead of ~/.cache/clatex/<dir>-<hash>')
    parser.add_argument('-z', '--tmp', action='store_true', help=argparse.SUPPRESS)  # old option: the cache is the default now
    parser.add_argument('-k', '--keep-tmp-files', dest='keep_tmp_files', action='store_true', help=argparse.SUPPRESS)  # old option: kept by default
    parser.add_argument('--rm-tmp', dest='rm_tmp', action='store_true', help='Remove the build dir after compiling (next compilation is slower)')
    parser.add_argument('--build-dir', dest='show_build_dir', action='store_true', help='Print the build dir of this directory and exit')
    parser.add_argument('-e', '--engine',  default='xelatex', help='Latex engine: pdflatex, xelatex (default), lualatex')
    parser.add_argument('--tikz',  action='store_true', help='Compile tikz picture')
    parser.add_argument('--table', action='store_true', help='Compile table')
    parser.add_argument('--plain', action='store_true', help='Compile plain text')
    parser.add_argument('-w', dest='watcher', action='store_true', help='Watch file for changes and compile')
    parser.add_argument('--nocrop', action='store_true', help='Don\'t crop pdf output')
    parser.add_argument('--no-preload', dest='no_preload', action='store_true', help='Slides (.sl): don\'t keep latex waiting in the background with the preamble read (faster next compilation)')
    parser.add_argument('--no-check', dest='no_check', action='store_true', help='Slides (.sl): don\'t report what does not fit')
    parser.add_argument('--scale', help='Table (--table): scale factor (\\scalebox)')
    parser.add_argument('--nodir', action='store_true', help='No clatex output dir')
    parser.add_argument('--atlas', action='store_true', help='Use --nodir and pdflatex engine (for ATLAS notes/papers)')

    # Merge pdfs in slides
    parser.add_argument('--plots', '--pdfs', dest='plots', action='store_true', help='Merge plots in slides')
    parser.add_argument('--cmp', dest='cmp_plots', action='store_true', help='Compare plots inside input directories (2<=N<=4)')
    parser.add_argument('--filter', help='Filter files (to use with --pdfs)')
    parser.add_argument('--sort', type=int, default=None, help='Plots (--plots): sort by the N-th field of the file name (fields split by --sort-sep)')
    parser.add_argument('--sort-sep', dest='sort_sep', default='_', help='Field separator for --sort (default: _)')


    # Templates
    parser.add_argument('--new', dest='new_sl', help='Create simplified slides template (.sl)')
    parser.add_argument('--completion', choices=['bash'], help='Print the shell completion script (bash; also zsh with bashcompinit)')
    config.args = parser.parse_args()

    if config.args.completion:
        print(completion_bash(parser))
        return 0

    if config.args.atlas:
        config.args.nodir = True
        config.args.engine = 'pdflatex'


    # Compilation directory
    if config.args.nodir:
        config.clatex_dir = None
    elif config.args.local:
        config.clatex_dir = '.clatex'
    else:
        config.clatex_dir = config.build_dir()

    if config.args.show_build_dir:
        print(config.clatex_dir if config.clatex_dir is not None else os.getcwd())
        return 0


    #
    # Templates (create and exit!)
    #
    if config.args.new_sl is not None:
        name = config.args.new_sl if config.args.new_sl.endswith('.sl') else '%s.sl' % config.args.new_sl
        if os.path.exists(name):
            print_err('%s already exists' % name)
            return 1
        with open(name, 'w+') as f:
            f.write(template_sl)
        print_good('Slides template created: %s' % name)
        return 0


    # clean clatex dir
    if config.args.clean:
        clean(config.clatex_dir)
        return 0

    if config.args.force:
        clean(config.clatex_dir)


    # create clatex dir
    if config.clatex_dir is not None:
        os.makedirs(config.clatex_dir, exist_ok=True)


    #
    # Find tex or create tmp tex if necessary
    #
    inputs = config.args.inputs

    main_tex = None
    tmp_tex  = None

    # Slides from input pdfs (--pdfs)
    if config.args.plots:

        plots = _prepare_plots(inputs)

        main_tex = '%s/plots.tex' % config.clatex_dir if config.args.tex is None else config.args.tex

        create_plots_tex(plots, main_tex)

    elif config.args.cmp_plots:

        main_tex = '%s/cmp_plots.tex' % config.clatex_dir if config.args.tex is None else config.args.tex

        create_cmp_plots_tex(inputs, main_tex)

    elif not inputs:
        main_tex = find_tex_file()

    elif inputs:
        main_tex = config.args.inputs[0]


    if main_tex is None:
        print_err('There is no tex to compile...')
        return 1


    main_pdf, tmp_tex, input_type = _prepare_tex(main_tex, tmp_tex)
    if input_type is None:
        return 1

    # exit now if only create tex option is used
    if config.args.onlytex:
        return 0


    #
    # Compilation
    #
    if tmp_tex is not None:
        status = _compile_tex(tmp_tex, main_pdf, input_type, config.args.force)
    else:
        status = _compile_tex(main_tex, main_pdf, input_type, config.args.force)

    # Continuous compilation
    if config.args.watcher:
        if watchdog_available:

            dependencies = get_tex_dependencies(main_tex)

            _watcher = TexWatcher()
            _watcher.run(main_tex, tmp_tex, main_pdf, input_type, dependencies)
        else:
            print_err('Ignoring -w option as watchdog is not installed')


    # Clean temporary files. By default the build dir is kept: with the aux files of
    # the previous compilation latex usually needs a single pass
    if config.args.rm_tmp and not config.args.nodir:
        clean(config.clatex_dir)

    # Open output pdf
    if config.args.open_pdf:
        subprocess.call([config.PDF_VIEWER, main_pdf])

    return status or 0
