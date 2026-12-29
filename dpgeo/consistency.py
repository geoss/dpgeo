"""Make noisy counts agree with each other across the tree.

After noise is added, a parent's count rarely equals the sum of its
children. Two post-processing steps fix that without spending any privacy
budget, because they only look at the noisy counts:

1. Weighted least squares (Hay et al., 2010, generalized to trees whose
   nodes have different fanouts and noise levels). The result is the set of
   counts that agree exactly (children sum to parent) and are as close as
   possible to the noisy counts, giving less weight to noisier ones. It is
   computed in one pass up the tree and one pass down.
2. Non-negative whole numbers. Going down from the region, each parent's
   whole-number total is shared among its children: their least-squares
   values are projected onto "non-negative and summing to the parent", then
   rounded so the sum is still exact. This is the same idea the Census
   Bureau's TopDown algorithm uses, with a simpler solver.
"""
import numpy as np


def least_squares(tree):
    """Fill node['ls'] with consistent real-valued estimates."""
    order = tree.postorder()
    z, v = {}, {}
    for key in order:
        node = tree.nodes[key]
        y, s2 = node['noisy'], node['var']
        kids = node['children']
        if not kids:
            z[key], v[key] = float(y), s2
            continue
        s = sum(z[c] for c in kids)
        sv = sum(v[c] for c in kids)
        w_own, w_kids = 1.0 / s2, 1.0 / sv
        z[key] = (y * w_own + s * w_kids) / (w_own + w_kids)
        v[key] = 1.0 / (w_own + w_kids)
    for key in reversed(order):  # parents before children
        node = tree.nodes[key]
        if node['parent'] is None:
            node['ls'] = z[key]
        kids = node['children']
        if not kids:
            continue
        gap = node['ls'] - sum(z[c] for c in kids)
        sv = sum(v[c] for c in kids)
        for c in kids:
            tree.nodes[c]['ls'] = z[c] + gap * v[c] / sv


def project_simplex(values, total):
    """Closest point (Euclidean) to `values` that is >= 0 and sums to total."""
    x = np.asarray(values, dtype=float)
    if total <= 0:
        return np.zeros_like(x)
    u = np.sort(x)[::-1]
    css = np.cumsum(u) - total
    idx = np.arange(1, len(u) + 1)
    rho = np.nonzero(u - css / idx > 0)[0][-1]
    theta = css[rho] / (rho + 1.0)
    return np.maximum(x - theta, 0.0)


def round_to_total(values, total):
    """Whole numbers that sum to `total`, rounding by largest remainder."""
    x = np.asarray(values, dtype=float)
    base = np.floor(x).astype(np.int64)
    short = int(total - base.sum())
    if short > 0:
        order = np.argsort(-(x - base), kind='stable')
        base[order[:short]] += 1
    elif short < 0:
        order = np.argsort(x - base, kind='stable')
        for i in order:
            if short == 0:
                break
            if base[i] > 0:
                base[i] -= 1
                short += 1
    return base


def nonnegative_integers(tree):
    """Fill node['count'] with non-negative integers that sum exactly."""
    for key in reversed(tree.postorder()):
        node = tree.nodes[key]
        if node['parent'] is None:
            node['count'] = int(max(round(node['ls']), 0))
        kids = node['children']
        if not kids:
            continue
        lsvals = [tree.nodes[c]['ls'] for c in kids]
        proj = project_simplex(lsvals, node['count'])
        ints = round_to_total(proj, node['count'])
        for c, val in zip(kids, ints):
            tree.nodes[c]['count'] = int(val)
