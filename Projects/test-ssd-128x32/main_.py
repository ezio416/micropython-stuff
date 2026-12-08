'''
c 2023-09-03
m 2023-09-03
'''
# text 16x4 chars

import framebuf
from machine import I2C, Pin
from ssd1306 import SSD1306_I2C

def leftpad(a: int, count: int = 5, char: str = '0'):
    if a > 9999: return str(a)
    if a > 999:  return char * 1 + str(a)
    if a > 99:   return char * 2 + str(a)
    if a > 9:    return char * 3 + str(a)
    if a > 0:    return char * 4 + str(a)
    return char * 5

i2c = 1, 6, 7
ssd = SSD1306_I2C(128, 32, I2C(i2c[0], sda=Pin(i2c[1]), scl=Pin(i2c[2])))

ssd.text('45% +25 C +68 F', 0, 0)
ssd.text(leftpad5(45239, ' ') + 'co2 ' + leftpad5(29345, ' ') + 'tv', 0, 8)
ssd.text('98723Pa', 0, 16)
# ssd.text("1234567890123456", 0, 24)

degree_fb = framebuf.FrameBuffer(bytearray([0x18, 0x24, 0x24, 0x18]), 8, 8, framebuf.MONO_HLSB)
ssd.blit(degree_fb, 7 << 3, 0)
ssd.blit(degree_fb, 13 << 3, 0)

ssd.show()