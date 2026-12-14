        PRESERVE8							;Preserving 8 byte stack alignment
        THUMB								;Tells the assembler to generate Thumb instruction set code

;Array-based Dijkstra implementation. Maximum supported vertices: 10.
; Graph, vertex count, source and destination are supplied by DijkstraTestCases.s.

        AREA    |.bss.noinit|, NOINIT, READWRITE, ALIGN=2	;RAM DATA SECTION

        EXPORT  DijkstraGraph				;Exporting the required addresses
        EXPORT  DijkstraDistance	
        EXPORT  DijkstraVisited	
        EXPORT  DijkstraParent	
        EXPORT  DijkstraPath	
        EXPORT  DijkstraCurrentNode	
        EXPORT  DijkstraNeighborNode	
        EXPORT  DijkstraMinVertex	
        EXPORT  DijkstraMinDistance	
        EXPORT  DijkstraSourceNode	
        EXPORT  DijkstraDestinationNode	
        EXPORT  DijkstraPathLength	
        EXPORT  DijkstraAlgorithmStatus	
        EXPORT  DijkstraIterationCount	

DijkstraGraph           SPACE   400			;400 Bytes for a 10 x 10 Graph. Each weight is 4 bytes
DijkstraDistance        SPACE   40			;40 Bytes for 10 distance values. Each value is 4 bytes
DijkstraVisited         SPACE   10			;10 Bytes for 10 visited flags. Each flag is 1 byte

						ALIGN   4			;Setting 16 Byte Alignment

DijkstraParent          SPACE   40			;40 Bytes for 10 parent values. Each value is 4 bytes

						ALIGN   4			;Setting 16 Byte Alignment

DijkstraPath            SPACE   40			;40 Bytes for 10 path values. Each value is 4 bytes

						ALIGN   4			;Setting 16 Byte Alignment
					
DijkstraCurrentNode     SPACE   4			;4 Byte Data for CurrentNode
DijkstraNeighborNode    SPACE   4			;4 Byte Data for NeighborNode, and so on
DijkstraMinVertex       SPACE   4			
DijkstraMinDistance     SPACE   4			
DijkstraSourceNode      SPACE   4			
DijkstraDestinationNode SPACE   4			
DijkstraPathLength      SPACE   4			
DijkstraAlgorithmStatus SPACE   4			
DijkstraIterationCount  SPACE   4			


; Graph data is supplied by DijkstraTestCases.s.

;Code
        AREA    |.text|, CODE, READONLY, ALIGN=2	;Exporting the required functions
        EXPORT  DijkstraMain				
        EXPORT  Dijkstra_Init				
        EXPORT  Dijkstra_LoadGraph	
        EXPORT  Dijkstra_Run	
        EXPORT  Dijkstra_ReconstructPath	

        IMPORT  DijkstraGraphROM					;Importing the required data
        IMPORT  DijkstraVertexCount	
        IMPORT  DijkstraSourceConfig	
        IMPORT  DijkstraDestinationConfig	

;Complete entry point: initialise, copy graph, run, reconstruct.
DijkstraMain PROC
        
		PUSH    {R4-R7, LR}							;PUSH to stack. Saving R4-R7 and LR
        SUB     SP, SP, #4							;Reserving 4 bytes to maintain 8-byte stack alignment
        BL      Dijkstra_Init						;Step 1: Initialize arrays and control variables
        BL      Dijkstra_LoadGraph					;Step 2: Copy graph from Flash to RAM
        BL      Dijkstra_Run						;Step 3: Execute Dijkstra algorithm
		
        BL      Dijkstra_ReconstructPath			;Step 4: Reconstruct the shortest path if one was found
        ADD     SP, SP, #4							
        POP     {R4-R7, PC}							
        ENDP										


;Initialise arrays and default source/destination.
Dijkstra_Init PROC
        
		PUSH    {R4-R7, LR}							;PUSH to stack. Saving R4-R7 and LR
        SUB     SP, SP, #4							;Reserving 4 bytes to maintain 8-byte stack alignment

        MOVS    R4, #0								;Set R4 = 0. R4 is the array index for initialization loops
        LDR     R0, =DijkstraVertexCount			
        LDR     R7, [R0]							;Load the number of vertices from memory into R7
        LDR     R5, =DijkstraDistance				;Load base address of DijkstraDistance into R5
        MOVW    R6, #0xFFFF							;Load lower 16 bits of INF (0x7FFFFFFF) into R6
        MOVT    R6, #0x7FFF       					;INF = 0x7FFFFFFF
		
Dijkstra_Init_Distance_Loop							;Loop to initialize every Distance entry
        
		STR     R6, [R5, R4, LSL #2]				;Store INF in DijkstraDistance[R4]. Each entry is 4 bytes, so offset = R4 x 4
        ADDS    R4, R4, #1							;Increment array index
        CMP     R4, R7								;Compare current index with number of vertices
        BLO     Dijkstra_Init_Distance_Loop			;Repeat while R4 is lower than the vertex count

        MOVS    R4, #0								;Set array index R4 = 0
        LDR     R5, =DijkstraVisited				;Load base address of DijkstraVisited into R5
        MOVS    R6, #0								;Set R6 = 0. All vertices are initially unvisited
		
Dijkstra_Init_Visited_Loop							;Loop to initialize every Visited entry
        
		STRB    R6, [R5, R4]						;Store byte value 0 in DijkstraVisited[R4]
        ADDS    R4, R4, #1							;Increment array index
        CMP     R4, R7								;Compare current index with number of vertices
        BLO     Dijkstra_Init_Visited_Loop			;Repeat while R4 is lower than the vertex count

        MOVS    R4, #0								;Set array index R4 = 0
        LDR     R5, =DijkstraParent	
        MVN     R6, #0								;Set R6 = 0xFFFFFFFF. This represents an invalid parent (-1)
		
Dijkstra_Init_Parent_Loop							;Loop to initialize every Parent entry
        
		STR     R6, [R5, R4, LSL #2]				;Store 0xFFFFFFFF in DijkstraParent[R4]. Each entry is 4 bytes
        ADDS    R4, R4, #1							;Increment array index
        CMP     R4, R7								;Compare current index with number of vertices
        BLO     Dijkstra_Init_Parent_Loop			;Repeat while R4 is lower than the vertex count

        MOVS    R4, #0								;Set array index R4 = 0
        LDR     R5, =DijkstraPath					;Load base address of DijkstraPath into R5
        MOVS    R6, #0								;Set R6 = 0. Clear path entries
		
Dijkstra_Init_Path_Loop								;Loop to initialize every Path entry
        
		STR     R6, [R5, R4, LSL #2]				;Store 0 in DijkstraPath[R4]. Each entry is 4 bytes
        ADDS    R4, R4, #1							;Increment array index
        CMP     R4, R7								;Compare current index with number of vertices
        BLO     Dijkstra_Init_Path_Loop				;Repeat while R4 is lower than the vertex count

        ;Control block is contiguous from DijkstraCurrentNode.
        LDR     R5, =DijkstraCurrentNode			;Load address of DijkstraCurrentNode into R5
        MOVS    R6, #0								;Set R6 = 0 for initializing control variables
        STR     R6, [R5, #0]      					;DijkstraCurrentNode
        STR     R6, [R5, #4]      					;DijkstraNeighborNode
        STR     R6, [R5, #8]      					;DijkstraMinVertex
        STR     R6, [R5, #12]     					;DijkstraMinDistance
        LDR     R0, =DijkstraSourceConfig			;Load address of configured source vertex into R0
        LDR     R6, [R0]							;Load configured source vertex value into R6
        STR     R6, [R5, #16]     					;DijkstraSourceNode
		
        LDR     R0, =DijkstraDestinationConfig		;Load address of configured destination vertex into R0
        LDR     R6, [R0]							;Load configured destination vertex value into R6
        STR     R6, [R5, #20]     					;DijkstraDestinationNode
        MOVS    R6, #0								;Set R6 = 0
        STR     R6, [R5, #24]     					;DijkstraPathLength
        STR     R6, [R5, #28]     					;DijkstraAlgorithmStatus
        STR     R6, [R5, #32]     					;DijkstraIterationCount

        ADD     SP, SP, #4							;Removing the 4 byte padding
        POP     {R4-R7, PC}							;POP from stack. Restore registers and return
        ENDP										;End of Procedure


;Copy V*V 32-bit weights from selected Flash graph to SRAM.
Dijkstra_LoadGraph PROC
        
		PUSH    {R4-R7, LR}	
        SUB     SP, SP, #4	
        LDR     R4, =DijkstraGraphROM				;R4 =>Graph from ROM
        LDR     R5, =DijkstraGraph					;R5 has DijkstraGraph for this file
        LDR     R0, =DijkstraVertexCount			;Load address of DijkstraVertexCount into R0
        LDR     R6, [R0]							;Load number of vertices into R6
        MUL     R6, R6, R6							;Calculate total number of graph entries: V x V
		
Dijkstra_LoadGraph_Loop								;Loop to copy all graph weights
        
		LDR     R7, [R4], #4						;Load one 32-bit weight from Flash into R7, then increment source address by 4
        STR     R7, [R5], #4						;Store the 32-bit weight in RAM, then increment destination address by 4
        SUBS    R6, R6, #1							;Decrement number of remaining graph entries and update flags
        BNE     Dijkstra_LoadGraph_Loop				;Repeat until all V x V entries have been copied
        ADD     SP, SP, #4	
        POP     {R4-R7, PC}	
        ENDP	


;Array-based Dijkstra, O(V^2), directed graph, non-negative weights.
Dijkstra_Run PROC
        
		PUSH    {R4-R11, LR}	

        ;R12 holds the selected graph's vertex count for this run.
        LDR     R0, =DijkstraVertexCount			;Load address of DijkstraVertexCount into R0
        LDR     R12, [R0]							;Load vertex count into R12

        ;Validate source and destination indices.
        LDR     R0, =DijkstraSourceNode				
        LDR     R4, [R0]							;Load source vertex index into R4
        CMP     R4, R12								;Compare source index with vertex count
        BHS     Dijkstra_Run_Error					;If source index >= vertex count => error
		
        LDR     R0, =DijkstraDestinationNode		;Load address of DijkstraDestinationNode into R0
        LDR     R5, [R0]							;Load destination vertex index into R5
        CMP     R5, R12								;Compare destination index with vertex count
        BHS     Dijkstra_Run_Error					;If destination index >= vertex count => error

        ;DijkstraDistance[source] = 0.
        LDR     R6, =DijkstraDistance				;Load base address of DijkstraDistance into R6
        MOVS    R0, #0	
        STR     R0, [R6, R4, LSL #2]				;Store 0 in DijkstraDistance[source]. Offset = source index x 4

        LDR     R0, =DijkstraAlgorithmStatus		;Load address of DijkstraAlgorithmStatus into R0
        MOVS    R1, #1								;Status = running
        STR     R1, [R0]							;Store Running status in memory

 ;Persistent bases: R8=DijkstraDistance, R9=DijkstraVisited, R10=DijkstraParent, R11=DijkstraGraph.
        LDR     R8, =DijkstraDistance	
        LDR     R9, =DijkstraVisited	
        LDR     R10, =DijkstraParent	
        LDR     R11, =DijkstraGraph	
        MOVS    R4, #0             					;outer iteration count

Dijkstra_Outer_Loop									;Main Dijkstra loop. Select one minimum-distance vertex per iteration
        
		CMP     R4, R12								;Compare outer iteration count with number of vertices
        BHS     Dijkstra_Run_Complete				;If all vertices have been processed, go to completion

        ;Find minimum-distance unvisited vertex.
        MOVS    R5, #0             					;scan index
        MVN     R6, #0             					;selected vertex = -1
        MOVW    R7, #0xFFFF							;Load lower 16 bits of INF into R7
        MOVT    R7, #0x7FFF       					;minimum = INF

Dijkstra_Find_Min_Loop								;Loop through all vertices to find the minimum-distance unvisited vertex
        
		CMP     R5, R12								;Compare scan index with number of vertices
        BHS     Dijkstra_Find_Min_Done				;If all vertices have been checked, finish minimum search
		
        LDRB    R0, [R9, R5]						;Load Visited[R5] byte into R0
        CMP     R0, #0								;Check whether this vertex is unvisited (value 0)
        BNE     Dijkstra_Find_Min_Next				;If already visited, skip this vertex
		
        LDR     R0, [R8, R5, LSL #2]				;Load tentative Distance[R5] into R0. Offset = R5 x 4
        CMP     R0, R7								;Compare this distance with the current minimum in R7
        BHS     Dijkstra_Find_Min_Next				;If distance >= current minimum, do not select this vertex
		
        MOV     R7, R0								;Update minimum distance with the smaller value
        MOV     R6, R5								;Store the index of the newly selected minimum vertex in R6
		
Dijkstra_Find_Min_Next	;							Continue scanning the next vertex
        
		ADDS    R5, R5, #1							;Increment scan index
        B       Dijkstra_Find_Min_Loop				;Repeat the minimum search loop

Dijkstra_Find_Min_Done								;Minimum-distance search completed
        
		MVN     R0, #0								;Load 0xFFFFFFFF into R0 as the no-vertex-selected sentinel
        CMP     R6, R0								;Compare selected vertex R6 with the sentinel
        BEQ     Dijkstra_Run_Complete				;If no reachable unvisited vertex was selected, finish the algorithm

        ;Publish selected vertex and distance.
        LDR     R0, =DijkstraCurrentNode			
        STR     R6, [R0]							;Store selected vertex index in DijkstraCurrentNode
        LDR     R0, =DijkstraMinVertex	;
        STR     R6, [R0]							;Store selected vertex index in DijkstraMinVertex
        LDR     R0, =DijkstraMinDistance	
        STR     R7, [R0]							;Store selected vertex distance in DijkstraMinDistance

        MOV     R5, R6             					;u = selected vertex
        MOVS    R0, #1						
        STRB    R0, [R9, R5]       					;DijkstraVisited[u] = 1

        LDR     R0, =DijkstraIterationCount			;Load address of DijkstraIterationCount into R0
        LDR     R1, [R0]							;Read current iteration count into R1
        ADDS    R1, R1, #1							;Increment iteration count
        STR     R1, [R0]							;Store updated iteration count

        ;Relax every outgoing edge u -> v.
        MOVS    R6, #0             					; v = 0
		
Dijkstra_Relax_Loop									;Loop through all possible destination vertices v
        
		CMP     R6, R12								;Compare neighbour index with number of vertices
        BHS     Dijkstra_Relax_Done					;If all neighbours have been checked, finish relaxation for this u

        LDR     R0, =DijkstraNeighborNode			;Load address of DijkstraNeighborNode into R0
        STR     R6, [R0]							;Store current neighbour index v

        ;Ignore already-finalised vertices.
        LDRB    R0, [R9, R6]						;Load Visited[v] byte into R0
        CMP     R0, #0								;Check whether neighbour v is unvisited
        BNE     Dijkstra_Relax_Next					;If already visited, skip relaxation for this neighbour

        ;Address = DijkstraGraph + ((u * V) + v) * 4.
        MUL     R0, R5, R12							;Calculate u x V
        ADDS    R0, R0, R6							;Add neighbour index v to obtain the graph element index
        LSLS    R0, R0, #2							;Multiply element index by 4 because each weight is 32 bits
		
        LDR     R1, [R11, R0]      					; weight(u,v)
        CMP     R1, #0								;Check whether the edge weight is zero
        BEQ     Dijkstra_Relax_Next					;If zero, no edge exists; skip this neighbour

        ;candidate = DijkstraDistance[u] + weight(u,v).
        ADDS    R2, R7, R1							;R2 = Distance[u] + weight(u,v). R7 holds Distance[u]
        LDR     R3, [R8, R6, LSL #2]				;Load current tentative Distance[v] into R3
        CMP     R2, R3								;Compare candidate distance with existing Distance[v]
        BHS     Dijkstra_Relax_Next					;If candidate >= existing distance, no update is needed

        STR     R2, [R8, R6, LSL #2]				;Update Distance[v] with the shorter candidate distance
        STR     R5, [R10, R6, LSL #2]				;Update Parent[v] to u, recording the predecessor vertex

Dijkstra_Relax_Next									;Continue with the next neighbour
        
		ADDS    R6, R6, #1							;Increment neighbour index v
        B       Dijkstra_Relax_Loop					;Repeat the relaxation loop

Dijkstra_Relax_Done									;All outgoing neighbours of current vertex u have been checked
        
		ADDS    R4, R4, #1							;Increment outer iteration count
        B       Dijkstra_Outer_Loop					;Return to select the next minimum-distance vertex


Dijkstra_Run_Complete								;Algorithm execution completed: determine whether destination is reachable
        
        LDR     R0, =DijkstraDestinationNode		;Load address of DijkstraDestinationNode into R0
        LDR     R1, [R0]							;Load destination vertex index into R1
        LDR     R2, [R8, R1, LSL #2]				;Load Distance[destination] into R2. Offset = destination index x 4
        
		MOVW    R3, #0xFFFF							;Load lower 16 bits of INF into R3
        MOVT    R3, #0x7FFF							;Load upper 16 bits. R3 = 0x7FFFFFFF
        CMP     R2, R3								;Compare destination distance with INF
        BEQ     Dijkstra_Run_NoPath					;If destination distance is INF, no path exists
		
        LDR     R0, =DijkstraAlgorithmStatus	
        MOVS    R1, #2								;Set status to 2 (Path Found)
        STR     R1, [R0]							;Store Path Found status
        B       Dijkstra_Run_Exit					;Exit Dijkstra_Run

Dijkstra_Run_NoPath									;Destination is unreachable from the source

        LDR     R0, =DijkstraAlgorithmStatus		;Load address of DijkstraAlgorithmStatus into R0
        MOVS    R1, #3								;Set status to 3 (No Path)
        STR     R1, [R0]							;Store No Path status
        B       Dijkstra_Run_Exit					;Exit Dijkstra_Run

Dijkstra_Run_Error									;Invalid source or destination index

        LDR     R0, =DijkstraAlgorithmStatus		;Load address of DijkstraAlgorithmStatus into R0
        MOVS    R1, #4								;Set status to 4 (Error)
        STR     R1, [R0]							;Store Error status

Dijkstra_Run_Exit									;Common exit from Dijkstra_Run

        POP     {R4-R11, PC}	
        ENDP	



Dijkstra_ReconstructPath PROC						;Path reconstruction procedure
        PUSH    {R4-R8, LR}	

        LDR     R0, =DijkstraAlgorithmStatus	
        LDR     R1, [R0]							;Load current algorithm status into R1
        CMP     R1, #2								;Check whether Dijkstra completed with status 2 (Path Found)
        BNE     Dijkstra_Reconstruct_Exit			;If no path was found or an error occurred, skip reconstruction

        LDR     R0, =DijkstraDestinationNode		;Load address of DijkstraDestinationNode into R0
        LDR     R4, [R0]            				;current node
        LDR     R6, =DijkstraPath					;Load base address of DijkstraPath into R6
        LDR     R7, =DijkstraParent					;Load base address of DijkstraParent into R7
        MOVS    R5, #0              				;path length

Dijkstra_Reconstruct_Backward						;Trace parent pointers backwards, starting from destination
        LDR     R0, =DijkstraVertexCount			;Load address of DijkstraVertexCount into R0
        LDR     R0, [R0]							;Load maximum number of vertices into R0
        CMP     R5, R0								;Compare current path length with maximum vertex count
        BHS     Dijkstra_Reconstruct_Error			;If path length reaches capacity, report reconstruction error
		
        STR     R4, [R6, R5, LSL #2]				;Store current vertex in Path[R5]. Each path element is 4 bytes
        ADDS    R5, R5, #1							;Increment number of vertices stored
		
        LDR     R0, =DijkstraPathLength				;Load address of DijkstraPathLength into R0
        STR     R5, [R0]							;Publish current path length

        LDR     R0, =DijkstraSourceNode				;Load address of DijkstraSourceNode into R0
        LDR     R0, [R0]							;Load source vertex index into R0
		
        CMP     R4, R0								;Check whether current vertex is the source
        BEQ     Dijkstra_Reconstruct_Reverse		;If source is reached, begin reversing the path

        LDR     R4, [R7, R4, LSL #2]				;Load Parent[current vertex] into R4. Offset = current vertex x 4
        MVN     R0, #0								;Load 0xFFFFFFFF into R0 as the invalid-parent sentinel
		
        CMP     R4, R0								;Compare parent value with invalid-parent sentinel
        BEQ     Dijkstra_Reconstruct_Error			;If parent is invalid before reaching source, report an error
		
        B       Dijkstra_Reconstruct_Backward		;Continue tracing from the parent vertex

Dijkstra_Reconstruct_Reverse						;Reverse the stored path so it runs from source to destination
        MOVS    R4, #0              				;left index
        SUBS    R8, R5, #1          				;right index
		
Dijkstra_Reconstruct_Swap_Loop						;Loop to swap elements from the two ends of the path
        CMP     R4, R8								;Compare left and right indices
        BHS     Dijkstra_Reconstruct_Done			;If left >= right, reversal is complete
		
        ADD     R0, R6, R4, LSL #2					;Calculate address of Path[left]. Offset = left index x 4
        LDR     R1, [R0]							;Load Path[left] into R1
		
        ADD     R2, R6, R8, LSL #2					;Calculate address of Path[right]. Offset = right index x 4
        LDR     R3, [R2]							;Load Path[right] into R3
		
        STR     R3, [R0]							;Store right-side value at the left-side address
        STR     R1, [R2]							;Store left-side value at the right-side address
		
        ADDS    R4, R4, #1							;Move left index one position forward
        SUBS    R8, R8, #1							;Move right index one position backward
		
        B       Dijkstra_Reconstruct_Swap_Loop		;Continue swapping path elements

Dijkstra_Reconstruct_Done							;Path reversal completed

        LDR     R0, =DijkstraPathLength				;Load address of DijkstraPathLength into R0
        STR     R5, [R0]							;Store final path length in memory
        B       Dijkstra_Reconstruct_Exit			;Exit path reconstruction successfully

Dijkstra_Reconstruct_Error							;Path reconstruction failed

        LDR     R0, =DijkstraPathLength				;Load address of DijkstraPathLength into R0
        MOVS    R1, #0								
        STR     R1, [R0]							;Clear path length
        LDR     R0, =DijkstraAlgorithmStatus		;Load address of DijkstraAlgorithmStatus into R0
        MOVS    R1, #4								
        STR     R1, [R0]							;Set status to 4 (Error)

Dijkstra_Reconstruct_Exit							;Exit from path reconstruction

        POP     {R4-R8, PC}	
        ENDP	
        END											;End of File
