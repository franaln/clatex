"""Coloured messages. -q (quiet) silences them all."""

from . import config


C_WARNING = '\033[93m'
C_ERROR   = '\033[0;31m'
C_INFO    = '\033[0;32m'
C_RESET   = '\033[0m'


def quiet():
    # args is None when the functions are used without the command line (tests)
    return config.args is not None and config.args.quiet

def print_info(msg):
    if quiet():
        return
    print(msg)

def print_good(msg):
    if quiet():
        return
    print(C_INFO + msg + C_RESET)

def print_warn(msg):
    if quiet():
        return
    print(C_WARNING + msg + C_RESET)

def print_err(msg):
    if quiet():
        return
    print(C_ERROR + msg + C_RESET)
