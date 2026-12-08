'''
c 2023-04-18
m 2023-04-23
'''
from framebuf import FrameBuffer, GS2_HMSB
from machine import Pin, SPI
from micropython import const
from time import sleep_ms


# screen dimensions
EPD_WIDTH              = const(400)
EPD_HEIGHT             = const(300)
EPD_WIDTH_BYTES        = const(EPD_WIDTH >> 2)  # 4 two-bit pixels per byte
EPD_TOTAL_BYTES        = const(EPD_HEIGHT * EPD_WIDTH_BYTES)
# bit masks for pulling pixel color data from bytes
MASKS                  = const((0b1100_0000, 0b0011_0000, 0b0000_1100, 0b0000_0011))
# commands                            datasheet ref #
PANEL_SETTING          = const(0x00)  # 1
POWER_SETTING          = const(0x01)  # 2
POWER_ON               = const(0x04)  # 5
BOOSTER_SOFT_START     = const(0x06)  # 7
DEEP_SLEEP             = const(0x07)  # 8
DISPLAY_TRANSMISSION_1 = const(0x10)  # 9
DISPLAY_TRANSMISSION_2 = const(0x13)  # unknown
DISPLAY_REFRESH        = const(0x12)  # 11
LUT_VCOM               = const(0x20)  # 12
LUT_WW_1               = const(0x21)  # 13
LUT_BW                 = const(0x22)  # 14
LUT_WB                 = const(0x23)  # 15
LUT_BB                 = const(0x24)  # 16
LUT_WW_2               = const(0x25)  # unknown
PLL_CONTROL            = const(0x30)  # 17
VCOM_DATA_INTERVAL     = const(0x50)  # 22
RESOLUTION_SETTING     = const(0x61)  # 25
GET_STATUS             = const(0x71)  # 27
VCOM_DC_SETTING        = const(0x82)  # 30


class EPD_4in2(FrameBuffer):
    # pixel colors (two-bit grayscale)
    BLACK = const(0x00)
    DGRAY = const(0xAA)
    LGRAY = const(0x55)
    WHITE = const(0xFF)
    # screen orientation
    ORIENT_LABEL_RIGHT = const(0)
    ORIENT_LABEL_UP    = const(1)
    ORIENT_LABEL_LEFT  = const(2)
    ORIENT_LABEL_DOWN  = const(3)

    def __init__(self, spi_bus: int, busy: int, rst: int, dc: int, cs: int, clk: int, din: int, orientation: int = ORIENT_LABEL_RIGHT):
        self.spi = SPI(spi_bus, sck=Pin(clk), mosi=Pin(din))
        self.spi.init(baudrate=4_000_000)

        self.busy_pin = Pin(busy, Pin.IN, Pin.PULL_UP)
        self.rst_pin  = Pin(rst, Pin.OUT)
        self.dc_pin   = Pin(dc, Pin.OUT)
        self.cs_pin   = Pin(cs, Pin.OUT)

        self.width  = EPD_WIDTH
        self.height = EPD_HEIGHT
        if orientation not in range(4):
            raise ValueError(f'bad orientation: {orientation}')
        self.orientation = orientation
        if orientation in (self.ORIENT_LABEL_UP, self.ORIENT_LABEL_DOWN):
            self._swap_dimensions()
        self.rotated = False

        self.buffer = bytearray(EPD_TOTAL_BYTES)
        super().__init__(self.buffer, self.width, self.height, GS2_HMSB)
        self._reset()
        self._init_commands()
        self._flush()
        # self.clear_buffer()
        self.fill(self.WHITE)
        sleep_ms(500)

    def clear_buffer(self) -> None:
        self.buffer = bytearray(self.WHITE for _ in range(EPD_TOTAL_BYTES))
        # self.buffer = bytearray(EPD_TOTAL_BYTES)
        # self._swap_dimensions()
        # self.fill(self.WHITE)
        # self._swap_dimensions()
        # self.fill(0)

    def clear_screen(self) -> None:
        print('clearing...')
        self.clear_buffer()
        self.show(False)

    def _command(self, cmd) -> None:
        self.dc_pin.low()
        self.cs_pin.low()
        self.spi.write(bytearray([cmd]))
        self.cs_pin.high()

    def _data(self, data) -> None:
        if type(data) is not list:
            data = [data]
        self.dc_pin.high()
        self.cs_pin.low()
        self.spi.write(bytearray(data))
        self.cs_pin.high()

    def _flush(self) -> None:
        def send() -> None:
            for _ in range(wide):
                self._data((self.WHITE) * self.height)

        print('flushing...')
        wide, mod = divmod(self.width, 8)
        if mod:
            wide += 1

        self._command(DISPLAY_TRANSMISSION_1)
        send()
        self._command(DISPLAY_TRANSMISSION_2)
        send()
        self._command(DISPLAY_REFRESH)
        sleep_ms(10)
        self._on()

    def _init_commands(self) -> None:
        self._command(POWER_SETTING)
        self._data(0x03)  # internal DC/DC for generating VGH/VGL
        self._data(0x00)  # VCOMH = VDH + VCOM_DC
                          # VCOML = VDL - VCOM_DC
                          # VGH   = +16V
                          # VGL   = -16V
        self._data(0x2B)  # VDH   = +11V
        self._data(0x2B)  # VDL   = -11V
        self._data(0x13)  # VDHR  = +6.2V
        self._command(BOOSTER_SOFT_START)
        self._data(0x17)  # BT_PHA -> start 10ms, strength 3, off 6.58us
        self._data(0x17)  # BT_PHB -> start 10ms, strength 3, off 6.58us
        self._data(0x17)  # BT_PHC ->             strength 3, off 6.58us
        self._command(POWER_ON)
        self._wait_until_idle()
        self._command(PANEL_SETTING)
        self._data(0x3F)  # 400x300, source S0-399, gate G0-299
                          # LUT from register
                          # B/W pixel
                          # scan gates up
                          # shift right
                          # booster on
                          # no reset
        self._command(PLL_CONTROL)
        self._data(0x3C)  # 50Hz
        self._command(RESOLUTION_SETTING)
        self._data(0x01)  # horizontal 400px (0x0190)
        self._data(0x90)
        self._data(0x01)  # vertical   300px (0x012C)
        self._data(0x2C)
        self._command(VCOM_DC_SETTING)
        self._data(0x12)  # -1V
        self._command(VCOM_DATA_INTERVAL)
        self._data(0x97)  # 10 hsync

    def _lut(self) -> None:
        lut_1 = [0x40, 0x0A, 0x00, 0x00, 0x00, 0x01]
        lut_2 = [0x90, 0x14, 0x14, 0x00, 0x00, 0x01]
        lut_3 = [0x00, 0x14, 0x0A, 0x00, 0x00, 0x01]
        lut_4 = [0x00] * 18
        self._command(LUT_VCOM)
        self._data([0x00, 0x0A, 0x00, 0x00, 0x00, 0x01,
                    0x60, 0x14, 0x14, 0x00, 0x00, 0x01,
                    0x00, 0x14, 0x00, 0x00, 0x00, 0x01,
                    0x00, 0x13, 0x0A, 0x01, 0x00, 0x01] + lut_4)
        self._command(LUT_WW_1)
        self._data(ww := lut_1 + lut_2 + [
            0x10, 0x14, 0x0A, 0x00, 0x00, 0x01,
            0xA0, 0x13, 0x01, 0x00, 0x00, 0x01] + lut_4)
        self._command(LUT_BW)
        self._data(lut_1 + lut_2 + lut_3 + [0x99, 0x0C, 0x01, 0x03, 0x04, 0x01] + lut_4)
        self._command(LUT_WB)
        self._data(lut_1 + lut_2 + lut_3 + [0x99, 0x0B, 0x04, 0x04, 0x01, 0x01] + lut_4)
        self._command(LUT_BB)
        self._data([0x80, 0x0A, 0x00, 0x00, 0x00, 0x01] + lut_2 + [
                    0x20, 0x14, 0x0A, 0x00, 0x00, 0x01,
                    0x50, 0x13, 0x01, 0x00, 0x00, 0x01] + lut_4)
        self._command(LUT_WW_2)
        self._data(ww)

    def _on(self) -> None:
        self._command(DISPLAY_REFRESH)
        sleep_ms(100)
        self._wait_until_idle()
        sleep_ms(500)

    def _reset(self) -> None:
        def on() -> None:
            self.rst_pin.high()
            sleep_ms(20)

        def off() -> None:
            self.rst_pin.low()
            sleep_ms(2)

        print('resetting...')
        on()
        off()
        on()
        off()
        on()
        off()
        on()

    def _rotate_90_clockwise(self) -> None:
        print('rotating 90...')
        width_bytes = self.width >> 2
        output = bytearray(self.WHITE for _ in range(EPD_TOTAL_BYTES))
        x_in, y_in = 0, 0

        for i, byte_in in enumerate(self.buffer):
            if i and not i % width_bytes:
                x_in = 0
                y_in += 1
            x_out = self.height - y_in - 1
            for j in range(4):
                y_out = x_in - (j << 1) + 3
                x_in += 1
                px_index_out = self.height * y_out + x_out
                byte_index_out, px_byte_pos_out = divmod(px_index_out, 4)
                px_byte_pos_out = 3 - px_byte_pos_out
                px_8_bit_in = byte_in & MASKS[j]
                px_2_bit = px_8_bit_in >> ((3 - j) << 1)
                px_8_bit_out = px_2_bit << 6 - (px_byte_pos_out << 1)
                masked_byte_out = output[byte_index_out] ^ MASKS[px_byte_pos_out]
                output[byte_index_out] = masked_byte_out | px_8_bit_out

        self.buffer = output
        # self._swap_dimensions()

    def _rotate_180(self) -> None:
        print('rotating 180...')
        output = bytearray(EPD_TOTAL_BYTES)

        for i, byte_in in enumerate(self.buffer):
            for j in range(4):
                px_byte_pos_out = 3 - j << 1
                px_8_bit_in = byte_in & MASKS[j]
                px_2_bit = px_8_bit_in >> px_byte_pos_out
                px_8_bit_out = px_2_bit << 6 - px_byte_pos_out
                output[EPD_TOTAL_BYTES - i - 1] |= px_8_bit_out

        self.buffer = output

    def show(self, rotate: bool = True) -> None:
        # if not self.rotated:
        #     self.rotated = True
        if rotate:
            if self.orientation > 1:
                self._rotate_180()
            if self.orientation % 2:
                self._rotate_90_clockwise()

        print('displaying...')
        self._command(DISPLAY_TRANSMISSION_1)
        for i in range(15000):
            tmp_2 = 0
            for j in range(2):
                tmp_1 = self.buffer[(i << 1) + j]
                for k in range(2):
                    tmp_2 |= 0b00 if (tmp_1 & 0b11) in (0b00, 0b10) else 0b01
                    tmp_2 <<= 1
                    tmp_1 >>= 2
                    tmp_2 |= 0b00 if (tmp_1 & 0b11) in (0b00, 0b10) else 0b01
                    if ((not j) | (not k)):
                        tmp_2 <<= 1
                    tmp_1 >>= 2
            self._data(tmp_2)

        self._command(DISPLAY_TRANSMISSION_2)
        for i in range(15000):
            tmp_2 = 0
            for j in range(2):
                tmp_1 = self.buffer[(i << 1) + j]
                for k in range(2):
                    tmp_2 |= 0b01 if (tmp_1 & 0b11) in (0b10, 0b11) else 0b00
                    tmp_2 <<= 1
                    tmp_1 >>= 2
                    tmp_2 |= 0b01 if (tmp_1 & 0b11) in (0b10, 0b11) else 0b00
                    if ((not j) | (not k)):
                        tmp_2 <<= 1
                    tmp_1 >>= 2
            self._data(tmp_2)

        self._lut()
        self._on()

        # if self.orientation in (self.ORIENT_LABEL_UP, self.ORIENT_LABEL_DOWN):
        #     self._swap_dimensions()

    def sleep(self) -> None:
        print('sleeping...')
        self._command(DEEP_SLEEP)
        self._data(0xA5)  # check code

    def _swap_dimensions(self) -> None:
        tmp = self.width
        self.width = self.height
        self.height = tmp

    def _wait_until_idle(self) -> None:
        print('busy...', end='')
        while not self.busy_pin.value():
            self._command(GET_STATUS)
            sleep_ms(100)
        print('idle')


if __name__ == '__main__':
    spi_bus = 0
    busy    = 12
    rst     = 11
    dc      = 10
    cs      = 5
    clk     = 6
    din     = 7

    d = EPD_4in2(spi_bus, busy, rst, dc, cs, clk, din)

    try:
        d.text('Waveshare', 5, 10, d.BLACK)
        d.text('Pico_ePaper-4.2', 5, 40, d.BLACK)
        d.text('Raspberry Pi Pico', 5, 70, d.BLACK)
        d.text('Very cool display', 5, 100, d.BLACK)

        # d.rect(10, 180, 50, 80, d.BLACK)
        # d.fill_rect(70, 180, 50, 80, d.LGRAY)
        # d.rect(70, 180, 50, 80, d.BLACK)
        # d.fill_rect(130, 180, 50, 80, d.DGRAY)
        # d.rect(130, 180, 50, 80, d.BLACK)
        # d.fill_rect(190, 180, 50, 80, d.BLACK)

        # d.fill_rect(170, 10, 250, 30, d.BLACK)
        # d.text('white with black background', 175, 21, d.WHITE)
        # d.fill_rect(170, 40, 250, 30, d.DGRAY)
        # d.text('lgray with dgray background', 175, 51, d.LGRAY)
        # d.fill_rect(170, 70, 250, 30, d.LGRAY)
        # d.text('dgray with lgray background', 175, 81, d.DGRAY)
        # d.text('black with white background', 175, 111, d.BLACK)

        # d.fill_rect(10, 325, 200, 50, d.LGRAY)

        # d.show()

        # print('waiting...')
        # sleep_ms(5000)
        # d.clear_buffer()
        # d.fill(d.WHITE)
        # sleep_ms(5000)
        # d.rect(10, 180, 50, 80, d.BLACK)
        # d.fill_rect(70, 180, 50, 80, d.LGRAY)
        # d.rect(70, 180, 50, 80, d.BLACK)
        # d.fill_rect(130, 180, 50, 80, d.DGRAY)
        # d.rect(130, 180, 50, 80, d.BLACK)
        # d.fill_rect(190, 180, 50, 80, d.BLACK)

        # d.show(False)
        # d.clear_screen()
        
        # palette = FrameBuffer(bytearray([0b0001_1011]), 4, 1, GS2_HMSB)
        fbc = FrameBuffer(bytearray([0b0001_0100, 0b0001_0100, 0b0001_0100]), 4, 3, GS2_HMSB)
        d.blit(fbc, 300, 200, 2)
        d.show()

    except KeyboardInterrupt:
        pass
    finally:
        d.sleep()
