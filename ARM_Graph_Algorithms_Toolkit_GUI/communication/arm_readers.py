"""
Qt-free helpers that turn ARM memory (read through UVSCInterface) into
plain Python objects.

The active test case is never hard-coded in the GUI.  Both test cases are
selected in the assembly (BFS_TEST_CASE / DIJKSTRA_TEST_CASE) and the
selected data is exported from Flash, so the GUI simply reads:

    BFS      : BFS_Rows, BFS_Columns, BFS_CellCount,
               BFS_StartNode, BFS_EndNode, MazeROM
    Dijkstra : DijkstraVertexCount, DijkstraSourceConfig,
               DijkstraDestinationConfig, DijkstraGraphROM

Rebuild + reload in Keil, press "Reload from ARM" (or just start live
monitoring again) and the GUI follows whichever test case is loaded.
"""

from dataclasses import dataclass, field


# Buffer sizes in the assembly (GraphMemory.s / Dijkstra.s)
MAX_MAZE_CELLS = 1024     # Maze / Visited / Parent / Path
MAX_VERTICES = 10         # DijkstraDistance etc. are sized for 10 vertices

BFS_STATUS_NAMES = {
    0: "Idle",
    1: "Searching",
    2: "Path found",
    3: "No path",
    4: "Error",
}

DIJKSTRA_STATUS_NAMES = {
    0: "Idle",
    1: "Running",
    2: "Path found",
    3: "No path",
    4: "Error",
}


def _require_stopped(uvsc, what):
    if not uvsc.is_target_stopped():
        raise RuntimeError(f"Stop the Keil target before reading {what}.")


# ============================================================
# BFS
# ============================================================

@dataclass
class BfsConfig:
    rows: int
    cols: int
    cells: int
    start: int
    end: int
    maze: list = field(repr=False)

    def rc(self, node):
        return divmod(node, self.cols)


@dataclass
class BfsSnapshot:
    status: int
    visited: set
    path_length: int
    path: list
    complete: bool


def read_bfs_config(uvsc):
    """Read the active BFS test case from Flash (target must be stopped)."""

    _require_stopped(uvsc, "the maze")
    uvsc.clear_symbol_cache()

    rows = uvsc.read_u32("BFS_Rows")
    cols = uvsc.read_u32("BFS_Columns")
    cells = uvsc.read_u32("BFS_CellCount")
    start = uvsc.read_u32("BFS_StartNode")
    end = uvsc.read_u32("BFS_EndNode")

    if not (1 <= rows <= MAX_MAZE_CELLS and 1 <= cols <= MAX_MAZE_CELLS):
        raise RuntimeError(f"Implausible maze size {rows} x {cols}.")
    if rows * cols != cells:
        raise RuntimeError(
            f"BFS_CellCount ({cells}) != rows x columns ({rows} x {cols})."
        )
    if cells > MAX_MAZE_CELLS:
        raise RuntimeError(
            f"Maze has {cells} cells; RAM buffers only hold {MAX_MAZE_CELLS}."
        )
    if start >= cells or end >= cells:
        raise RuntimeError("Start/destination node is outside the maze.")

    maze = uvsc.read_u8_array("MazeROM", cells)

    if any(v not in (0, 1, 2, 3) for v in maze):
        raise RuntimeError("MazeROM contains an invalid cell value.")

    return BfsConfig(rows, cols, cells, start, end, maze)


def is_complete_bfs_path(path, start, end, cols):
    """
    True only for the finished path: start ... end, every step to a
    4-neighbour.  BFS_ReconstructPath first writes end->start, then swaps
    in place, so a half-built or half-reversed path fails this test.
    """

    if not path or path[0] != start or path[-1] != end:
        return False

    for a, b in zip(path, path[1:]):
        ra, ca = divmod(a, cols)
        rb, cb = divmod(b, cols)
        if abs(ra - rb) + abs(ca - cb) != 1:
            return False

    return True


def read_bfs_snapshot(uvsc, cfg):
    visited_bytes = uvsc.read_u8_array("Visited", cfg.cells)
    visited = {i for i, v in enumerate(visited_bytes) if v}

    status = uvsc.read_u32("AlgorithmStatus")
    path_length = uvsc.read_u32("PathLength")

    if 0 < path_length <= cfg.cells:
        path = list(uvsc.read_u16_array("Path", path_length))
    else:
        path = []

    complete = is_complete_bfs_path(path, cfg.start, cfg.end, cfg.cols)

    return BfsSnapshot(status, visited, path_length, path, complete)


# ============================================================
# DIJKSTRA
# ============================================================

@dataclass
class DijkstraConfig:
    n: int
    source: int
    dest: int
    matrix: list = field(repr=False)     # flat n*n, row = source vertex
    edges: list = field(default_factory=list)   # (u, v, weight)


@dataclass
class DijkstraSnapshot:
    status: int
    distances: list
    visited: list
    current: int
    neighbor: int
    iterations: int
    path_length: int
    path: list
    complete: bool


def edges_from_matrix(flat, n):
    edges = []
    for u in range(n):
        for v in range(n):
            w = flat[u * n + v]
            if w and u != v:
                edges.append((u, v, int(w)))
    return edges


def read_dijkstra_config(uvsc):
    """Read the active Dijkstra test case from Flash (target must be stopped)."""

    _require_stopped(uvsc, "the graph")
    uvsc.clear_symbol_cache()

    n = uvsc.read_u32("DijkstraVertexCount")
    source = uvsc.read_u32("DijkstraSourceConfig")
    dest = uvsc.read_u32("DijkstraDestinationConfig")

    if not 1 <= n <= MAX_VERTICES:
        raise RuntimeError(
            f"DijkstraVertexCount = {n}; the GUI/RAM buffers support 1-{MAX_VERTICES}."
        )
    if source >= n or dest >= n:
        raise RuntimeError("Source/destination vertex is outside the graph.")

    matrix = uvsc.read_u32_array("DijkstraGraphROM", n * n)

    return DijkstraConfig(
        n, source, dest, matrix, edges_from_matrix(matrix, n)
    )


def is_complete_dijkstra_path(path, cfg):
    """source ... destination where every step is an edge in the graph."""

    if not path or path[0] != cfg.source or path[-1] != cfg.dest:
        return False

    for a, b in zip(path, path[1:]):
        if a >= cfg.n or b >= cfg.n or cfg.matrix[a * cfg.n + b] == 0:
            return False

    return True


def read_dijkstra_snapshot(uvsc, cfg):
    n = cfg.n

    distances = list(uvsc.read_u32_array("DijkstraDistance", n))
    visited_bytes = uvsc.read_u8_array("DijkstraVisited", n)
    visited = [i for i, v in enumerate(visited_bytes) if v]

    current = uvsc.read_u32("DijkstraCurrentNode")
    neighbor = uvsc.read_u32("DijkstraNeighborNode")
    iterations = uvsc.read_u32("DijkstraIterationCount")
    status = uvsc.read_u32("DijkstraAlgorithmStatus")
    path_length = uvsc.read_u32("DijkstraPathLength")

    path = []
    if status == 2 and 0 < path_length <= n:
        path = list(uvsc.read_u32_array("DijkstraPath", path_length))

    complete = is_complete_dijkstra_path(path, cfg)

    return DijkstraSnapshot(
        status, distances, visited, current, neighbor,
        iterations, path_length, path, complete
    )
