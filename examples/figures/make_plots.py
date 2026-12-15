#! /usr/bin/env python3
""" Generic plots for examples/example.sl (toy data, fixed seed).

usage: python3 make_plots.py   (needs numpy and matplotlib; writes the pdfs next to this file)
"""
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.size': 13,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'legend.frameon': False,
})
BLUE, ORANGE, GREY = '#3b6fb6', '#e07b39', '#555555'


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, name))
    plt.close(fig)


# mass.pdf: a peak over a falling background, with the fit
def mass():
    sig = rng.normal(91, 2.6, 4000)
    bkg = 60 + rng.exponential(25, 6000)
    data = np.concatenate([sig, bkg[bkg < 120]])
    edges = np.linspace(60, 120, 61)
    n, _ = np.histogram(data, edges)
    x = 0.5 * (edges[1:] + edges[:-1])
    width = edges[1] - edges[0]
    xs = np.linspace(60, 120, 400)
    b = len(bkg[bkg < 120]) * width / 25 * np.exp(-(xs - 60) / 25) / (1 - np.exp(-60 / 25))
    s = len(sig) * width / (2.6 * np.sqrt(2 * np.pi)) * np.exp(-0.5 * ((xs - 91) / 2.6) ** 2)

    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.fill_between(xs, b, color=GREY, alpha=0.18, lw=0, label='Background')
    ax.plot(xs, s + b, color=BLUE, lw=2, label='Signal + background fit')
    ax.errorbar(x, n, yerr=np.sqrt(n), fmt='o', ms=3.5, color='black', label='Data')
    ax.set_xlabel('Invariant mass [GeV]')
    ax.set_ylabel('Events / GeV')
    ax.set_xlim(60, 120)
    ax.set_ylim(0, 1.5 * n.max())   # room for the legend
    ax.legend(loc='upper right')
    save(fig, 'mass.pdf')


# eff_bin1..3.pdf: efficiency vs pT for two methods, one plot per eta bin
def efficiency(ibin, plateau, turn_on):
    edges = np.array([10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150])
    x = 0.5 * (edges[1:] + edges[:-1])
    xerr = 0.5 * (edges[1:] - edges[:-1])

    def curve(pt):
        return plateau / (1 + np.exp(-(pt - turn_on) / 5))

    fig, (ax, rax) = plt.subplots(2, 1, figsize=(6, 4.5), sharex=True,
                                  gridspec_kw={'height_ratios': [3, 1]})
    ratios = []
    for name, colour, shift, err in (('Method A', BLUE, -0.6, 0.012), ('Method B', ORANGE, 0.6, 0.02)):
        y = curve(x) + rng.normal(0, err, len(x))
        ax.errorbar(x + shift, y, xerr=xerr, yerr=err, fmt='o', ms=4, color=colour, label=name)
        ratios.append((y / curve(x), colour, shift, err))
    ax.set_ylabel('Efficiency')
    ax.set_ylim(0.2, 1.08)
    ax.text(0.97, 0.06, r'$%.1f < |\eta| < %.1f$' % ((ibin - 1) * 0.8, ibin * 0.8),
            transform=ax.transAxes, ha='right')
    ax.legend(loc='lower center')
    for r, colour, shift, err in ratios:
        rax.errorbar(x + shift, r, yerr=err, fmt='o', ms=3, color=colour)
    rax.axhline(1, color=GREY, lw=1)
    rax.set_ylim(0.9, 1.1)
    rax.set_ylabel('Data / fit')
    rax.set_xlabel(r'$p_\mathrm{T}$ [GeV]')
    rax.set_xscale('log')
    rax.set_xticks([10, 20, 50, 100])
    rax.set_xticklabels(['10', '20', '50', '100'])
    save(fig, 'eff_bin%d.pdf' % ibin)


# map.pdf: a 2D map
def map2d():
    x = np.linspace(-2.4, 2.4, 13)
    y = np.array([10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150])
    xc = 0.5 * (x[1:] + x[:-1])
    z = 0.97 + 0.02 * np.cos(xc)[None, :] - 0.15 / np.sqrt(y[:-1])[:, None] + rng.normal(0, 0.004, (len(y) - 1, len(xc)))

    fig, ax = plt.subplots(figsize=(6, 4.5))
    m = ax.pcolormesh(x, y, z, cmap='viridis', vmin=0.9, vmax=1.0)
    fig.colorbar(m, ax=ax, label='Scale factor')
    ax.set_yscale('log')
    ax.set_yticks([10, 20, 50, 100])
    ax.set_yticklabels(['10', '20', '50', '100'])
    ax.set_xlabel(r'$\eta$')
    ax.set_ylabel(r'$p_\mathrm{T}$ [GeV]')
    save(fig, 'map.pdf')


if __name__ == '__main__':
    mass()
    for i, (plateau, turn_on) in enumerate(((0.96, 18), (0.94, 20), (0.91, 23)), 1):
        efficiency(i, plateau, turn_on)
    map2d()
