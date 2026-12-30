"""Noise mechanisms.

These use numpy's random generator. That is fine for research and for
demonstrating the method, but floating-point noise samplers can leak
information in ways the math does not account for (Mironov, 2012). A
production release should draw its noise from a vetted library such as
OpenDP (https://opendp.org) and keep the rest of this pipeline as is.
"""
import numpy as np


def laplace(rng, scale, size=None):
    """Continuous Laplace noise with the given scale (b)."""
    return rng.laplace(0.0, scale, size)


def discrete_laplace(rng, epsilon, sensitivity, size=None):
    """Two-sided geometric noise (the discrete Laplace mechanism).

    Adding this to an integer count whose value can change by at most
    `sensitivity` gives epsilon-differential privacy, and the result stays
    an integer. P(noise = z) is proportional to alpha ** |z|, with
    alpha = exp(-epsilon / sensitivity).
    """
    alpha = np.exp(-epsilon / sensitivity)
    p = 1.0 - alpha
    # numpy's geometric starts at 1; the difference of two geometrics
    # started at 0 is two-sided geometric
    g1 = rng.geometric(p, size) - 1
    g2 = rng.geometric(p, size) - 1
    return g1 - g2


def discrete_laplace_variance(epsilon, sensitivity):
    alpha = np.exp(-epsilon / sensitivity)
    return 2.0 * alpha / (1.0 - alpha) ** 2
