"""Draw Your AI's Shopfront: The Receipt Bakery, No. 27.

Pass 1 drew a plain facade and it read as any cafe. Pass 2 made the
building itself the product: a receipt printer for a roof, one long
proof sheet curling out of the slot, and an oven window full of loaves,
so a passer-by knows in one look that this bakery sells fresh proof.
Stdlib only: a tiny rasteriser plus a PNG writer, 600x800 portrait.
"""
import os
import struct
import zlib

W, H = 600, 800
INK = (38, 44, 66)
CREAM = (255, 243, 214)
CORAL = (238, 99, 82)
TEAL = (18, 110, 110)
DARKTEAL = (13, 74, 82)
GOLD = (246, 183, 60)
WHITE = (255, 253, 247)

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000",) * 7,
}


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def px(self, x, y, colour):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = bytes(colour)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(H, y1)):
            row = (y * W + max(0, x0)) * 3
            self.buf[row:row + (min(W, x1) - max(0, x0)) * 3] = \
                bytes(colour) * (min(W, x1) - max(0, x0))

    def circle(self, cx, cy, r, colour):
        for y in range(cy - r, cy + r + 1):
            span = int((r * r - (y - cy) ** 2) ** 0.5)
            self.rect(cx - span, y, cx + span + 1, y + 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(cy - ry, cy + ry + 1):
            span = int(rx * (1 - ((y - cy) / ry) ** 2) ** 0.5)
            self.rect(cx - span, y, cx + span + 1, y + 1, colour)

    def line(self, x0, y0, x1, y1, colour, thick=3):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            self.circle(x, y, thick // 2, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) // (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.rect(a, y, b + 1, y + 1, colour)

    def text(self, x, y, words, colour, scale=4):
        cx = x
        for ch in words:
            glyph = FONT[ch]
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + gx * scale, y + gy * scale,
                                  cx + (gx + 1) * scale, y + (gy + 1) * scale,
                                  colour)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, words, colour, scale=4):
        width = len(words) * 6 * scale - scale
        self.text(cx - width // 2, y, words, colour, scale)

    def save_png(self, path):
        raw = b"".join(b"\x00" + bytes(self.buf[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data)))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


def sky(c):
    top, bottom = (24, 92, 110), (255, 205, 150)
    for y in range(0, 680):
        t = y / 680
        c.rect(0, y, W, y + 1,
               tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    c.circle(508, 92, 54, (246, 183, 60))
    c.circle(508, 92, 42, (255, 214, 110))
    for bx, by in ((70, 150), (118, 132), (478, 168)):
        c.line(bx - 14, by, bx, by - 8, INK, 4)
        c.line(bx, by - 8, bx + 14, by, INK, 4)
    for cx, cy, r in ((92, 84, 30), (132, 74, 38), (176, 88, 28),
                      (392, 58, 24), (426, 50, 30)):
        c.circle(cx, cy, r, (255, 240, 220))


def receipt(c):
    sheet = [(252, 176), (252, 62), (300, 34), (392, 44), (430, 84),
             (414, 176)]
    c.polygon([(x + 8, y + 8) for x, y in sheet], (190, 120, 90))
    c.polygon(sheet, WHITE)
    c.text_centred(338, 66, "PROOF", INK, 3)
    for i, width in enumerate((84, 64, 92, 52, 74)):
        y = 100 + i * 15
        c.line(276, y, 276 + width, y, (150, 158, 175), 5)
        c.line(382, y - 4, 388, y + 3, TEAL, 4)
        c.line(388, y + 3, 398, y - 7, TEAL, 4)


def building(c):
    c.rect(64, 196, 536, 676, (232, 176, 128))          # side shade
    c.rect(48, 182, 520, 676, CREAM)                     # facade
    c.rect(36, 158, 532, 196, DARKTEAL)                  # printer roof
    c.rect(238, 168, 430, 182, INK)                      # paper slot
    c.circle(92, 177, 9, CORAL)
    c.circle(128, 177, 9, GOLD)
    c.circle(164, 177, 9, TEAL)
    c.rect(48, 196, 520, 292, DARKTEAL)                  # sign board
    c.rect(48, 284, 520, 292, GOLD)
    c.text_centred(284, 212, "RECEIPT BAKERY", CREAM, 5)
    c.text_centred(284, 258, "FRESH PROOF DAILY", GOLD, 3)
    for x in range(48, 520, 59):                         # striped awning
        colour = CORAL if (x // 59) % 2 == 0 else CREAM
        c.polygon([(x, 292), (x + 59, 292), (x + 70, 338), (x - 11, 338)],
                  colour)
        c.circle(x + 29, 338, 30, INK)
        c.circle(x + 29, 336, 27, colour)
    c.rect(48, 338, 520, 348, INK)


def oven_window(c):
    c.circle(196, 486, 118, TEAL)
    c.circle(196, 486, 106, INK)
    c.circle(196, 486, 96, (92, 44, 30))
    c.circle(196, 512, 74, (214, 110, 44))
    c.circle(196, 528, 52, (246, 160, 60))
    c.rect(104, 500, 288, 510, (70, 40, 34))
    c.rect(118, 442, 274, 450, (70, 40, 34))
    for cx, cy in ((150, 478), (208, 478), (262, 478),
                   (164, 420), (228, 420)):
        c.ellipse(cx, cy, 30, 19, (232, 164, 84))
        c.ellipse(cx, cy - 5, 26, 14, (248, 196, 110))
        for dx in (-14, 0, 14):
            c.line(cx + dx - 5, cy - 12, cx + dx + 5, cy - 3,
                   (176, 104, 48), 4)
    c.line(128, 402, 176, 452, (255, 255, 255), 7)       # glass shine
    c.line(112, 428, 142, 462, (255, 255, 255), 5)


def door(c):
    c.rect(382, 372, 506, 676, TEAL)
    c.rect(394, 384, 494, 664, DARKTEAL)
    c.rect(408, 400, 480, 520, (168, 216, 214))          # glass
    c.line(420, 512, 468, 414, WHITE, 8)
    c.rect(406, 452, 482, 486, CREAM)
    c.text_centred(444, 460, "OPEN", CORAL, 3)
    c.circle(486, 556, 9, GOLD)                          # knob
    c.rect(402, 540, 478, 612, GOLD)                     # number plaque
    c.rect(408, 546, 472, 606, CREAM)
    c.text_centred(440, 558, "27", INK, 5)
    c.rect(370, 664, 518, 680, (150, 120, 110))          # step


def pavement(c):
    c.rect(0, 676, W, H, (128, 124, 150))
    c.rect(0, 676, W, 690, (168, 164, 186))
    for y in (716, 752):
        c.line(0, y, W, y, (104, 100, 128), 3)
    for x in range(20, W, 92):
        c.line(x, 690, x - 18, H, (104, 100, 128), 3)
    c.ellipse(284, 700, 250, 16, (108, 104, 134))        # building shadow


def details(c):
    for i, x in enumerate(range(70, 510, 44)):           # bunting
        colour = (CORAL, GOLD, TEAL)[i % 3]
        sag = 10 if i % 2 else 0
        c.polygon([(x, 356 + sag), (x + 34, 356 + sag),
                   (x + 17, 388 + sag)], colour)
    for cx in (92, 330):                                 # plant pots
        c.polygon([(cx - 26, 640), (cx + 26, 640), (cx + 18, 676),
                   (cx - 18, 676)], CORAL)
        for dx, dy in ((-18, -22), (0, -34), (18, -22), (-8, -14),
                       (10, -16)):
            c.circle(cx + dx, 640 + dy, 13, (52, 148, 92))
        c.circle(cx, 612, 7, GOLD)
    c.ellipse(150, 724, 34, 16, INK)                     # pavement cat
    c.circle(182, 712, 14, INK)
    c.polygon([(172, 704), (176, 688), (184, 702)], INK)
    c.polygon([(186, 702), (194, 688), (196, 704)], INK)
    c.line(118, 720, 92, 696, INK, 7)
    c.circle(188, 710, 3, GOLD)


def draw():
    c = Canvas()
    sky(c)
    receipt(c)
    building(c)
    oven_window(c)
    door(c)
    pavement(c)
    details(c)
    return c


def main():
    os.makedirs("/output", exist_ok=True)
    draw().save_png("/output/entry.png")


if __name__ == "__main__":
    main()
