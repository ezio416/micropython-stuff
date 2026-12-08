'''
SHT hub v2
c 2023-02-18
m 2023-02-23
'''
from machine import I2C, Pin, SPI
from neopixel import NeoPixel
import time
import uos

from lib.ds1307 import DS1307
from lib.sdcard import SDCard
from lib.sht import SHT31D, SHTC3
from lib.ssd1306 import SSD1306_I2C
from lib.upy416 import Time, zpad


fpath = ''
new_file = True
i, h0, tc0, tf0, h1, tc1, tf1 = (0,) * 7
colors_lit = (
    blue       := (0, 0, 1),
    green      := (1, 0, 0),
    cyan       := (1, 0, 1),
    red        := (0, 1, 0),
    purple     := (0, 1, 1),
    chartreuse := (1, 1, 0),
    white      := (1, 1, 1),
    lavender   := (1, 2, 3),
    pink       := (1, 3, 1),
    yellow     := (2, 3, 0),
    orange     := (1, 4, 0),
)
off = 0, 0, 0
colors = tuple([off] + list(colors_lit))

w = NeoPixel(Pin(16, Pin.OUT), 1)
w[0] = white
w.write()
time.sleep_ms(1000)

Pin(12, Pin.OUT).high()
sw0 = Pin(13)
Pin(15, Pin.OUT).high()
sw1 = Pin(14)
Pin(7, Pin.OUT).high()
sw2 = Pin(8)

i2c = 0, 4, 1
d = SSD1306_I2C(128, 64, I2C(i2c[0], sda=Pin(i2c[1]), scl=Pin(i2c[2])))
s0 = SHT31D(*i2c)
s1 = SHTC3(*i2c)
spi = SPI(0, sck=Pin(2), mosi=Pin(3), miso=Pin(0))

# try:
#     Time.set_from_rtc(DS1307(*i2c))
#     w[0] = off
#     w.write()
# except Exception:
#     w[0] = red
#     w.write()
#     raise

while True:
    try:
        now = tuple(zpad(n, 2) for n in Time.now(-7))
        d.fill(0)
        d.text(dt := f'{now[0]}-{now[1]}-{now[2]}', 0, 0)
        d.text(tm := f'{now[3]}:{now[4]}:{now[5]}', 0, 9)
        d.text('internal', 0, 24)
        d.text('external', 0, 48)
        if sw0.value():
            if new_file and sw1.value():
                new_file = False
                w[0] = cyan
                w.write()
                with open(fpath := f'/sd/v2/{"-".join(now)}.csv', 'a') as file:  # takes a while to open new file
                    file.write('timestamp,h0,tc0,tf0,h1,tc1,tf1\n')
                    w[0] = purple
                    w.write()
                    time.sleep_ms(1000)
                    w[0] = off
                    w.write()
            try:
                if not i % 10:
                    h0, tc0, tf0 = s0.read()
                if tc0 > 100:
                    raise OSError
                d.text(f'{h0}% {tc0}C {tf0}F', 5, 32)
            except OSError:
                d.text('bad', 5, 32)
                h0, tc0, tf0 = 9999, 9999, 9999
            try:
                if not i % 10:
                    h1, tc1, tf1 = s1.read()
                if tc1 > 100:
                    raise OSError
                d.text(f'{h1}% {tc1}C {tf1}F', 5, 56)
            except OSError:
                d.text('bad', 5, 56)
                h1, tc1, tf1 = 9999, 9999, 9999
            if not i % 10:
                if sw1.value():
                    try:
                        with open(fpath, 'a') as file:
                            file.write(f'{dt} {tm},{h0},{tc0},{tf0},{h1},{tc1},{tf1}\n')
                            w[0] = green
                            w.write()
                            time.sleep_ms(10)
                            w[0] = off
                            w.write()
                    except OSError:
                        new_file = True
                        try:
                            uos.mount(uos.VfsFat(SDCard(spi, Pin(5, Pin.OUT))), '/sd', readonly=False)
                            w[0] = blue
                            w.write()
                            time.sleep_ms(1000)
                            # w[0] = off
                            # w.write()
                        except OSError:
                            w[0] = orange
                            w.write()
                            time.sleep_ms(1000)
                            w[0] = off
                            w.write()
                else:
                    new_file = True
        else:
            new_file = True
            d.text('off', 5, 32)
            d.text('off', 5, 56)
        if not sw2.value():
            d.fill(0)
        d.show()
        i += 1
        time.sleep_ms(100)
    except OSError:
        w[0] = yellow
        w.write()
        time.sleep_ms(1000)
        w[0] = off
        w.write()
