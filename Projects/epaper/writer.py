'''
c 2023-04-25
m 2023-04-26
'''
from framebuf import FrameBuffer, MONO_HLSB, MONO_HMSB


class Writer():
    def __init__(self, device, font):
        if not font.hmap():
            raise ValueError('font must be horizontally mapped')
        if font.height() >= device.height or font.max_width() >= device.width:
            raise ValueError('font too large for screen')
        self.char_height = 0
        self.char_pos = 0
        self.char_width = 0
        self.clip_horiz = False
        self.clip_vert = False
        self.clip_width = 0
        self.col = 0
        self.device = device
        self.font = font
        self.font_height = font.height()
        self.glyph = None
        self.map = MONO_HMSB if font.reverse() else MONO_HLSB
        self.row = 0
        self.tab = 4
        self.wrap = True

    def _get_char(self, char: str, recurse: bool) -> None:
        if not recurse:
            if char == '\n':
                self.char_pos = 0
            elif char == '\t':
                nspaces = self.tab - (self.char_pos % self.tab)
                if nspaces == 0:
                    nspaces = self.tab
                while nspaces:
                    nspaces -= 1
                    self._print_char(' ', recurse=True)
                self.glyph = None
                return
        self.glyph = None
        if char == '\n':
            self._new_line()
            return
        glyph, char_height, char_width = self.font.get_ch(char)
        printable_cols = None
        if self.row + char_height > self.device.height:
            if self.clip_vert:
                return
            self._new_line()
        if (overhang := self.col + char_width - self.device.width) > 0:
            if self.clip_horiz or self.wrap:
                if (printable_cols := char_width - overhang) <= 0:
                    return
            else:
                self._new_line()
        self.glyph = glyph
        self.char_height = char_height
        self.char_width = char_width
        self.clip_width = char_width if printable_cols is None else printable_cols

    def _new_line(self) -> None:
        if (margin := self.device.height - self.row) < 0 and not self.clip_vert:
            self.device.scroll(0, margin)
            self.device.fill_rect(0, self.device.height + margin, self.device.width, abs(margin), 1)

    def _print_char(self, char: str, invert: bool = False, recurse: bool = False) -> None:
        self._get_char(char, recurse)
        if self.glyph is None:
            return
        buf = bytearray(self.glyph)
        if not invert:  # invert is backwards for black-on-white
            for i, byte in enumerate(buf):
                buf[i] = 0xFF & ~ byte
        self.device.blit(FrameBuffer(buf, self.clip_width, self.char_height, self.map), self.col, self.row, 1)
        self.col += self.char_width
        self.char_pos += 1

    def _print_line(self, string: str, invert: bool) -> None:
        r_str = None
        if self.wrap and self._string_len(string, overhang=True):
            pos = 0
            l_str = string[:]
            while self._string_len(l_str, overhang=True):
                pos = l_str.rfind(' ')
                l_str = l_str[:pos].rstrip()
            if pos > 0:
                r_str = string[pos + 1:]
                string = l_str
        for char in string:
            self._print_char(char, invert)
        if r_str is not None:
            self._print_char('\n')
            self._print_line(r_str, invert)

    def print_string(self, string: str, x = None, y = None, invert: bool = False) -> None:
        state = None
        if x or y:
            state = self.row, self.col
            if x:
                if x < 0 or x >= self.device.width:
                    raise ValueError('x outside of screen bounds')
                self.col = x
            if y:
                if y < 0 or y >= self.device.height:
                    raise ValueError('y outside of screen bounds')
                self.row = y
        last = len(lines := string.split('\n')) - 1
        for i, line in enumerate(lines):
            if line:
                self._print_line(line, invert)
            if i != last:
                self._print_char('\n')
        if state:
            self.row, self.col = state

    def _string_len(self, string: str, overhang: bool = False) -> int:
        if not len(string):
            return 0
        length = 0
        for char in string[:-1]:
            _, _, char_width = self.font.get_ch(char)
            length += char_width
            if overhang and length + self.col > self.device.width:
                return 1
        char = string[-1]
        _, _, char_width = self.font.get_ch(char)
        length += self._true_len(char) if (overhang and length + self.col + char_width > self.device.width) else char_width
        return length + self.col > self.device.width if overhang else length

    def _true_len(self, char: str) -> int:
        glyph, height, width = self.font.get_ch(char)
        div, mod = divmod(width, 8)
        glyph_row_bytes = div + 1 if mod else div
        max_filled_col = 0
        data = glyph[(width - 1) >> 3]
        for row in range(height):
            for col in range(width - 1, -1, -1):
                glyph_byte, glyph_bit = divmod(col, 8)
                if glyph_bit == 0:
                    data = glyph[row * glyph_row_bytes + glyph_byte]
                if col <= max_filled_col:
                    break
                if data & (1 << (7 - glyph_bit)):
                    max_filled_col = col
                    break
            if max_filled_col + 1 == width:
                break
        return max_filled_col + 1


class CenterWriter(Writer):
    def __init__(self, device, font):
        super().__init__(device, font)
        self.clip_horiz = True
        self.clip_vert = True
        self.wrap = False

    def centered_lines(self, text: str, vert_spacing: int = 0, vert_offset: int = 0, invert: bool = False):
        lines = text.split('\n')
        total_height = (self.font_height + vert_spacing) * len(lines) - vert_spacing
        row = ((self.device.height - total_height) >> 1) + vert_offset
        if row < 0 or (row + total_height) >= self.device.height:
            raise ValueError('vertical limit exceeded')

        for line in lines:
            self.row = row
            length = self._string_len(line)
            self.col = ((self.device.width - length) >> 1) if length < self.device.width else 0
            self.print_string(line, invert=invert)

            row += (self.font_height + vert_spacing)
            if row >= self.device.height:
                break
