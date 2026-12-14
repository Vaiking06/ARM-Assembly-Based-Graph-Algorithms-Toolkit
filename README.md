# ARM Assembly Based Graph Algorithms Toolkit

An ARM Cortex-M4 implementation of two graph algorithms—Breadth-First Search (BFS) and Dijkstra's shortest-path algorithm—with a Python desktop GUI for live visualization.

The algorithms execute in ARM assembly inside the **Keil µVision Cortex-M4 simulator**. The Python GUI connects to the simulator through **Keil UVSOCK / UVSC**, reads the algorithm state from target memory, and visualizes the execution. The GUI does not implement or execute the graph algorithms.

## Features

- **BFS maze pathfinding**
  - Queue-based breadth-first search.
  - Tracks visited cells, parent information, and the resulting path.
  - Visualizes the maze-search process in the desktop GUI.
- **Dijkstra shortest path**
  - Array-based \(O(V^2)\) implementation for a directed graph with non-negative edge weights.
  - Tracks tentative distances, visited vertices, and parent vertices.
  - Reconstructs and visualizes the shortest path.
- **Python desktop GUI**
  - Built with PySide6.
  - Connects to Keil through the UVSC interface.
  - Reads the ARM program's memory while the simulator is stopped.

## Demo captures

The `Demo_Captures/` folder contains screenshots of the GUI during execution and after completion. These demonstrate the Python visualisation reading algorithm state from the Keil Cortex-M4 simulator.

### BFS maze pathfinding

**Live execution — visited cells**

![BFS maze pathfinding during execution](Demo_Captures/BFS_Run_Progress.webp)

**Completed run — reconstructed shortest path**

![BFS maze pathfinding after completion](Demo_Captures/BFS_Run_Complete.webp)

### Dijkstra shortest path

**Live execution — vertex selection and tentative distances**

![Dijkstra execution in progress](Demo_Captures/Dijkstra_Run_Progress.webp)

**Completed run — shortest path highlighted**

![Dijkstra completed shortest path](Demo_Captures/Dijkstra_Run_Complete.webp)

## Repository structure

```text
IMT2023566_ARM_Final_Project/
│
├── ARM_Graph_Algorithms_ToolKit_Keil/
│   ├── Graph_Toolkit.uvprojx
│   ├── main.c
│   ├── GraphMemory.s
│   ├── BFSTestCases.s
│   ├── Dijkstra.s
│   ├── DijkstraTestCases.s
│   └── RTE/
│
├── ARM_Graph_Algorithms_Toolkit_GUI/
│   ├── main.py
│   ├── requirements.txt
│   ├── communication/
│   │   ├── __init__.py
│   │   ├── arm_readers.py
│   │   └── uvsc_interface.py
│   └── visualization/
│       ├── __init__.py
│       ├── maze_view.py
│       ├── dijkstra_page.py
│       ├── dijkstra_view.py
│       └── graph_layout.py
│
├── IMT2023566_ARM_Graph_Algorithms_Toolkit.pdf
└── README.md
```

The repository should contain source files and the Keil project configuration. Generated build files, Python cache files, and machine-specific Keil user settings are not required.

## Requirements

- Windows
- Keil µVision / MDK with ARM Compiler 6 and the ARM Cortex-M4 device support pack
- 64-bit Python
- PySide6 (installed through `requirements.txt`)
- The 64-bit Keil UVSC library (`UVSC64.dll`) provided by the local Keil installation

No physical ARM development board is required; the project runs in the Keil software simulator.

## Setup

### 1. Clone the repository

```powershell
git clone <YOUR_REPOSITORY_URL>
cd IMT2023566_ARM_Final_Project
```

### 2. Set up the Python environment

Open PowerShell in the repository root:

```powershell
cd ARM_Graph_Algorithms_Toolkit_GUI

py -3 -m venv .venv
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell prevents virtual-environment activation, use Command Prompt and run:

```bat
.venv\Scripts\activate.bat
```

### 3. Open and build the Keil project

1. Open `ARM_Graph_Algorithms_ToolKit_Keil/Graph_Toolkit.uvprojx` in Keil µVision.
2. Select the `Target_1` target.
3. Build the project using **Project → Build Target**.
4. Start the debugger using **Debug → Start/Stop Debug Session**.
5. Confirm that the selected debug target is the **Simulator**, not a physical debug adapter.

### 4. Configure UVSOCK in Keil

The Python application connects to the Keil debug session through the UVSC interface.

1. In Keil µVision, open **Edit → Configuration**.
2. Open the **Other** tab.
3. Locate the **UVSOCK (TCP/IP) Settings**.
4. Enable/configure the UVSOCK TCP/IP server.
5. Set the Keil server port to **4823**.
6. Apply the settings and restart the debug session if required.

The Python interface uses these port settings in `communication/uvsc_interface.py`:

```python
UVSC_PORT_MIN = 5101
UVSC_PORT_MAX = 5110
KEIL_SERVER_PORT = 4823
```

If you change the server port in Keil, update `KEIL_SERVER_PORT` to match.

### 5. Check the UVSC DLL

The current Python implementation loads `UVSC64.dll` from the Keil installation at:

```text
%LOCALAPPDATA%\Keil_v5\UV4\UVSC64.dll
```

The path is constructed automatically in `ARM_Graph_Algorithms_Toolkit_GUI/communication/uvsc_interface.py` using the Windows `LOCALAPPDATA` environment variable.

- Install Keil µVision/MDK on the same Windows machine where the GUI will run.
- Confirm that the DLL exists at the path above.
- Use **64-bit Python** with the 64-bit `UVSC64.dll`.
- If your Keil installation stores the DLL elsewhere, update `DLL_PATH` in `uvsc_interface.py`.

`UVSC64.dll` is a Keil-provided library and is not included as a project dependency to redistribute. Use the copy installed with your own Keil installation.

## Running the application

Start the Keil project first:

1. Build the project.
2. Start the Cortex-M4 simulator debug session.
3. Keep the debug session open.

Then, in a separate PowerShell window, run the GUI:

```powershell
cd path\to\IMT2023566_ARM_Final_Project\ARM_Graph_Algorithms_Toolkit_GUI
.venv\Scripts\Activate.ps1
python main.py
```

In the GUI:

1. Click **Connect to Keil**.
2. Select the **Maze Pathfinding** workspace for BFS or the **Weighted Graph** workspace for Dijkstra.
3. Step through the assembly in Keil using **F11**, or run using **F5** until execution reaches a breakpoint.
4. Observe the state and path updates in the GUI.

**Important:** The GUI reads target memory when the Keil simulator is stopped. If the target is running continuously, the GUI waits until execution pauses at a breakpoint. Keep the Keil debug session active while using the GUI.

## Breakpoints used by the GUI

The following source locations correspond to the submitted project version. If the source files are edited, locate the matching instructions/labels again rather than relying on the old line numbers.

### BFS — `GraphMemory.s`

| Source line | Purpose |
|---:|---|
| 305 | Current-node processing |
| 495 | Neighbor/path-node processing |
| 562 | Function exit / return point |

### Dijkstra — `Dijkstra.s`

| Source line | Purpose |
|---:|---|
| 262 | Mark the selected vertex as visited |
| 305 | Advance the neighbor index during relaxation |
| 376 | Load the configured source node during path reconstruction |
| 416 | Successful path-reconstruction exit |

Set each breakpoint by opening the relevant assembly file in Keil and clicking in the editor's left margin beside the specified source line.

## Selecting test cases

The BFS and Dijkstra test-case data and selection configuration are provided in the corresponding assembly test-case files:

- `BFSTestCases.s`
- `DijkstraTestCases.s`

To change a selected test case:

1. Open the relevant test-case assembly file in Keil.
2. Change the test-case selection configuration.
3. Rebuild the Keil project.
4. Restart the debug session.
5. Reconnect the GUI.

Ensure that the Keil build and the GUI are using the same selected test case.

## Troubleshooting

### The GUI cannot connect to Keil

- Confirm that the Keil simulator debug session is active.
- Confirm that UVSOCK TCP/IP is enabled.
- Check that the Keil server port and `KEIL_SERVER_PORT` match (default: `4823`).
- Confirm that the UVSC port range is `5101–5110`.
- Check that `%LOCALAPPDATA%\Keil_v5\UV4\UVSC64.dll` exists.
- Use 64-bit Python with the 64-bit UVSC DLL.
- Check whether local firewall/security software is blocking the connection.

### The GUI connects, but the visualization does not update

- Confirm that the target is stopped at a breakpoint.
- Check that the required breakpoints are enabled.
- Step through the program with **F11**, or run with **F5** until the next breakpoint.
- Rebuild and restart the debug session after changing test-case configuration.

### Python reports a missing module

Activate the virtual environment and run:

```powershell
pip install -r requirements.txt
```

### Python cannot import a project module

Run the application from inside `ARM_Graph_Algorithms_Toolkit_GUI`:

```powershell
python main.py
```

## Technical notes

- The ARM assembly code is responsible for BFS and Dijkstra execution.
- The Python GUI is a debugger client and visualization layer.
- The project targets an ARM Cortex-M4 simulator in Keil µVision.
- Dijkstra's implementation assumes non-negative edge weights.
- The GUI reads exported algorithm data from simulator memory through UVSC.

## Project report

The accompanying PDF report, `IMT2023566_ARM_Graph_Algorithms_Toolkit.pdf`, describes the design, implementation, memory organization, algorithms, UVSOCK communication, and visualization.

## License

No open-source license is currently specified. Unless a license is added to this repository, the source code remains subject to the default copyright rules; users should not assume that it is licensed for reuse or redistribution.
