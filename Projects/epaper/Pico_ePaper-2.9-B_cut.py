# c 2023-04-18
from framebuf import FrameBuffer, MONO_HLSB
from machine import Pin, SPI
import time


WIDTH    = 128
HEIGHT   = 296

BUSY_PIN = 13
RST_PIN  = 12
DC_PIN   = 8
CS_PIN   = 9


class EPD_2in9_B:
    def __init__(self):
        self.width = WIDTH
        self.height = HEIGHT

        self.busy_pin = Pin(BUSY_PIN, Pin.IN, Pin.PULL_UP)
        self.cs_pin = Pin(CS_PIN, Pin.OUT)
        self.dc_pin = Pin(DC_PIN, Pin.OUT)
        self.reset_pin = Pin(RST_PIN, Pin.OUT)

        self.spi = SPI(1)
        self.spi.init(baudrate=4_000_000)

        self.buffer_black = bytearray(self.height * self.width // 8)
        self.buffer_red = bytearray(self.height * self.width // 8)
        self.image_black = FrameBuffer(self.buffer_black, self.width, self.height, MONO_HLSB)
        self.image_red = FrameBuffer(self.buffer_red, self.width, self.height, MONO_HLSB)
        self.init()

    def clear(self, color_black, color_red):
        print('clearing')
        self.send_command(0x10)
        self.send_data_1([color_black] * self.height * int(self.width / 8))
        self.send_command(0x13)
        self.send_data_1([color_red] * self.height * int(self.width / 8))
        self.on()

    def display(self) -> None:
        print('displaying')
        self.send_command(0x10)
        self.send_data_1(self.buffer_black)
        self.send_command(0x13)
        self.send_data_1(self.buffer_red)
        self.on()

    def exit(self):
        self.write_pin(self.reset_pin, 0)

    def init(self) -> None:
        print('init')
        self.reset()
        self.send_command(0x04)
        self.read_busy()  # waiting for the electronic paper IC to release the idle signal

        self.send_command(0x00)  # panel setting
        self.send_data(0x0f)  # LUT from OTP, 128x296
        self.send_data(0x89)  # Temperature sensor, boost and other related timing settings

        self.send_command(0x61)  # resolution setting
        self.send_data(0x80)
        self.send_data(0x01)
        self.send_data(0x28)

        self.send_command(0X50)  # VCOM AND DATA INTERVAL SETTING
        self.send_data(0x77) # WBmode:VBDF 17|D7 VBDW 97 VBDB 57
                             # WBRmode:VBDF F7 VBDW 77 VBDB 37  VBDR B7

    def on(self):
        self.send_command(0x12)
        self.read_busy()

    def read_busy(self) -> None:
        print('busy')
        self.send_command(0x71)
        while(self.read_pin(self.busy_pin) == 0):
            self.send_command(0x71)
            time.sleep_ms(10)
        print('busy release')

    def read_pin(self, pin) -> int:
        return pin.value()

    def reset(self):
        self.write_pin(self.reset_pin, 1)
        time.sleep_ms(50)
        self.write_pin(self.reset_pin, 0)
        time.sleep_ms(2)
        self.write_pin(self.reset_pin, 1)
        time.sleep_ms(50)

    def send_command(self, command):
        self.write_pin(self.dc_pin, 0)
        self.write_pin(self.cs_pin, 0)
        self.spi_write_byte([command])
        self.write_pin(self.cs_pin, 1)

    def send_data(self, data):
        self.write_pin(self.dc_pin, 1)
        self.write_pin(self.cs_pin, 0)
        self.spi_write_byte([data])
        self.write_pin(self.cs_pin, 1)

    def send_data_1(self, buf):
        self.write_pin(self.dc_pin, 1)
        self.write_pin(self.cs_pin, 0)
        self.spi.write(bytearray(buf))
        self.write_pin(self.cs_pin, 1)

    def sleep(self):
        print('sleeping')
        self.send_command(0x02)  # power off
        self.read_busy()
        self.send_command(0x07)  # deep sleep
        self.send_data(0xA5)

        time.sleep_ms(2000)
        self.exit()

    def spi_write_byte(self, data) -> None:
        self.spi.write(bytearray(data))

    def write_pin(self, pin, value):
        pin.value(value)


if __name__=='__main__':
    d = EPD_2in9_B()
    d.clear(0xff, 0xff)

    # d.image_black.fill(0xff)
    # d.image_red.fill(0xff)
    # d.image_black.text('Waveshare', 0, 10, 0x00)
    # d.image_red.text('ePaper-2.9-B', 0, 25, 0x00)
    # d.image_black.text('RPi Pico', 0, 40, 0x00)
    # d.image_red.text('Hello World', 0, 55, 0x00)
    # d.image_black.text('eat my ass', 0, 70, 0x00)
    # d.display()
    # time.sleep_ms(2000)

    # epd.imagered.vline(10, 90, 40, 0x00)
    # epd.imagered.vline(90, 90, 40, 0x00)
    # epd.imageblack.hline(10, 90, 80, 0x00)
    # epd.imageblack.hline(10, 130, 80, 0x00)
    # epd.imagered.line(10, 90, 90, 130, 0x00)
    # epd.imageblack.line(90, 90, 10, 130, 0x00)
    # epd.display()
    # time.sleep_ms(2000)

    # epd.imageblack.rect(10, 150, 40, 40, 0x00)
    # epd.imagered.fill_rect(60, 150, 40, 40, 0x00)
    # epd.display()
    # time.sleep_ms(2000)

    # d.clear(0xff, 0xff)
    time.sleep_ms(2000)
    d.sleep()
