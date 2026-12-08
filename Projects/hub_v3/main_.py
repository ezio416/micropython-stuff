'''
c 2023-04-23
m 2023-04-25
'''
from machine import I2C, Pin
import time

from lib.aht import AHT
from lib.epd_4in2 import EPD_4in2 as EPD
from lib.sgp30 import SGP30 as SGP
from lib.ssd1306 import SSD1306_I2C
from lib.sht import SHT31D as SHT


spi_bus = 0
busy    = 12
rst     = 11
dc      = 10
cs      = 5
clk     = 6
din     = 7
e = EPD(spi_bus, busy, rst, dc, cs, clk, din, EPD.ORIENT_LABEL_RIGHT)
# print(e.width, e.height)

sda0 = 0
scl0 = 1
a = AHT(0, sda0, scl0)
h = SHT(0, sda0, scl0)
s = SSD1306_I2C(128, 64, I2C(0, sda=Pin(sda0), scl=Pin(scl0)))
s.text('init sgp...', 0, 0)
s.show()

sda1 = 14
scl1 = 15
g = SGP(1, sda1, scl1)

i = 0
try:
    while True:
        i += 1
        cycle = i % 300
        s.fill(0)
        rh0, tc0, tf0 = a.read()
        a0 = f'{rh0}% {tc0}C {tf0}F'
        rh1, tc1, tf1 = h.read()
        h0 = f'{rh1}% {tc1}C {tf1}F'
        co2, tvoc = g.read()
        g0 = f'{co2}co2 {tvoc}tvoc'
        s.text(f'{cycle}', 0, 0)
        s.text(a0, 0, 16)
        s.text(h0, 0, 32)
        s.text(g0, 0, 48)
        s.show()
        if not cycle:
            s.text('epaper...', 0, 8)
            s.show()
            
            e.clear_buffer()
            e.text(a0, 5, 5, e.BLACK)
            e.text(h0, 5, 25, e.BLACK)
            e.text(g0, 5, 45, e.BLACK)
            e.show()
            # print(e.width, e.height)
        time.sleep_ms(750)
except KeyboardInterrupt:
    pass
finally:
    e.sleep()
