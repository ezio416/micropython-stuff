# c 2023-04-15


from machine import Pin
import network
import socket
import time


def connect(ssid: str, pasw: str, wait_time: int = 10) -> network.WLAN:
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, pasw)

    while wait_time > 0:
        print('stat | waiting for connection...')
        time.sleep(1)
        status = wlan.status()
        if 3 <= status < 0:
            break
        wait_time -= 1
    if wlan.status() != 3:
        raise RuntimeError('connection failed')

    print('stat | connected')
    return wlan


def serve(sock: socket.socket) -> None:
    led = Pin('LED', Pin.OUT)
    while True:
        client = sock.accept()[0]
        req = str(client.recv(1024))
        try:
            req = req.split()[1]
        except IndexError:
            pass
        print(f'req  | {req}')

        if req == '/on?':
            led.on()
        elif req == '/off?':
            led.off()

        html = f'''<!DOCTYPE html>
            <html>
                <body>
                    <form action="./on">
                        <input type="submit" value="on" />
                    </form>
                    <form action="./off">
                        <input type="submit" value="off" />
                    </form>
                </body>
            </html>
            '''
        client.send(html)
        client.close()


ssid = ''
pasw = ''
wlan = connect(ssid, pasw)

ip = wlan.ifconfig()[0]
print(f'ip   | {ip}')
if ip is None:
    raise Exception('no ip!')

addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
print(f'addr | {addr}')
sock = socket.socket()
sock.bind(addr)
sock.listen(1)
print(f'sock | {sock}')
serve(sock)
