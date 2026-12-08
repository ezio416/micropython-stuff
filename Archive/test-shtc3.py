import time

from shtc3 import SHTC3

sensor = SHTC3(num=0, sda=20, scl=21)
while True:
    data = sensor.read()
    print(data)
    #print(f'{data[0]}%, {data[1]}°C, {data[2]}°F')
    time.sleep(1)