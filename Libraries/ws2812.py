'''
c 2023-02-13
m 2023-02-21
'''
from machine import Pin
from neopixel import NeoPixel
import time


colors_lit = (
    blue       := (0, 0, 1),
    green      := (0, 1, 0),
    cyan       := (0, 1, 1),
    red        := (1, 0, 0),
    purple     := (1, 0, 1),
    chartreuse := (1, 1, 0),
    white      := (1, 1, 1),
    lavender   := (2, 1, 3),
    pink       := (3, 1, 1),
    yellow     := (3, 2, 0),
    orange     := (4, 1, 0),
)
off = (0, 0, 0)
colors = tuple([off] + list(colors_lit))


class WS2812Matrix:
    '''
    Assumes a single 32x8 matrix of WS2812 LEDs in the following layout:

    000 015 016 ...          ... 239 240 255
    001 014                          241 254
    002 013                          242 253
    003 012                          243 252
    004 011                          244 251
    005 010                          245 250
    006 009                          246 249
    007 008                          247 248
    '''
    def __init__(self, pin: int, width: int = 32, height: int = 8):
        self.pin = pin
        self.width = width
        self.height = height
        self.length = width * height
        self.np = NeoPixel(Pin(pin, Pin.OUT), self.length)
        self.valid_3x5 = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ !%^*()[]{}<>:;.,`/?+=-_\'\\°'

        self.matrix = []
        for i in range(self.width >> 1):
            a = 2 * self.height * i
            self.matrix.append(tuple(reversed(range(a, (a := a + self.height)))))
            self.matrix.append(tuple(range(a, a + self.height)))

    def update(self, update: bool = True):
        if update:
            self.np.write()

    def fill(self, color: tuple[int, int, int] = off, update: bool = False):
        for i in range(self.length):
            self.np[i] = color
        self.update(update)

    def pixel(self, loc: tuple[int, int] = (0, 0), color: tuple[int, int, int] = white, wrap: bool = False, update: bool = False):
        x, y = loc
        if not wrap and any([
            x < 0,
            x >= self.width,
            y < 0,
            y >= self.height
        ]):
            return
        while x < 0:
            x += self.width
        while x >= self.width:
            x -= self.width
        while y < 0:
            y += self.height
        while y >= self.height:
            y -= self.height
        self.np[self.matrix[x][y]] = color
        self.update(update)

    def rect(self, start: tuple[int, int] = (0, 0), width: int = 1, height: int = 1, color: tuple[int, int, int] = white, wrap: bool = False, update: bool = False):
        col = start[1]
        while col < height + start[1]:
            row = start[0]
            while row < width + start[0]:
                self.pixel((row, col), color, wrap)
                row += 1
            col += 1
        self.update(update)

    def ch_3x5(self, char, start: tuple[int, int] = (0, 0), color: tuple[int, int, int] = white, wrap: bool = False, update: bool = False):
        x, y = start
        if not len(char := str(char)) == 1:
            raise ValueError('char must be of length 1')
        if not char in self.valid_3x5:
            raise ValueError(f'char not valid, must be in: {self.valid_3x5}')

        if char == '!':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 3, color, wrap)  # top
            # self.pixels(((x + 1, y), (x + 1, y + 2), (x + 1, y + 3), (x + 1, y + 4)), color, wrap=wrap)
        # elif char == '"':
        # elif char == '#':
        # elif char == '$':
        elif char == '%':
            self.rect((x + 0, y + 4), 1, 1, color, wrap)  # top-left
            self.rect((x + 2, y + 3), 1, 2, color, wrap)  # top-right
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 2, color, wrap)  # bottom-left
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom-right
            # self.pixels(((x, y), (x + 2, y), (x, y + 1), (x + 1, y + 2), (x + 2, y + 3), (x, y + 4), (x + 2, y + 4)), color, wrap=wrap)
        # elif char == '&':
        elif char == "'":
            self.rect((x + 1, y + 3), 1, 2, color, wrap)
            # self.pixels(((x + 1, y + 3), (x + 1, y + 4)), color, wrap=wrap)
        elif char == '(':
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 3, color, wrap)  # middle
            self.rect((x + 2, y + 4), 1, 1, color, wrap)  # top
        elif char == ')':
            self.rect((x + 0, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 3, color, wrap)  # middle
            self.rect((x + 0, y + 4), 1, 1, color, wrap)  # top
        elif char == '*':
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # bottom-left
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # bottom-right
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 1, 1, color, wrap)  # top-left
            self.rect((x + 2, y + 4), 1, 1, color, wrap)  # top-right
        elif char == '+':
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 2), 3, 1, color, wrap)  # middle
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # top
        elif char == ',':
            self.rect((x + 0, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # top
        elif char == '-':
            self.rect((x + 0, y + 2), 3, 1, color, wrap)
        elif char == '.':
            self.rect((x + 1, y + 1), 1, 1, color, wrap)
        elif char == '/':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 2, color, wrap)  # right
        elif char == '0':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 4, color, wrap)  # right
        elif char == '1':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 4, color, wrap)  # middle
            self.rect((x + 0, y + 3), 1, 1, color, wrap)  # left
        elif char == '2':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 2), 3, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # right
        elif char == '3':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 2), 2, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == '4':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 2), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == '5':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 2), 3, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 3), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 1, color, wrap)  # right
        elif char == '6':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 2, color, wrap)  # right
        elif char == '7':
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 2, y + 0), 1, 4, color, wrap)  # right
        elif char == '8':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 4, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 4, color, wrap)  # right
        elif char == '9':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 2), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == ':':
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # top
        elif char == ';':
            self.rect((x + 0, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # top
        elif char == '<':
            self.rect((x + 1, y + 1), 2, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 3), 2, 1, color, wrap)  # top
        elif char == '=':
            self.rect((x + 0, y + 1), 3, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 3), 3, 1, color, wrap)  # top
        elif char == '>':
            self.rect((x + 0, y + 1), 2, 1, color, wrap)  # bottom
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 3), 2, 1, color, wrap)  # top
        elif char == '?':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # right
        # elif char == '@':
        elif char == 'A':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 4, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 4, color, wrap)  # right
        elif char == 'B':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 2, y + 1), 1, 1, color, wrap)  # bottom-right
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # top-right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'C':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 3, color, wrap)  # left
        elif char == 'D':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 3, color, wrap)  # right
        elif char == 'E':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'F':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'G':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 2, color, wrap)  # right
        elif char == 'H':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == 'I':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 3, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
        elif char == 'J':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 4, color, wrap)  # right
        elif char == 'K':
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom-right
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle-bottom
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # middle-top
            self.rect((x + 2, y + 4), 1, 1, color, wrap)  # top-right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'L':
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # bottom
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # left
        elif char == 'M':
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # middle
        elif char == 'N':
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
            self.rect((x + 1, y + 2), 1, 2, color, wrap)  # middle
        elif char == 'O':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 3, color, wrap)  # right
        elif char == 'P':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # right
        elif char == 'Q':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 1), 3, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 3, color, wrap)  # right
        elif char == 'R':
            self.rect((x + 2, y + 0), 1, 2, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # top-right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'S':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 3), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 1, color, wrap)  # right
        elif char == 'T':
            self.rect((x + 1, y + 0), 1, 4, color, wrap)  # middle
            self.rect((x + 0, y + 4), 3, 1, color, wrap)  # top
        elif char == 'U':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == 'V':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 1), 1, 4, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 4, color, wrap)  # right
        elif char == 'W':
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle
        elif char == 'X':
            self.rect((x + 0, y + 0), 1, 2, color, wrap)  # bottom-left
            self.rect((x + 2, y + 0), 1, 2, color, wrap)  # bottom-right
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 3), 1, 2, color, wrap)  # top-left
            self.rect((x + 2, y + 3), 1, 2, color, wrap)  # top-right
        elif char == 'Y':
            self.rect((x + 1, y + 0), 1, 3, color, wrap)  # middle
            self.rect((x + 0, y + 3), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 2, color, wrap)  # right
        elif char == 'Z':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 2, color, wrap)  # right
        elif char == '[':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 3, color, wrap)  # middle
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
        elif char == '\\':
            self.rect((x + 0, y + 3), 1, 2, color, wrap)  # left
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 2, y + 0), 1, 2, color, wrap)  # right
        elif char == ']':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 3, color, wrap)  # middle
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
        elif char == '^':
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 3), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # right
        elif char == '_':
            self.rect((x + 0, y + 0), 3, 1, color, wrap)
        elif char == '`':
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 4), 1, 1, color, wrap)  # top
        elif char == 'a':
            self.rect((x + 0, y + 0), 3, 2, color, wrap)  # bottom
            self.rect((x + 0, y + 3), 3, 1, color, wrap)  # top
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # right
        elif char == 'b':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 2, 1, color, wrap)  # top
            self.rect((x + 2, y + 1), 1, 1, color, wrap)  # right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'c':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
        elif char == 'd':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 5, color, wrap)  # right
        elif char == 'e':
            self.rect((x + 0, y + 2), 3, 2, color, wrap)  # top
            self.rect((x + 0, y + 0), 3, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 1), 1, 1, color, wrap)  # left
        elif char == 'f':
            self.rect((x + 1, y + 0), 1, 5, color, wrap)  # middle
            self.rect((x + 2, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # right
        elif char == 'g':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 3), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 3, color, wrap)  # right
        elif char == 'h':
            self.rect((x + 1, y + 2), 2, 1, color, wrap)  # top
            self.rect((x + 2, y + 0), 1, 2, color, wrap)  # right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'i':
            self.rect((x + 1, y + 0), 1, 3, color, wrap)  # bottom
            self.rect((x + 1, y + 4), 1, 1, color, wrap)  # top
        elif char == 'j':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 2, y + 4), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 1), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 2, color, wrap)  # right
        elif char == 'k':
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom-right
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle-bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle-top
            self.rect((x + 2, y + 3), 1, 1, color, wrap)  # top-right
            self.rect((x + 0, y + 0), 1, 5, color, wrap)  # left
        elif char == 'l':
            self.rect((x + 1, y + 0), 1, 5, color, wrap)  # middle
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # right
        elif char == 'm':
            self.rect((x + 1, y + 1), 1, 2, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 3, color, wrap)  # right
        elif char == 'n':
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 3, color, wrap)  # right
        elif char == 'o':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 3, color, wrap)  # right
        elif char == 'p':
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 4, color, wrap)  # left
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # right
        elif char == 'q':
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # top
            self.rect((x + 2, y + 0), 1, 4, color, wrap)  # left
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # right
        elif char == 'r':
            self.rect((x + 1, y + 2), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
        elif char == 's':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 3), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 2), 2, 1, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 1, color, wrap)  # right
        elif char == 't':
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 0), 1, 5, color, wrap)  # middle
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # left
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # right
        elif char == 'u':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 3, color, wrap)  # right
        elif char == 'v':
            self.rect((x + 1, y + 0), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 1), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 2, color, wrap)  # right
        elif char == 'w':
            self.rect((x + 1, y + 0), 1, 2, color, wrap)  # middle
            self.rect((x + 0, y + 0), 1, 3, color, wrap)  # left
            self.rect((x + 2, y + 0), 1, 3, color, wrap)  # right
        elif char == 'x':
            self.rect((x + 0, y + 0), 1, 1, color, wrap)  # bottom-left
            self.rect((x + 2, y + 0), 1, 1, color, wrap)  # bottom-right
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # top-left
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # top-right
        elif char == 'y':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 2), 1, 1, color, wrap)  # middle
            self.rect((x + 0, y + 3), 1, 2, color, wrap)  # left
            self.rect((x + 2, y + 1), 1, 4, color, wrap)  # right
        elif char == 'z':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 0, y + 3), 2, 1, color, wrap)  # top
            self.rect((x + 1, y + 2), 2, 1, color, wrap)  # left
            self.rect((x + 0, y + 1), 1, 1, color, wrap)  # right
        elif char == '{':
            self.rect((x + 1, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle-bottom
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # middle-top
            self.rect((x + 1, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 0, y + 2), 1, 1, color, wrap)  # left
        elif char == '|':
            self.rect((x + 1, y + 0), 1, 5, color, wrap)
        elif char == '}':
            self.rect((x + 0, y + 0), 2, 1, color, wrap)  # bottom
            self.rect((x + 1, y + 1), 1, 1, color, wrap)  # middle-bottom
            self.rect((x + 1, y + 3), 1, 1, color, wrap)  # middle-top
            self.rect((x + 0, y + 4), 2, 1, color, wrap)  # top
            self.rect((x + 2, y + 2), 1, 1, color, wrap)  # right
        # elif char == '~':
        elif char == '°':
            self.rect((x + 0, y + 3), 2, 2, color)
        else:
            pass
        self.update(update)

    def str_3x5(self, text, start: tuple[int, int] = (0, 0), color: tuple[int, int, int] = white, gap: int = 1, wrap: bool = False, update: bool = False):
        text = str(text)
        x, y = start
        for char in text:
            self.ch_3x5(
                char=char,
                start=(x, y),
                color=color,
                wrap=wrap
            )
            x += 3 + gap
        self.update(update)

    def pixels(self, coords: tuple, color: tuple = white, colors: tuple = (), wrap: bool = False, update: bool = False):
        def wrap_coords(coords: tuple) -> tuple:
            if wrap:
                print('wrapping')
                x, y = coords
                while x < 0:
                    x += self.width
                while x >= self.width:
                    x -= self.width
                while y < 0:
                    y += self.height
                while y >= self.height:
                    y -= self.height
                return x, y
            return coords

        if colors:
            if not len(coords) == len(colors):
                raise ValueError('colors, if provided, must be same length as coords')
            for i, pair in enumerate(coords):
                x, y = wrap_coords(pair)
                try:
                    self.np[self.matrix[x][y]] = colors[i]
                except IndexError:
                    pass
        else:
            for pair in coords:
                # x, y = wrap_coords(pair)
                x, y = pair
                try:
                    self.np[self.matrix[x][y]] = color
                except IndexError:
                    pass
        self.update(update)


m = WS2812Matrix(14)

# text = 'Hi! You look lonely. Maybe cheer up a bit? Sad fucker can\'t even read straight, let alone homosexually...'
text = '!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\'!%\''
gap = 1

len_text = len(text)
len_pixels_text = (3 * len_text) + (gap * (len_text - 1))
while True:
    for i, x in enumerate(range(m.width, -len_pixels_text, -1)):
        m.str_3x5(
            text=text,
            start=(x, 3),
            color=red,
            gap=gap,
            wrap=False,
            update=True
        )
        time.sleep_ms(50)
        m.fill(update=True)

# coords = (
#     (0, 0),
#     (1, 1),
#     (2, 2)
# )

# m.pixels(
#     coords=coords,
#     update=True
# )

# m.ch_3x5('\'', (1, 2), green, update=True)