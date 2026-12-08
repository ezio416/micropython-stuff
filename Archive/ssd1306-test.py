from machine import Pin, I2C
from ssd1306 import SSD1306_I2C

i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
oled = SSD1306_I2C(128, 64, i2c)

oled.text('0123456789012345', 0, 0)
oled.text('0123456789012345', 0, 9)

oled.text('0123456789012345', 0, 16)
oled.text('0123456789012345', 0, 24)
oled.text('0123456789012345', 0, 32)
oled.text('0123456789012345', 0, 40)
oled.text('0123456789012345', 0, 48)
oled.text('0123456789012345', 0, 56)

oled.show()
