from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFrame, QLabel, QPushButton
)

from visualization.dijkstra_view import DijkstraGraphView, VERTEX_LABELS
from communication.arm_readers import (
    read_dijkstra_config, read_dijkstra_snapshot, DIJKSTRA_STATUS_NAMES
)


class DijkstraPage(QWidget):
    """Dijkstra workspace; the graph and live state come from Keil via UVSC."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.uvsc = window.uvsc
        self.cfg = None

        self.live_timer = QTimer(self)
        self.live_timer.setInterval(250)
        self.live_timer.timeout.connect(self.poll_arm_state)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        back = QPushButton("←  Back to Home")
        back.clicked.connect(self.window.show_home)
        header.addWidget(back)
        header.addStretch()

        title = QLabel("DIJKSTRA SHORTEST PATH")
        title.setObjectName("sectionHeading")
        header.addWidget(title)
        header.addStretch()

        self.connection_chip = QLabel("● NOT CONNECTED")
        self.connection_chip.setObjectName("chip")
        header.addWidget(self.connection_chip)
        root.addLayout(header)

        self.subtitle = QLabel(
            "Directed weighted graph · Cortex-M4 Dijkstra"
        )
        self.subtitle.setObjectName("muted")
        root.addWidget(self.subtitle)

        body = QHBoxLayout()
        body.setSpacing(14)

        side = QFrame()
        side.setObjectName("panel")
        side.setFixedWidth(265)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(12, 12, 12, 12)
        sl.setSpacing(9)

        heading = QLabel("GRAPH INFORMATION")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.graph_info = QLabel(
            "Vertices: —\nDirected edges: —\nSource: —\nDestination: —"
        )
        self.graph_info.setObjectName("stat")
        self.graph_info.setWordWrap(True)
        sl.addWidget(self.graph_info)

        heading = QLabel("DIJKSTRA STATUS")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.algorithm_info = QLabel(
            "Status: Waiting for ARM\nCurrent node: —\n"
            "Comparing node: —\nIterations: —"
        )
        self.algorithm_info.setObjectName("stat")
        self.algorithm_info.setWordWrap(True)
        sl.addWidget(self.algorithm_info)

        heading = QLabel("SHORTEST PATH RESULT")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.result_info = QLabel("Path: —\nTotal cost: —\nPath length: —")
        self.result_info.setObjectName("stat")
        self.result_info.setWordWrap(True)
        sl.addWidget(self.result_info)

        heading = QLabel("ARM MONITORING")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.reload_button = QPushButton("Reload Graph from ARM")
        self.reload_button.clicked.connect(self.reload_graph)
        self.reload_button.setEnabled(False)
        sl.addWidget(self.reload_button)

        self.start_monitor_button = QPushButton("Start Live Monitoring")
        self.start_monitor_button.clicked.connect(self.start_live_monitor)
        self.start_monitor_button.setEnabled(False)
        sl.addWidget(self.start_monitor_button)

        self.stop_monitor_button = QPushButton("Stop Monitoring")
        self.stop_monitor_button.clicked.connect(self.stop_live_monitor)
        self.stop_monitor_button.setEnabled(False)
        sl.addWidget(self.stop_monitor_button)

        self.link_note = QLabel(
            "Connect to Keil from Home. The graph (test case 1 or 2) is read "
            "from ARM Flash automatically."
        )
        self.link_note.setObjectName("muted")
        self.link_note.setWordWrap(True)
        sl.addWidget(self.link_note)

        sl.addStretch()
        body.addWidget(side)

        graph_panel = QFrame()
        graph_panel.setObjectName("panel")
        graph_layout = QVBoxLayout(graph_panel)
        graph_layout.setContentsMargins(10, 10, 10, 10)
        graph_layout.setSpacing(8)

        toolbar = QHBoxLayout()
        graph_title = QLabel("WEIGHTED DIRECTED GRAPH")
        graph_title.setObjectName("sectionHeading")
        toolbar.addWidget(graph_title)
        toolbar.addStretch()

        fit_button = QPushButton("Fit")
        fit_button.clicked.connect(self.reset_graph_zoom)
        toolbar.addWidget(fit_button)
        graph_layout.addLayout(toolbar)

        self.graph_view = DijkstraGraphView()
        graph_layout.addWidget(self.graph_view, 1)

        legend = QLabel(
            '<span style="color:#66809e">●</span> Unseen&nbsp;&nbsp;'
            '<span style="color:#38a9c9">●</span> Tentative distance&nbsp;&nbsp;'
            '<span style="color:#f5b942">●</span> Comparing&nbsp;&nbsp;'
            '<span style="color:#35d0a0">●</span> Visited&nbsp;&nbsp;'
            '<span style="color:#e18bff">●</span> Shortest path'
        )
        legend.setObjectName("muted")
        graph_layout.addWidget(legend)

        body.addWidget(graph_panel, 1)
        root.addLayout(body, 1)

    # --------------------------------------------------------
    def reset_graph_zoom(self):
        self.graph_view.reset_zoom()

    # --------------------------------------------------------
    # LOAD ACTIVE TEST CASE FROM ARM FLASH
    # --------------------------------------------------------
    def load_graph_from_arm(self):
        cfg = read_dijkstra_config(self.uvsc)      # raises if target running
        self.cfg = cfg

        self.graph_view.set_graph(cfg.n, cfg.edges, cfg.source, cfg.dest)

        names = VERTEX_LABELS
        self.graph_info.setText(
            f"Vertices: {names[0]}–{names[cfg.n - 1]} ({cfg.n})\n"
            f"Directed edges: {len(cfg.edges)}\n"
            f"Source: {names[cfg.source]} ({cfg.source})\n"
            f"Destination: {names[cfg.dest]} ({cfg.dest})"
        )
        self.subtitle.setText(
            f"Directed weighted graph · {cfg.n} vertices · Cortex-M4 Dijkstra"
        )
        self.algorithm_info.setText(
            "Status: Waiting for ARM\nCurrent node: —\n"
            "Comparing node: —\nIterations: —"
        )
        self.result_info.setText("Path: —\nTotal cost: —\nPath length: —")
        self.link_note.setText(
            f"Loaded {cfg.n}-vertex graph with {len(cfg.edges)} edges "
            "from ARM Flash."
        )

    def reload_graph(self):
        try:
            self.load_graph_from_arm()
        except Exception as exc:
            self.link_note.setText(f"Could not load graph:\n{exc}")

    def update_connection_status(self, connected):
        self.connection_chip.setText(
            "● CONNECTED" if connected else "● NOT CONNECTED"
        )
        self.start_monitor_button.setEnabled(bool(connected))
        self.reload_button.setEnabled(bool(connected))

        if not connected:
            self.stop_live_monitor()
            self.link_note.setText("Connect to Keil from the home screen.")
            return

        self.reload_graph()

    # --------------------------------------------------------
    # LIVE MONITORING
    # --------------------------------------------------------
    def start_live_monitor(self):
        if not self.window.connected:
            self.link_note.setText("Connect to Keil first.")
            return

        # Pick up a rebuilt / switched test case (only readable when stopped).
        try:
            if self.uvsc.is_target_stopped():
                self.load_graph_from_arm()
        except Exception as exc:
            self.link_note.setText(f"Could not refresh graph:\n{exc}")

        if self.cfg is None:
            return

        self.live_timer.start()
        self.start_monitor_button.setEnabled(False)
        self.stop_monitor_button.setEnabled(True)
        self.link_note.setText(
            "Monitoring ARM memory. Use F11 in Keil to step through "
            "Dijkstra while the target is paused between steps."
        )
        self.poll_arm_state()

    def stop_live_monitor(self):
        self.live_timer.stop()
        self.start_monitor_button.setEnabled(bool(self.window.connected))
        self.stop_monitor_button.setEnabled(False)

    def poll_arm_state(self):
        if not self.window.connected:
            self.stop_live_monitor()
            return

        if self.cfg is None:
            return

        try:
            # UVSC memory reads are valid only while the Keil target is stopped.
            if not self.uvsc.is_target_stopped():
                return

            cfg = self.cfg
            snap = read_dijkstra_snapshot(self.uvsc, cfg)
            labels = VERTEX_LABELS

            # Control variables are only meaningful once the run has started.
            active = snap.status in (1, 2, 3)
            current_node = snap.current if active and snap.current < cfg.n else None
            comparing_node = (
                snap.neighbor
                if snap.status == 1 and snap.neighbor < cfg.n else None
            )

            self.graph_view.set_snapshot(
                distances=snap.distances,
                visited=snap.visited,
                current_node=current_node,
                comparing_node=comparing_node,
                path=snap.path,
                compared_edge=(
                    (current_node, comparing_node)
                    if current_node is not None and comparing_node is not None
                    else None
                ),
            )

            current_text = labels[current_node] if current_node is not None else "—"
            neighbor_text = (
                labels[comparing_node] if comparing_node is not None else "—"
            )
            self.algorithm_info.setText(
                f"Status: {DIJKSTRA_STATUS_NAMES.get(snap.status, 'Unknown')}\n"
                f"Current node: {current_text}\n"
                f"Comparing node: {neighbor_text}\n"
                f"Iterations: {snap.iterations}"
            )

            if snap.complete:
                self.result_info.setText(
                    f"Path: {' → '.join(labels[i] for i in snap.path)}\n"
                    f"Total cost: {snap.distances[cfg.dest]}\n"
                    f"Path length: {snap.path_length} vertices"
                )
                self.link_note.setText(
                    "Dijkstra completed. Result read from ARM memory."
                )
                self.stop_live_monitor()
            elif snap.status == 2:
                self.link_note.setText("Reconstructing shortest path…")
            elif snap.status == 3:
                self.result_info.setText("No path exists.")
                self.stop_live_monitor()
            elif snap.status == 4:
                self.link_note.setText("Dijkstra reported an error.")
                self.stop_live_monitor()

        except Exception as exc:
            self.link_note.setText(f"ARM memory read error:\n{exc}")
