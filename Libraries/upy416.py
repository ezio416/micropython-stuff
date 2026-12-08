'''
Library for other sensor libraries
c 2023-01-28
m 2023-02-19
'''
from machine import I2C, Pin, RTC
from time import gmtime, mktime


class DeviceI2C:
    def __init__(self, bus: int, sda: int, scl: int, addr: int):
        self.bus = bus
        self.sda = sda
        self.scl = scl
        self.addr = addr
        self.i2c = I2C(bus, sda=Pin(sda), scl=Pin(scl))


class DeviceRTC(DeviceI2C):
    def __init__(self, bus: int, sda: int, scl: int, addr: int):
        super().__init__(bus, sda, scl, addr)

    def get(self) -> tuple[int, int, int, int, int, int]:
        return (0,) * 6

    def set(self, datetime: tuple) -> tuple[int, int, int, int, int, int]:
        return (0,) * 6


class Time:
    @staticmethod
    def now(tz_offset: float = 0) -> tuple[int, int, int, int, int, int]:
        return tuple(gmtime(int(Time.now_unix() + (tz_offset * 3600)))[:6])

    @staticmethod
    def now_unix() -> int:
        now = gmtime()
        return mktime((now[0], now[1], now[2], now[3], now[4], now[5], 0, 0))

    @staticmethod
    def set_from_rtc(device: DeviceRTC) -> tuple[int, int, int, int, int, int]:
        ddt = device.get()
        RTC().datetime((ddt[0], ddt[1], ddt[2], 0, ddt[3], ddt[4], ddt[5], 0))
        return Time.now()


def zpad(thing, width: int):
    return '{:0>{w}}'.format(thing, w=width)
