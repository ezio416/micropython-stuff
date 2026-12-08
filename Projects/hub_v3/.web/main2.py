'''
c 2023-04-12
m 2023-04-16
'''
from machine import I2C, Pin
import network
import socket
from time import sleep, time

from lib.aht import AHT
from lib.sgp30 import SGP30
from lib.sht import SHTC3, SHT31D
from lib.ssd1306 import SSD1306_I2C


def connect(ssid: str, pasw: str, wait_time: int = 10) -> network.WLAN:
    network.country('US')
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, pasw)

    while wait_time > 0:
        print('stat | waiting for connection...')
        sleep(1)
        if 3 <= wlan.status() < 0:
            break
        wait_time -= 1
    if wlan.status() != 3:
        raise RuntimeError('connection failed')

    print('stat | connected')
    return wlan


_i2c = 0, 20, 21
i2c = I2C(_i2c[0], sda=Pin(_i2c[1]), scl=Pin(_i2c[2]))
print([hex(i) for i in i2c.scan()])

ssd = SSD1306_I2C(128, 64, i2c)
ssd.text('init sensors...', 0, 8)
ssd.show()
aht = AHT(_i2c[0], _i2c[1], _i2c[2])
sgp = SGP30(_i2c[0], _i2c[1], _i2c[2])
sht31d = SHT31D(1, 18, 19)
shtc3 = SHTC3(1, 18, 19)

ssd.fill(0)
ssd.text('connecting...', 0, 8)
ssd.show()
ssid = ''
pasw = ''
wlan = connect(ssid, pasw)
ip = wlan.ifconfig()[0]
print(f'ip   | {ip}')
if ip is None:
    raise ConnectionError

# addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
# print(f'addr | {addr}')
# sock = socket.socket()
# sock.bind(addr)
# sock.listen(1)
# print(f'sock | {sock}')

last_read = 0
hum0, tempC0, tempF0, hum1, tempC1, tempF1, eco2, tvoc = [0] * 8
while True:
    now = int(time())
    if now != last_read:
        last_read = now
        ssd.fill(0)
        ssd.text(f'{ip}', 0, 0)

        hum0, tempC0, tempF0 = aht.read()
        ssd.text(f'{tempC0}', 0, 16)
        ssd.text(f'deg C', 70, 16)
        ssd.text(f'{hum0}', 0, 32)
        ssd.text(f'% hum', 70, 32)

        hum1, tempC1, tempF1 = sht31d.read()
        ssd.text(f'{tempC1}', 0, 24)
        ssd.text(f'deg C', 70, 24)
        ssd.text(f'{hum1}', 0, 40)
        ssd.text(f'% hum', 70, 40)

        eco2, tvoc = sgp.read()
        ssd.text(f'{eco2}', 0, 56)
        ssd.text(f'ppm co2', 70, 56)

        ssd.show()

    # print('stat | waiting for sock...')
    # client = sock.accept()[0]
    html = f'''<!DOCTYPE html>
        <html>
            <body>
                <p>
                    {tempC0} deg C
                </p>
                <p>
                    {hum0} % hum
                </p>
            </body>
        </html>
        '''
    # client.send(html)
    # client.close()
