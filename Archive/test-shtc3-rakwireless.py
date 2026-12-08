import time
from machine import I2C, Pin

i2c = I2C(0, sda=Pin(20), scl=Pin(21))
address = i2c.scan()[0]

def shtc3_init(addr=address):
  buf0 = bytearray([0x35, 0x17])
  i2c.writeto(addr, buf0)
  time.sleep_ms(500)
  buf = bytearray([0xEF, 0xC8])
  i2c.writeto(addr, buf)
  i2c.readfrom_into(addr, buf)
  num = int.from_bytes(buf, 'big')
  print('I2C device shtc3 init and id is %d'%num)

def read_sensor(addr=0x0, echo=False, ret=True):
    if not addr:
        addr = address
    buf = bytearray([0x7C, 0xA2])
    i2c.writeto(addr, buf)
    buf2 = bytearray([0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
    i2c.readfrom_into(addr, buf2)
    temp = (buf2[1] | (buf2[0] << 8)) * 175 / 65536.0 - 45.0
    humi = (buf2[4] | (buf2[3] << 8)) * 100 / 65536.0
    return int(temp * 10) / 10, int(humi)

#shtc3_init()
while True:
    #print(address)
    data = read_sensor()
    data_str = f'{data[0]}°C, {data[1]}%'
    print(data_str)
    time.sleep(1)