# utils.py
# Shared constants and small utility functions used across snakeoil modules.

import math

PI = 3.14159265359

data_size = 2**17


def clip(v, lo, hi):
    """Clip value v to the range [lo, hi]."""
    if v < lo:
        return lo
    elif v > hi:
        return hi
    else:
        return v


def bargraph(x, mn, mx, w, c='X'):
    """Draws a simple ASCII-art bar graph. Very handy for
    visualising what's going on with the data.
    x  = Value from sensor
    mn = minimum plottable value
    mx = maximum plottable value
    w  = width of plot in characters
    c  = the character to plot with"""
    if not w:
        return ''           # No width!
    if x < mn:
        x = mn              # Clip to bounds.
    if x > mx:
        x = mx              # Clip to bounds.
    tx = mx - mn            # Total real units possible to show on graph.
    if tx <= 0:
        return 'backwards'  # Stupid bounds.
    upw = tx / float(w)     # X Units per output char width.
    if upw <= 0:
        return 'what?'      # Don't let this happen.
    negpu, pospu, negnonpu, posnonpu = 0, 0, 0, 0
    if mn < 0:              # Then there is a negative part to graph.
        if x < 0:           # And the plot is on the negative side.
            negpu = -x + min(0, mx)
            negnonpu = -mn + x
        else:               # Plot is on pos. Neg side is empty.
            negnonpu = -mn + min(0, mx)
    if mx > 0:              # There is a positive part to the graph.
        if x > 0:           # And the plot is on the positive side.
            pospu = x - max(0, mn)
            posnonpu = mx - x
        else:               # Plot is on neg. Pos side is empty.
            posnonpu = mx - max(0, mn)
    nnc = int(negnonpu / upw) * '-'
    npc = int(negpu / upw) * c
    ppc = int(pospu / upw) * c
    pnc = int(posnonpu / upw) * '_'
    return '[%s]' % (nnc + npc + ppc + pnc)
