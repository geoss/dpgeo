"""Merge small released cells with their neighbours (post-processing).

Within one region, the leaf cells of the tree tile the region. Any group of
cells whose released count is below `min_count` is merged into the touching
group with the smallest released count, smallest groups first. Choosing the
smallest neighbour keeps a small cell from swallowing a large, detailed one,
which was the cause of the collapse in the original top-down method.

Only released (noisy) counts are used, so this step costs no privacy.
"""
import heapq

import numpy as np
import pandas as pd

from .geometry import touching_matrix


def merge_small_areas(tree, region_id, min_count):
    leaves = tree.leaves(region_id)
    if not leaves:
        root = tree.nodes[(region_id, '')]
        return pd.DataFrame([dict(region=region_id, cells=[], count=root['count'],
                                  n_cells=0, below_min=root['count'] < min_count)])
    boxes = np.array([tree.nodes[k]['box'] for k in leaves])
    counts = [tree.nodes[k]['count'] for k in leaves]
    touch = touching_matrix(boxes)
    centers = np.column_stack([(boxes[:, 0] + boxes[:, 1]) / 2,
                               (boxes[:, 2] + boxes[:, 3]) / 2])

    members = {i: [i] for i in range(len(leaves))}
    total = {i: counts[i] for i in range(len(leaves))}
    nbrs = {i: set(np.nonzero(touch[i])[0].tolist()) for i in range(len(leaves))}
    heap = [(total[i], i) for i in members if total[i] < min_count]
    heapq.heapify(heap)

    while heap and len(members) > 1:
        c, g = heapq.heappop(heap)
        if g not in members or total[g] != c or c >= min_count:
            continue
        cands = [n for n in nbrs[g] if n in members]
        if not cands:
            # no touching group (for example an island): use the nearest one
            mine = centers[members[g]].mean(axis=0)
            others = [o for o in members if o != g]
            cands = [min(others, key=lambda o: float(
                np.min(((centers[members[o]] - mine) ** 2).sum(axis=1))))]
        target = min(cands, key=lambda n: (total[n], n))
        members[target].extend(members.pop(g))
        total[target] += total.pop(g)
        merged_nbrs = (nbrs.pop(g) | nbrs[target]) - {g, target}
        nbrs[target] = merged_nbrs
        for n in merged_nbrs:
            nbrs[n].discard(g)
            nbrs[n].add(target)
        if total[target] < min_count:
            heapq.heappush(heap, (total[target], target))

    rows = []
    for g, idx in members.items():
        cells = sorted(leaves[i][1] for i in idx)
        rows.append(dict(region=region_id, cells=cells, count=int(total[g]),
                         n_cells=len(cells), below_min=total[g] < min_count))
    return pd.DataFrame(rows)
