'''
c 2023-04-12
m 2023-04-16
'''
from machine import I2C, Pin
import network
from time import sleep
import uasyncio as aio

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


async def serve(reader, writer):
    print('stat | client connected')
    request_line = await reader.readline()
    print(f'req  | {request_line}')
    while await reader.readline() != b'\r\n':  # skip request headers
        pass

    html = '''<!DOCTYPE html>
    <html>
        <head> <title>Pico W</title> </head>
        <body> <h1>Pico W</h1>

        </body>
    </html>
    '''

    writer.write('HTTP/1.0 200 OK\r\nContent-type: text/html\r\n\r\n')
    writer.write(html)

    await writer.drain()
    await writer.wait_closed()
    print('stat | client disconnected')


async def main():
    _i2c = 0, 20, 21
    i2c = I2C(_i2c[0], sda=Pin(_i2c[1]), scl=Pin(_i2c[2]))
    print([hex(i) for i in i2c.scan()])

    ssd = SSD1306_I2C(128, 64, i2c)
    ssd.text('init sensors...', 0, 8)
    ssd.show()
    aht = AHT(_i2c[0], _i2c[1], _i2c[2])
    sgp = SGP30(_i2c[0], _i2c[1], _i2c[2])
    sht31d = SHT31D(1, 18, 19)
    # shtc3 = SHTC3(1, 18, 19)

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

    print('stat | starting server...')
    aio.create_task(aio.start_server(serve, '0.0.0.0', 80))

    hum0, tempC0, tempF0, hum1, tempC1, tempF1, eco2, tvoc = [0] * 8
    while True:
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
        await aio.sleep(1)


try:
    aio.run(main())
finally:
    aio.new_event_loop()
