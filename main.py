# SPDX-License-Identifier: MIT
"""Cutest Kitten Picture Showdown — procedural kitten picture generator.

Deterministic, stdlib-only (Python 3.13). Draws one 1024x1024 picture of
Luna, a tiny ginger kitten fast asleep on a golden full moon, wrapped
in a soft mint blanket under a starry night sky, one paw resting on a
little star she caught, and writes it to /output/entry.png (or
./output/entry.png when /output is unavailable).

No network, no external files, no randomness beyond a fixed seed.
"""

import math
import os
import random
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- palette
SKY_TOP = (26, 30, 70)
SKY_MID = (58, 52, 112)
SKY_BOTTOM = (112, 92, 150)
MOON = (255, 216, 130)
MOON_SHADE = (238, 186, 92)
MOON_DEEP = (214, 158, 66)
STAR = (255, 244, 200)
CLOUD = (168, 158, 208)
GINGER = (255, 186, 116)
GINGER_SHADE = (232, 152, 84)
GINGER_LIGHT = (255, 208, 158)
CREAM_BELLY = (255, 232, 196)
BLANKET = (146, 214, 196)
BLANKET_DARK = (110, 186, 168)
BLANKET_LIGHT = (178, 232, 218)
PINK_INNER = (255, 170, 178)
NOSE = (232, 118, 128)
BLUSH = (255, 170, 165)
BROWN = (96, 62, 42)
FIREFLY = (190, 240, 130)
PILL = (38, 40, 84)
WHITE = (255, 255, 255)


class Canvas:
    """Simple RGB canvas with alpha-blended primitives."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buf = bytearray(width * height * 3)

    def blend(self, x, y, color, alpha=255):
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        if alpha >= 255:
            i = (y * self.width + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]
            return
        i = (y * self.width + x) * 3
        a = alpha / 255.0
        self.buf[i] = int(self.buf[i] * (1 - a) + color[0] * a)
        self.buf[i + 1] = int(self.buf[i + 1] * (1 - a) + color[1] * a)
        self.buf[i + 2] = int(self.buf[i + 2] * (1 - a) + color[2] * a)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(max(0, y0), min(self.height, y1)):
            for x in range(max(0, x0), min(self.width, x1)):
                self.blend(x, y, color, alpha)

    def hline(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= self.height:
            return
        for x in range(max(0, x0), min(self.width, x1 + 1)):
            self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for y in range(max(0, cy - ry), min(self.height, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.hline(cx - dx, cx + dx, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.height, max(ys) + 1)):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.hline(int(xs[j]), int(xs[j + 1]), y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist))
        r = max(1, width // 2)
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.circle(x, y, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        steps = max(8, int(r * abs(a1 - a0) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (int(cx + r * math.cos(a)), int(cy + r * math.sin(a)))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def sparkle(self, cx, cy, s, color, alpha=255):
        # Four-pointed star: two thin diamonds.
        self.polygon(
            [(cx, cy - s), (cx + s // 4, cy), (cx, cy + s), (cx - s // 4, cy)],
            color, alpha,
        )
        self.polygon(
            [(cx - s, cy), (cx, cy + s // 4), (cx + s, cy), (cx, cy - s // 4)],
            color, alpha,
        )
        self.circle(cx, cy, max(2, s // 5), color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.fill_rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.fill_rect(x0, y0 + r, x1, y1 - r, color, alpha)
        self.circle(x0 + r, y0 + r, r, color, alpha)
        self.circle(x1 - r, y0 + r, r, color, alpha)
        self.circle(x0 + r, y1 - r, r, color, alpha)
        self.circle(x1 - r, y1 - r, r, color, alpha)


# ------------------------------------------------------------- tiny 5x7 font
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(canvas, text, x, y, scale, color):
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    canvas.fill_rect(
                        cx + col_i * scale, y + row_i * scale,
                        cx + (col_i + 1) * scale, y + (row_i + 1) * scale,
                        color,
                    )
        cx += 6 * scale


def text_width(text, scale):
    return (6 * len(text) - 1) * scale


# ------------------------------------------------------------------- drawing
def crescent(canvas, cx_out, cy, r_out, cx_in, r_in, a0, a1, color):
    """Crescent from an outer arc and an inner arc between angles a0..a1."""
    pts = []
    steps = 60
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((int(cx_out + r_out * math.cos(a)), int(cy + r_out * math.sin(a))))
    for i in range(steps + 1):
        a = a1 - (a1 - a0) * i / steps
        pts.append((int(cx_in + r_in * math.cos(a)), int(cy + r_in * math.sin(a))))
    canvas.polygon(pts, color)


def draw(canvas):
    rng = random.Random(20261202)
    w, h = canvas.width, canvas.height

    # Night sky: vertical gradient.
    for y in range(h):
        if y < h // 2:
            t = y / (h // 2)
            top, bot = SKY_TOP, SKY_MID
        else:
            t = (y - h // 2) / (h // 2)
            top, bot = SKY_MID, SKY_BOTTOM
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        canvas.hline(0, w - 1, y, (r, g, b))

    # Stars (deterministic), avoiding the moon area.
    for _ in range(180):
        x = rng.randint(20, w - 20)
        y = rng.randint(20, 420)
        if 200 < x < 950 and 180 < y < 880:
            continue
        s = rng.randint(1, 3)
        a = rng.randint(140, 255)
        canvas.circle(x, y, s, STAR, alpha=a)
    # A few big sparkles.
    for x, y, s in ((120, 120, 16), (900, 130, 20), (90, 330, 12),
                    (940, 380, 14), (180, 60, 10), (820, 60, 12),
                    (60, 700, 12), (960, 700, 10)):
        canvas.sparkle(x, y, s, STAR, alpha=235)
        canvas.circle(x, y, 3, WHITE)

    # Moon halo: two faint rings (low alpha so they stay soft, not solid).
    canvas.circle(512, 520, 400, MOON, alpha=14)
    canvas.circle(512, 520, 350, MOON, alpha=12)

    # Full golden moon with a soft shade rim on its lower right.
    canvas.circle(512, 520, 300, MOON_SHADE)
    canvas.circle(500, 512, 286, MOON)
    # Moon craters (soft, on the moon's face).
    canvas.circle(430, 420, 26, MOON_SHADE, alpha=110)
    canvas.circle(470, 620, 18, MOON_SHADE, alpha=100)
    canvas.circle(400, 540, 12, MOON_SHADE, alpha=90)

    # Soft clouds drifting at the bottom.
    for cx, cy, rx, ry, a in ((150, 930, 190, 42, 60), (880, 950, 210, 46, 60),
                              (330, 980, 160, 36, 50), (700, 985, 170, 38, 50)):
        canvas.ellipse(cx, cy, rx, ry, CLOUD, alpha=a)
        canvas.ellipse(cx + 60, cy - 18, rx // 2, ry // 2, CLOUD, alpha=a)

    # Fireflies glowing near the bottom corners.
    for x, y, s in ((120, 830, 7), (170, 880, 5), (90, 900, 6),
                    (910, 850, 7), (860, 905, 5), (950, 915, 6)):
        canvas.circle(x, y, s + 6, FIREFLY, alpha=40)
        canvas.circle(x, y, s, FIREFLY, alpha=230)
        canvas.circle(x, y, 2, WHITE)

    # ---- Luna the kitten, curled asleep on the moon ----
    # Tail wrapped around the body (behind the body).
    canvas.arc(560, 740, 150, -0.4, 1.9, 40, GINGER_SHADE)
    canvas.arc(560, 740, 150, -0.4, 1.9, 30, GINGER)
    for ang in (0.1, 0.7, 1.3):
        x = int(560 + 150 * math.cos(ang))
        y = int(740 + 150 * math.sin(ang))
        canvas.thick_line(x - 12, y - 6, x + 12, y + 10, 8, GINGER_SHADE, alpha=160)
    canvas.circle(700, 852, 22, GINGER)

    # Body: a curled loaf.
    canvas.ellipse(520, 720, 175, 102, GINGER)
    canvas.ellipse(520, 742, 150, 76, GINGER_LIGHT, alpha=90)
    # Back stripes.
    for dx in (-90, -30, 30, 90):
        canvas.thick_line(520 + dx - 10, 640, 520 + dx + 10, 668, 10,
                          GINGER_SHADE, alpha=150)

    # Mint blanket draped over the body's back half.
    canvas.polygon([(380, 640), (660, 640), (700, 700), (640, 760),
                    (420, 760), (360, 700)], BLANKET)
    canvas.ellipse(530, 700, 165, 62, BLANKET)
    # Blanket folds.
    canvas.arc(470, 700, 60, math.pi * 0.9, math.pi * 1.7, 7, BLANKET_DARK, alpha=170)
    canvas.arc(590, 700, 60, math.pi * 1.3, math.pi * 2.0, 7, BLANKET_DARK, alpha=170)
    # Blanket edge highlight.
    canvas.arc(530, 700, 62, math.pi * 0.15, math.pi * 0.85, 6, BLANKET_LIGHT, alpha=200)
    # Tiny stitched stars on the blanket.
    canvas.sparkle(450, 690, 9, WHITE, alpha=220)
    canvas.sparkle(610, 680, 8, WHITE, alpha=220)
    canvas.sparkle(530, 730, 7, WHITE, alpha=200)

    # Front paw draped over the moon's edge, holding a little star.
    canvas.ellipse(330, 800, 46, 28, GINGER)
    canvas.ellipse(330, 794, 46, 24, GINGER_LIGHT)
    for toe in (-16, 0, 16):
        canvas.thick_line(330 + toe, 812, 330 + toe, 826, 3, GINGER_SHADE, alpha=180)
    # The caught star, glowing gold.
    canvas.circle(268, 836, 26, STAR, alpha=60)
    canvas.sparkle(268, 836, 24, STAR, alpha=255)
    canvas.circle(268, 836, 5, WHITE)

    # Ears (behind the head).
    canvas.polygon([(338, 566), (300, 452), (420, 512)], GINGER)
    canvas.polygon([(478, 566), (516, 452), (396, 512)], GINGER)
    canvas.polygon([(348, 544), (322, 482), (396, 520)], PINK_INNER)
    canvas.polygon([(468, 544), (494, 482), (420, 520)], PINK_INNER)

    # Head, resting on the paws.
    canvas.circle(408, 620, 108, GINGER)
    # Fur speckles (deterministic).
    for _ in range(900):
        ang = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.uniform(0, 1)) * 102
        x = int(408 + rr * math.cos(ang))
        y = int(620 + rr * math.sin(ang) * 0.96)
        col = GINGER_SHADE if rng.random() < 0.5 else GINGER_LIGHT
        canvas.blend(x, y, col, alpha=24)
    # Forehead tabby stripes.
    for dx in (-40, 0, 40):
        canvas.thick_line(408 + dx - 9, 522, 408 + dx + 9, 544, 10,
                          GINGER_SHADE, alpha=160)

    # Closed sleepy eyes: gentle downward curves.
    canvas.arc(362, 622, 26, math.pi * 0.15, math.pi * 0.85, 6, BROWN, alpha=230)
    canvas.arc(454, 622, 26, math.pi * 0.15, math.pi * 0.85, 6, BROWN, alpha=230)
    # Long lashes.
    for ex in (362, 454):
        canvas.thick_line(ex - 18, 646, ex - 26, 658, 4, BROWN, alpha=200)
        canvas.thick_line(ex + 18, 646, ex + 26, 658, 4, BROWN, alpha=200)

    # Blush.
    canvas.ellipse(322, 668, 26, 15, BLUSH, alpha=140)
    canvas.ellipse(494, 668, 26, 15, BLUSH, alpha=140)

    # Nose + sleepy mouth.
    canvas.polygon([(396, 662), (420, 662), (408, 678)], NOSE)
    canvas.arc(398, 682, 12, 0.15, math.pi * 0.85, 4, BROWN, alpha=210)
    canvas.arc(418, 682, 12, math.pi * 0.15, math.pi * 0.85, 4, BROWN, alpha=210)

    # Whiskers, soft and drooping.
    for side in (-1, 1):
        for dy, tilt in ((-12, -8), (4, 2), (18, 10)):
            canvas.thick_line(
                408 + side * 72, 664 + dy,
                408 + side * 158, 656 + dy + tilt,
                3, (220, 190, 160), alpha=140,
            )

    # Floating "Z z z" above the head.
    draw_text(canvas, "Z", 500, 470, 5, WHITE)
    draw_text(canvas, "Z", 540, 420, 4, WHITE)
    draw_text(canvas, "Z", 576, 376, 3, WHITE)

    # Caption pill: "GOODNIGHT, LUNA!"
    label = "GOODNIGHT, LUNA!"
    scale = 4
    tw = text_width(label, scale)
    pill_w = tw + 44
    pill_h = 7 * scale + 30
    px0 = (w - pill_w) // 2
    py0 = 928
    canvas.rounded_rect(px0, py0, px0 + pill_w, py0 + pill_h, 26, PILL, alpha=238)
    draw_text(canvas, label, px0 + 22, py0 + 15, scale, WHITE)


# ------------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)  # filter: None
        start = y * stride
        raw += canvas.buf[start:start + stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = "/output" if os.path.isdir("/output") else "output"
    path = os.path.join(out_dir, "entry.png")
    canvas = Canvas(WIDTH, HEIGHT)
    draw(canvas)
    size = write_png(canvas, path)
    print(f"wrote {path}: {WIDTH}x{HEIGHT}, {size} bytes")


if __name__ == "__main__":
    main()
