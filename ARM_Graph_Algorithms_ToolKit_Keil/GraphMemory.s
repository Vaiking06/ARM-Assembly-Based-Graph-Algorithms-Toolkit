        PRESERVE8				;Preserving 8 byte stack alignment
        THUMB					;Tells the assembler to generate Thumb instruction set code

; RAM DATA SECTION

        AREA    |.bss.noinit|, NOINIT, READWRITE, ALIGN=2

        EXPORT  Maze					;Exporting the required Namesof Address Locations
        EXPORT  Visited
        EXPORT  Queue
        EXPORT  Parent
        EXPORT  Distance
        EXPORT  Path

        EXPORT  QueueHead
        EXPORT  QueueTail
        EXPORT  CurrentNode
        EXPORT  NeighborNode
        EXPORT  StartNode
        EXPORT  EndNode
        EXPORT  PathLength
        EXPORT  AlgorithmStatus

Maze			SPACE   1024			;1024 Bytes MAX Maze Data array Size        
Visited			SPACE   1024			;1024 Bytes MAX Visited array Size
        
				ALIGN   2				;Setting 4 Byte Alignment
				
Queue			SPACE   2048			;2048 Bytes MAX Queue Size (2 Bytes per element)
Parent			SPACE   2048			;2048 Bytes MAX Parent Array Size (2 Bytes per element)
Distance		SPACE   2048			;2048 Bytes MAX Distance Array Size (2 Bytes per element)
Path			SPACE   2048			;2048 Bytes MAX Path Array Size (2 Bytes per element)
QueueHead		SPACE   4				;4 Byte Data for QueueHead 
QueueTail		SPACE   4				;4 Byte Data for QueueTail 
CurrentNode		SPACE   4				;4 Byte Data for CurrrentNode
NeighborNode 	SPACE   4				;4 Byte Data for NeighborNode
StartNode		SPACE   4				;4 Byte Data for StartNode
EndNode			SPACE   4				;4 Byte Data for EndNode
PathLength		SPACE   4				;4 Byte Data for PathLength        
AlgorithmStatus	SPACE   4				;4 Byte Data for AlgrithmStatus
	

        AREA    |.text|, CODE, READONLY, ALIGN=2	; CODE SECTION

        EXPORT  GraphProjectMain		;Exporting the required Procedures
        EXPORT  InitializeGraphMemory
        EXPORT  LoadMazeToRAM
        EXPORT  BFS_Init
	    EXPORT  BFS_Dequeue
		EXPORT  BFS_ProcessNeighbor
		EXPORT  BFS_ExpandCurrentNode
		EXPORT  BFS_Run
		EXPORT  BFS_ReconstructPath

        IMPORT  BFS_MazeROM				;Importing the required Maze Data
        IMPORT  BFS_Rows
        IMPORT  BFS_Columns
        IMPORT  BFS_CellCount
        IMPORT  BFS_StartNode
        IMPORT  BFS_EndNode
			
; Entry point called from main.c

GraphProjectMain PROC

        PUSH    {R4-R6, LR}				;PUSH to stack

        BL      InitializeGraphMemory	;Step 1:	Initialize Graph Memory
        BL      LoadMazeToRAM			;Step 2:	Load Maze to ROM
        BL      BFS_Init				;Step 3:	Initialize BFS Variables
        BL      BFS_Run					;Step 4:	Run BFS

        ; Reconstruct only when BFS found the destination.
        LDR     R0, =AlgorithmStatus
        LDR     R0, [R0]
        CMP     R0, #2					;Checlk AlgorithmStatus = 2 (Succesful run and path found)
        BNE     GraphProjectMain_Done	;Not 2 means we are done.
        BL      BFS_ReconstructPath		;If 2, then we reconstruct path using parent pointers.

GraphProjectMain_Done
		
        POP     {R4-R6, PC}				;POP from stack
        ENDP							;End of Procedure

; Initialises BFS working arrays and control variables.
; Maze itself is loaded separately from Flash.

InitializeGraphMemory PROC

        PUSH    {R4-R6, LR}				;PUSH to stack

        LDR     R4, =Visited			;Stores initial address of Visited into R4
        MOVS    R5, #0					;R5 = 0 is the value that will be stored in all 1024 bytes
        MOVW    R6, #1024				;Counter to count for 1024 byes

Visited_Init_Loop						;Initialise Visited. 1024 bytes, all zero

        STRB    R5, [R4], #1			;Store-Byte (Post-Index Addressing). Stores lowest 8 bits of R5 at memory address in R4. Then increments R4 by 1. 
        SUBS    R6, R6, #1				;Substracts counter, and updates the condition flags.
        BNE     Visited_Init_Loop		;SUBS sets the flags based on R6 value. When R6 becomes 1-1 => zero flag => signifies equality.


        LDR     R4, =Queue				;Stores initial address of Queue into R4
        MOVW    R6, #1024				;Counter to count for 1024 Half-Words

Queue_Init_Loop							;Initialise Queue. 1024 halfwords, all zero

        STRH    R5, [R4], #2			;Store Half-Word, Least 16 bits of R5 go to address in R4. (Followed by address + 2)
        SUBS    R6, R6, #1				;Decrease Counter and update flags
        BNE     Queue_Init_Loop			;Branch based on zero flag.


        LDR     R4, =Path				;Stores initial address of Path into R4
        MOVW    R6, #1024				;Counter for 1024 Half-Words

Path_Init_Loop							; Initialise Path. 1024 halfwords, all zero

        STRH    R5, [R4], #2			;Store Half-Word, Least 16 bits of R5 go to address in R4. (Followed by address + 2)
        SUBS    R6, R6, #1				;Decrease Counter and update flags
        BNE     Path_Init_Loop			;Branch based on zero flag.

        LDR     R4, =Parent				;Stores initial address of Parent into R4
        MOVW    R6, #1024				;Counter for 1024 Half-Words
        MVN     R5, #0					;Move NOT (bitwise not of 0) => 0xFFFF 

Parent_Init_Loop						;Initialise Parent. 1024 halfwords, all 0xFFFF

        STRH    R5, [R4], #2			;Store Half-Word, Least 16 bits of R5 go to address in R4. (Followed by address + 2)
        SUBS    R6, R6, #1				;Decrease Counter and update flags
        BNE     Parent_Init_Loop		;Branch based on zero flag.


        LDR     R4, =Distance			;Stores initial address of Distance into R4
        MOVW    R6, #1024				;Counter for 1024 Half-Words

Distance_Init_Loop						;Initialise Distance. 1024 halfwords, all 0xFFFF

        STRH    R5, [R4], #2			;Store Half-Word, Least 16 bits of R5 go to address in R4. (Followed by address + 2)9
        SUBS    R6, R6, #1				;Decrease Counter and update flags
        BNE     Distance_Init_Loop		;Branch based on zero flag.

		; Initialise control variables
        LDR     R4, =QueueHead			;Stores initial address of DueueHead into R4

        MOVS    R5, #0					;Storing 0 into R5, and updating flags

        STR     R5, [R4, #0]      		;stores R5 to address of QueueHead
        STR     R5, [R4, #4]      		;stores R5 to address of QueueTail
        STR     R5, [R4, #8]      		;stores R5 to address of CurrentNode
        STR     R5, [R4, #12]     		;stores R5 to address of NeighborNode
        STR     R5, [R4, #16]     		;stores R5 to address of StartNode
        STR     R5, [R4, #24]     		;stores R5 to address of PathLength
        STR     R5, [R4, #28]     		;stores R5 to address of AlgorithmStatus

        ; Load selected test-case endpoints.
        LDR     R0, =BFS_StartNode		;Stores initial address of BFS_StartNode into R0
        LDR     R5, [R0]				;Stores value at address of R0 into R5 
        STR     R5, [R4, #16]     		;Stores value of R5 into address of StartNode for current BFS

        LDR     R0, =BFS_EndNode		;Stores initial address of BFS_EndNode into R0
        LDR     R5, [R0]				;Stores value at address of R0 into R5
        STR     R5, [R4, #20]     		;Stores value of R5 into address of EndNode for current BFS

        POP     {R4-R6, PC}				;POP from stack
        ENDP							;End of Procedure

;R4 = Flash source pointer, R5 = RAM destination pointer, R6 = byte counter, R7 = temporary byte

LoadMazeToRAM PROC

        PUSH    {R4-R7, LR}				;PUSH to stack

        LDR     R4, =BFS_MazeROM		;Stores address of MazeROM in R4
        LDR     R5, =Maze				;Stores address of Maze in R5
        LDR     R0, =BFS_CellCount		;Stores address of Cell Count in R0
        LDR     R6, [R0]				;Stores the value at the address into R6

Maze_Copy_Loop

        LDRB    R7, [R4], #1			;Copies the value at address R4 into R7, increments R4 address by 1
        STRB    R7, [R5], #1			;Copies the least byte of R7 into the address at R5, increments R5 address by 1

        SUBS    R6, R6, #1				;Decrement counter and update flag
        BNE     Maze_Copy_Loop			;Branch to loop based on flags

        POP     {R4-R7, PC}				;POP from stack
        ENDP							;End of Procedure

BFS_Init PROC

        PUSH    {R4-R7, LR}				;PUSH to stack

        LDR     R0, =StartNode			;Load start node address onto R0
        LDR     R4, [R0]				;Load value at R0 into R4. R4 has StartNode

        LDR     R0, =QueueHead			;Load QueueHead address onto R0
        MOVS    R1, #0					;Set R1 to 0
        STR     R1, [R0]				;Store 0 in the address off QueueHead (As queue is empty)
		
        LDR     R5, =Queue				;Loads the starting address of the Queue array into R5
        LSLS    R6, R1, #1				;Logical Left shift, R6 = R1 x 2. Each queue element is Half Word => 2 Bytes offset 
        STRH    R4, [R5, R6]			;Stores the lower 16 bits of R4 into the queue at the calculated offset.
										;Queue[R6] = CurrentNode => Queue[0] = StartNode

        LDR     R0, =QueueTail			;Load QueueTail Address onto R0
        LDR     R1, [R0]				;Set R1 to the value at R0
        ADDS    R1, R1, #1				;Add 1 to R1
        STR     R1, [R0]				;Store Value of R1 at the Address location in R0
										;Increments QueueTail after Adding a Node	

        LDR     R5, =Visited			;Load Visited Address into R5
        MOVS    R1, #1					;Set R1 to 1
        STRB    R1, [R5, R4]			;Stores R1 values at address location R5(Visited) + R4(StartNode)
										;Store 1 at Visited[StartNode]. Hence marking StartNode as Visited.

        LDR     R5, =Distance			;Load Distance Address into R5
        LSLS    R6, R4, #1				;Logical Left shift, R6 = R4 x 2. Each distance element is Half Word => 2 Bytes offset 
        MOVS    R1, #0					;Set R1 to 0
        STRH    R1, [R5, R6]			;Set Distance of StartNode as 0. R1 value stored at address R5 + R6.

        LDR     R5, =Parent				;Load Parent Address into R5
        MVN     R1, #0					;Set R1 to Bitwise not of 0 => 0xFFFF
        STRH    R1, [R5, R6]			;Store R1 Value at Parent of StartNode (Address of Parent + StartNode*2)

        LDR     R0, =AlgorithmStatus	;Load AlgorithmStatus address onto R0
        MOVS    R1, #1					;Set R1 to 1
        STR     R1, [R0]				;Store the Value 1 at AlgorithmStatus Address => Running

        POP     {R4-R7, PC}				;POP From stack
        ENDP							;End of Procedure

BFS_Dequeue PROC

        PUSH    {R4-R6, LR}				;PUSH to stack

        LDR     R4, =QueueHead			;Load the address of QueueHead Variable into R4
        LDR     R5, [R4]				;Store the value at that address into R5. Value is Index of a node in QueueArray.

        LDR     R6, =QueueTail			;Load the address of QueueTail Variable into R6
        LDR     R1, [R6]				;Store the value at that address into R1. Value is Index of a node in QueueArray.

        CMP     R5, R1					;Comparing R5 and R1. Checking whether queue is empty (R5=R1)
        BHS     BFS_Dequeue_Empty		;If higher than or same, Queue is now expty. QueueHead < QueueTail for Non_Empty Queue.

        LDR     R6, =Queue				;Load the address of actual Queue into R6
        LSLS    R2, R5, #1				;QueueHead is multiplied by 2
        LDRH    R3, [R6, R2]			;Loads Value at address R6 + R2 into R3 (Queue[QueueHead])

        LDR     R6, =CurrentNode		;Load address of CurrentNode into R6
        STR     R3, [R6]				;Store dequeued node in CurrentNode

        ADDS    R5, R5, #1				;Increment QueueHead
        STR     R5, [R4]				;Store The new QueueHead Value

        MOVS    R0, #1					;Return success
        B       BFS_Dequeue_Exit		;Branch to Dequeue Exit

BFS_Dequeue_Empty						;When Queue is empty

        MOVS    R0, #0					;Return 0 for Empty Queue

BFS_Dequeue_Exit

        POP     {R4-R6, PC}				;POP From stack
        ENDP							;End of Procedure

;R0 = 1 if successful dequeue, else  R0 = 0 and queue empty

BFS_ProcessNeighbor PROC				;To check if this neighbor can be visited, is not already visited etc 

        PUSH    {R4-R7, LR}				;PUSH to stack

        LDR     R4, =NeighborNode		;Load candidate node into R5
        LDR     R5, [R4]

        LDR     R6, =BFS_CellCount		;Load address of number of cells
        LDR     R6, [R6]
        CMP     R5, R6					;Check candidate index < 1024
        BHS     BFS_Neighbor_Rejected	;If not, then rejected

        LDR     R4, =Maze				;Load base address of Maze
        LDRB    R6, [R4, R5]			;Addres of Maze base + Current node is stored in R6

        CMP     R6, #1					;Check whether candidate is a wall
        BEQ     BFS_Neighbor_Rejected	;If wall then rejected

        LDR     R4, =Visited			;Load base address of Visited Array
        LDRB    R6, [R4, R5]			;Go to Address of current node in that array and get the visited value for this node.

        CMP     R6, #0					;Check whether candidate was already visited
        BNE     BFS_Neighbor_Rejected	;If Visited is not 0, then this neighbor was already visited

        LDR     R4, =QueueTail			;Check queue capacity. QueueTail has Next Free Position in Queue
        LDR     R6, [R4]

        MOVW    R7, #1024
        CMP     R6, R7					;If QueueTail >= 1024, then reject it
        BHS     BFS_Neighbor_Rejected
		
		LDR     R4, =Visited
		MOVS    R7, #1					;Mark candidate as visited
		STRB    R7, [R4, R5]

		;Store parent = CurrentNode
        LDR     R4, =CurrentNode
        LDR     R7, [R4]				;R7 gets index of current Node

        LDR     R4, =Parent				;R4 gets base address of parent array
        LSLS    R6, R5, #1				;R5 X 2 (Candidate X 2) stored in R6
        STRH    R7, [R4, R6]			;Index of currrent node is stored as Parent of Candidate

        LDR     R4, =Distance			;R4 gets base address of Distance array

        LDR     R7, =CurrentNode
        LDR     R7, [R7]				;R7 gets index of current node

        LSLS    R7, R7, #1				;R7 X 2
        LDRH    R7, [R4, R7]			;R7 = Distance[current node] 

        ADDS    R7, R7, #1				;Increment Distance
        STRH    R7, [R4, R6]			;Distance[Candidate] = Distance[current node] + 1

;Enqueue candidate
        LDR     R4, =Queue				;Address of Queue stored to R4
        LDR     R6, =QueueTail			;Address of QueueTail stored to R6
        LDR     R7, [R6]				;Value of QueueTail stored to R7

        LSLS    R7, R7, #1				;R7 X 2
        STRH    R5, [R4, R7]			;Stores Candidate Node from R5 into the Queue Tail

        LDR     R7, [R6]				;Value of QueueTail Stored back to R7

        ADDS    R7, R7, #1				;Incrementing QueueTail
        STR     R7, [R6]				;Storing new QueueTail index at QueueTail address 

        MOVS    R0, #1					;Return value 1 stored in R0 after succesfully enqueue-ing
        B       BFS_Neighbor_Exit		;Go to exit from ProcessNeighbor

BFS_Neighbor_Rejected					;If neighbor rejected

        MOVS    R0, #0					;Return value 0 stored in R0

BFS_Neighbor_Exit						;Exit from ProcessNeighbor

        POP     {R4-R7, PC}				;POP from stack
        ENDP							;End of Procedure

; Return: R0 = 1 => successfully enqueued, else R0 = 0 => rejected

; Generates and processes the four possible neighbours: Up, Down, Left, Right
; CurrentNode = row * BFS_Columns + column
; Boundary checks use BFS_Rows and BFS_Columns.

BFS_ExpandCurrentNode PROC

        PUSH    {R4-R7, LR}				;PUSH to stack
        SUB     SP, SP, #4       		;Maintain 8-byte alignment with a padding of 4 bytes

        LDR     R4, =CurrentNode
        LDR     R5, [R4]				;R5 = current node,

        LDR     R4, =BFS_Columns
        LDR     R4, [R4]
        UDIV    R6, R5, R4				;R6 = row, row = CurrentNode / columns

        ; Calculate column = CurrentNode - (row * columns)
        MLS     R7, R6, R4, R5			;R7 = column. R7 = R5 - (R6 X R4) (Multiply and Subtract)

BFS_Check_Up							;UP: valid when row > 0.
										
        CMP     R6, #0					;Compare R6 with 0
        BEQ     BFS_Check_Down			;If equal, then go to checking down
        LDR     R4, =BFS_Columns		
        LDR     R4, [R4]				;R4 gets number of Columns in Maze
        SUBS    R0, R5, R4				;Current Node - NUmber of Columns => we go one node up. 
        LDR     R4, =NeighborNode		
        STR     R0, [R4]				;Store this node index as our neighbor
        BL      BFS_ProcessNeighbor		;Process this neighbor

BFS_Check_Down							;DOWN: valid when row < rows - 1.
        
        LDR     R4, =BFS_Rows
        LDR     R4, [R4]				;R4 gets value of number of Rows in the maze
        SUBS    R4, R4, #1				;R4 = R4 - 1
        CMP     R6, R4					;Compare R6 with number of rows - 1
        BHS     BFS_Check_Left			;IF R6 >= Number of Rows - 1 => Go to checking left
        LDR     R4, =BFS_Columns
        LDR     R4, [R4]
        ADDS    R0, R5, R4				;Current Node + NUmber of Columns => we go one node down.
        LDR     R4, =NeighborNode
        STR     R0, [R4]				;Store this node index as our neighbor
        BL      BFS_ProcessNeighbor		;Process this neighbor

BFS_Check_Left							;LEFT: valid when column > 0.
        
        CMP     R7, #0					;Compare R7 with 0
        BEQ     BFS_Check_Right			;If equal, then go to chekcing rigbht
        SUBS    R0, R5, #1				;If not, then We can go left by subtracting 1
        LDR     R4, =NeighborNode
        STR     R0, [R4]				;Load this index as the next neighbor
        BL      BFS_ProcessNeighbor		;Process this neighbor

BFS_Check_Right							;RIGHT: valid when column < columns - 1.
        
        LDR     R4, =BFS_Columns
        LDR     R4, [R4]				;R4 gets value of number of Columns in the maze
        SUBS    R4, R4, #1				;R4 = R4 - 1
        CMP     R7, R4					;Compare R7 with the value of Number of Columns - 1
        BHS     BFS_Expand_Done			;If R7 >= Columns - 1 => Expansion done, can't go right
        ADDS    R0, R5, #1				;IF not, thengo right by adding 1
        LDR     R4, =NeighborNode
        STR     R0, [R4]				;Load this index as our next neighbir
        BL      BFS_ProcessNeighbor		;Process this neighbor

BFS_Expand_Done
        ADD     SP, SP, #4				;Removing the 4 byte padding
        POP     {R4-R7, PC}				;POP from stack
        ENDP							;End of Procedure

;Dequeue next node, Check if It is Destination, If not Explore all Neighbors
;Else If queue empty, set status = 3 (no path).
;AlgorithmStatus: 1 = Running, 2 = Path found, 3 = No path, 4 = Error

BFS_Run PROC

        PUSH    {R4-R7, LR}				;PUSH to stack
        SUB     SP, SP, #4       		;Maintain 8-byte alignment with a padding of 4 bytes

BFS_Run_Loop

        BL      BFS_Dequeue				;Dequeue next node
        CMP     R0, #0					;Check whether dequeue was successful
        BEQ     BFS_Run_NoPath			;If Unsuccesful, Then No Path

        LDR     R4, =CurrentNode		;Load Address of CurrentNode 
        LDR     R5, [R4]				;Store Value at CurrentNode into R5. (Index of CurrentNode in the Maze)
        LDR     R6, =EndNode			;Load Address of EndNode
        LDR     R6, [R6]				;Store Value at EndNode into R6. (Index of EndNode in the Maze)

        CMP     R5, R6					;Check whether current node is destination
        BEQ     BFS_Run_Found			;If yes, then we have found our Path

        BL      BFS_ExpandCurrentNode	;Expand current node to go to its neighbors progressively.
        B       BFS_Run_Loop			;Process next queue node

BFS_Run_Found							;Destination reached

        LDR     R4, =AlgorithmStatus	;Set Algorithm Status to Path Found
        MOVS    R5, #2
        STR     R5, [R4]

        B       BFS_Run_Exit			;Exit From BFS Run

BFS_Run_NoPath							;Queue empty: no path exists

        LDR     R4, =AlgorithmStatus	;Set Algorithm Status to Path Found
        MOVS    R5, #3
        STR     R5, [R4]

BFS_Run_Exit

        ADD     SP, SP, #4				;Removing the 4 byte padding
        POP     {R4-R7, PC}				;POP From stack
        ENDP							;End of Procedure


BFS_ReconstructPath PROC

		PUSH {R4-R7, LR}				;PUSH to stack
		SUB  SP, SP, #4					;Maintain 8-byte alignment with a padding of 4 bytes

;R4 = Current node, R5 = Number of nodes stored, R6 = Path base address, R7 = Parent base address

		LDR  R0, =EndNode
		LDR  R4, [R0]					;Index of EndNode is in R4. R4 Will keep track of Current Maze Node.

		MOVS R5, #0						;R5 is set to 0. R5 keeps track of PathLength.
        LDR  R0, =PathLength
        STR  R5, [R0]					;Set visible path length to 0

        LDR  R6, =Path					;R6 has address of Path
		LDR  R7, =Parent				;R7 has address of Parent
		
BFS_Reconstruct_Trace
		
		CMP  R5, #1024					;Prevent path buffer overflow. If path > 1024 =>Error
		BHS  BFS_Reconstruct_Error

		;Store current node in reverse order (From destination to source.
		;Path[0] = EndNode and Path[PathLength] = StartNode.
        LSLS R0, R5, #1					;Calculates R0 = R5 X 2 as 2 bytes per path elementh.
        ADDS R0, R6, R0					;R0 now has Address of Path[R5x2]
        STRH R4, [R0]					;Storing Current Maze Node into Path element.

        ADDS R5, R5, #1					;Increment number of stored nodes

        LDR  R0, =PathLength			;Updating current path length
        STR  R5, [R0]
		
		LDR  R0, =StartNode				;Checking if we have reached the start node
		LDR  R0, [R0]
		CMP  R4, R0
		BEQ  BFS_Reconstruct_Reverse	;If yes, Then we go to Reconstruct Reverse

		LSLS R0, R4, #1					;R0 = CurrentNode Index X 2
		ADDS R0, R7, R0					;Calculates the address of Parent[current node]. R7 has base of Parent
		LDRH R4, [R0]					;Loads the Parent Value (Index) into R4

		MOVW R0, #0xFFFF				;R0 has 0xFFFF
		CMP  R4, R0						;Check if the obtained Parent Value is 0xFFFF
		BEQ  BFS_Reconstruct_Error		;If yes then we have an error because only Start Node has that parent.
		B    BFS_Reconstruct_Trace		;If not, then we can continue our reconstruct trace.

BFS_Reconstruct_Reverse					;To get Path from Start to Stop.

		MOV  R7, R5						;Preserve total number of path nodes in R7
		MOVS R4, #0						;R4 = 0 (Left index)
		SUBS R5, R5, #1					;R5 = PathLenth -1 (Right index)

BFS_Reconstruct_Swap

		CMP  R4, R5						;Check if Left Index = Right Index
		BHS  BFS_Reconstruct_Done		;If yes, then we have fully reversed the path successfully,

		LSLS R0, R4, #1					;R0 = Left index X 2
		ADDS R0, R6, R0					;R6 (Base Address of Path) + (2 X R4). R0 has Address of Path[left]
		LDRH R1, [R0]					;Stores Value of Path[Left] to R1

		LSLS R2, R5, #1					;R2 = Right index X 2
		ADDS R2, R6, R2					;R6 (Base Address of Path) + (2 X R5). R2 Address of Path[right]
		LDRH R3, [R2]					;Stores Value of Path[Right] to R3 

		;Swap the two nodes
		STRH R3, [R0]					;Stores R3's Value at R0's Address
		STRH R1, [R2]					;Stores R1's Value at R2's Address

		ADDS R4, R4, #1					;Increment Left Index
		SUBS R5, R5, #1					;Decrement Right Index

		B    BFS_Reconstruct_Swap		;Continue Swapping

BFS_Reconstruct_Done

		LDR  R0, =PathLength			;Store final path length
		STR  R7, [R0]

		B    BFS_Reconstruct_Exit		;Exit From Reconstruct

BFS_Reconstruct_Error
		
		LDR  R0, =PathLength			;Clear path length and indicate error
		MOVS R4, #0
		STR  R4, [R0]

		LDR  R0, =AlgorithmStatus		;Set Algorithm Status to 4 (Error)
		MOVS R4, #4
		STR  R4, [R0]

BFS_Reconstruct_Exit

		ADD  SP, SP, #4					;Removing the 4 byte padding
		POP  {R4-R7, PC}				;POP From Stack
		ENDP							;End of Procedure
        END								;End of File