import framebuf
from machine import I2C, Pin
import time

from shtc3 import SHTC3
from ssd1306 import SSD1306_I2C

WIDTH = 128
HEIGHT = 64

def display_date(display:SSD1306_I2C, clear=True) -> None:
    if clear:
        display.fill(0)
    now = time.localtime()
    today = f'{now[0]}-{zf(now[1])}-{zf(now[2])}'
    now = f'{zf(now[3])}:{zf(now[4])}:{zf(now[5])}'
    display.text(today, 0, 0)
    display.text(now, 0, 9)
    display.show()

def round1(num:float) -> str:
    return f'{"".join(str(int(num * 10))[:-1])}.{str(int(num * 10))[-1]}'

def test_display():
    pass
    #display.text('0123456789012345', 0, 0)
    #display.text('0123456789012345', 0, 9)

    #display.text('0123456789012345', 0, 16)
    #display.text('0123456789012345', 0, 24)
    #display.text('0123456789012345', 0, 32)
    #display.text('0123456789012345', 0, 40)
    #display.text('0123456789012345', 0, 48)
    #display.text('0123456789012345', 0, 56)

def zf(val):
    val = str(val)
    if len(val) == 1:
        return f'0{val}'
    else:
        return val

def main():
    init_display = False
    init_sensor = False
    while True:
        if not init_display:
            while True:
                try:
                    display = SSD1306_I2C(WIDTH, HEIGHT, I2C(0, sda=Pin(0), scl=Pin(1)))
                    init_display = True
                    break
                except Exception as e:
                    print(f'e1: {e}')
                    time.sleep(1)
        if not init_sensor:
            while True:
                try:
                    sensor = SHTC3(num=1, sda=18, scl=19)
                    init_sensor = True
                    break
                except IndexError:
                    if init_display:
                        display_date(display)
                        display.text('sensor init err', 0, 32)
                        display.show()
                    time.sleep(1)
        
        display.fill(0)
        now = time.localtime()
        today = f'{now[0]}-{zf(now[1])}-{zf(now[2])}'
        now = f'{zf(now[3])}:{zf(now[4])}:{zf(now[5])}'
        display.text(today, 0, 0)
        display.text(now, 0, 9)
        data = sensor.read()
        try:
            display.text(f'{data[0]}%', 0, 24)
            display.text(f'{round1(data[1])}C', 0, 32)
            display.text(f'{round1(data[2])}F', 0, 40)
        except Exception as e:
            print(f'e3: {e}')
            display_date(display)
            display.text('sensor lost', 0, 32)
        display.show()
        time.sleep(1)

if __name__ == '__main__':
    while True:
        try:
            main()
        except Exception as e:
            print(f'e0: {e}')