'''
Internal (receiver) module
c 2023-04-29
m 2023-09-04
'''
import framebuf
from hashlib import sha256
from machine import I2C, Pin
from struct import unpack
from time import sleep_ms, ticks_diff, ticks_ms

from lib.aht      import                AHT
from lib.bmp280   import BMP280      as BMP
from lib.epd_4in2 import EPD_4in2    as EPD
from lib.nrf24l01 import                NRF
from lib.sgp30    import SGP30       as SGP
from lib.sht      import SHT31D      as SHT
from lib.ssd1306  import SSD1306_I2C as SSD


def roundd(num: float, places: int = 0) -> float | int:
    num = round(num, places)  # normal rounding may still leave trailing digits i.e. 25.6667
    factor = float(10 ** places)
    result = int(num * factor) / factor
    if places == 0:
        return int(result)
    return result


def main():
    print('init I2C bus 0...')
    _i2c0 = 0, 20, 21
    aht = AHT(_i2c0[0], _i2c0[1], _i2c0[2])
    bmp = BMP(_i2c0[0], _i2c0[1], _i2c0[2])
    sht = SHT(_i2c0[0], _i2c0[1], _i2c0[2])
    ssd = SSD(128, 32, I2C(_i2c0[0], sda=Pin(_i2c0[1]), scl=Pin(_i2c0[2])))

    print('init I2C bus 1...')  # SGP is finicky so gets its own bus
    ssd.text('sgp init...', 0, 0)
    ssd.show()
    sgp = SGP(1, 26, 27)

    print('init SPI bus 0...')
    nrf = NRF(bus=0, sck=18, mosi=19, miso=16, cs=17, ce=22, channel=70, payload_size=12)
    pipes = (b'\xe1\xf0\xf0\xf0\xf0', b'\xd2\xf0\xf0\xf0\xf0')
    nrf.open_tx_pipe(pipes[1])
    nrf.open_rx_pipe(pipes[0], 1)
    nrf.start_listening()

    print('init SPI bus 1...')
    epd = EPD(bus=1, busy=10, rst=11, dc=12, cs=13, clk=14, din=15)

    avg_interval_s   = 120
    avg_interval_ms  = avg_interval_s * 1000
    avg_start        = ticks_ms()
    avg_text         = f'(avg last {avg_interval_s} s)'
    dots             = 0
    epd_clear        = False
    last_hash        = None
    mine_data        = []
    read_interval_s  = 2
    read_interval_ms = read_interval_s * 1000
    read_start       = ticks_ms()
    recv_data        = []
    recv_data_count  = 0
    sw1 = Pin(4)
    sw2 = Pin(8)

    print('receiver running...')
    epd.fill(epd.WHITE)
    epd.text("waiting for data...", 10, 10, epd.BLACK)
    epd.show()

    try:
        while True:
            if not epd_clear and sw1.value():
                ssd.fill(0)
                ssd.text("clearing EPD...", 0, 0)
                ssd.show()

                epd.fill(epd.WHITE)
                epd.show()
                # epd.sleep()
                epd_clear = True

            if epd_clear and not sw1.value():
                epd_clear = False

            if nrf.data_available():
                buf = nrf.recv()
                resp = unpack('HHHhs', buf)
                tvoc, co2, pres, tempC, hum = resp  # type: ignore
                pres += 40_000
                tempC = roundd(tempC / 10., 1)
                tempF = roundd(tempC * 1.8 + 32, 1)
                hum = ord(hum)
                hash = sha256(buf).digest()[:8]
                if hash != last_hash:
                    recv_data_count += 1
                    recv_data.append((hum, tempC, pres, co2, tvoc))
                    print(f'recv - {hum}% {tempC}C {tempF}F {pres}Pa {co2}co2 {tvoc}tvoc')
                last_hash = hash
                dots += 1
                if dots == 8:
                    dots = 0
                sleep_ms(25)

            now = ticks_ms()
            if ticks_diff(now, read_start) < read_interval_ms:
                continue

            read_start = now
            h0, tc0, _ = aht.read()
            h1, tc1, _ = sht.read()
            p, tc2, _  = bmp.read()
            c, tv      = sgp.read()
            h = (h0 + h1) >> 1
            tc = roundd((tc0 + tc1 + tc2) / 3, 1)
            tf = roundd(tc * 1.8 + 32, 1)
            p = roundd(p)
            mine_data.append((h, tc, p, c, tv))
            print(f'mine - {h}% {tc}C {tf}F {p}Pa {c}co2 {tv}tvoc')

            ssd.fill(0)
            if not sw2.value():
                tc = int(tc)
                tf = int(tf)
                ssd.text(f'{h}% {"+" if tc >= 0 else "-"}{tc} C {"+" if tf >= 0 else "-"}{tf} F', 0, 0)
                degree_fb = framebuf.FrameBuffer(bytearray([0x18, 0x24, 0x24, 0x18]), 8, 8, framebuf.MONO_HLSB)
                ssd.blit(degree_fb, 7 << 3, 0)
                ssd.blit(degree_fb, 13 << 3, 0)
                ssd.text(f'{p}Pa', 0, 8)
                ssd.text(f'c:{c} t:{tv}', 0, 16)
                ssd.text(f'listening ... {recv_data_count}', 0, 24)
            ssd.show()

            if ticks_diff(now, avg_start) < avg_interval_ms:
                continue
            avg_start = now
            print(avg_text)
            mine_sum_hum, mine_sum_tempC, mine_sum_pres, mine_sum_co2, mine_sum_tvoc = (0,) * 5
            for group in mine_data:
                mine_sum_hum   += group[0]
                mine_sum_tempC += group[1]
                mine_sum_pres  += group[2]
                mine_sum_co2   += group[3]
                mine_sum_tvoc  += group[4]
            mine_data_count = len(mine_data)
            mine_avg_tempC = roundd(mine_sum_tempC / mine_data_count, 1)
            mine_avg_text = f'{roundd(mine_sum_hum / mine_data_count)}% {mine_avg_tempC}C ' \
                + f'{roundd(mine_avg_tempC * 1.8 + 32, 1)}F {roundd(mine_sum_pres / mine_data_count)}Pa ' \
                + f'{roundd(mine_sum_co2 / mine_data_count)}co2 {roundd(mine_sum_tvoc / mine_data_count)}tvoc'
            print(mine_avg_text)
            mine_data = []
            recv_sum_hum, recv_sum_tempC, recv_sum_pres, recv_sum_co2, recv_sum_tvoc = (0,) * 5
            for group in recv_data:
                recv_sum_hum   += group[0]
                recv_sum_tempC += group[1]
                recv_sum_pres  += group[2]
                recv_sum_co2   += group[3]
                recv_sum_tvoc  += group[4]
            try:
                recv_avg_tempC = roundd(recv_sum_tempC / recv_data_count, 1)
                recv_avg_text = f'{roundd(recv_sum_hum / recv_data_count)}% {recv_avg_tempC}C ' \
                    + f'{roundd(recv_avg_tempC * 1.8 + 32, 1)}F {roundd(recv_sum_pres / recv_data_count)}Pa ' \
                    + f'{roundd(recv_sum_co2 / recv_data_count)}co2 {roundd(recv_sum_tvoc / recv_data_count)}tvoc'
                print(recv_avg_text)
            except ZeroDivisionError:
                recv_avg_text = 'none'
            recv_data = []

            if not epd_clear and not sw1.value():
                epd.fill(epd.WHITE)
                epd.text(avg_text,                        10, 10, epd.BLACK)
                epd.text(f'internal ({mine_data_count})', 10, 30, epd.BLACK)
                epd.text(mine_avg_text,                   10, 40, epd.BLACK)
                epd.text(f'external ({recv_data_count})', 10, 60, epd.BLACK)
                epd.text(recv_avg_text,                   10, 70, epd.BLACK)
                epd.show()

            recv_data_count = 0

    except KeyboardInterrupt:
        epd.sleep()

    except Exception as e:
        try:
            ssd.text("error", 0, 0)
            ssd.text(f'{e}', 0, 8)
        except:
            pass


if __name__ == '__main__':
    main()
