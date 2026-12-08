'''
c 2023-04-25
m 2023-04-26
'''
from epd_4in2 import EPD_4in2 as EPD
from writer import CenterWriter, Writer
import fonts.bahnschrift30 as font


spi_bus = 0
busy    = 8
rst     = 7
dc      = 6
cs      = 5
clk     = 2
din     = 3
epd = EPD(spi_bus, busy, rst, dc, cs, clk, din)

# cw = CenterWriter(epd, font)
# text = 'nobody knew me\nuntil I robbed\nthe museum\n\n1234567890'
# text = '!"#$%&\'()*+,-./\n0123456789:;<=>?@\nABCDEFGHIJKLM\nNOPQRSTUVWXYZ[\\]^_`\nabcdefghijklm\nnopqrstuvwxyz{|}~\n£¬°Ωαβγδθλμπωϕ'
# cw.centered_lines(text, 10)

w = Writer(epd, font)
w.print_string('where am I?', 40, 20)
w.print_string('you\'re alone', 150, 250)

epd.show()
epd.sleep()
