"""
fingerprint.py - MicroPython driver for the DFRobot SEN0348 (ID809)
capacitive fingerprint sensor, UART version, Raspberry Pi Pico W.

Wiring (Pico W  ->  sensor):
    GP16 (UART0 TX)  ->  sensor RX
    GP17 (UART0 RX)  <-  sensor TX
    GP20             <-  sensor IRQ  (HIGH while a finger touches the sensor)
    3V3              ->  sensor VCC
    GND              ->  sensor GND

Frames are fixed 26 bytes, little-endian:
    command : 55 AA | SID | DID | CMD(2) | LEN(2) | DATA (16, padded) | CKS(2)
    response: AA 55 | SID | DID | RCM(2) | LEN(2) | RET(2)+DATA (16)  | CKS(2)
    CKS = sum of the first 24 bytes, & 0xFFFF
"""

from machine import Pin, UART
import time

# --- command codes ---------------------------------------------------------
CMD_TEST_CONNECTION = 0x0001
CMD_GET_IMAGE = 0x0020
CMD_FINGER_DETECT = 0x0021
CMD_SLED_CTRL = 0x0024
CMD_STORE_CHAR = 0x0040
CMD_LOAD_CHAR = 0x0041
CMD_DEL_CHAR = 0x0044
CMD_GET_EMPTY_ID = 0x0045
CMD_GET_STATUS = 0x0046
CMD_GET_ENROLL_COUNT = 0x0048
CMD_GENERATE = 0x0060
CMD_MERGE = 0x0061
CMD_SEARCH = 0x0063
CMD_VERIFY = 0x0064
CMD_ENTER_STANDBY = 0x000C

# --- LED ring --------------------------------------------------------------
LED_BREATHING = 1
LED_FAST_BLINK = 2
LED_KEEPS_ON = 3
LED_CLOSE = 4
LED_FADE_IN = 5
LED_FADE_OUT = 6
LED_SLOW_BLINK = 7

LED_GREEN = 1
LED_RED = 2
LED_YELLOW = 3
LED_BLUE = 4
LED_CYAN = 5
LED_MAGENTA = 6
LED_WHITE = 7

DELALL = 0xFF

ERRORS = {
    0x01: "command failed",
    0x10: "1:1 comparison failed",
    0x11: "no matching fingerprint",
    0x12: "no template at this ID",
    0x13: "ID already has a template",
    0x14: "no templates registered",
    0x15: "no free ID",
    0x16: "no damaged template",
    0x17: "invalid template data",
    0x18: "fingerprint already registered",
    0x19: "poor image quality",
    0x1A: "template merge failed",
    0x1B: "not authorized",
    0x1C: "flash error",
    0x1D: "invalid template ID",
    0x22: "invalid parameter",
    0x23: "acquisition timeout",
    0x25: "invalid number of samples to merge",
    0x26: "invalid buffer ID",
    0x28: "no finger detected",
    0x41: "command cancelled",
    0x42: "wrong data length",
    0x43: "wrong checksum",
    0x45: "too many acquisitions",
    0x46: "communication timeout",
}


class FingerPrintError(Exception):
    """args[0] = message, args[1] = sensor error code (or None)."""
    pass


def _code(e):
    return e.args[1] if len(e.args) > 1 else None


class FingerPrintReader:
    CAPACITY = 80          # IDs 1..80
    COLLECT_NUMBER = 3     # samples merged into one template

    def __init__(self, uart_id=0, baudrate=115200, debug=False):
        # pins defined inline
        self.tx = Pin(16)
        self.rx = Pin(17)
        self.irq = Pin(20, Pin.IN, Pin.PULL_DOWN)       # active high
        self.uart = UART(uart_id, baudrate=baudrate, tx=self.tx, rx=self.rx,
                         bits=8, parity=None, stop=1, timeout=50, rxbuf=512)
        self.uart_id = uart_id
        self.baudrate = baudrate
        self.debug = debug
        self.strict_checksum = False
        self.last_error = 0

    # ------------------------------------------------------------------
    # low level
    # ------------------------------------------------------------------
    def _log(self, *args):
        if self.debug:
            print("[fp]", *args)

    @staticmethod
    def _sum(buf):
        return sum(buf) & 0xFFFF

    def _pack(self, cmd, data=b""):
        """Command frames are fixed 26 bytes: 8 header + 16 data (zero
        padded, LEN = real data length) + 2 checksum."""
        n = len(data)
        if n > 16:
            raise ValueError("command data longer than 16 bytes")
        pkt = bytearray(26)
        pkt[0] = 0x55                   # 0xAA55 little-endian
        pkt[1] = 0xAA
        pkt[2] = 0x00                   # SID
        pkt[3] = 0x00                   # DID
        pkt[4] = cmd & 0xFF
        pkt[5] = cmd >> 8
        pkt[6] = n & 0xFF
        pkt[7] = n >> 8
        pkt[8:8 + n] = data
        cks = self._sum(pkt[:24])
        pkt[24] = cks & 0xFF
        pkt[25] = cks >> 8
        return pkt

    def _read_exact(self, n, timeout_ms):
        buf = bytearray()
        end = time.ticks_add(time.ticks_ms(), timeout_ms)
        while len(buf) < n:
            if time.ticks_diff(end, time.ticks_ms()) <= 0:
                return None
            chunk = self.uart.read(n - len(buf))
            if chunk:
                buf.extend(chunk)
            else:
                time.sleep_ms(1)
        return buf

    def _read_packet(self, timeout_ms):
        """Response frames are fixed 26 bytes and start with the bytes AA 55
        (0x55AA little-endian). Return (rcm, ret, data) or None on timeout."""
        end = time.ticks_add(time.ticks_ms(), timeout_ms)
        prev = -1
        while True:                                     # sync on AA 55
            left = time.ticks_diff(end, time.ticks_ms())
            if left <= 0:
                return None
            b = self._read_exact(1, left)
            if b is None:
                return None
            if prev == 0xAA and b[0] == 0x55:
                break
            prev = b[0]
        rest = self._read_exact(24, 1000)               # 22 + 2 checksum
        if rest is None:
            return None
        frame = bytearray([0xAA, 0x55]) + rest
        got = frame[24] | (frame[25] << 8)
        if got != self._sum(frame[:24]):
            self._log("checksum mismatch", hex(got), hex(self._sum(frame[:24])))
            if self.strict_checksum:
                return None
        rcm = frame[4] | (frame[5] << 8)
        length = frame[6] | (frame[7] << 8)             # RET + data
        if length > 16:
            length = 16
        ret = frame[8] | (frame[9] << 8)
        return rcm, ret, bytes(frame[10:8 + length])

    def _command(self, cmd, data=b"", timeout_ms=1500, retries=3):
        """Send a command and return the response data bytes.
        Raises FingerPrintError if the sensor reports an error or is silent."""
        for _ in range(retries):
            while self.uart.any():
                self.uart.read()                        # flush stale bytes
            pkt = self._pack(cmd, data)
            self._log("tx", bytes(pkt).hex())
            self.uart.write(pkt)
            resp = self._read_packet(timeout_ms)
            if resp is None:
                self._log("no response")
                time.sleep_ms(80)                       # module may be waking
                continue
            rcm, ret, payload = resp
            self._log("rx", hex(rcm), hex(ret), payload.hex())
            if ret != 0:
                code = payload[0] if payload else ret
                self.last_error = code
                raise FingerPrintError("error 0x%02X: %s"
                                       % (code, ERRORS.get(code, "unknown")), code)
            self.last_error = 0
            return payload
        raise FingerPrintError("no response from sensor")

    # ------------------------------------------------------------------
    # connection / diagnostics
    # ------------------------------------------------------------------
    def begin(self):
        """True if the sensor answers a connection test."""
        return self.is_connected()

    def is_connected(self):
        try:
            self._command(CMD_TEST_CONNECTION, retries=5)
            return True
        except FingerPrintError:
            return False

    def find_baud(self):
        """Try every baud rate the module supports. On success the UART is
        left at that rate and the rate is returned, otherwise None."""
        for baud in (115200, 9600, 19200, 38400, 57600):
            self.uart.init(baudrate=baud, tx=self.tx, rx=self.rx,
                           bits=8, parity=None, stop=1, timeout=50, rxbuf=512)
            self.baudrate = baud
            if self.is_connected():
                return baud
        self.uart.init(baudrate=115200, tx=self.tx, rx=self.rx,
                       bits=8, parity=None, stop=1, timeout=50, rxbuf=512)
        self.baudrate = 115200
        return None

    def raw_probe(self):
        """Send a connection test and return whatever raw bytes come back."""
        while self.uart.any():
            self.uart.read()
        self.uart.write(self._pack(CMD_TEST_CONNECTION))
        time.sleep_ms(300)
        return self.uart.read()

    # ------------------------------------------------------------------
    # LED / finger detection
    # ------------------------------------------------------------------
    def ctrl_led(self, mode, color=LED_GREEN, blink_count=0):
        """Set the LED ring. Never raises - the LED is cosmetic."""
        for data in (bytes([mode, color, color, blink_count]),
                     bytes([mode, color, blink_count])):
            try:
                self._command(CMD_SLED_CTRL, data, retries=1)
                return True
            except FingerPrintError as e:
                if _code(e) != 0x42:                    # only retry on bad length
                    return False
        return False

    def detect_finger(self):
        try:
            d = self._command(CMD_FINGER_DETECT, retries=1)
            return 1 if d and d[0] == 1 else 0
        except FingerPrintError:
            return 0

    def irq_active(self):
        return self.irq.value() == 1

    # ------------------------------------------------------------------
    # template buffer operations
    # ------------------------------------------------------------------
    def collect(self, timeout=10, ram_number=0):
        """Wait up to `timeout` seconds for a finger, capture the image and
        generate a template into RAM buffer `ram_number` (0..2)."""
        end = time.ticks_add(time.ticks_ms(), int(timeout * 1000))
        while not self.detect_finger():
            if timeout and time.ticks_diff(end, time.ticks_ms()) <= 0:
                raise FingerPrintError("timeout waiting for finger")
            time.sleep_ms(40)
        self._command(CMD_GET_IMAGE, timeout_ms=3000)
        self._command(CMD_GENERATE, bytes([ram_number, 0]), timeout_ms=3000)

    def wait_release(self, timeout=5):
        end = time.ticks_add(time.ticks_ms(), int(timeout * 1000))
        while self.detect_finger():
            if time.ticks_diff(end, time.ticks_ms()) <= 0:
                return False
            time.sleep_ms(50)
        return True

    def generate(self, ram_number):
        self._command(CMD_GENERATE, bytes([ram_number, 0]), timeout_ms=3000)

    def merge(self, count=None):
        """Merge `count` generated templates (buffers 0..count-1)."""
        if count is None:
            count = self.COLLECT_NUMBER
        self._command(CMD_MERGE, bytes([0, 0, count]), timeout_ms=3000)

    def store(self, finger_id):
        """Save the merged template into `finger_id` (1..80)."""
        if not 1 <= finger_id <= self.CAPACITY:
            raise ValueError("finger_id must be 1..%d" % self.CAPACITY)
        last = None
        for data in (bytes([finger_id, 0, 0, 0]), bytes([finger_id, 0, 0])):
            try:
                self._command(CMD_STORE_CHAR, data, timeout_ms=3000)
                return
            except FingerPrintError as e:
                last = e
                if _code(e) != 0x42:                    # only retry on bad length
                    raise
        raise last

    # ------------------------------------------------------------------
    # database
    # ------------------------------------------------------------------
    def get_empty_id(self):
        d = self._command(CMD_GET_EMPTY_ID, bytes([1, 0, self.CAPACITY, 0]))
        return d[0] | (d[1] << 8) if len(d) > 1 else d[0]

    def get_enroll_count(self):
        d = self._command(CMD_GET_ENROLL_COUNT, bytes([1, 0, self.CAPACITY, 0]))
        return d[0] | (d[1] << 8) if len(d) > 1 else d[0]

    def is_registered(self, finger_id):
        d = self._command(CMD_GET_STATUS, bytes([finger_id, 0]))
        return d[0] == 0                                # 0 = registered

    def delete(self, finger_id=DELALL):
        if finger_id == DELALL:
            data = bytes([1, 0, self.CAPACITY, 0])
        else:
            data = bytes([finger_id, 0, finger_id, 0])
        self._command(CMD_DEL_CHAR, data, timeout_ms=3000)

    def standby(self):
        self._command(CMD_ENTER_STANDBY, retries=1)

    # ------------------------------------------------------------------
    # high level
    # ------------------------------------------------------------------
    def enroll(self, finger_id=None, timeout=10, on_step=None):
        """Capture the finger COLLECT_NUMBER times, merge and store it.
        Returns the ID used. `on_step(n)` is called before each sample."""
        if finger_id is None:
            finger_id = self.get_empty_id()
        for i in range(self.COLLECT_NUMBER):
            if on_step:
                on_step(i + 1)
            self.ctrl_led(LED_BREATHING, LED_BLUE, 0)
            self.collect(timeout, i)
            self.ctrl_led(LED_FAST_BLINK, LED_YELLOW, 3)
            self.wait_release()
        self.merge(self.COLLECT_NUMBER)
        self.store(finger_id)
        self.ctrl_led(LED_KEEPS_ON, LED_GREEN, 0)
        time.sleep_ms(800)
        self.ctrl_led(LED_CLOSE, LED_BLUE, 0)
        return finger_id

    def search(self, timeout=10):
        """Wait for a finger and compare it with the whole database.
        Returns the matched ID (1..80), or 0 if there is no match."""
        self.ctrl_led(LED_BREATHING, LED_BLUE, 0)
        try:
            self.collect(timeout, 0)
            d = self._command(CMD_SEARCH, bytes([0, 0, 1, 0, self.CAPACITY, 0]),
                              timeout_ms=3000)
        except FingerPrintError as e:
            if _code(e) in (0x11, 0x14, 0x19, 0x28) or "timeout" in str(e):
                self.ctrl_led(LED_KEEPS_ON, LED_RED, 0)
                time.sleep_ms(800)
                self.ctrl_led(LED_CLOSE, LED_BLUE, 0)
                return 0
            self.ctrl_led(LED_CLOSE, LED_BLUE, 0)
            raise
        fid = d[0] | (d[1] << 8) if len(d) > 1 else d[0]
        self.ctrl_led(LED_KEEPS_ON, LED_GREEN, 0)
        time.sleep_ms(800)
        self.ctrl_led(LED_CLOSE, LED_BLUE, 0)
        return fid

    def verify(self, finger_id, timeout=10):
        """1:1 check of the touching finger against `finger_id`. True/False."""
        try:
            self.collect(timeout, 0)
            self._command(CMD_VERIFY, bytes([finger_id, 0, 0, 0]), timeout_ms=3000)
            return True
        except FingerPrintError as e:
            if _code(e) in (0x10, 0x12, 0x19, 0x28) or "timeout" in str(e):
                return False
            raise
