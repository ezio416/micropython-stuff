'''
Library for nRF24L01+ wireless module
Adapted from official micropython driver
c 2023-04-29
m 2023-04-29
'''
from machine import SPI, Pin
from micropython import const
from time import sleep_ms, sleep_us, ticks_diff, ticks_ms


_REG_DYN_PAYLOAD      = const(0x1C)
_REG_EN_RXADDR        = const(0x02)
_REG_RF_CHANNEL       = const(0x05)
_REG_RF_SETUP         = const(0x06)
_REG_RX_ADDR_P0       = const(0x0A)
_REG_RX_PW_P0         = const(0x11)
_REG_SETUP_ADDR_WIDTH = const(0x03)
_REG_SETUP_RETR       = const(0x04)
_REG_TX_ADDR          = const(0x10)

_REG_CONFIG = const(0x00)
_CRCO       = const(0x04)  # CRC encoding scheme; 0=1 byte, 1=2 bytes
_ENABLE_CRC = const(0x08)
_PRIM_RX    = const(0x01)  # RX/TX control; 0=PTX, 1=PRX
_PWR_UP     = const(0x02)  # 1=power up, 0=power down

_REG_STATUS = const(0x07)
_MAX_RT     = const(0x10)  # max retransmits reached; write 1 to clear
_RX_DR      = const(0x40)  # RX data ready; write 1 to clear
_TX_DS      = const(0x20)  # TX data sent; write 1 to clear

_REG_FIFO_STATUS = const(0x17)
_RX_EMPTY        = const(0x01)  # 1 if RX FIFO is empty

_READ_RX_PAYLOAD  = const(0x61)
_WRITE_TX_PAYLOAD = const(0xA0)
_FLUSH_TX_FIFO    = const(0xE1)
_FLUSH_RX_FIFO    = const(0xE2)


class NRF:
    POWER_0    = const(0x00)  # -18 dBm
    POWER_1    = const(0x02)  # -12 dBm
    POWER_2    = const(0x04)  # -6 dBm
    POWER_3    = const(0x06)  # 0 dBm
    SPEED_250K = const(0x20)
    SPEED_1M   = const(0x00)
    SPEED_2M   = const(0x08)

    def __init__(self, bus: int, sck: int, mosi: int, miso: int, cs: int, ce: int,
                 channel: int = 46, payload_size: int = 16, power: int = POWER_3, speed: int = SPEED_2M):
        assert payload_size <= 32
        self.spi = SPI(bus, baudrate=4_000_000, sck=Pin(sck), mosi=Pin(mosi), miso=Pin(miso))
        self.cs = Pin(cs, Pin.OUT)
        self.cs.value(1)
        self.ce = Pin(ce, Pin.OUT)
        self.ce.value(0)
        self.buf = bytearray(1)
        self.payload_size = payload_size
        self.pipe0_read_addr = None
        sleep_ms(5)
        self._reg_write(_REG_SETUP_ADDR_WIDTH, 0b11)
        if self._reg_read(_REG_SETUP_ADDR_WIDTH) != 0b11:
            raise OSError('nRF24L01+ not responding')
        self._reg_write(_REG_DYN_PAYLOAD, 0)  # disable dynamic payloads
        # auto retransmit delay: 1750us
        # auto retransmit count: 8
        self._reg_write(_REG_SETUP_RETR, (6 << 4) | 8)
        self.set_power_speed(power, speed)
        self._set_crc(2)
        self._reg_write(_REG_STATUS, _RX_DR | _TX_DS | _MAX_RT)
        self._set_channel(channel)
        self._flush_rx()
        self._flush_tx()

    def data_available(self) -> bool:
        return not bool(self._reg_read(_REG_FIFO_STATUS) & _RX_EMPTY)

    def _flush_rx(self) -> None:
        self.cs.value(0)
        self.spi.readinto(self.buf, _FLUSH_RX_FIFO)
        self.cs.value(1)

    def _flush_tx(self) -> None:
        self.cs.value(0)
        self.spi.readinto(self.buf, _FLUSH_TX_FIFO)
        self.cs.value(1)

    def open_rx_pipe(self, address: bytes, pipe_id: int) -> None:
        '''
        pipe 0 and 1 have 5 byte address
        pipes 2-5 use same 4 most-significant bytes as pipe 1, plus 1 extra byte
        '''
        assert len(address) == 5
        assert 0 <= pipe_id <= 5
        if pipe_id == 0:
            self.pipe0_read_addr = address
        if pipe_id < 2:
            self._reg_write_bytes(_REG_RX_ADDR_P0 + pipe_id, address)
        else:
            self._reg_write(_REG_RX_ADDR_P0 + pipe_id, address[0])
        self._reg_write(_REG_RX_PW_P0 + pipe_id, self.payload_size)
        self._reg_write(_REG_EN_RXADDR, self._reg_read(_REG_EN_RXADDR) | (1 << pipe_id))

    def open_tx_pipe(self, address: bytes) -> None:
        assert len(address) == 5
        self._reg_write_bytes(_REG_RX_ADDR_P0, address)
        self._reg_write_bytes(_REG_TX_ADDR, address)
        self._reg_write(_REG_RX_PW_P0, self.payload_size)

    def recv(self) -> bytes:
        self.cs.value(0)
        self.spi.readinto(self.buf, _READ_RX_PAYLOAD)
        buf = self.spi.read(self.payload_size)
        self.cs.value(1)
        self._reg_write(_REG_STATUS, _RX_DR)
        return buf

    def _reg_read(self, reg: int) -> int:
        self.cs.value(0)
        self.spi.readinto(self.buf, reg)
        self.spi.readinto(self.buf)
        self.cs.value(1)
        return self.buf[0]

    def _reg_write(self, reg: int, value: int) -> int:
        self.cs.value(0)
        self.spi.readinto(self.buf, 0x20 | reg)
        ret = self.buf[0]
        self.spi.readinto(self.buf, value)
        self.cs.value(1)
        return ret

    def _reg_write_bytes(self, reg: int, buf: bytes) -> int:
        self.cs.value(0)
        self.spi.readinto(self.buf, 0x20 | reg)
        self.spi.write(buf)
        self.cs.value(1)
        return self.buf[0]

    def send(self, buf: bytes, timeout_ms: int = 500) -> bool:
        self._send_start(buf)
        start = ticks_ms()
        result = 0
        while result == 0 and ticks_diff(ticks_ms(), start) < timeout_ms:
            result = self._send_result()
        return bool(result)

    def _send_result(self) -> int:
        ''' returns 0 for fail, 1 if still in progress, 2 for success '''
        if not (self._reg_read(_REG_STATUS) & (_TX_DS | _MAX_RT)):
            return 1
        status = self._reg_write(_REG_STATUS, _RX_DR | _TX_DS | _MAX_RT)
        self._reg_write(_REG_CONFIG, self._reg_read(_REG_CONFIG) & ~_PWR_UP)
        return 2 if status & _TX_DS else 0

    def _send_start(self, buf: bytes) -> None:
        self._reg_write(_REG_CONFIG, (self._reg_read(_REG_CONFIG) | _PWR_UP) & ~_PRIM_RX)
        sleep_us(150)
        self.cs.value(0)
        self.spi.readinto(self.buf, _WRITE_TX_PAYLOAD)
        self.spi.write(buf)
        if len(buf) < self.payload_size:
            self.spi.write(b'\x00' * (self.payload_size - len(buf)))
        self.cs.value(1)
        self.ce.value(1)
        sleep_us(15)  # needs to be >10us
        self.ce.value(0)

    def _set_crc(self, length: int) -> None:
        assert 0 <= length <= 2
        config = self._reg_read(_REG_CONFIG) & ~(_CRCO | _ENABLE_CRC)
        if length == 0:
            pass
        elif length == 1:
            config |= _ENABLE_CRC
        else:
            config |= _ENABLE_CRC | _CRCO
        self._reg_write(_REG_CONFIG, config)

    def _set_channel(self, channel: int) -> None:
        self._reg_write(_REG_RF_CHANNEL, min(channel, 125))

    def set_power_speed(self, power: int, speed: int) -> None:
        assert power in (self.POWER_0, self.POWER_1, self.POWER_2, self.POWER_3)
        assert speed in (self.SPEED_250K, self.SPEED_1M, self.SPEED_2M)
        setup = self._reg_read(_REG_RF_SETUP) & 0b1101_0001
        self._reg_write(_REG_RF_SETUP, setup | power | speed)

    def start_listening(self) -> None:
        self._reg_write(_REG_CONFIG, self._reg_read(_REG_CONFIG) | _PWR_UP | _PRIM_RX)
        self._reg_write(_REG_STATUS, _RX_DR | _TX_DS | _MAX_RT)
        if self.pipe0_read_addr is not None:
            self._reg_write_bytes(_REG_RX_ADDR_P0, self.pipe0_read_addr)
        self._flush_rx()
        self._flush_tx()
        self.ce.value(1)
        sleep_us(130)

    def stop_listening(self) -> None:
        self.ce.value(0)
        self._flush_tx()
        self._flush_rx()


'''Test for nrf24l01 module'''
# Addresses are in little-endian format. They correspond to big-endian
# 0xf0f0f0f0e1, 0xf0f0f0f0d2
pipes = (b'\xe1\xf0\xf0\xf0\xf0', b'\xd2\xf0\xf0\xf0\xf0')

from ustruct import pack, unpack

def nrf_sender():
    nrf = NRF(0, 6, 7, 4, 5, 8, channel=70, payload_size=12)
    nrf.open_tx_pipe(pipes[0])
    nrf.open_rx_pipe(pipes[1], 1)
    nrf.start_listening()
    num_needed = 16
    num_successes = 0
    num_failures = 0
    count = 0
    print(f'NRF24L01 sender mode, sending {num_needed} packets...')
    start_time = ticks_ms()

    while num_successes < num_needed and num_failures < num_needed:
        nrf.stop_listening()
        count += 1
        co2 = 24_567
        hum = 47
        hum_ch = chr(hum)
        pres = 83_456
        temp = -27.9
        temp10x = int(temp * 10)
        tvoc = 2543
        print('sending:', count, co2, hum_ch, pres, temp10x, tvoc)
        send_time = ticks_ms()
        buf = pack('HHsHhH', count, co2, hum_ch, pres, temp10x, tvoc)
        print(buf)
        while not nrf.data_available():
            nrf.stop_listening()
            while not nrf.send(buf):
                pass
            print('.', end='')
            nrf.start_listening()
            sleep_ms(100)
        # start_time = ticks_ms()
        # timeout = False
        # while not (nrf.data_available() or timeout):
        #     if ticks_diff(ticks_ms(), start_time) > 500:
        #         timeout = True
        # if timeout:
        #     print('timed out')
        #     num_failures += 1
        # else:
        print()
        resp = unpack('HHsHhH', nrf.recv())
        print(f'got response (roundtrip {ticks_diff(ticks_ms(), send_time)} ms): {resp} ===============================')
        num_successes += 1
        sleep_ms(250)
    print(f'done pinging after {ticks_diff(ticks_ms(), start_time)} ms; successes: {num_successes}, failures: {num_failures}')


nrf_sender()
