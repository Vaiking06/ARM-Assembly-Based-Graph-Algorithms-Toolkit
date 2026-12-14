ARM Graph Algorithms Toolkit GUI

Install: pip install -r requirements.txt
Run:     python main_clean.py

Both test cases (BFS 1/2, Dijkstra 1/2) are auto-detected from ARM Flash.
Change BFS_TEST_CASE / DIJKSTRA_TEST_CASE in the .s files, rebuild, start the
Keil debug session, then Connect (or press "Reload ... from ARM") with the target stopped.
