'''
c 2023-09-13
m 2023-09-14
'''
from machine import I2C, Pin, RTC
import network
import socket
import struct
import time

import auth
from ssd1306 import SSD1306_I2C
import ws2812


def date_from_tuple(now: tuple) -> str:
    return f'{now[0]}-{z_pad_2(now[1])}-{z_pad_2(now[2])} {z_pad_2(now[3])}:{z_pad_2(now[4])}:{z_pad_2(now[5])}'


def localtime(offset: int = 0) -> tuple:
    return time.gmtime(time.time() + offset * 3600)


def set_time() -> bool:
    print('setting time')

    query = bytearray(48)
    query[0] = 0x1B
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        sock.settimeout(1)
        sock.sendto(query, socket.getaddrinfo('pool.ntp.org', 123)[0][-1])
        msg = sock.recv(48)
    except Exception:
        print('failed to get time')
        return False
    finally:
        sock.close()

    tm = time.gmtime(struct.unpack('!I', msg[40:44])[0] - 2_208_988_800)
    RTC().datetime((tm[0], tm[1], tm[2], tm[6] + 1, tm[3], tm[4], tm[5], 0))

    return True


def z_pad_2(num: int) -> str:
    return '0' + str(num) if num < 10 else str(num)


def main():
    text = ''

    time_set_interval = 3600
    time_set_interval_current = int(time_set_interval)  # set time on startup

    ssd = SSD1306_I2C(128, 64, I2C(1, sda=Pin(6), scl=Pin(7)))

    w = ws2812.WS2812Matrix(22)

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    while True:
        time_set_interval_current += 1

        if wlan.status() == 3:  # -3 bad pasw, -2 no ap, -1 fail, 0 idle, 1 connecting, 2 no ip, 3 good
            cfg = wlan.ifconfig()
            print(f'connected: {cfg}')

            if time_set_interval_current >= time_set_interval:
                while True:
                    if set_time():
                        break
                    time.sleep_ms(1000)
                time_set_interval_current = 0

            print(date_from_tuple(time.gmtime()))
            now = date_from_tuple(localtime(-6))
            print(now)

            ssd.fill(0)
            ssd.text(cfg[0], 0, 0)
            ssd.text(now[:10], 0, 16)
            ssd.text(now[11:], 0, 24)
            ssd.text(f'interval cur:', 0, 40)
            ssd.text(f'  {time_set_interval_current} / {time_set_interval}', 0, 48)
            ssd.show()

            w.fill()
            w.str_3x5(now[11:], start=(1, 1), color=ws2812.green, update=True)
        else:
            text = 'connecting...'
            print(text)
            ssd.fill(0)
            ssd.text(text, 0, 0)
            ssd.show()

            wlan.connect(auth.ssid, auth.pasw)

            while True:
                time.sleep_ms(1000)

                stat = wlan.status()
                if stat == 3:
                    break
                if stat < 0 or stat == 2:
                    text = f'error: ({stat})'
                    print(text)
                    ssd.fill(0)
                    ssd.text(text, 0, 0)
                    ssd.show()
                    break

                text = f'waiting... ({stat})'
                print(text)
                ssd.fill(0)
                ssd.text(text, 0, 0)
                ssd.show()

        time.sleep_ms(100)


if __name__ == '__main__':
    main()
