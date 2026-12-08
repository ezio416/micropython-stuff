'''
Library for SGP30 sensor (air quality)
Adapted from https://github.com/alexmrqt/micropython-sgp30
c 2023-04-12
m 2023-04-29
'''
from math import exp
from micropython import const
from time import sleep

from upy416 import DeviceI2C


class SGP30(DeviceI2C):
    CRC8_INIT       = const(0xFF)
    CRC8_POLYNOMIAL = const(0x31)
    FEATURE_SET_0   = const(0x0020)
    FEATURE_SET_1   = const(0x0022)
    WORD_LEN        = const(2)

    def __init__(self, bus: int, sda: int, scl: int, noprint: bool = False):
        super().__init__(bus, sda, scl, 0x58)
        self.serial = self._profile([0x36, 0x82], 0.01, 3)
        feature_set = self._profile([0x20, 0x2f], 0.01, 1)
        if feature_set[0] not in (self.FEATURE_SET_0, self.FEATURE_SET_1):
            raise RuntimeError('SGP30 Not detected')
        self._profile([0x20, 0x03], 0.01, 0)  # init sensor
        self._profile([0x20, 0x03], 0.01, 0)  # need to init twice after power loss
        if not noprint:
            print('Waiting 15 seconds for SGP30 init')
        sleep(15)

    def _crc_8(self, data):
        ''' Calculate 8-Bit checksum with given polynomial '''
        crc = self.CRC8_INIT
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x80:
                    crc = (crc << 1) ^ self.CRC8_POLYNOMIAL
                else:
                    crc <<= 1
        return crc & 0xFF

    def _profile(self, command: list, delay: float, reply_size: int) -> list:
        ''' Run an SGP command query, get a reply, and CRC results if necessary '''
        self.i2c.writeto(self.addr, bytes(command))
        sleep(delay)
        if not reply_size:
            return []
        crc_result = bytearray(reply_size * (self.WORD_LEN + 1))
        self.i2c.readfrom_into(self.addr, crc_result)
        result = []
        for i in range(reply_size):
            word = (crc_result[3 * i], crc_result[3 * i + 1])
            if self._crc_8(word) != crc_result[3 * i + 2]:
                raise RuntimeError('CRC Error')
            result.append(word[0] << 8 | word[1])
        return result

    def read(self) -> list[int]:
        return self._profile([0x20, 0x08], 0.05, 2)

    def _set_hum(self, gramsPM3) -> None:
        ''' Set the humidity in g/m3 for eCO2 and TVOC compensation algorithm '''
        buffer = []
        for value in [int(gramsPM3 * 256)]:
            arr = [value >> 8, value & 0xFF]
            arr.append(self._crc_8(arr))
            buffer += arr
        self._profile([0x20, 0x61] + buffer, 0.01, 0)

    def set_rel_hum(self, rh, temp) -> None:
        ''' Set the relative humidity in % for eCO2 and TVOC compensation algorithm '''
        # Formula from 'Generic SGP Driver Integration for Software I2C'
        gramsPM3 = rh / 100.0 * 6.112 * exp(17.62 * temp / (243.12 + temp))
        gramsPM3 *= 216.7 / (273.15 + temp)
        self._set_hum(gramsPM3)
