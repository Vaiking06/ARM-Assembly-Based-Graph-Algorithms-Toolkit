
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import *

from visualization.maze_view import MazeView
from visualization.dijkstra_page import DijkstraPage
from communication.uvsc_interface import UVSCInterface
from communication.arm_readers import (
    read_bfs_config, read_bfs_snapshot, BFS_STATUS_NAMES
)



# ============================================================
# HOME PAGE
# ============================================================

class HomePage(QWidget):

    def __init__(self, window):
        super().__init__()

        self.window = window

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 30)
        root.setSpacing(20)

        # Header
        title = QLabel("ARM / GRAPH LAB")
        title.setObjectName("homeTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "ARM Graph Algorithms Toolkit  ·  Cortex-M4 Simulator"
        )
        subtitle.setObjectName("muted")
        root.addWidget(subtitle)

        root.addSpacing(20)

        heading = QLabel("WORKSPACES")
        heading.setObjectName("sectionHeading")
        root.addWidget(heading)

        description = QLabel(
            "Select a workspace to get started."
        )
        description.setObjectName("muted")
        root.addWidget(description)

        # Workspace cards
        grid = QGridLayout()
        grid.setSpacing(16)

        self.workspace_buttons = []

        workspaces = [
            (
                "01",
                "Maze Pathfinding",
                "Grid maze · Breadth-First Search · test case 1 or 2",
                "grid-3x3",
                0
            ),
            (
                "02",
                "Weighted Graph",
                "Directed weighted graph · Dijkstra · test case 1 or 2",
                "workflow",
                1
            )
        ]

        for index, (number, name, desc, icon, page_index) in enumerate(workspaces):

            card = QPushButton()
            card.setObjectName("workspaceCard")
            card.setMinimumHeight(145)
            card.setCursor(Qt.PointingHandCursor)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 16, 20, 16)
            card_layout.setSpacing(8)

            number_label = QLabel(number)
            number_label.setObjectName("cardNumber")

            name_label = QLabel(name)
            name_label.setObjectName("cardTitle")

            desc_label = QLabel(desc)
            desc_label.setObjectName("muted")
            desc_label.setWordWrap(True)

            card_layout.addWidget(number_label)
            card_layout.addWidget(name_label)
            card_layout.addWidget(desc_label)
            card_layout.addStretch()

            card.clicked.connect(
                lambda checked=False, p=page_index:
                self.window.open_workspace(p)
            )

            grid.addWidget(card, index // 2, index % 2)
            self.workspace_buttons.append(card)

        root.addLayout(grid)
        root.addStretch()

        # Keil connection section
        connection_panel = QFrame()
        connection_panel.setObjectName("panel")

        cp = QVBoxLayout(connection_panel)
        cp.setContentsMargins(20, 16, 20, 16)
        cp.setSpacing(10)

        connection_heading = QLabel("KEIL SIMULATOR CONNECTION")
        connection_heading.setObjectName("sectionHeading")
        cp.addWidget(connection_heading)

        connection_row = QHBoxLayout()

        self.connection_status = QLabel("● NOT CONNECTED")
        self.connection_status.setObjectName("chip")
        connection_row.addWidget(self.connection_status)

        connection_row.addStretch()

        self.connect_button = QPushButton("Connect to Keil")
        self.connect_button.clicked.connect(
            self.window.toggle_keil_connection
        )
        connection_row.addWidget(self.connect_button)

        cp.addLayout(connection_row)

        self.connection_note = QLabel(
            "Connect to the Keil µVision simulator to retrieve ARM data."
        )
        self.connection_note.setObjectName("muted")
        self.connection_note.setWordWrap(True)
        cp.addWidget(self.connection_note)

        root.addWidget(connection_panel)

        footer = QLabel(
            "TARGET DEVICE: ARM Cortex-M4  |  Keil µVision Simulator"
        )
        footer.setObjectName("status")
        root.addWidget(footer)

    def update_connection_status(self, connected, message=None):

        if connected:
            self.connection_status.setText("● CONNECTED")
            self.connect_button.setText("Disconnect")
            self.connection_note.setText(
                message or "Connected to Keil. You can now open a workspace."
            )
        else:
            self.connection_status.setText("● NOT CONNECTED")
            self.connect_button.setText("Connect to Keil")
            self.connection_note.setText(
                message or "Connect to the Keil µVision simulator to retrieve ARM data."
            )


# ============================================================
# MAZE PAGE
# ============================================================

class MazePage(QWidget):

    def __init__(self, window):

        super().__init__()

        self.window = window

        # Shared ARM connection
        self.uvsc = window.uvsc

        # Live monitoring
        self.live_timer = QTimer(self)
        self.live_timer.setInterval(300)
        self.live_timer.timeout.connect(self.poll_arm_visited)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        header = QHBoxLayout()

        self.back_button = QPushButton("←  Back to Home")
        self.back_button.clicked.connect(
            self.window.show_home
        )
        header.addWidget(self.back_button)

        header.addStretch()

        title = QLabel("MAZE PATHFINDING")
        title.setObjectName("sectionHeading")
        header.addWidget(title)

        header.addStretch()

        self.connection_chip = QLabel("● NOT CONNECTED")
        self.connection_chip.setObjectName("chip")
        header.addWidget(self.connection_chip)

        root.addLayout(header)

        self.subtitle = QLabel(
            "Cortex-M4 BFS  ·  ARM-generated shortest path"
        )
        self.subtitle.setObjectName("muted")
        root.addWidget(self.subtitle)

        self.cfg = None

        # ----------------------------------------------------
        # MAIN BODY
        # ----------------------------------------------------

        body = QHBoxLayout()
        body.setSpacing(14)

        # LEFT SIDEBAR
        side = QFrame()
        side.setObjectName("panel")
        side.setFixedWidth(285)

        sl = QVBoxLayout(side)
        sl.setContentsMargins(12, 12, 12, 12)
        sl.setSpacing(9)

        # Maze information
        heading = QLabel("MAZE INFORMATION")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.maze_info = QLabel(
            "Dimensions: —\n"
            "Total cells: —\n"
            "Start node: —\n"
            "Destination: —"
        )
        self.maze_info.setObjectName("stat")
        sl.addWidget(self.maze_info)

        # BFS result
        heading = QLabel("BFS RESULT")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.path_info = QLabel(
            "Path length: —\n"
            "Distance: —\n"
            "Visited cells: —"
        )
        self.path_info.setObjectName("stat")
        sl.addWidget(self.path_info)

        # Cell inspector
        heading = QLabel("CELL INSPECTOR")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.info = QLabel("Hover over a cell.")
        self.info.setObjectName("stat")
        self.info.setWordWrap(True)
        sl.addWidget(self.info)

        # Keil monitoring
        heading = QLabel("ARM MONITORING")
        heading.setObjectName("sectionHeading")
        sl.addWidget(heading)

        self.reload_button = QPushButton("Reload Maze from ARM")
        self.reload_button.clicked.connect(self.reload_maze)
        self.reload_button.setEnabled(False)
        sl.addWidget(self.reload_button)

        self.live_button = QPushButton("Start Live Monitoring")
        self.live_button.clicked.connect(self.start_live_monitor)
        self.live_button.setEnabled(False)
        sl.addWidget(self.live_button)

        self.stop_live_button = QPushButton("Stop Monitoring")
        self.stop_live_button.clicked.connect(self.stop_live_monitor)
        self.stop_live_button.setEnabled(False)
        sl.addWidget(self.stop_live_button)

        self.link_note = QLabel(
            "Connect to Keil from the home screen."
        )
        self.link_note.setObjectName("muted")
        self.link_note.setWordWrap(True)
        sl.addWidget(self.link_note)

        sl.addStretch()

        body.addWidget(side)

        # ----------------------------------------------------
        # MAZE VISUALIZATION
        # ----------------------------------------------------

        maze_panel = QFrame()
        maze_panel.setObjectName("panel")

        pl = QVBoxLayout(maze_panel)
        pl.setContentsMargins(12, 12, 12, 12)

        tools = QHBoxLayout()

        maze_heading = QLabel("MAZE MAP")
        maze_heading.setObjectName("sectionHeading")
        tools.addWidget(maze_heading)

        tools.addStretch()

        self.view = MazeView()
        self.view.cellHovered.connect(self.inspect)

        for txt, fn in [
            ("−", lambda: self.view.scale(0.87, 0.87)),
            ("+", lambda: self.view.scale(1.15, 1.15)),
            ("Fit", self.view.reset_zoom)
        ]:

            button = QPushButton(txt)
            button.clicked.connect(fn)
            tools.addWidget(button)

        pl.addLayout(tools)
        pl.addWidget(self.view, 1)

        legend = QLabel(
            '<span style="color:#922B36">■</span> Wall&nbsp;&nbsp;'
            '<span style="color:#FFFFFF">■</span> Unvisited&nbsp;&nbsp;'
            '<span style="color:#16B957">■</span> Visited&nbsp;&nbsp;'
            '<span style="color:#FFD700">■</span> Path&nbsp;&nbsp;'
            '<span style="color:#20C997">■</span> Start&nbsp;&nbsp;'
            '<span style="color:#FF647C">■</span> Destination'
        )

        legend.setObjectName("muted")
        pl.addWidget(legend)

        body.addWidget(maze_panel, 1)

        root.addLayout(body, 1)

    # --------------------------------------------------------
    # LOAD THE MAZE FROM ARM FLASH
    # --------------------------------------------------------

    def load_maze_from_arm(self):

        # Reads BFS_Rows/Columns/CellCount/Start/End + MazeROM from Flash,
        # so test case 1 (32x32) and 2 (19x19) are both detected.
        cfg = read_bfs_config(self.uvsc)      # raises if target running
        self.cfg = cfg

        self.view.set_maze(cfg.maze, cfg.rows, cfg.cols)

        sr, sc = cfg.rc(cfg.start)
        er, ec = cfg.rc(cfg.end)

        self.maze_info.setText(
            f"Dimensions: {cfg.rows} × {cfg.cols}\n"
            f"Total cells: {cfg.cells:,}\n"
            f"Start node: {cfg.start} · ({sr},{sc})\n"
            f"Destination: {cfg.end} · ({er},{ec})"
        )

        self.subtitle.setText(
            f"{cfg.rows} × {cfg.cols} maze  ·  Cortex-M4 BFS  ·  "
            "ARM-generated shortest path"
        )

        self.path_info.setText(
            "Path length: —\n"
            "Distance: —\n"
            "Visited cells: —"
        )

        self.link_note.setText(
            f"Loaded {cfg.rows} × {cfg.cols} maze from ARM Flash."
        )

    def reload_maze(self):

        try:
            self.load_maze_from_arm()
        except Exception as e:
            self.link_note.setText(f"Could not load MazeROM:\n{e}")

    # --------------------------------------------------------
    # CONNECTION STATUS
    # --------------------------------------------------------

    def update_connection_status(self, connected):

        self.connection_chip.setText(
            "● CONNECTED" if connected else "● NOT CONNECTED"
        )

        self.live_button.setEnabled(connected)
        self.reload_button.setEnabled(connected)

        if not connected:

            self.stop_live_monitor()

            self.link_note.setText(
                "Connect to Keil from the home screen."
            )

            return

        self.reload_maze()

    # --------------------------------------------------------
    # LIVE BFS MONITORING
    # --------------------------------------------------------

    def start_live_monitor(self):

        if not self.window.connected:
            self.link_note.setText("Connect to Keil first.")
            return

        # Pick up a rebuilt / switched test case (readable only when stopped).
        try:
            if self.uvsc.is_target_stopped():
                self.load_maze_from_arm()
        except Exception as e:
            self.link_note.setText(f"Could not refresh maze:\n{e}")

        if self.cfg is None or self.view.maze_data is None:
            self.link_note.setText(
                "MazeROM has not been loaded. Stop the target in Keil and "
                "press Reload Maze from ARM."
            )
            return

        self.live_timer.start()

        self.live_button.setEnabled(False)
        self.stop_live_button.setEnabled(True)

        self.link_note.setText(
            "Live monitoring active. Step through BFS using F5/F11 in Keil."
        )

    def stop_live_monitor(self):

        self.live_timer.stop()

        self.live_button.setEnabled(self.window.connected)
        self.stop_live_button.setEnabled(False)

        if self.window.connected:
            self.link_note.setText("Live monitoring stopped.")

    def poll_arm_visited(self):

        if not self.window.connected or self.cfg is None:
            self.stop_live_monitor()
            return

        try:

            # Read memory only when Keil is stopped
            if not self.uvsc.is_target_stopped():
                return

            cfg = self.cfg
            snap = read_bfs_snapshot(self.uvsc, cfg)

            visited_nodes = snap.visited
            partial_path = snap.path
            partial_path_nodes = set(partial_path)

            # Finished path: start ... end, correctly ordered
            if snap.complete:

                self.view.set_final_path(partial_path)

                self.path_info.setText(
                    f"Path length: {snap.path_length}\n"
                    f"Distance: {snap.path_length - 1}\n"
                    f"Visited cells: {len(visited_nodes)}"
                )

                self.link_note.setText(
                    f"Path reconstruction complete. "
                    f"{snap.path_length} nodes in final path."
                )

                self.stop_live_monitor()
                return

            if snap.status == 3:

                self.view.set_visited(visited_nodes)

                self.path_info.setText(
                    "No path exists.\n"
                    f"Visited cells: {len(visited_nodes)}"
                )

                self.link_note.setText("BFS finished: destination unreachable.")

                self.stop_live_monitor()
                return

            if snap.status == 4:

                self.link_note.setText("BFS reported an error.")
                self.stop_live_monitor()
                return

            # Search or reconstruction still in progress
            visited_changed = (
                visited_nodes != self.view.visited_nodes
            )

            path_changed = (
                partial_path_nodes != self.view.path_nodes
            )

            if visited_changed:
                self.view.set_visited(visited_nodes)

            if path_changed:
                self.view.set_path(partial_path)

            if visited_changed or path_changed:

                self.path_info.setText(
                    f"Status: {BFS_STATUS_NAMES.get(snap.status, 'Unknown')}\n"
                    f"Visited cells: {len(visited_nodes)}\n"
                    f"Reconstructed path nodes: "
                    f"{len(partial_path_nodes)}"
                )

                self.link_note.setText(
                    f"ARM BFS: {len(visited_nodes)} cells visited. "
                    f"Reconstruction: {len(partial_path_nodes)} nodes."
                )

        except Exception as e:

            self.link_note.setText(
                f"Monitoring error: {e}"
            )

    # --------------------------------------------------------
    # CELL INSPECTOR
    # --------------------------------------------------------

    def inspect(self, row, col, node):

        if self.view.maze_data is None:
            return

        value = self.view.maze_data[node]

        names = [
            "Traversable",
            "Wall",
            "Start",
            "Destination"
        ]

        state = (
            "Visited"
            if node in self.view.visited_nodes
            else "Unvisited"
        )

        if node in self.view.path_nodes:
            state = "Path"

        self.info.setText(
            f"ROW: {row}\n"
            f"COLUMN: {col}\n"
            f"NODE: {node}\n"
            f"TYPE: {names[value]}\n"
            f"STATE: {state}"
        )


# ============================================================
# MEMORY EXPLORER PAGE
# ============================================================


# MAIN WINDOW
# ============================================================

class Window(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("ARM Graph Algorithms Toolkit")

        # ----------------------------------------------------
        # LEFT-SIDE APPLICATION WINDOW
        # ----------------------------------------------------

        screen = QApplication.primaryScreen().availableGeometry()

        ui_width = int(screen.width() * 0.65)
        self.ui_width = ui_width

        self.setGeometry(
            screen.x(),
            screen.y(),
            ui_width,
            screen.height()
        )

        self.setMinimumSize(750, 600)
        self.setMaximumWidth(ui_width)

        # One shared UVSOCK connection for all workspaces
        self.uvsc = UVSCInterface()
        self.connected = False

        # Main stacked pages
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)

        # Home screen
        self.home_page = HomePage(self)
        self.pages.addWidget(self.home_page)

        # Maze workspace
        self.maze_page = MazePage(self)
        self.pages.addWidget(self.maze_page)

        # Weighted Graph / Dijkstra workspace
        self.weighted_page = DijkstraPage(self)
        self.pages.addWidget(self.weighted_page)

        self.show_home()

        # ----------------------------------------------------
        # APPLICATION STYLE
        # ----------------------------------------------------

        self.setStyleSheet("""

            QWidget {
                background: #0b1120;
                color: #dce6f4;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }

            #homeTitle {
                font-size: 30pt;
                font-weight: 800;
                color: #eaf4ff;
            }

            #title {
                font-size: 21pt;
                font-weight: 750;
                color: #edf5ff;
            }

            #sectionHeading {
                font-size: 10pt;
                font-weight: 700;
                color: #70def5;
            }

            #muted {
                color: #8295af;
            }

            #workspaceCard {
                text-align: left;
                background: #101e32;
                border: 1px solid #2b405b;
                border-radius: 12px;
                padding: 10px;
            }

            #workspaceCard:hover {
                background: #142c40;
                border: 1px solid #3c819a;
            }

            #cardNumber {
                color: #70def5;
                font-size: 10pt;
                font-weight: 700;
            }

            #cardTitle {
                color: #edf5ff;
                font-size: 15pt;
                font-weight: 700;
            }

            QPushButton {
                background: #17263b;
                border: 1px solid #2b405b;
                border-radius: 6px;
                padding: 7px 10px;
            }

            QPushButton:hover {
                background: #203650;
                border: 1px solid #3b6787;
            }

            QPushButton:disabled {
                color: #53647a;
                background: #111d30;
            }

            #panel {
                background: #101b2d;
                border: 1px solid #263a53;
                border-radius: 10px;
                padding: 8px;
            }

            #stat {
                background: #121f32;
                border: 1px solid #263a53;
                border-radius: 8px;
                padding: 10px;
                color: #d5e3f4;
            }

            #chip {
                color: #72d8c1;
                background: #12302f;
                border: 1px solid #24564f;
                border-radius: 9px;
                padding: 7px;
            }

            #status {
                background: #0e1728;
                color: #7188a3;
                border-top: 1px solid #1d2b40;
                padding: 9px;
            }

        """)

    # --------------------------------------------------------
    # NAVIGATION
    # --------------------------------------------------------

    def show_home(self):

        self.pages.setCurrentWidget(self.home_page)

    def open_workspace(self, index):

        workspace_pages = [
            self.maze_page,
            self.weighted_page
        ]

        if 0 <= index < len(workspace_pages):
            self.pages.setCurrentWidget(workspace_pages[index])

    # --------------------------------------------------------
    # KEIL CONNECTION
    # --------------------------------------------------------

    def toggle_keil_connection(self):

        if self.connected:
            self.disconnect_keil()
        else:
            self.connect_keil()

    def connect_keil(self):

        self.home_page.connection_note.setText(
            "Connecting to Keil..."
        )

        QApplication.processEvents()

        try:

            self.uvsc.connect()
            self.connected = True

            self.home_page.update_connection_status(
                True,
                "Successfully connected to the Keil simulator."
            )

            self.maze_page.update_connection_status(True)
            self.weighted_page.update_connection_status(True)

        except Exception as e:

            self.connected = False

            self.home_page.update_connection_status(
                False,
                f"Connection error:\n{e}"
            )

            self.maze_page.update_connection_status(False)
            self.weighted_page.update_connection_status(False)

    def disconnect_keil(self):

        self.maze_page.stop_live_monitor()
        self.weighted_page.stop_live_monitor()

        try:
            self.uvsc.disconnect()
        except Exception:
            pass

        self.connected = False

        self.home_page.update_connection_status(
            False,
            "Disconnected from Keil."
        )

        self.maze_page.update_connection_status(False)
        self.weighted_page.update_connection_status(False)

    # --------------------------------------------------------
    # CLEAN EXIT
    # --------------------------------------------------------

    def closeEvent(self, event):

        self.maze_page.stop_live_monitor()
        self.weighted_page.stop_live_monitor()

        if self.connected:
            self.disconnect_keil()

        event.accept()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = Window()
    window.show()

    sys.exit(app.exec())
