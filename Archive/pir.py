# c 2023-04-11

from machine import Pin
from neopixel import NeoPixel
import time

w = NeoPixel(Pin(16, Pin.OUT), 1)
# 
# w.write()

p = Pin(5)

l = Pin(2, Pin.OUT)
# l.high()

while True:
    time.sleep_ms(100)
    if p.value():
        w[0] = 2, 0, 0
        l.high()
    else:
        w[0] = 0, 2, 2
        l.low()
    w.write()
