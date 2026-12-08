from machine import I2C, Pin, SPI
from micropython import const
from time import sleep, sleep_ms
import uos

# from adxl345 import ADXL345
from ds1307 import DS1307
from mpu6050 import MPU6050
from sdcard import SDCard
from sht import SHTC3, SHT31D
from ssd1306 import SSD1306_I2C
from upy416 import Time, zpad


i2c = 0, 16, 17

d = DS1307(*i2c)

try:
    Time.set_from_rtc(d)
except OSError:
    print('no RTC!')

spi = SPI(
    1,
    baudrate=1_000_000,
    polarity=0,
    phase=0,
    bits=8,
    firstbit=SPI.MSB,
    sck=Pin(10),
    mosi=Pin(11),
    miso=Pin(8)
)
sd = SDCard(spi, Pin(9, Pin.OUT))
vfs = uos.VfsFat(sd)
try:
    print('mounting...')
    uos.mount(vfs, '/sd', readonly=False)
except OSError:
    print('mount failed, making filesystem...')
    uos.VfsFat.mkfs(sd)
    print('mounting...')
    uos.mount(vfs, '/sd', readonly=False)

print(' dt:', now := Time.now(-7))

s = SHTC3(*i2c)
print('sht:', s.read())

m = MPU6050(*i2c, alt=True)
print('mpu:', m.accel_millig())

print([hex(i) for i in d.i2c.scan()])
print(hex(d.addr))
print(hex(s.addr))
print(hex(m.addr))

c = SSD1306_I2C(128, 64, I2C(0, sda=Pin(i2c[1]), scl=Pin(i2c[2])))

i = 0
h, tc, tf, x, y, z = [0] * 6

with open(fpath := f'/sd/{"-".join(zpad(j, "0", 2) for j in Time.now(-7))}.csv', 'a') as file:
    file.write('timestamp,humidity,temp_C,temp_F,accel_X,accel_Y,accel_Z\n')

while True:
    sleep_ms(10)
    with open(fpath, 'a') as file:
        c.fill(0)  # clear screen

        now = [zpad(n, '0', 2) for n in Time.now(-7)]
        if not i % 10:
            h, tc, tf = s.read()
        x, y, z = m.accel_millig()

        c.text(dt := f'{now[0]}-{now[1]}-{now[2]}', 0, 0)
        c.text(tm := f'{now[3]}:{now[4]}:{now[5]}', 0, 9)
        # c.text('0123456789012345', 0, 16)
        # c.text('0123456789012345', 0, 24)
        c.text(hum_temp := f'{h}% {tc}C {tf}F', 0, 32)
        # c.text('0123456789012345', 0, 40)
        c.text(f'{x}', 0, 48); c.text(f'{y}', 40, 48); c.text(f'{z}', 88, 48)
        # c.text('0123456789012345', 0, 56)

        c.show()

        file.write(f'{dt}T{tm},{h},{tc},{tf},{x},{y},{z}\n')

        i += 1