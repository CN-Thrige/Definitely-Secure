import time
from machine import Pin, SPI, PWM
import framebuf #micropython library to drawlines


class Display:
 
    def __init__(self):
        #Configure the GPIO pins and SPI
        self.cs = Pin(9, Pin.OUT, value=1) #9 
        self.dc = Pin(8, Pin.OUT, value=0)
        self.rst = Pin(12, Pin.OUT, value=1)

        self.backlight = PWM(Pin(13))
        self.backlight.freq(1000)
        self.backlight.duty_u16(0)

        self.spi = SPI(
            1,
            baudrate=10_000_000,
            polarity=0,
            phase=0,
            sck=Pin(10),
            mosi=Pin(11),
            miso=None
        )
        #Reset and initialize the display
        time.sleep_ms(100)

        self.rst.value(0)
        time.sleep_ms(100)

        self.rst.value(1)
        time.sleep_ms(100)

        self._initialize_panel()
        self.set_backlight(0.7)

    def command(self, command, data=None):
        self.cs.value(0)

        try:
            self.dc.value(0)
            self.spi.write(bytes((command,)))

            if data is not None:
                self.dc.value(1)
                self.spi.write(data)

        finally: #finally always runs, whether the code succeeds or an error occurs
            self.cs.value(1)

    def _initialize_panel(self):

        #initialization commands
        commands = [
        (0x36, b"\x70"),
        (0x3A, b"\x05"),
        (0xB1, b"\x01\x2c\x2d"),
        (0xB2, b"\x01\x2c\x2d"),
        (0xB3, b"\x01\x2c\x2d\x01\x2c\x2d"),
        (0xB4, b"\x07"),
        (0xC0, b"\xa2\x02\x84"),
        (0xC1, b"\xc5"),
        (0xC2, b"\x0a\x00"),
        (0xC3, b"\x8a\x2a"),
        (0xC4, b"\x8a\xee"),
        (0xC5, b"\x0e"),
        (0xE0, b"\x0f\x1a\x0f\x18\x2f\x28\x20\x22"b"\x1f\x1b\x23\x37\x00\x07\x02\x10"),
        (0xE1, b"\x0f\x1b\x0f\x17\x33\x2c\x29\x2e"b"\x30\x30\x39\x3f\x00\x07\x03\x10"),
        (0xF0, b"\x01"),
        (0xF6, b"\x00"),
        ]

        #Send the commands to the display
        for command, data in commands:
            self.command(command, data)
        
        #final initialization sequence
        self.command(0x11)
        time.sleep_ms(120)

        self.command(0x29)
        time.sleep_ms(120)

    def set_backlight(self, brightness): #PWM
        brightness = max(0.0, min(1.0, brightness))
        self.backlight.duty_u16(int(65535 * brightness))

    def fill(self, color): # only for testing purposes !!
        self.cs.value(0)

        try:
            self.dc.value(0)
            self.spi.write(b"\x2A")
            self.dc.value(1)
            self.spi.write(b"\x00\x00\x00\x9F")

            self.dc.value(0)
            self.spi.write(b"\x2B")
            self.dc.value(1)
            self.spi.write(b"\x00\x00\x00\x7F")

            self.dc.value(0)
            self.spi.write(b"\x2C")

            self.dc.value(1)

            line = color.to_bytes(2, "big") * 160

            for _ in range(128):
                self.spi.write(line)

        finally:
            self.cs.value(1)

    def show_image(self, data):
        self.cs.value(0)

        try:
            self.dc.value(0)
            self.spi.write(b"\x2c")
            self.dc.value(1)
            self.spi.write(data)
        finally:
            self.cs.value(1)

    def _draw_line(self, x, y, text):
        raw = bytearray(160 * 8 * 2)
        buf = framebuf.FrameBuffer(raw, 160, 8, framebuf.RGB565)
        buf.text(text, x, 0, 0xFFFF)
        self.command(0x2A, b"\x00\x00\x00\x9F")
        self.command(0x2B, y.to_bytes(2, "big") + (y + 7).to_bytes(2, "big"))
        self.command(0x2C, raw)

    def show_text(self, lines, selected=None):
        self.fill(0x0000)
        for i, line in enumerate(lines):
            prefix = "> " if i == selected else "  "
            self._draw_line(0, i * 12, prefix + str(line))

    def show_menu(self, menu_items, selected=0):

        self.fill(0x0000)

        for i, item in enumerate(menu_items):
            prefix = "> " if i == selected else "  "

            label = str(item)[:16]

            full_text = prefix + label

            x = 5
            y = 28 + i * 24

            self._draw_line(x, y, full_text)