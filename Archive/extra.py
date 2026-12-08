
def rnd(num, digits):
    return int(num * (order := 10 ** digits)) / order


def space_fill(s, width):
    return '{: >{w}}'.format(s, w=width)

SSD1306_12832_DEFAULT_ADDRESS = const(0x3C)