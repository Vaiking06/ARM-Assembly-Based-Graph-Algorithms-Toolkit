
import ctypes
import struct


# ============================================================
# CONFIGURATION
# ============================================================

import os
from pathlib import Path

DLL_PATH = str(
    Path(os.environ["LOCALAPPDATA"]) / "Keil_v5" / "UV4" / "UVSC64.dll"
)

if not Path(DLL_PATH).is_file():
    raise FileNotFoundError(
        f"UVSC64.dll not found at: {DLL_PATH}. "
        "Check your Keil µVision installation."
    )

#DLL_PATH = str(Path(__file__).resolve().parent.parent.parent / "UVSC64.dll")

UVSC_PORT_MIN = 5101
UVSC_PORT_MAX = 5110
KEIL_SERVER_PORT = 4823

MAX_READ_BYTES = 64


# ============================================================
# UVSOCK STRUCTURES
# ============================================================

class SSTR(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("nLen", ctypes.c_int),
        ("szStr", ctypes.c_char * 256)
    ]


class TVAL(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("vType", ctypes.c_int),
        ("value", ctypes.c_uint64)
    ]


class VSET(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("val", TVAL),
        ("str", SSTR)
    ]


class AMEM(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("nAddr", ctypes.c_uint64),
        ("nBytes", ctypes.c_uint32),
        ("ErrAddr", ctypes.c_uint64),
        ("nErr", ctypes.c_uint32),
        ("aBytes", ctypes.c_uint8 * 64)
    ]


# ============================================================
# UVSOCK INTERFACE
# ============================================================

class UVSCInterface:

    def __init__(self):
        self.dll = None
        self.handle = ctypes.c_int(-1)

        self.initialized = False
        self.connected = False

        self.addresses = {}

    # --------------------------------------------------------
    # LOAD DLL AND DECLARE FUNCTIONS
    # --------------------------------------------------------

    def load_dll(self):

        if self.dll is not None:
            return

        self.dll = ctypes.WinDLL(DLL_PATH)

        dll = self.dll

        dll.UVSC_Init.argtypes = [
            ctypes.c_int,
            ctypes.c_int
        ]
        dll.UVSC_Init.restype = ctypes.c_int

        dll.UVSC_UnInit.argtypes = []
        dll.UVSC_UnInit.restype = ctypes.c_int

        dll.UVSC_OpenConnection.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_ubyte,
            ctypes.c_void_p
        ]
        dll.UVSC_OpenConnection.restype = ctypes.c_int

        dll.UVSC_CloseConnection.argtypes = [
            ctypes.c_int,
            ctypes.c_int
        ]
        dll.UVSC_CloseConnection.restype = ctypes.c_int

        dll.UVSC_DBG_STATUS.argtypes = [
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int)
        ]
        dll.UVSC_DBG_STATUS.restype = ctypes.c_int

        dll.UVSC_DBG_CALC_EXPRESSION.argtypes = [
            ctypes.c_int,
            ctypes.POINTER(VSET),
            ctypes.c_int
        ]
        dll.UVSC_DBG_CALC_EXPRESSION.restype = ctypes.c_int

        dll.UVSC_DBG_MEM_READ.argtypes = [
            ctypes.c_int,
            ctypes.POINTER(AMEM),
            ctypes.c_int
        ]
        dll.UVSC_DBG_MEM_READ.restype = ctypes.c_int

    # --------------------------------------------------------
    # CONNECT TO KEIL
    # --------------------------------------------------------

    def connect(self):

        if self.connected:
            return True

        self.load_dll()

        result = self.dll.UVSC_Init(
            UVSC_PORT_MIN,
            UVSC_PORT_MAX
        )

        if result != 0:
            raise RuntimeError(
                f"UVSC_Init failed: {result}"
            )

        self.initialized = True

        port = ctypes.c_int(KEIL_SERVER_PORT)

        result = self.dll.UVSC_OpenConnection(
            b"PythonGraphToolkit",
            ctypes.byref(self.handle),
            ctypes.byref(port),
            None,
            0,
            None,
            None,
            None,
            0,
            None
        )

        if result != 0:
            self.disconnect()
            raise RuntimeError(
                f"Could not connect to Keil: {result}"
            )

        self.connected = True

        return True

    # --------------------------------------------------------
    # DISCONNECT
    # --------------------------------------------------------

    def disconnect(self):

        if self.connected:

            self.dll.UVSC_CloseConnection(
                self.handle.value,
                0
            )

            self.connected = False

        if self.initialized:

            self.dll.UVSC_UnInit()
            self.initialized = False

        self.addresses.clear()

    # --------------------------------------------------------
    # CHECK TARGET STATUS
    # --------------------------------------------------------


    def read_u8_array(self, symbol, count):
        """Read an array of unsigned bytes from ARM memory."""

        address = self.get_symbol_address(symbol)

        data = bytearray()
        offset = 0

        while offset < count:
            chunk_size = min(64, count - offset)

            chunk = self.read_memory(
                address + offset,
                chunk_size
            )

            data.extend(chunk)
            offset += chunk_size

        return list(data)


    def is_target_stopped(self):

        self._check_connection()

        status = ctypes.c_int(-1)

        result = self.dll.UVSC_DBG_STATUS(
            self.handle.value,
            ctypes.byref(status)
        )

        if result != 0:
            raise RuntimeError(
                f"Debug status read failed: {result}"
            )

        # In our working monitor:
        # 0 = stopped, non-zero = running
        return status.value == 0

    # --------------------------------------------------------
    # RESOLVE SYMBOL ADDRESS
    # --------------------------------------------------------

    def get_symbol_address(self, symbol):

        self._check_connection()

        if symbol in self.addresses:
            return self.addresses[symbol]

        expression = VSET()

        expression.val.vType = 0

        expression_text = (
            "&" + symbol
        ).encode("ascii")

        expression.str.nLen = len(expression_text) + 1

        ctypes.memmove(
            ctypes.addressof(expression.str) + 4,
            expression_text + b"\0",
            len(expression_text) + 1
        )

        result = self.dll.UVSC_DBG_CALC_EXPRESSION(
            self.handle.value,
            ctypes.byref(expression),
            ctypes.sizeof(VSET)
        )

        if result != 0:
            raise RuntimeError(
                f"Could not resolve {symbol}: {result}"
            )

        address = expression.val.value & 0xFFFFFFFF

        self.addresses[symbol] = address

        return address

    # --------------------------------------------------------
    # READ TARGET MEMORY
    # --------------------------------------------------------

    def read_memory(self, address, number_of_bytes):

        self._check_connection()

        if not 1 <= number_of_bytes <= MAX_READ_BYTES:
            raise ValueError(
                "Memory reads must be between 1 and 64 bytes."
            )

        memory = AMEM()

        memory.nAddr = address
        memory.nBytes = number_of_bytes

        result = self.dll.UVSC_DBG_MEM_READ(
            self.handle.value,
            ctypes.byref(memory),
            24 + number_of_bytes
        )

        if result != 0:
            raise RuntimeError(
                f"Memory read failed at 0x{address:08X}: {result}"
            )

        if memory.nErr != 0:
            raise RuntimeError(
                f"Target memory error at 0x{memory.ErrAddr:08X}"
            )

        return bytes(
            memory.aBytes[:number_of_bytes]
        )

    # --------------------------------------------------------
    # READ 32-BIT VARIABLE
    # --------------------------------------------------------

    def read_u32(self, symbol):

        address = self.get_symbol_address(symbol)

        raw = self.read_memory(address, 4)

        return struct.unpack("<I", raw)[0]

    # --------------------------------------------------------
    # READ 32-BIT ARRAY
    # --------------------------------------------------------

    def read_u32_array(self, symbol, count):

        address = self.get_symbol_address(symbol)

        values = []
        remaining = count

        while remaining > 0:

            elements = min(remaining, MAX_READ_BYTES // 4)
            byte_count = elements * 4

            raw = self.read_memory(address, byte_count)

            values.extend(
                struct.unpack("<" + "I" * elements, raw)
            )

            address += byte_count
            remaining -= elements

        return values

    # --------------------------------------------------------
    # FORGET CACHED SYMBOL ADDRESSES (after a rebuild/reload)
    # --------------------------------------------------------

    def clear_symbol_cache(self):

        self.addresses.clear()

    # --------------------------------------------------------
    # READ 16-BIT ARRAY
    # --------------------------------------------------------

    def read_u16_array(self, symbol, count):

        address = self.get_symbol_address(symbol)

        values = []
        remaining = count
        current_address = address

        while remaining > 0:

            elements = min(
                remaining,
                MAX_READ_BYTES // 2
            )

            byte_count = elements * 2

            raw = self.read_memory(
                current_address,
                byte_count
            )

            chunk = struct.unpack(
                "<" + "H" * elements,
                raw
            )

            values.extend(chunk)

            current_address += byte_count
            remaining -= elements

        return values

    # --------------------------------------------------------
    # READ BFS RESULT
    # --------------------------------------------------------

    def read_bfs_result(self):

        if not self.is_target_stopped():
            raise RuntimeError(
                "Target is running. Stop it before reading the BFS result."
            )

        status = self.read_u32("AlgorithmStatus")
        path_length = self.read_u32("PathLength")

        if status != 2:
            raise RuntimeError(
                f"BFS has not reported PATH FOUND. Status = {status}"
            )

        if not 1 <= path_length <= 1024:
            raise RuntimeError(
                f"Invalid PathLength: {path_length}"
            )

        path = self.read_u16_array(
            "Path",
            path_length
        )

        return {
            "status": status,
            "path_length": path_length,
            "distance": path_length - 1,
            "path": path
        }

    # --------------------------------------------------------
    # INTERNAL CHECK
    # --------------------------------------------------------

    def _check_connection(self):

        if not self.connected:
            raise RuntimeError(
                "Not connected to Keil."
            )
