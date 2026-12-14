
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QBrush, QPen
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene


class MazeView(QGraphicsView):

    cellHovered = Signal(int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.cell = 17

        # Maze data read dynamically from ARM MazeROM
        self.maze_data = None
        self.rows = 32
        self.cols = 32
        self.cell_count = 1024

        # BFS visualization state
        self.visited_nodes = set()
        self.path_nodes = set()

        self.setScene(QGraphicsScene(self))
        self.setBackgroundBrush(QColor("#0b1423"))

        self.setFrameShape(QGraphicsView.NoFrame)

        self.setTransformationAnchor(
            QGraphicsView.AnchorUnderMouse
        )

        self.setResizeAnchor(
            QGraphicsView.AnchorViewCenter
        )

        self.setMouseTracking(True)

        self.draw_maze()

    # --------------------------------------------------------
    # LOAD MAZE FROM ARM MEMORY
    # --------------------------------------------------------

    def set_maze(self, maze_data, rows=32, cols=32):
        """
        Load rows*cols cell values read from ARM MazeROM.

        Encoding:
            0 = Traversable
            1 = Wall
            2 = Start
            3 = Destination
        """

        rows, cols = int(rows), int(cols)

        if len(maze_data) != rows * cols:
            raise ValueError(
                f"Expected {rows * cols} maze bytes, received {len(maze_data)}"
            )

        maze_data = [int(value) for value in maze_data]

        if any(value not in (0, 1, 2, 3) for value in maze_data):
            raise ValueError("Invalid maze cell encoding.")

        self.maze_data = maze_data
        self.rows = rows
        self.cols = cols
        self.cell_count = rows * cols

        # Reset visualization when a new maze is loaded
        self.visited_nodes.clear()
        self.path_nodes.clear()

        self.draw_maze()

        # Fit only when loading a new maze
        self.reset_zoom()

    # --------------------------------------------------------
    # SET VISITED NODES
    # --------------------------------------------------------

    def set_visited(self, visited_nodes):

        self.visited_nodes = {
            int(node)
            for node in visited_nodes
            if 0 <= int(node) < self.cell_count
        }

        self.draw_maze()

    # --------------------------------------------------------
    # SET PATH DURING RECONSTRUCTION
    # --------------------------------------------------------

    def set_path(self, path):

        self.path_nodes = {
            int(node)
            for node in path
            if 0 <= int(node) < self.cell_count
        }

        self.draw_maze()

    # --------------------------------------------------------
    # DISPLAY FINAL PATH ONLY
    # --------------------------------------------------------

    def set_final_path(self, path):

        self.path_nodes = {
            int(node)
            for node in path
            if 0 <= int(node) < self.cell_count
        }

        # Remove green BFS exploration
        self.visited_nodes.clear()

        self.draw_maze()

    # --------------------------------------------------------
    # CLEAR PATH
    # --------------------------------------------------------

    def clear_path(self):

        self.path_nodes.clear()
        self.draw_maze()

    # --------------------------------------------------------
    # DRAW MAZE
    # --------------------------------------------------------

    def draw_maze(self):

        sc = self.scene()
        sc.clear()

        if self.maze_data is None:

            sc.addText(
                "Connect to Keil to load MazeROM"
            ).setDefaultTextColor(QColor("#8295af"))

            sc.setSceneRect(
                0,
                0,
                self.cols * self.cell,
                self.rows * self.cell
            )

            return

        # Original maze cell colours
        colors = {
            0: "#FFFFFF",  # Unvisited
            1: "#922B36",  # Wall
            2: "#20C997",  # Start
            3: "#FF647C"   # Destination
        }

        visited_color = "#16B957"
        path_color = "#FFD700"

        # Normal cell border
        cell_pen = QPen(QColor("#26364B"))
        cell_pen.setWidthF(0.5)

        # Bold black path border
        path_pen = QPen(QColor("#111111"))
        path_pen.setWidthF(1.3)

        # Wall brick texture
        brick_pen = QPen(QColor("#050505"))
        brick_pen.setWidthF(1.0)

        for r in range(self.rows):

            for c in range(self.cols):

                node = r * self.cols + c

                # Get cell type from ARM-loaded maze
                value = self.maze_data[node]

                x = c * self.cell
                y = r * self.cell

                # ----------------------------------------
                # COLOUR PRIORITY
                # ----------------------------------------
                # 1. Reconstructed path -> Yellow
                # 2. BFS visited -> Green
                # 3. Original maze cell colour
                # ----------------------------------------

                if node in self.path_nodes:
                    color = path_color

                    # Strong outline for path cells
                    current_pen = path_pen

                elif value == 0 and node in self.visited_nodes:
                    color = visited_color

                    current_pen = cell_pen

                else:
                    color = colors[value]

                    current_pen = cell_pen

                # Draw maze cell
                sc.addRect(
                    x,
                    y,
                    self.cell,
                    self.cell,
                    current_pen,
                    QBrush(QColor(color))
                )

                # ----------------------------------------
                # BRICK TEXTURE FOR WALLS
                # ----------------------------------------

                if value == 1:

                    mid_y = y + self.cell / 2

                    sc.addLine(
                        x,
                        mid_y,
                        x + self.cell,
                        mid_y,
                        brick_pen
                    )

                    joint_x = (
                        x + self.cell * 0.35
                        if r % 2 == 0
                        else x + self.cell * 0.65
                    )

                    sc.addLine(
                        joint_x,
                        y,
                        joint_x,
                        y + self.cell,
                        brick_pen
                    )

        sc.setSceneRect(
            0,
            0,
            self.cols * self.cell,
            self.rows * self.cell
        )

    # --------------------------------------------------------
    # MOUSE WHEEL ZOOM
    # --------------------------------------------------------

    def wheelEvent(self, e):

        factor = (
            1.15
            if e.angleDelta().y() > 0
            else 1 / 1.15
        )

        self.scale(factor, factor)

    # --------------------------------------------------------
    # CELL HOVER INSPECTION
    # --------------------------------------------------------

    def mouseMoveEvent(self, e):

        if self.maze_data is not None:

            p = self.mapToScene(
                e.position().toPoint()
            )

            c = int(p.x() // self.cell)
            r = int(p.y() // self.cell)

            if 0 <= r < self.rows and 0 <= c < self.cols:

                node = r * self.cols + c

                self.cellHovered.emit(
                    r,
                    c,
                    node
                )

        super().mouseMoveEvent(e)

    # --------------------------------------------------------
    # RESET ZOOM
    # --------------------------------------------------------

    def reset_zoom(self):

        self.resetTransform()

        self.fitInView(
            self.scene().sceneRect(),
            Qt.KeepAspectRatio
        )
