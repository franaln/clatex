"""Small helpers: labels, file times and sizes, image conversion, moving and cleaning files."""

import os
import shutil

from . import config


#
# utils
#
def fix_label(s):
    return s.replace('_', r'\_')

def resize_label(s):
    if len(s) > 75:
        return '{\\tiny %s}' % s
    elif len(s) > 60:
        return '{\\scriptsize %s}' % s
    elif len(s) > 45:
        return '{\\small %s}' % s
    else:
        return s

def resize_fix_label(s):
    return resize_label(fix_label(s))

def get_mtime(fname):
    return os.path.getmtime(fname)

def bytes_to_human(num):
    num = int(num)
    for unit in ['', 'K', 'M', 'G', 'T', 'P', 'E', 'Z']:
        if abs(num) < 1024.0:
            return "%3.1f %sB" % (num, unit)
        num /= 1024.0
    return "%.1f %sB" % (num, 'Y')

def convert_image(fname):
    iname = fname
    oname = os.path.splitext(fname)[0] + '.pdf'
    cmd = 'convert %s %s' % (iname, oname)
    os.system(cmd)

def crop_pdf(input_pdf, output_pdf):
    os.system('pdfcrop {0} {1} > /dev/null'.format(input_pdf, output_pdf))

def move_file(old_path, new_path):
    # overwrite the existing file in place instead of replacing it: pdf viewers
    # (e.g. VS Code) see a change and reload, instead of a delete that closes them
    if os.path.isfile(new_path) and not os.path.islink(new_path):
        shutil.copyfile(old_path, new_path)
        os.remove(old_path)
    else:
        shutil.move(old_path, new_path)

def clean(fname):
    if config.clatex_dir is None:
        # FIX: actually we have to remove all .aux/.pdf files
        return

    # try:a
    #     os.unlink(fname)
    # except FileNotFoundError:
    #     pass
    # except IsADirectoryError:

    path = os.path.abspath(fname)

    # latex runs waiting in the build dir (preload.py)
    from .preload import stop_all
    stop_all(path)

    if os.path.exists(path):
        shutil.rmtree(path)
