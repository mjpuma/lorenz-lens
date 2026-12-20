"""Lorenz lens: Lorenz curve, dual Lorenz curve and Gini for disruption bounds.

Units i have a size s_i > 0 (the extent that can be disrupted) and a value
v_i >= 0 (what is lost). Their intensity is v_i / s_i.

* Lorenz curve L(x): units ranked by intensity, lowest first. The least value
  that can be lost when a share x of total size is disrupted.
* Dual Lorenz curve D(x) = 1 - L(1 - x): highest intensity first. The most
  value that can be lost.
* Lorenz zonoid ("lens"): the region between them. Every disruption of share
  x, whichever units it hits, lies inside it. Its area equals the Gini
  coefficient G (size-weighted), because the lens is symmetric about the
  diagonal and the area between L and the diagonal is G/2.

Units may be split fractionally (a footprint can cover part of a unit), which
makes the curves piecewise linear between unit boundaries.
"""
from __future__ import annotations
import numpy as np

__all__ = ["lorenz", "dual", "gini", "bounds", "lens_position"]


def _prep(size, value):
    s = np.asarray(size, float); v = np.asarray(value, float)
    if s.shape != v.shape:
        raise ValueError("size and value must have the same length")
    keep = s > 0
    if np.any(v[keep] < 0):
        raise ValueError("values must be non-negative")
    return s[keep], v[keep]


def lorenz(size, value, shares=True):
    """Vertices (x, y) of the Lorenz curve, lowest intensity first."""
    s, v = _prep(size, value)
    o = np.argsort(v / s, kind="stable")
    x = np.concatenate([[0.0], np.cumsum(s[o])])
    y = np.concatenate([[0.0], np.cumsum(v[o])])
    if shares:
        x, y = x / x[-1], y / y[-1]
    return x, y


def dual(size, value, shares=True):
    """Vertices (x, y) of the dual Lorenz curve, highest intensity first."""
    s, v = _prep(size, value)
    o = np.argsort(-(v / s), kind="stable")
    x = np.concatenate([[0.0], np.cumsum(s[o])])
    y = np.concatenate([[0.0], np.cumsum(v[o])])
    if shares:
        x, y = x / x[-1], y / y[-1]
    return x, y


def gini(size, value):
    """Size-weighted Gini coefficient = area of the Lorenz lens (in shares)."""
    x, y = lorenz(size, value)
    return float(1.0 - np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1])))


def bounds(size, value, x, shares=True):
    """(least, most) value lost when a share x (0..1) of total size is disrupted."""
    lx, ly = lorenz(size, value, shares)
    dx, dy = dual(size, value, shares)
    xx = np.asarray(x, float) * (1.0 if shares else lx[-1])
    return np.interp(xx, lx, ly), np.interp(xx, dx, dy)


def lens_position(size, value, event_size_share, event_value_share):
    """Where an event sits inside the lens: 0 = on the Lorenz curve (best case),
    1 = on the dual curve (worst case)."""
    lo, hi = bounds(size, value, event_size_share)
    return (np.asarray(event_value_share) - lo) / np.where(hi > lo, hi - lo, np.nan)
