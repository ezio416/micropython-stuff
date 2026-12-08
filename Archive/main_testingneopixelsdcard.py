from machine import I2C, Pin, SPI
# from micropython import const
from neopixel import NeoPixel
from time import sleep, sleep_ms
import uos

# from adxl345 import ADXL345
# from ds1307 import DS1307
# from mpu6050 import MPU6050
from sdcard import SDCard
from sht import SHTC3, SHT31D
# from ssd1306 import SSD1306_I2C
# from upy416 import Time, charfill


def update_pixel(n: NeoPixel, r: int = 0, g: int = 0, b: int = 0) -> None:
    i = len(n)
    while i:
        n[(i := i - 1)] = g, r, b
    n.write()


pin = Pin(16, Pin.OUT)
n = NeoPixel(pin, 1)

sht = SHT31D(
    bus=1,
    sda=14,
    scl=15,
)

spi = SPI(
    0,
    baudrate=1_000_000,
    polarity=0,
    phase=0,
    bits=8,
    firstbit=SPI.MSB,
    sck=Pin(6),
    mosi=Pin(7),
    miso=Pin(4),
)
sd = SDCard(spi=spi, cs=Pin(5, Pin.OUT))
vfs = uos.VfsFat(sd)
try:
    print('mounting...')
    uos.mount(vfs, '/sd', readonly=False)
except OSError:
    print('mount failed, making filesystem...')
    uos.VfsFat.mkfs(sd)
    print('mounting...')
    uos.mount(vfs, '/sd', readonly=False)

update_pixel(n, g=10)
sleep(1)
update_pixel(n)
sleep(1)

with open(fpath := f'/sd/test.txt', 'a') as file:
    file.write('testing\n')

update_pixel(n, g=10)
sleep(1)
update_pixel(n)
sleep(1)

with open(fpath := f'/sd/test.txt', 'a') as file:
    file.write(', '.join(str(i) for i in sht.read()))

update_pixel(n, g=10)
sleep(1)
update_pixel(n)
sleep(1)
