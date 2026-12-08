'''
c 2023-02-25
m 2023-02-25
'''
from micropython import const

# from upy416 import DeviceI2C
from machine import I2C, Pin, RTC
class DeviceI2C:
    def __init__(self, bus: int, sda: int, scl: int, addr: int):
        self.bus = bus
        self.sda = sda
        self.scl = scl
        self.addr = addr
        self.i2c = I2C(bus, sda=Pin(sda), scl=Pin(scl))


# VL53LDK_DEFAULT_ADDRESS = const(0x52)
VL53LDK_DEFAULT_ADDRESS = const(0x29)
class VL53L0X(DeviceI2C):
    def __init__(self, bus: int, sda: int, scl: int, addr: int = VL53LDK_DEFAULT_ADDRESS):
        super(VL53L0X, self).__init__(bus, sda, scl, addr)

    def verify(self) -> bool:
        if all([
            self.i2c.readfrom_mem(self.addr, 0xC0, 3) == b'\xee\xaa\x10',
            self.i2c.readfrom_mem(self.addr, 0x51, 2) == b'\x00\x99',
            self.i2c.readfrom_mem(self.addr, 0x61, 2) == b'\x00\x00',
        ]):
            return True
        return False

    

v = VL53L0X(1, 14, 15)
print(res := v.i2c.readfrom_mem(v.addr, 0x88, 1))
print(f'0x{res.hex()}')