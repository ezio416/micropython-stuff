'''Test for nrf24l01 module'''
from machine import I2C, Pin
from time import sleep_ms
from ustruct import pack, unpack

from nrf24l01 import NRF
from ssd1306 import SSD1306_I2C

# Addresses are in little-endian format. They correspond to big-endian
# 0xf0f0f0f0e1, 0xf0f0f0f0d2
pipes = (b'\xe1\xf0\xf0\xf0\xf0', b'\xd2\xf0\xf0\xf0\xf0')


def nrf_receiver():
    nrf = NRF(0, 6, 7, 4, 5, 12, channel=70, payload_size=12)
    nrf.open_tx_pipe(pipes[1])
    nrf.open_rx_pipe(pipes[0], 1)
    nrf.start_listening()
    ssd = SSD1306_I2C(128, 64, I2C(0, sda=Pin(20), scl=Pin(21)))
    ssd.text('recv waiting...', 0, 0)
    ssd.show()
    print('NRF24L01 receiver mode, waiting for packets... (ctrl-C to stop)')

    last_count = 0
    respond_attempts = 0
    while True:
        if nrf.data_available():
            count, co2, hum_ch, pres, temp10x, tvoc = (0,) * 6
            while nrf.data_available():
                buf = nrf.recv()
                resp = unpack('HHsHhH', buf)
                print(resp)
                (count, co2, hum_ch, pres, temp10x, tvoc) = resp
                if count != last_count:
                    respond_attempts = 0
                respond_attempts += 1
                t = 'received:'
                print(t, count, co2, hum_ch, pres, temp10x, tvoc)
                ssd.fill(0)
                ssd.text(t, 0, 16)
                ssd.text(str(count), 0, 24)
                ssd.show()
                sleep_ms(15)
            sleep_ms(10)
            nrf.stop_listening()
            buf = pack('HHsHhH', count, co2, hum_ch, pres, temp10x, tvoc)
            while not nrf.send(buf):
                pass
            print(f'sent response (attempt {respond_attempts})')
            ssd.text('sent', 0, 32)
            ssd.show()
            last_count = count
            nrf.start_listening()


nrf_receiver()
