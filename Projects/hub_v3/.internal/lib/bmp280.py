'''
Library for BMP280 sensor (atmospheric pressure + temperature)
Adapted from https://github.com/dafvid/micropython-bmp280
c 2023-04-28
m 2023-04-29
'''
from micropython import const
from ustruct import unpack

from upy416 import DeviceI2C


class BMP280(DeviceI2C):
    USE_CASE_DROP         = const(4)
    USE_CASE_FLOOR        = const(3)
    USE_CASE_HANDHELD_DYN = const(1)
    USE_CASE_HANDHELD_LOW = const(0)
    USE_CASE_INDOOR       = const(5)
    USE_CASE_WEATHER      = const(2)

    def __init__(self, bus: int, sda: int, scl: int, use_case: int = USE_CASE_HANDHELD_LOW):
        super().__init__(bus, sda, scl, 0x76)
        power_mode, oversample, iir, standby = [[3,4,2,1],[3,2,4,0],[1,0,0,0],[3,2,2,2],[3,1,0,0],[3,4,4,0]][use_case]
        p_oversample, t_oversample = [[1,1],[2,1],[3,1],[4,1],[5,2]][oversample]
        self.i2c.writeto_mem(self.addr, 0xF5, bytearray([(iir << 2) + (standby << 5)]))
        self.i2c.writeto_mem(self.addr, 0xF4, bytearray([power_mode + (p_oversample << 2) + (t_oversample << 5)]))
        self._T1 = unpack('<H', self.i2c.readfrom_mem(self.addr, 0x88, 2))[0]
        self._T2 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x8A, 2))[0]
        self._T3 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x8C, 2))[0]
        self._P1 = unpack('<H', self.i2c.readfrom_mem(self.addr, 0x8E, 2))[0]
        self._P2 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x90, 2))[0]
        self._P3 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x92, 2))[0]
        self._P4 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x94, 2))[0] << 35
        self._P5 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x96, 2))[0]
        self._P6 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x98, 2))[0]
        self._P7 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x9A, 2))[0] << 4
        self._P8 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x9C, 2))[0]
        self._P9 = unpack('<h', self.i2c.readfrom_mem(self.addr, 0x9E, 2))[0]

    def read(self) -> tuple[float, float, float]:
        ''' Returns - pressure (Pa), temp (degC), temp (degF) '''
        data = self.i2c.readfrom_mem(self.addr, 0xF7, 6)
        p_raw = (data[0] << 12) + (data[1] << 4) + (data[2] >> 4)
        t_raw = (data[3] << 12) + (data[4] << 4) + (data[5] >> 4)
        t_fine = (self._T2 * ((t_raw >> 3) - (self._T1 << 1)) >> 11) \
            + (self._T3 * (((t_raw >> 4) - self._T1) ** 2 >> 12) >> 14)
        tmp = t_fine - 128_000
        tmp_sq = tmp ** 2
        try:
            p = (3125 * ((1_048_576 - p_raw << 31) - (self._P4 + (self._P5 * tmp << 17) + self._P6 * tmp_sq))) \
                // (self._P1 * ((1 << 47) + (self._P2 * tmp << 12) + (self._P3 * tmp_sq >> 8)) >> 33)
            p_Pa = (self._P7 + (((self._P8 * p >> 19) + (self._P9 * (p >> 13) ** 2 >> 25) + p) >> 8)) / 256
        except ZeroDivisionError:
            p_Pa = 0
        t_C = (t_fine * 5 + 128 >> 8) / 100
        t_F = t_C * 1.8 + 32
        return tuple(round(i, 1) for i in (p_Pa, t_C, t_F))

    def status(self) -> int:
        ''' Returns - 0: idle, 1: measuring, 2: updating registers '''
        stat = self.i2c.readfrom_mem(self.addr, 0xF3, 1)[0]
        if stat >> 3 & 1:
            return 1
        if stat & 1:
            return 2
        return 0
