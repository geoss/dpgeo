"""Noise mechanisms, with two interchangeable sources of noise.

- "opendp" (the default) draws every noise value from OpenDP
  (https://opendp.org), a vetted, open-source differential privacy library.
  Its samplers are built to avoid the floating-point attacks that naive
  samplers are open to (Mironov, 2012), and OpenDP itself reports the
  epsilon each noise step spends, which the release checks against its own
  accounting. OpenDP draws from the operating system's secure randomness,
  so its results cannot be repeated with a seed.
- "numpy" uses numpy's seeded random generator. Results repeat exactly for
  the same seed, which is handy for tests and experiments, but it is not
  hardened for a real release.

Both give the same distributions: continuous Laplace noise for PrivTree's
split decisions and discrete Laplace (two-sided geometric) noise for counts.
"""
import numpy as np


def discrete_laplace(rng, epsilon, sensitivity, size=None):
    """Two-sided geometric noise from numpy.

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


class NumpyNoise:
    name = 'numpy'

    def __init__(self, rng):
        self.rng = rng
        self.spent = []

    def add_laplace(self, value, scale):
        return float(value) + float(self.rng.laplace(0.0, scale))

    def add_discrete_laplace(self, counts, epsilon, sensitivity):
        counts = np.asarray(counts, dtype=np.int64)
        return counts + discrete_laplace(self.rng, epsilon, sensitivity, len(counts))


class OpenDPNoise:
    name = 'opendp'

    def __init__(self):
        try:
            import opendp.prelude as dp
        except ImportError as e:  # pragma: no cover
            raise ImportError("noise='opendp' needs the opendp package "
                              "(pip install opendp), or use noise='numpy'") from e
        # OpenDP asks callers to opt in to components still under review
        dp.enable_features('contrib')
        self.dp = dp
        self._float = {}
        self.spent = []  # (what, epsilon reported by OpenDP)

    def _laplace_float(self, scale):
        meas = self._float.get(scale)
        if meas is None:
            dp = self.dp
            meas = dp.m.make_laplace(dp.atom_domain(T=float, nan=False),
                                     dp.absolute_distance(T=float), scale=scale)
            self._float[scale] = meas
        return meas

    def add_laplace(self, value, scale):
        return float(self._laplace_float(scale)(float(value)))

    def add_discrete_laplace(self, counts, epsilon, sensitivity):
        dp = self.dp
        scale = sensitivity / epsilon
        meas = dp.m.make_laplace(dp.vector_domain(dp.atom_domain(T=int)),
                                 dp.l1_distance(T=int), scale=scale)
        reported = meas.map(sensitivity)
        if reported > epsilon * (1 + 1e-9):
            raise AssertionError(f"OpenDP reports epsilon {reported}, expected {epsilon}")
        self.spent.append(('counts, one level', float(reported)))
        return np.asarray(meas([int(c) for c in counts]), dtype=np.int64)

    def record_privtree(self, lam, sensitivity, beta):
        """PrivTree's cost from OpenDP's own accounting of one Laplace draw.

        OpenDP reports the epsilon of a single draw at scale lam. PrivTree's
        theorem (Zhang et al., 2016) multiplies that by (2 beta - 1)/(beta - 1)
        to cover every split decision in the tree."""
        per_draw = float(self._laplace_float(lam).map(float(sensitivity)))
        total = per_draw * (2 * beta - 1) / (beta - 1)
        self.spent.append(('tree shape (PrivTree)', total))
        return total


def make_noise(kind, rng):
    if kind == 'opendp':
        return OpenDPNoise()
    if kind == 'numpy':
        return NumpyNoise(rng)
    raise ValueError("noise must be 'opendp' or 'numpy'")
