'''
External (sender) module
c 2023-04-29
m 2023-04-30
'''
# from machine import I2C, Pin
from struct import pack
from time import sleep_ms

from lib.aht      import                AHT
from lib.bmp280   import BMP280      as BMP
from lib.nrf24l01 import                NRF
from lib.sgp30    import SGP30       as SGP
from lib.sht      import SHT31D      as SHT
# from lib.ssd1306  import SSD1306_I2C as SSD


def main():
    print('init I2C bus 0...')
    _i2c0 = 0, 20, 21
    aht = AHT(_i2c0[0], _i2c0[1], _i2c0[2])
    bmp = BMP(_i2c0[0], _i2c0[1], _i2c0[2])
    sht = SHT(_i2c0[0], _i2c0[1], _i2c0[2])
    # ssd = SSD(128, 32, I2C(_i2c0[0], sda=Pin(_i2c0[1]), scl=Pin(_i2c0[2])))

    print('init I2C bus 1...')  # SGP is finicky so gets its own bus
    # ssd.text('sgp init...', 0, 0)
    # ssd.show()
    sgp = SGP(1, 26, 27)

    print('init SPI bus 0...')
    nrf = NRF(bus=0, sck=18, mosi=19, miso=16, cs=17, ce=22, channel=70, payload_size=12)
    pipes = (b'\xe1\xf0\xf0\xf0\xf0', b'\xd2\xf0\xf0\xf0\xf0')
    nrf.open_tx_pipe(pipes[0])
    nrf.open_rx_pipe(pipes[1], 1)

    print('sender running...')
    while True:
        # ssd.fill(0)

        h0, tc0, tf0 = aht.read()
        print(line0 := f'{h0}% {tc0}C {tf0}F')
        # ssd.text(line0, 0, 0)

        h1, tc1, tf1 = sht.read()
        print(line1 := f'{h1}% {tc1}C {tf1}F')
        # ssd.text(line1, 0, 8)

        p, tc2, tf2 = bmp.read()
        print(line2 := f'    {tc2}C {tf2}F')
        # ssd.text(line2, 0, 16)
        print(line3 := f'{p}Pa')
        # ssd.text(line3, 0, 16)

        co2, tvoc = sgp.read()
        print(line4 := f'{co2}co2 {tvoc}tvoc')
        # ssd.text(line4, 0, 24)

        # ssd.show()

        hum = (h0 + h1) >> 1
        tempC = round((tc0 + tc1 + tc2) / 3, 1)
        pres = round(p)
        print(f'{hum}% {tempC}C {pres}Pa {co2}co2 {tvoc}tvoc')
        buf = pack('HHHhs', tvoc, co2, pres - 40_000, int(tempC * 10), chr(hum))

        print('sending data', end='')
        for _ in range(10):
            print('.', end='')
            sleep_ms(100)
            while not nrf.send(buf):
                pass
        print()


if __name__ == '__main__':
    main()
