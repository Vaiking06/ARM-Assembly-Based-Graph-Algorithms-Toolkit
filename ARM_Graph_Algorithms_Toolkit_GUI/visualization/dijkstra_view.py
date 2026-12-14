import math

from PySide6.QtCore import Qt, QPointF, QLineF, QRectF
from PySide6.QtGui import (
    QColor, QBrush, QPen, QFont, QPainter, QPolygonF, QPainterPath
)
from PySide6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsEllipseItem,
    QGraphicsPolygonItem, QGraphicsSimpleTextItem
)

from visualization.graph_layout import (
    layered_positions, edge_control_point, bezier_point
)

VERTEX_LABELS = list("ABCDEFGHIJ")
NODE_RADIUS = 34
BASE_RECT = QRectF(0, 0, 1000, 510)

COLORS = {
    "unvisited_fill": "#14243a", "unvisited_border": "#66809e",
    "seen_fill": "#18344a", "seen_border": "#38a9c9",
    "compared_fill": "#5a3b12", "compared_border": "#f5b942",
    "visited_fill": "#123f38", "visited_border": "#35d0a0",
    "current_fill": "#153f65", "current_border": "#42b9ff",
    "path_fill": "#4a244d", "path_border": "#e18bff",
    "text": "#eaf3ff", "edge": "#71849e",
}


class DijkstraGraphView(QGraphicsView):
    """
    Graph renderer.  The graph itself (vertex count, edges, source,
    destination) is supplied by set_graph() from the active ARM test case;
    live state arrives via set_snapshot().
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.graph_scene = QGraphicsScene(self)
        self.setScene(self.graph_scene)
        self.setBackgroundBrush(QColor("#0b1423"))
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setRenderHint(QPainter.TextAntialiasing, True)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setMinimumHeight(430)

        self.n = 0
        self.edges = []
        self.source = None
        self.dest = None
        self.positions = {}
        self._reverse = set()

        self._reset_state()
        self._draw()
        self.reset_zoom()

    # ------------------------------------------------------------
    def _reset_state(self):
        self.distances = [None] * self.n
        self.visited = set()
        self.current_node = None
        self.comparing_node = None
        self.path_nodes = set()
        self.compared_edge = None
        self.path_edges = set()

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)

    def reset_zoom(self):
        self.resetTransform()
        self.fitInView(self.graph_scene.sceneRect(), Qt.KeepAspectRatio)

    def _valid_node(self, node):
        if node is None:
            return None
        node = int(node)
        return node if 0 <= node < self.n else None

    # ------------------------------------------------------------
    def set_graph(self, n, edges, source, dest):
        """Load the active test-case graph (edges = [(u, v, weight)])."""
        self.n = int(n)
        self.edges = [(int(u), int(v), int(w)) for u, v, w in edges]
        self.source = int(source)
        self.dest = int(dest)

        raw = layered_positions(self.n, self.edges, self.source)
        self.positions = {k: QPointF(x, y) for k, (x, y) in raw.items()}
        pairs = {(u, v) for u, v, _ in self.edges}
        self._reverse = {(u, v) for u, v in pairs if (v, u) in pairs}

        self.show_initial_state()
        self.reset_zoom()

    def show_initial_state(self):
        self._reset_state()
        if self.n:
            self.distances[self.source] = 0
        self._draw()

    def set_snapshot(
        self, distances=None, visited=None, current_node=None,
        comparing_node=None, path=None, compared_edge=None
    ):
        if distances is not None:
            if len(distances) != self.n:
                raise ValueError(
                    f"Expected {self.n} Dijkstra distances, got {len(distances)}."
                )
            self.distances = [
                None if value is None or int(value) >= 0x7FFFFFFF
                else int(value)
                for value in distances
            ]

        if visited is not None:
            self.visited = {int(v) for v in visited if 0 <= int(v) < self.n}

        self.current_node = self._valid_node(current_node)
        self.comparing_node = self._valid_node(comparing_node)
        path = [int(v) for v in (path or []) if 0 <= int(v) < self.n]
        self.path_nodes = set(path)
        self.path_edges = set(zip(path, path[1:]))
        self.compared_edge = compared_edge
        self._draw()

    def _state(self, node):
        if node in self.path_nodes:
            return "path"
        if node == self.comparing_node:
            return "compared"
        if node == self.current_node:
            return "current"
        if node in self.visited:
            return "visited"
        if self.distances[node] is not None:
            return "seen"
        return "unvisited"

    # ------------------------------------------------------------
    def _draw(self):
        self.graph_scene.clear()

        if self.n == 0:
            self.graph_scene.addText(
                "Connect to Keil to load the graph from ARM Flash"
            ).setDefaultTextColor(QColor("#8295af"))
            self.graph_scene.setSceneRect(0, 0, 1000, 510)
            return

        self._placed_weight_labels = []
        for u, v, weight in self.edges:
            self._draw_edge(u, v, weight)
        for node in range(self.n):
            self._draw_node(node)

        rect = self.graph_scene.itemsBoundingRect().united(BASE_RECT)
        self.graph_scene.setSceneRect(rect.adjusted(-10, -10, 10, 10))

    @staticmethod
    def _unit(a, b):
        dx, dy = b.x() - a.x(), b.y() - a.y()
        length = max(math.hypot(dx, dy), 1.0)
        return dx / length, dy / length

    def _edge_label_position(self, start, end, ctrl, label_width, label_height,
                             u, v):
        """
        Find a readable weight-label position on/near this edge.

        Candidate positions are sampled at several points along the edge and
        offset perpendicular to the local edge direction. The score penalizes
        overlap with other weight labels and proximity to unrelated vertices.
        """
        if ctrl is None:
            dx = end.x() - start.x()
            dy = end.y() - start.y()
            length = max(math.hypot(dx, dy), 1.0)
            samples = []
            for t in (0.35, 0.50, 0.65):
                x = start.x() + t * dx
                y = start.y() + t * dy
                tx, ty = dx / length, dy / length
                samples.append((x, y, tx, ty))
        else:
            cx, cy = ctrl
            samples = []
            for t in (0.30, 0.40, 0.50, 0.60, 0.70):
                one_minus = 1.0 - t
                x = (one_minus * one_minus * start.x()
                     + 2 * one_minus * t * cx + t * t * end.x())
                y = (one_minus * one_minus * start.y()
                     + 2 * one_minus * t * cy + t * t * end.y())

                # Derivative of the quadratic Bezier gives the local tangent.
                tx = 2 * one_minus * (cx - start.x()) + 2 * t * (end.x() - cx)
                ty = 2 * one_minus * (cy - start.y()) + 2 * t * (end.y() - cy)
                tangent_length = max(math.hypot(tx, ty), 1.0)
                samples.append((x, y, tx / tangent_length, ty / tangent_length))

        offsets = (15, -15, 25, -25, 36, -36, 0)
        best_position = None
        best_score = float("inf")

        for x, y, tx, ty in samples:
            # Unit normal perpendicular to the local edge tangent.
            nx, ny = -ty, tx

            for offset in offsets:
                lx = x + nx * offset
                ly = y + ny * offset

                left = lx - label_width / 2 - 3
                right = lx + label_width / 2 + 3
                top = ly - label_height / 2 - 2
                bottom = ly + label_height / 2 + 2

                score = 0.0

                # Penalize overlap with labels already placed.
                for old_left, old_top, old_right, old_bottom in self._placed_weight_labels:
                    overlap_x = max(0.0, min(right, old_right) - max(left, old_left))
                    overlap_y = max(0.0, min(bottom, old_bottom) - max(top, old_top))
                    if overlap_x > 0 and overlap_y > 0:
                        score += 10000.0 + overlap_x * overlap_y * 20.0

                # Keep labels away from every non-endpoint vertex.
                for node, point in self.positions.items():
                    if node in (u, v):
                        continue
                    distance = math.hypot(lx - point.x(), ly - point.y())
                    required = NODE_RADIUS + max(label_width, label_height) / 2 + 9
                    if distance < required:
                        score += (required - distance) ** 2 * 8.0

                # A small preference for modest offsets and central positions.
                score += abs(offset) * 0.08
                score += abs(x - (start.x() + end.x()) / 2) * 0.015

                if score < best_score:
                    best_score = score
                    best_position = QPointF(lx, ly)
                    best_rect = (left, top, right, bottom)

        self._placed_weight_labels.append(best_rect)
        return best_position

    def _draw_edge(self, u, v, weight):
        p1, p2 = self.positions[u], self.positions[v]
        raw_pos = {k: (p.x(), p.y()) for k, p in self.positions.items()}
        ctrl = edge_control_point(
            u, v, raw_pos, NODE_RADIUS, (u, v) in self._reverse
        )

        if ctrl is None:
            ux, uy = self._unit(p1, p2)
            sx, sy = ux, uy
            ex, ey = ux, uy
        else:
            c = QPointF(*ctrl)
            sx, sy = self._unit(p1, c)
            ex, ey = self._unit(c, p2)

        start = QPointF(p1.x() + sx * NODE_RADIUS, p1.y() + sy * NODE_RADIUS)
        end = QPointF(
            p2.x() - ex * (NODE_RADIUS + 2), p2.y() - ey * (NODE_RADIUS + 2)
        )

        edge = (u, v)
        if edge in self.path_edges:
            color, width = QColor(COLORS["path_border"]), 3.2
        elif edge == self.compared_edge:
            color, width = QColor(COLORS["compared_border"]), 3.0
        else:
            color, width = QColor(COLORS["edge"]), 1.6

        if ctrl is None:
            self.graph_scene.addLine(QLineF(start, end), QPen(color, width))
        else:
            path = QPainterPath(start)
            path.quadTo(QPointF(*ctrl), end)
            self.graph_scene.addPath(path, QPen(color, width))

        # Draw the arrowhead at the destination end of the directed edge.
        angle = math.atan2(ey, ex)
        alen, a = 11, math.pi / 6
        p_a = QPointF(end.x() - alen * math.cos(angle - a),
                      end.y() - alen * math.sin(angle - a))
        p_b = QPointF(end.x() - alen * math.cos(angle + a),
                      end.y() - alen * math.sin(angle + a))
        arrow = QGraphicsPolygonItem(QPolygonF([end, p_a, p_b]))
        arrow.setBrush(QBrush(color))
        arrow.setPen(QPen(color, 0.8))
        self.graph_scene.addItem(arrow)

        # Measure the label before choosing its position.
        label = QGraphicsSimpleTextItem(str(weight))
        label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        label.setBrush(QBrush(QColor("#e5edf8")))
        bounds = label.boundingRect()

        label_pos = self._edge_label_position(
            start, end, ctrl, bounds.width(), bounds.height(), u, v
        )

        label.setPos(label_pos.x() - bounds.width() / 2,
                     label_pos.y() - bounds.height() / 2)

        # Opaque background keeps the weight readable over crossing edges.
        bg = self.graph_scene.addRect(
            label_pos.x() - bounds.width() / 2 - 3,
            label_pos.y() - bounds.height() / 2 - 2,
            bounds.width() + 6, bounds.height() + 4,
            QPen(QColor("#0b1423"), 0.5), QBrush(QColor("#0b1423"))
        )
        bg.setZValue(2)
        label.setZValue(3)
        self.graph_scene.addItem(label)

    def _draw_node(self, node):
        center = self.positions[node]
        state = self._state(node)
        fill_key, border_key = {
            "unvisited": ("unvisited_fill", "unvisited_border"),
            "seen": ("seen_fill", "seen_border"),
            "compared": ("compared_fill", "compared_border"),
            "current": ("current_fill", "current_border"),
            "visited": ("visited_fill", "visited_border"),
            "path": ("path_fill", "path_border"),
        }[state]
        border = QColor(COLORS[border_key])

        circle = QGraphicsEllipseItem(
            center.x() - NODE_RADIUS, center.y() - NODE_RADIUS,
            NODE_RADIUS * 2, NODE_RADIUS * 2
        )
        circle.setBrush(QBrush(QColor(COLORS[fill_key])))
        circle.setPen(QPen(border, 2.8 if state != "unvisited" else 1.8))
        circle.setZValue(10)
        self.graph_scene.addItem(circle)

        name = QGraphicsSimpleTextItem(VERTEX_LABELS[node])
        name.setFont(QFont("Segoe UI", 15, QFont.Bold))
        name.setBrush(QBrush(QColor(COLORS["text"])))
        b = name.boundingRect()
        name.setPos(center.x() - b.width() / 2, center.y() - 24)
        name.setZValue(11)
        self.graph_scene.addItem(name)

        separator = self.graph_scene.addLine(
            center.x() - 20, center.y() + 1,
            center.x() + 20, center.y() + 1,
            QPen(QColor("#9db1c9"), 1.0)
        )
        separator.setZValue(11)

        distance = self.distances[node]
        value = QGraphicsSimpleTextItem("∞" if distance is None else str(distance))
        value.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        value.setBrush(QBrush(QColor("#ffffff")))
        vb = value.boundingRect()
        value.setPos(center.x() - vb.width() / 2, center.y() + 5)
        value.setZValue(11)
        self.graph_scene.addItem(value)

        status = {
            "unvisited": "UNSEEN", "seen": "TENTATIVE",
            "compared": "COMPARING", "current": "CURRENT",
            "visited": "VISITED", "path": "SHORTEST PATH",
        }[state]
        status_item = QGraphicsSimpleTextItem(status)
        status_item.setFont(QFont("Segoe UI", 8, QFont.Bold))
        status_item.setBrush(QBrush(border))
        sb = status_item.boundingRect()
        status_item.setPos(center.x() - sb.width() / 2,
                           center.y() - NODE_RADIUS - 21)
        status_item.setZValue(12)
        self.graph_scene.addItem(status_item)

        role = "SOURCE" if node == self.source else (
            "DESTINATION" if node == self.dest else None
        )
        if role:
            tag = QGraphicsSimpleTextItem(role)
            tag.setFont(QFont("Segoe UI", 8, QFont.Bold))
            tag.setBrush(QBrush(QColor("#70def5")))
            tb = tag.boundingRect()
            tag.setPos(center.x() - tb.width() / 2,
                       center.y() + NODE_RADIUS + 4)
            tag.setZValue(12)
            self.graph_scene.addItem(tag)
