'''
test parts of sht-hub v2
'''
import time
import uos

from machine import I2C, Pin, SPI
from neopixel import NeoPixel
from sdcard import SDCard
from sht import SHT31D, SHTC3
from ssd1306 import SSD1306_I2C


w = NeoPixel(Pin(16, Pin.OUT), 1)

spi = SPI(
    0,
    baudrate=1_000_000,
    polarity=0,
    phase=0,
    bits=8,
    firstbit=SPI.MSB,
    sck=Pin(2),
    mosi=Pin(3),
    miso=Pin(0)
)
w[0] = 1, 1, 1  # w
try:
    sd = SDCard(spi, Pin(5, Pin.OUT))
    vfs = uos.VfsFat(sd)
    try:
        print('mounting...')
        uos.mount(vfs, '/sd', readonly=False)
        w[0] = 1, 0, 0  # g
    except OSError:
        w[0] = 0, 1, 0  # r
        print('mount failed, making filesystem...')
        uos.VfsFat.mkfs(sd)
        print('mounting...')
        uos.mount(vfs, '/sd', readonly=False)
        w[0] = 0, 0, 1  # b
    except Exception as e:
        print(e)
        w[0] = 1, 0, 1  # p
except OSError:
    w[0] = 2, 3, 0  # y
w.write()

d = SSD1306_I2C(128, 64, I2C(0, sda=Pin(4), scl=Pin(1)))
d.text('hi!', 0, 0)
d.show()

s = SHT31D(0, 4, 1)
s1 = SHTC3(0, 4, 1)
while True:
    d.fill(0)
    try:
        d.text(str(s.read()), 0, 17)
    except OSError:
        d.text('bad', 0, 17)
    try:
        d.text(str(s1.read()), 0, 33)
    except OSError:
        d.text('bad', 0, 33)
    d.show()
    time.sleep(1)