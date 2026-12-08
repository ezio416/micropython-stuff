from machine import I2C, Pin
import time

from shtc3 import SHTC3
from ssd1306 import SSD1306_I2C as Disp

disp = None

def blank(x:int, y:int) -> None:
    disp_char(' ', (x, y))

def disp_char(char, pos:tuple) -> None:
    y_vals = 0, 16, 33, 50
    
    char = str(char)
    
    x, y = pos
    if x not in range(13):
        raise ValueError('x out of range')
    if y not in range(4):
        raise ValueError('y out of range')
    
    x *= 10
    y = y_vals[y]
    
    diag = lambda: disp.line(x, y + 13, x + 7, y, 1)
    
    if char == '0':
        disp.rect(x, y, 8, 14, 1)
        diag()
    elif char == '1':
        disp.hline(x + 2, y + 1, 2, 1)
        disp.vline(x + 4, y, 13, 1)
        disp.hline(x, y + 13, 8, 1)
    elif char == '2':
        disp.hline(x, y, 8, 1)
        disp.vline(x + 7, y, 6, 1)
        disp.hline(x, y + 6, 8, 1)
        disp.vline(x, y + 7, 6, 1)
        disp.hline(x, y + 13, 8, 1)
    elif char == '3':
        disp.vline(x + 7, y, 13, 1)
        disp.hline(x, y, 7, 1)
        disp.hline(x + 2, y + 6, 5, 1)
        disp.hline(x, y + 13, 8, 1)
    elif char == '4':
        disp.vline(x, y, 6, 1)
        disp.hline(x, y + 6, 7, 1)
        disp.vline(x + 7, y, 14, 1)
    elif char == '5':
        disp.hline(x, y, 8, 1)
        disp.vline(x, y, 6, 1)
        disp.hline(x, y + 6, 7, 1)
        disp.vline(x + 7, y + 6, 7, 1)
        disp.hline(x, y + 13, 8, 1)
    elif char == '6':
        disp.hline(x, y, 7, 1)
        disp.vline(x, y, 6, 1)
        disp.rect(x, y + 6, 8, 8, 1)
    elif char == '7':
        disp.hline(x, y, 7, 1)
        diag()
        disp.hline(x + 1, y + 6, 6, 1)
    elif char == '8':
        disp.rect(x + 1, y, 6, 7, 1)
        disp.rect(x, y + 6, 8, 8, 1)
    elif char == '9':
        disp.rect(x, y, 8, 7, 1)
        disp.vline(x + 7, y + 6, 7, 1)
        disp.hline(x + 1, y + 13, 7, 1)
    elif char == 'C':
        disp.vline(x, y, 14, 1)
        disp.hline(x, y, 7, 1)
        disp.hline(x, y + 13, 8, 1)
    elif char == 'F':
        disp.vline(x, y, 14, 1)
        disp.hline(x, y, 7, 1)
        disp.hline(x, y + 6, 7, 1)
    elif char == '.':
        disp.hline(x + 3, y + 12, 2, 1)
        disp.hline(x + 3, y + 13, 2, 1)
    elif char == '%':
        disp.rect(x, y, 4, 4, 1)
        diag()
        disp.rect(x + 5, y + 10, 4, 4, 1)
    elif char == '°':
        disp.rect(x + 1, y, 6, 6, 1)
    elif char == ' ':
        disp.fill_rect(x, y, 8, 14, 0)
    disp.show()

def disp_date(clear:bool=True) -> None:
    if clear:
        disp.fill(0)
    now = time.localtime()
    today = f'{now[0]}-{zf(now[1])}-{zf(now[2])}'
    now = f'{zf(now[3])}:{zf(now[4])}:{zf(now[5])}'
    disp.text(today, 0, 0)
    disp.text(now, 0, 9)
    disp.show()

def disp_full(top:bool=True, bottom:bool=True) -> None:
    if top:
        pass
        disp.rect(0, 0, 128, 16, 1)
    if bottom:
        disp.rect(0, 16, 128, 48, 1)
        pass
    #disp.hline(127, 15, 1, 1)
    #disp.hline(127, 63, 1, 1)
    disp.show()

def display(val, pos:tuple) -> None:
    val = str(val)
    x, y = pos
    for char in val:
        disp_char(char, (x, y))
        x += 1

def round1(num:float) -> str:
    return f'{"".join(str(int(num * 10))[:-1])}.{str(int(num * 10))[-1]}'

def zf(val):
    val = str(val)
    if len(val) == 1:
        return f'0{val}'
    else:
        return val

def main(width:int=128, height:int=64):
    global disp
    init_disp = False
    init_sensor = False
    while not init_disp:
        try:
            disp = Disp(width, height, I2C(0, sda=Pin(0), scl=Pin(1)))
            init_disp = True
        except Exception as e:
            print(f'e1: {e}')
            time.sleep(1)
    while not init_sensor:
        try:
            sensor = SHTC3(num=1, sda=18, scl=19)
            init_sensor = True
        except IndexError:
            if init_disp:
                display_date(display)
                display.text('sensor init err', 0, 32)
                display.show()
            time.sleep(1)
    while True:
        data = sensor.read()
        disp_date()
        try:
            display(f'{round1(data[1])}°C', (0, 2))
            display(f'{round1(data[2])}°F', (0, 3))
            display(f'{data[0]}%', (9, 3))
        except Exception as e:
            print(f'e3: {e}')
            disp_date(display)
            disp.text('sensor lost', 0, 32)
        disp.show()
        time.sleep(1)

if __name__ == '__main__':
    #while True:
        #try:
            main()
            #break
        #except Exception as e:
            #print(f'e0: {e}')
            #time.sleep(1)
