"""
Qt-free layout helpers so any adjacency matrix (test case 1, 2, ...) is
drawn as a clean left-to-right layered graph.
"""

import math


def compute_layers(n, edges, source):
    """Longest-path layering; falls back to BFS depth if the graph has a cycle."""

    succs = [[] for _ in range(n)]
    indeg = [0] * n

    for u, v, _ in edges:
        succs[u].append(v)
        indeg[v] += 1

    layer = [0] * n
    queue = [i for i in range(n) if indeg[i] == 0]
    processed = 0

    while queue:
        u = queue.pop(0)
        processed += 1
        for v in succs[u]:
            layer[v] = max(layer[v], layer[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)

    if processed == n:
        return layer

    # Cyclic graph: depth from the source, unreachable vertices last.
    depth = [None] * n
    depth[source] = 0
    queue = [source]

    while queue:
        u = queue.pop(0)
        for v in succs[u]:
            if depth[v] is None:
                depth[v] = depth[u] + 1
                queue.append(v)

    last = max((d for d in depth if d is not None), default=0)
    return [d if d is not None else last + 1 for d in depth]


def layered_positions(
    n, edges, source,
    width=1000, height=510, margin_x=75, margin_y=65
):
    """Return {vertex: (x, y)}."""

    raw = compute_layers(n, edges, source)

    used = sorted(set(raw))
    layer = [used.index(x) for x in raw]
    num_layers = len(used)

    preds = [[] for _ in range(n)]
    succs = [[] for _ in range(n)]
    for u, v, _ in edges:
        preds[v].append(u)
        succs[u].append(v)

    columns = [[] for _ in range(num_layers)]
    for i in range(n):
        columns[layer[i]].append(i)

    def y_positions(col):
        k = len(col)
        if k == 1:
            return {col[0]: height / 2}
        span = min(height - 2 * margin_y, (k - 1) * 180)
        top = height / 2 - span / 2
        return {node: top + i * span / (k - 1) for i, node in enumerate(col)}

    y = {}
    for col in columns:
        y.update(y_positions(col))

    # Barycentre sweeps to reduce edge crossings.
    for _ in range(3):
        for L in range(1, num_layers):
            columns[L].sort(
                key=lambda v: (
                    sum(y[p] for p in preds[v]) / len(preds[v])
                    if preds[v] else y[v],
                    v,
                )
            )
            y.update(y_positions(columns[L]))
        for L in range(num_layers - 2, -1, -1):
            columns[L].sort(
                key=lambda v: (
                    sum(y[s] for s in succs[v]) / len(succs[v])
                    if succs[v] else y[v],
                    v,
                )
            )
            y.update(y_positions(columns[L]))

    positions = {}
    for L, col in enumerate(columns):
        x = (
            width / 2 if num_layers == 1
            else margin_x + L * (width - 2 * margin_x) / (num_layers - 1)
        )
        for node in col:
            positions[node] = (x, y[node])

    return positions


# ------------------------------------------------------------
# Edge routing
# ------------------------------------------------------------

def _segment_distance(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def bezier_point(p0, c, p2, t):
    a, b, d = (1 - t) ** 2, 2 * (1 - t) * t, t * t
    return (
        a * p0[0] + b * c[0] + d * p2[0],
        a * p0[1] + b * c[1] + d * p2[1],
    )


def edge_control_point(u, v, positions, radius, has_reverse=False):
    """
    None  -> draw a straight line.
    (x,y) -> quadratic-Bezier control point that bows the edge around
             vertices in the way (or apart from an opposite-direction edge).
    """

    p1, p2 = positions[u], positions[v]
    others = [positions[k] for k in positions if k not in (u, v)]
    clearance = radius + 10

    blocked = any(
        _segment_distance(ox, oy, p1[0], p1[1], p2[0], p2[1]) < clearance
        for ox, oy in others
    )

    if not blocked and not has_reverse:
        return None

    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length

    if not blocked:
        # Opposite-direction pair: each bows to its own side.
        return (mx + nx * 70, my + ny * 70)

    best, best_clear = None, -1.0

    for magnitude in (110, 160, 220, 280):
        for sign in (1, -1):
            c = (mx + nx * magnitude * sign, my + ny * magnitude * sign)
            clear = min(
                (
                    math.hypot(
                        bezier_point(p1, c, p2, t)[0] - ox,
                        bezier_point(p1, c, p2, t)[1] - oy,
                    )
                    for t in (i / 20 for i in range(1, 20))
                    for ox, oy in others
                ),
                default=1e9,
            )
            if clear >= clearance:
                return c
            if clear > best_clear:
                best, best_clear = c, clear

    return best
