'''
Library for DS1307 RTC sensor + AT24C32N EEPROM
Adapted from https://github.com/mcauser/micropython-tinyrtc-i2c
c 2023-01-29
m 2023-04-29
'''
from micropython import const

from upy416 import DeviceRTC


class DS1307(DeviceRTC):
    CHIP_HALT    = const(128)
    REG_CONTROL  = const(0x07)
    REG_DATETIME = const(0x00)  # 0x00-0x06
    REG_RAM      = const(0x08)  # 0x08-0x3F

    def __init__(self, bus: int, sda: int, scl: int):
        super().__init__(bus, sda, scl, 0x68)
        self._halt = False

    def _bcd_to_decimal(self, value):
        ''' Convert binary coded decimal (BCD) to decimal '''
        return ((value >> 4) * 10) + (value & 0x0F)

    def _decimal_to_bcd(self, value):
        ''' Convert decimal to binary coded decimal (BCD) '''
        return (value // 10) << 4 | (value % 10)

    def get(self) -> tuple[int, int, int, int, int, int]:
        '''
        Get device datetime
        (year, month, day, hour, minute, second)
        '''
        buf = self.i2c.readfrom_mem(self.addr, self.REG_DATETIME, 7)
        return (
            self._bcd_to_decimal(buf[6]) + 2000,  # year
            self._bcd_to_decimal(buf[5]),         # month
            self._bcd_to_decimal(buf[4]),         # day
            self._bcd_to_decimal(buf[2]),         # hour
            self._bcd_to_decimal(buf[1]),         # minute
            self._bcd_to_decimal(buf[0] & 0x7F),  # second
        )

    def halt(self, val=None):
        ''' Power up, power down, or check status '''
        if val is None:
            return self._halt
        reg = self.i2c.readfrom_mem(self.addr, self.REG_DATETIME, 1)[0]
        if val:
            reg |= self.CHIP_HALT
        else:
            reg &= ~self.CHIP_HALT
        self._halt = bool(val)
        self.i2c.writeto_mem(self.addr, self.REG_DATETIME, bytearray([reg]))

    def set(self, datetime: tuple) -> tuple[int, int, int, int, int, int]:
        '''
        Set device datetime, also return it
        (year, month, day, hour, minute, second)
        '''
        buf = bytearray(7)
        buf[6] = self._decimal_to_bcd(datetime[0] - 2000)  # year
        buf[5] = self._decimal_to_bcd(datetime[1])         # month
        buf[4] = self._decimal_to_bcd(datetime[2])         # day
        buf[2] = self._decimal_to_bcd(datetime[3])         # hour
        buf[1] = self._decimal_to_bcd(datetime[4])         # minute
        buf[0] = self._decimal_to_bcd(datetime[5]) & 0x7F  # second, msb = CH, 1=halt, 0=go
        if self._halt:
            buf[0] |= (1 << 7)
        self.i2c.writeto_mem(self.addr, self.REG_DATETIME, buf)
        return self.get()
