'''
c 2023-04-18
m 2023-04-19
'''
from framebuf import FrameBuffer, GS2_HMSB
from machine import Pin, SPI
from time import sleep_ms


class EPD_4in2:
    def __init__(self, busy: int, rst: int, dc: int, cs: int):
        self.busy_pin = Pin(busy, Pin.IN, Pin.PULL_UP)
        self.rst_pin = Pin(rst, Pin.OUT)
        self.dc_pin = Pin(dc, Pin.OUT)
        self.cs_pin = Pin(cs, Pin.OUT)

        self.width = 400
        self.height = 300

        self.spi = SPI(1)
        self.spi.init(baudrate=4_000_000)

        self._buf = bytearray(self.height * self.width // 4)
        self.buffer = FrameBuffer(self._buf, self.width, self.height, GS2_HMSB)

        self.BLACK = 0x00
        self.DGRAY = 0xAA
        self.LGRAY = 0x55
        self.WHITE = 0xFF

        self.init()
        self.clear()
        sleep_ms(500)

    def clear(self) -> None:
        def send() -> None:
            for _ in range(0, wide):
                self._send_data_1([0xFF] * self.height)

        if (self.width % 8 == 0):
            wide = self.width // 8
        else:
            wide = self.width // 8 + 1

        self._send_command(0x10)
        send()
        self._send_command(0x13)
        send()
        self._send_command(0x12)
        sleep_ms(10)
        self._on()

    def display(self) -> None:
        self._send_command(0x10)
        for i in range(0, 15000):
            temp3 = 0
            for j in range(0, 2):
                temp1 = self._buf[i * 2 + j]
                for k in range(0, 2):
                    temp2 = temp1 & 0x03
                    if (temp2 == 0x03):
                        temp3 |= 0x01  # white
                    elif (temp2 == 0x00):
                        temp3 |= 0x00  # black
                    elif (temp2 == 0x02):
                        temp3 |= 0x00  # gray1
                    else:
                        temp3 |= 0x01  # gray2
                    temp3 <<= 1
                    temp1 >>= 2
                    temp2 = temp1 & 0x03
                    if (temp2 == 0x03):
                        temp3 |= 0x01  # white
                    elif (temp2 == 0x00):
                        temp3 |= 0x00  # black
                    elif (temp2 == 0x02):
                        temp3 |= 0x00  # gray1
                    else:
                        temp3 |= 0x01  # gray2
                    if ((j != 1) | (k != 1)):
                        temp3 <<= 1
                    temp1 >>= 2
            self._send_data(temp3)

        self._send_command(0x13)
        for i in range(0, 15000):
            temp3 = 0
            for j in range(0, 2):
                temp1 = self._buf[i * 2 + j]
                for k in range(0, 2):
                    temp2 = temp1 & 0x03
                    if (temp2 == 0x03):
                        temp3 |= 0x01  # white
                    elif (temp2 == 0x00):
                        temp3 |= 0x00  # black
                    elif (temp2 == 0x02):
                        temp3 |= 0x01  # gray1
                    else:
                        temp3 |= 0x00  # gray2
                    temp3 <<= 1
                    temp1 >>= 2
                    temp2 = temp1&0x03
                    if (temp2 == 0x03):
                        temp3 |= 0x01  # white
                    elif (temp2 == 0x00):
                        temp3 |= 0x00  # black
                    elif (temp2 == 0x02):
                        temp3 |= 0x01  # gray1
                    else:
                        temp3 |= 0x00  # gray2
                    if ((j != 1) | (k != 1)):
                        temp3 <<= 1
                    temp1 >>= 2
            self._send_data(temp3)

        self._set_lut()
        self._on()

    def init(self) -> None:
        self.reset()
        self._send_command(0x01)  # power setting
        self._send_data(0x03)
        self._send_data(0x00)     # VGH = 20V, VGL = -20V
        self._send_data(0x2b)     # VDH = 15V
        self._send_data(0x2b)     # VDL = -15V
        self._send_data(0x13)

        self._send_command(0x06)  # booster soft start
        self._send_data(0x17)     # A
        self._send_data(0x17)     # B
        self._send_data(0x17)     # C

        self._send_command(0x04)
        self.read_busy()

        self._send_command(0x00)  # panel setting
        self._send_data(0x3f)     # KW-3f   KWR-2F   BWROTP 0f   BWOTP 1f

        self._send_command(0x30)  # PLL setting
        self._send_data(0x3c)     # 100hz

        self._send_command(0x61)  # resolution setting
        self._send_data(0x01)     # 400
        self._send_data(0x90)
        self._send_data(0x01)     # 300
        self._send_data(0x2c)

        self._send_command(0x82)  # vcom_DC setting
        self._send_data(0x12)

        self._send_command(0X50)  # vcom and data internal setting
        self._send_data(0x97)

    def _on(self) -> None:
        self._send_command(0x12)
        sleep_ms(100)
        self.read_busy()
        sleep_ms(500)

    def read_busy(self) -> None:
        print('busy')
        while not self.busy_pin.value():  # LOW: idle, HIGH: busy
            self._send_command(0x71)
            sleep_ms(100)
        print('busy release')

    def reset(self) -> None:
        def on() -> None:
            self.rst_pin.value(1)
            sleep_ms(20)
        def off() -> None:
            self.rst_pin.value(0)
            sleep_ms(2)
        on()
        off()
        on()
        off()
        on()
        off()
        on()

    def _send_command(self, cmd) -> None:
        self.dc_pin.value(0)
        self.cs_pin.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs_pin.value(1)

    def _send_data(self, data) -> None:
        self.dc_pin.value(1)
        self.cs_pin.value(0)
        self.spi.write(bytearray([data]))
        self.cs_pin.value(1)

    def _send_data_1(self, data) -> None:
        self.dc_pin.value(1)
        self.cs_pin.value(0)
        self.spi.write(bytearray(data))
        self.cs_pin.value(1)

    def _set_lut(self) -> None:
        self._send_command(0x20)
        self._send_data_1([0x00, 0x0A, 0x00, 0x00, 0x00, 0x01,  # lut_vcom
                           0x60, 0x14, 0x14, 0x00, 0x00, 0x01,
                           0x00, 0x14, 0x00, 0x00, 0x00, 0x01,
                           0x00, 0x13, 0x0A, 0x01, 0x00, 0x01] + [0x00] * 18)
        self._send_command(0x21)
        self._send_data_1(lut_ww := [0x40, 0x0A, 0x00, 0x00, 0x00, 0x01,
                                     0x90, 0x14, 0x14, 0x00, 0x00, 0x01,
                                     0x10, 0x14, 0x0A, 0x00, 0x00, 0x01,
                                     0xA0, 0x13, 0x01, 0x00, 0x00, 0x01] + [0x00] * 18)
        self._send_command(0x22)
        self._send_data_1([0x40, 0x0A, 0x00, 0x00, 0x00, 0x01,  # lut_bw
                           0x90, 0x14, 0x14, 0x00, 0x00, 0x01,
                           0x00, 0x14, 0x0A, 0x00, 0x00, 0x01,
                           0x99, 0x0C, 0x01, 0x03, 0x04, 0x01] + [0x00] * 18)
        self._send_command(0x23)
        self._send_data_1([0x40, 0x0A, 0x00, 0x00, 0x00, 0x01,  # lut_wb
                           0x90, 0x14, 0x14, 0x00, 0x00, 0x01,
                           0x00, 0x14, 0x0A, 0x00, 0x00, 0x01,
                           0x99, 0x0B, 0x04, 0x04, 0x01, 0x01] + [0x00] * 18)
        self._send_command(0x24)
        self._send_data_1([0x80, 0x0A, 0x00, 0x00, 0x00, 0x01,  # lut_bb
                           0x90, 0x14, 0x14, 0x00, 0x00, 0x01,
                           0x20, 0x14, 0x0A, 0x00, 0x00, 0x01,
                           0x50, 0x13, 0x01, 0x00, 0x00, 0x01] + [0x00] * 18)
        self._send_command(0x25)
        self._send_data_1(lut_ww)

    def sleep(self):
        self._send_command(0x07)  # deep sleep
        self._send_data(0xA5)


if __name__ == '__main__':
    BUSY_PIN = 13
    RST_PIN  = 12
    DC_PIN   = 8
    CS_PIN   = 9

    d = EPD_4in2(BUSY_PIN, RST_PIN, DC_PIN, CS_PIN)
    d.buffer.fill(d.WHITE)

    d.buffer.text('Waveshare', 5, 10, d.BLACK)
    d.buffer.text('Pico_ePaper-4.2', 5, 40, d.BLACK)
    d.buffer.text('Raspberry Pico', 5, 70, d.BLACK)
    d.buffer.text('Very cool display', 5, 100, d.BLACK)
    d.display()

    d.buffer.rect(10, 180, 50, 80, d.BLACK)
    d.buffer.fill_rect(70, 180, 50, 80, d.LGRAY)
    d.buffer.rect(70, 180, 50, 80, d.BLACK)
    d.buffer.fill_rect(130, 180, 50, 80, d.DGRAY)
    d.buffer.rect(130, 180, 50, 80, d.BLACK)
    d.buffer.fill_rect(190, 180, 50, 80, d.BLACK)
    d.display()

    d.buffer.fill_rect(170, 10, 250, 30, d.BLACK)
    d.buffer.text('white with black background', 175, 21, d.WHITE)
    d.buffer.fill_rect(170, 40, 250, 30, d.DGRAY)
    d.buffer.text('lgray with dgray background', 175, 51, d.LGRAY)
    d.buffer.fill_rect(170, 70, 250, 30, d.LGRAY)
    d.buffer.text('dgray with lgray background', 175, 81, d.DGRAY)
    d.buffer.text('black with white background', 175, 111, d.BLACK)
    d.display()

    d.sleep()
