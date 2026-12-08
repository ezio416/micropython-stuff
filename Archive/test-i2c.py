from machine import I2C, Pin

i2c = I2C(0, sda=Pin(0), scl=Pin(1))
print([hex(item) for item in i2c.scan()][0])