'''
c 2023-04-25
m 2023-04-26
'''
from writer3 import Writer


class CenterWriter(Writer):
    def __init__(self, device, font):
        super().__init__(device, font)
        self.clip_horiz = True
        self.clip_vert = True
        self.vert_spacing = 0
        self.vert_offset = 0
        self.wrap = False

    def centered_lines(self, lines, invert: bool = False):
        total_height = (self.font_height + self.vert_spacing) * len(lines) - self.vert_spacing
        row = ((self.device.height - total_height) >> 1) + self.vert_offset
        if row < 0 or (row + total_height) >= self.device.height:
            raise ValueError('vertical limit exceeded')

        for line in lines:
            length = self.string_len(line)
            col = (self.device.width - length) // 2 if length < self.device.width else 0

            self.row = row
            self.col = col
            self.print_string(line, invert)

            row += (self.font_height + self.vert_spacing)
            if row >= self.device.height:
                break
