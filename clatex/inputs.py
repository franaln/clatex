"""Generated .tex for plain text, tikz, tables, python scripts and plot collections."""

import os
import string
import subprocess

from .output import print_err, print_good, print_warn
from .templates import template_footer, template_plain_header, template_plots_cmp_2, template_plots_cmp_3, template_plots_cmp_4, template_plots_header, template_python_after, template_python_before, template_python_fns, template_table_header, template_tikz_header
from .util import resize_fix_label


#
# Create temporary tex files
#
def create_plain_tex(input_tex, output_tex):

    text = open(input_tex, 'r').read()

    with open(output_tex, 'wt', encoding='utf-8') as of:
        of.write(template_plain_header)
        of.write(text)
        of.write(template_footer)

def create_tikz_tex(input_tex, output_tex):

    tikzplot = open(input_tex, 'r').read()

    with open(output_tex, 'wt', encoding='utf-8') as of:
        of.write(template_tikz_header)
        of.write(tikzplot)
        of.write(template_footer)

def create_table_tex(input_tex, output_tex, scale):

    text = template_table_header

    text += '\n'
    if scale is not None:
        text += r'\scalebox{%s}{%s}' % (float(scale), open(input_tex).read())
    else:
        text += open(input_tex).read()

    text += template_footer

    with open(output_tex, 'wt', encoding='utf-8') as of:
        of.write(text)

def create_plots_tex(input_plots, output_tex):

    body = ""
    counter = 0

    #chunks = [pdf_files[x:x+config.args.cols] for x in xrange(0, len(pdf_files), config.args.cols)]

    for plot in input_plots:

        if plot[-3:] not in ('pdf', 'png'):
            continue

        title = plot[:-4].replace('_', r'\_')

        if len(title) > 75:
            title = '{\\tiny %s}' % title
        elif len(title) > 60:
            title = '{\\scriptsize %s}' % title
        elif len(title) > 45:
            title = '{\\small %s}' % title

        body += r"""
\begin{frame}{%s}
    \includegraphics[width=0.9\textwidth,height=0.9\textheight,keepaspectratio]{%s}
\end{frame}
""" % (title, plot)
        counter += 1

    if not body:
        print_err('No plots to add')
        return None

    text = template_plots_header + body + template_footer

    with open(output_tex, 'w+') as f:
        f.write(text)

    print_good('Created slides "%s" with %i plots' % (output_tex, counter))

    return

def create_cmp_plots_tex(inputs, output_tex):

    # Input should be 2-4 directories

    if not isinstance(inputs, list):
        print_err('The input for cmp_plot shoul be a list of directories (<=4)')
        return []

    dirs = [ name for name in inputs if os.path.isdir(name) ]

    if len(dirs) < 2 or len(dirs) > 4:
        print_err('The input for cmp_plot shoul be a list of directories (<=4)')
        return []


    body = ""
    counter = 0

    for name in os.listdir(dirs[0]):
        if name[-3:] not in ('pdf', 'png'):
            continue

        plots = [ os.path.join(d, name) for d in dirs if os.path.exists(os.path.join(d, name)) ]


        if len(plots) != len(dirs):
            print_warn(f'skipping {name} ...')
            continue

        counter += 1

        title = resize_fix_label(name[:-4])

        labels = [ resize_fix_label(s) for s in dirs ]

        if len(plots) == 2:
            body += string.Template(template_plots_cmp_2).substitute({
                'title': title,
                'label1': labels[0],
                'label2': labels[1],
                'plot1': plots[0],
                'plot2': plots[1]
                })

        elif len(plots) == 3:
            body += string.Template(template_plots_cmp_3).substitute({
                'title': title,
                'label1': labels[0],
                'label2': labels[1],
                'label3': labels[2],
                'plot1': plots[0],
                'plot2': plots[1],
                'plot3': plots[2]
                })
        elif len(plots) == 4:
            body += string.Template(template_plots_cmp_4).substitute({
                'title': title,
                'label1': labels[0],
                'label2': labels[1],
                'label3': labels[2],
                'label4': labels[3],
                'plot1': plots[0],
                'plot2': plots[1],
                'plot3': plots[2],
                'plot4': plots[3],
                })

    if not body:
        print_err('No plots to add')
        return None

    text = template_plots_header + body + template_footer

    with open(output_tex, 'w+') as f:
        f.write(text)

    print_good('Created %i slides "%s" comparing plots' % (counter, output_tex))

    return

def create_python_text(input_py, tmp_py, output_tex):

    python_code = template_python_fns + \
        template_python_before + \
        open(input_py).read() +\
        template_python_after

    with open(tmp_py, 'w+') as f:
        f.write(python_code)

    out = subprocess.check_output(['python3', tmp_py])

    with open(output_tex, 'w+') as f:
        f.write(out.decode('utf-8'))
