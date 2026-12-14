        PRESERVE8
        THUMB

;A-J graph.
;Adjacency matrix: row=source, column=destination; zero=no edge.

DIJKSTRA_TEST_CASE   EQU     1

        AREA    |.rodata|, DATA, READONLY, ALIGN=2

        EXPORT  DijkstraGraphROM
        EXPORT  DijkstraGraphROM_End
        EXPORT  DijkstraVertexCount
        EXPORT  DijkstraSourceConfig
        EXPORT  DijkstraDestinationConfig

        IF      DIJKSTRA_TEST_CASE = 1
DijkstraVertexCount       DCD     10
DijkstraSourceConfig      DCD     0       ; A
DijkstraDestinationConfig DCD     9       ; J
        ELSE
        IF      DIJKSTRA_TEST_CASE = 2
DijkstraVertexCount       DCD     10
DijkstraSourceConfig      DCD     0       ; A
DijkstraDestinationConfig DCD     9       ; J
        ELSE
        ERROR   "DIJKSTRA_TEST_CASE must be 1 or 2"
        ENDIF
        ENDIF

DijkstraGraphROM
        IF      DIJKSTRA_TEST_CASE = 1
        DCD     0,2,4,3,0,0,0,0,0,0   ; A
        DCD     0,0,0,0,7,4,6,0,0,0   ; B
        DCD     0,0,0,0,3,2,4,0,0,0   ; C
        DCD     0,0,0,0,3,1,5,0,0,0   ; D
        DCD     0,0,0,0,0,0,0,1,4,0   ; E
        DCD     0,0,0,0,0,0,0,6,3,0   ; F
        DCD     0,0,0,0,0,0,0,3,3,0   ; G
        DCD     0,0,0,0,0,0,0,0,0,3   ; H
        DCD     0,0,0,0,0,0,0,0,0,4   ; I
        DCD     0,0,0,0,0,0,0,0,0,0   ; J
        ELSE
        DCD     0,4,1,7,0,0,0,0,0,0   ; A
        DCD     0,0,0,0,1,7,0,0,0,0   ; B
        DCD     0,2,0,5,5,0,0,0,0,0   ; C
        DCD     0,0,0,0,0,2,0,0,0,0   ; D
        DCD     0,0,0,0,0,2,6,0,0,0   ; E
        DCD     0,0,0,0,0,0,0,3,5,0   ; F
        DCD     0,0,0,0,0,0,0,0,1,0   ; G
        DCD     0,0,0,0,0,0,0,0,0,4   ; H
        DCD     0,0,0,0,0,0,0,0,0,2   ; I
        DCD     0,0,0,0,0,0,0,0,0,0   ; J
        ENDIF

DijkstraGraphROM_End

        ALIGN   2
        END
