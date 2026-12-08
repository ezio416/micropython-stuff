'''
c 2023-04-18
m 2023-04-21
'''
from framebuf import FrameBuffer, GS2_HMSB
from machine import Pin, SPI
from micropython import const
from time import sleep_ms


# module screen dimensions
EPD_WIDTH         = const(400)
EPD_WIDTH_BYTES   = EPD_WIDTH // 4
EPD_HEIGHT        = const(300)

# portrait orientation, not yet working
CANVAS_WIDTH  = EPD_HEIGHT
CANVAS_HEIGHT = EPD_WIDTH

# commands                                datasheet ref #
PANEL_SETTING              = const(0x00)  # 1
POWER_SETTING              = const(0x01)  # 2
POWER_ON                   = const(0x04)  # 5
BOOSTER_SOFT_START         = const(0x06)  # 7
DEEP_SLEEP                 = const(0x07)  # 8
DISPLAY_TRANSMISSION_1     = const(0x10)  # 9
DISPLAY_TRANSMISSION_2     = const(0x13)  # unknown
DISPLAY_REFRESH            = const(0x12)  # 11
LUT_VCOM                   = const(0x20)  # 12
LUT_WW_1                   = const(0x21)  # 13
LUT_BW                     = const(0x22)  # 14
LUT_WB                     = const(0x23)  # 15
LUT_BB                     = const(0x24)  # 16
LUT_WW_2                   = const(0x25)  # unknown
PLL_CONTROL                = const(0x30)  # 17
VCOM_DATA_INTERVAL_SETTING = const(0x50)  # 22
RESOLUTION_SETTING         = const(0x61)  # 25
GET_STATUS                 = const(0x71)  # 27
VCOM_DC_SETTING            = const(0x82)  # 30


class EPD_4in2(FrameBuffer):
    def __init__(self, busy: int, rst: int, dc: int, cs: int):
        self.busy_pin = Pin(busy, Pin.IN, Pin.PULL_UP)
        self.rst_pin = Pin(rst, Pin.OUT)
        self.dc_pin = Pin(dc, Pin.OUT)
        self.cs_pin = Pin(cs, Pin.OUT)

        self.width = EPD_WIDTH
        self.height = EPD_HEIGHT
        # self.width = CANVAS_WIDTH
        # self.height = CANVAS_HEIGHT

        self.spi = SPI(1)
        self.spi.init(baudrate=4_000_000)

        self._buffer = bytearray(EPD_HEIGHT * EPD_WIDTH_BYTES)
        super().__init__(self._buffer, self.width, self.height, GS2_HMSB)

        self.BLACK = const(0x00)
        self.DGRAY = const(0xAA)
        self.LGRAY = const(0x55)
        self.WHITE = const(0xFF)

        self._init()
        self.clear()
        sleep_ms(500)

    def clear(self) -> None:
        def send() -> None:
            for _ in range(wide):
                self._data([self.WHITE] * self.height)

        if (self.width % 8 == 0):
            wide = self.width // 8
        else:
            wide = self.width // 8 + 1

        print('clearing')
        self._command(DISPLAY_TRANSMISSION_1)
        send()
        self._command(DISPLAY_TRANSMISSION_2)
        send()
        self._command(DISPLAY_REFRESH)
        sleep_ms(10)
        self._on()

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

    def _init(self) -> None:
        self.reset()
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
        self.wait_until_idle()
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
        self._command(VCOM_DATA_INTERVAL_SETTING)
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
        self.wait_until_idle()
        sleep_ms(500)

    def print_buffer_mostly_white(self, buf = None) -> None:
        if buf is None:
            buf = self._buffer
        _255 = 0
        for i in buf:
            if i == 255:
                _255 += 1
            else:
                if _255:
                    print(f'0xFF({_255})', end=' ')
                    _255 = 0
                print(hex(i), end=' ')
        if _255:
            print(f'0xFF({_255})', end=' ')
        print()

    def reset(self) -> None:
        def on() -> None:
            self.rst_pin.high()
            sleep_ms(20)

        def off() -> None:
            self.rst_pin.low()
            sleep_ms(2)

        print('resetting')
        on()
        off()
        on()
        off()
        on()
        off()
        on()

    def rotate90cw(self) -> None:
        # area = self.height * self.width
        width_bytes = self.width // 4
        output = bytearray(0xFF for _ in range(self.height * width_bytes))
        x_in = 0
        y_in = 0

        # print('pre-rotate')
        # self.print_buffer_mostly_white()
        for i, byte in enumerate(self._buffer):
            # print(i, end=' ')
            if i and not i % width_bytes:
                x_in = 0
                y_in += 1
            x_out = self.height - y_in - 1
            for j in range(4):
                # print(j, end=' ')
                # new_px_index = grid_index(area, self.height, x_out, x_in)
                new_px_index = (self.height * x_in) + x_out
                # print('post-grid', end=' ')
                new_byte_index, new_px_pos_in_byte = divmod(new_px_index, 4)
                masked_byte_in = byte & pixel_mask(j)
                px_raw = masked_byte_in >> (2 * (3 - j))
                px_for_new_pos = px_raw << 6 - (2 * new_px_pos_in_byte)
                masked_byte_out = output[new_byte_index] ^ pixel_mask(new_px_pos_in_byte)
                tmp = masked_byte_out | px_for_new_pos
                # print(bin(masked_byte_out), bin(px_for_new_pos), bin(tmp))
                output[new_byte_index] = tmp
                x_in += 1
            # print()

        self._buffer = output
        # print('post-rotate')
        # self.print_buffer_mostly_white(output)
        tmp = self.width
        self.width = self.height
        self.height = tmp

    def show(self) -> None:
        print('displaying')
        self._command(DISPLAY_TRANSMISSION_1)
        for i in range(15000):
            tmp_2 = 0
            for j in range(2):
                tmp_1 = self._buffer[i * 2 + j]
                for k in range(2):
                    tmp_2 |= 0x00 if (tmp_1 & 0x03) in (0x00, 0x02) else 0x01
                    tmp_2 <<= 1
                    tmp_1 >>= 2
                    tmp_2 |= 0x00 if (tmp_1 & 0x03) in (0x00, 0x02) else 0x01
                    if ((not j) | (not k)):
                        tmp_2 <<= 1
                    tmp_1 >>= 2
            self._data(tmp_2)

        self._command(DISPLAY_TRANSMISSION_2)
        for i in range(15000):
            tmp_2 = 0
            for j in range(2):
                tmp_1 = self._buffer[i * 2 + j]
                for k in range(2):
                    tmp_2 |= 0x01 if (tmp_1 & 0x03) in (0x02, 0x03) else 0x00
                    tmp_2 <<= 1
                    tmp_1 >>= 2
                    tmp_2 |= 0x01 if (tmp_1 & 0x03) in (0x02, 0x03) else 0x00
                    if ((not j) | (not k)):
                        tmp_2 <<= 1
                    tmp_1 >>= 2
            self._data(tmp_2)

        self._lut()
        self._on()

    def sleep(self) -> None:
        print('sleeping')
        self._command(DEEP_SLEEP)
        self._data(0xA5)  # check code

    def wait_until_idle(self) -> None:
        print('busy', end=' ')
        while not self.busy_pin.value():
            self._command(GET_STATUS)
            sleep_ms(100)
        print('idle')


def grid_index(array_length: int, width: int, x: int, y: int) -> int:
    '''
      x---->     x, y start at 0, 0
    y  0 1 2
    |  3 4 5
    V  6 7 8
    '''
    col = 0
    row = 0
    for i in range(array_length):
        if i > 1 and not i % width:
            row += 1
        if row < y:
            continue
        if col < x:
            col += 1
            continue
        return i
    return 0

def pixel_mask(px_pos_in_byte: int) -> int:
    if px_pos_in_byte == 0:
        return 0b1100_0000
    if px_pos_in_byte == 1:
        return 0b0011_0000
    if px_pos_in_byte == 2:
        return 0b0000_1100
    return 0b0000_0011


if __name__ == '__main__':
    BUSY_PIN = 13
    RST_PIN  = 12
    DC_PIN   = 8
    CS_PIN   = 9

    d = EPD_4in2(BUSY_PIN, RST_PIN, DC_PIN, CS_PIN)
    d.fill(d.WHITE)
    # d.hline(0, 1, 9, d.BLACK)
    # d.show()

    d.text('Waveshare', 5, 10, d.BLACK)
    d.text('Pico_ePaper-4.2', 5, 40, d.BLACK)
    d.text('Raspberry Pi Pico', 5, 70, d.BLACK)
    d.text('Very cool display', 5, 100, d.BLACK)
    d.show()

    d.rect(10, 180, 50, 80, d.BLACK)
    d.fill_rect(70, 180, 50, 80, d.LGRAY)
    d.rect(70, 180, 50, 80, d.BLACK)
    d.fill_rect(130, 180, 50, 80, d.DGRAY)
    d.rect(130, 180, 50, 80, d.BLACK)
    d.fill_rect(190, 180, 50, 80, d.BLACK)
    d.show()

    d.fill_rect(170, 10, 250, 30, d.BLACK)
    d.text('white with black background', 175, 21, d.WHITE)
    d.fill_rect(170, 40, 250, 30, d.DGRAY)
    d.text('lgray with dgray background', 175, 51, d.LGRAY)
    d.fill_rect(170, 70, 250, 30, d.LGRAY)
    d.text('dgray with lgray background', 175, 81, d.DGRAY)
    d.text('black with white background', 175, 111, d.BLACK)
    d.rotate90cw()
    d.rotate90cw()
    d.show()

    # d.clear()
    # d.reset()

    d.sleep()
