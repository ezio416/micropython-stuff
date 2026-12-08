'''
Library for ADXL345 sensor (accelerometer, 3-axis) (GY-291 board)
c 2023-01-28
m 2023-01-28
'''
import math
from micropython import const

from upy416 import DeviceI2C


DEFAULT_ADDRESS = const(0x53)
ALT_ADDRESS = const(0x1D)

# AXES_DATA = 0x32
# BW_RATE = 0x2C
# BW_RATE_100HZ = 0x0B
# DATA_FORMAT = 0x31
# MEASURE = 0x08
POWER_CTL = const(0x2D)
# RANGE_2G = 0x00
REG_ADDR = const(0x32)
TO_READ = 6

class ADXL345(DeviceI2C):
    def __init__(self, bus: int, sda: int, scl: int, addr: int = DEFAULT_ADDRESS):
        super(ADXL345, self).__init__(bus, sda, scl, addr)

        b = bytearray(b'\x00\x10\x08')
        [self.i2c.writeto_mem(self.addr, POWER_CTL, bytes(byte)) for byte in b]
        # self.i2c.writeto_mem(self.addr, POWER_CTL, bytes(b[1]))
        # self.i2c.writeto_mem(self.addr, POWER_CTL, bytes(b[2]))

        # self.setBandwidthRate(BW_RATE_100HZ)
        # self.setRange(RANGE_2G)
        # self.enableMeasurement()

    def read(self):
        buff = self.i2c.readfrom_mem(self.addr, REG_ADDR, TO_READ)
        print(buff)
        x = (int(buff[1]) << 8) | buff[0]
        if x > 32767:
            x -= 65536
        y = (int(buff[3]) << 8) | buff[2]
        if y > 32767:
            y -= 65536
        z = (int(buff[5]) << 8) | buff[4]
        if z > 32767:
            z -= 65536
        return x, y, z
    
    def RP_calculate(self, x, y, z):
        roll = math.atan2(y , z) * 57.3
        pitch = math.atan2((- x) , math.sqrt(y * y + z * z)) * 57.3
        return roll, pitch
            
    # def enableMeasurement(self):
    #     self.i2c.writeto(self.addr, bytes(POWER_CTL))

    # def setBandwidthRate(self, rate_flag):
    #     self.i2c.writeto(self.addr, bytes(BW_RATE), rate_flag)

# set the measurement range for 10-bit readings
    # def setRange(self, range_flag):
    #     value = self.i2c.readfrom(self.addr, DATA_FORMAT)

    #     value &= ~0x0F
    #     value |= range_flag
    #     value |= 0x08

    #     self.i2c.writeto(self.addr, bytes(DATA_FORMAT), value)

    def raw(self):
        pass


if __name__ == '__main__':
    s = ADXL345(0, 16, 17)
    # print(s.i2c.scan())
    print(s.read())