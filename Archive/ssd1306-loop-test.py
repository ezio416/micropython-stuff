from machine import Pin, I2C
from ssd1306 import SSD1306_I2C
import framebuf
import time

WIDTH = 128
HEIGHT = 64

i2c = I2C(0, sda=Pin(0), scl=Pin(1))
display = SSD1306_I2C(WIDTH, HEIGHT, i2c)

#display.text('0123456789012345', 0, 0)
#display.text('0123456789012345', 0, 9)

#display.text('0123456789012345', 0, 16)
#display.text('0123456789012345', 0, 24)
#display.text('0123456789012345', 0, 32)
#display.text('0123456789012345', 0, 40)
#display.text('0123456789012345', 0, 48)
#display.text('0123456789012345', 0, 56)

while True:
    display.fill(0)
    display.text(f'{time.time()}', 0, 16)
    display.show()
    time.sleep(0.01)
