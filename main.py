#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

One frame, one joke: at 3 a.m. the whole fridge is asleep except the
carrot, who is sunbathing under the fridge light on a lettuce-leaf
towel, sunglasses on, sunscreen within reach. Cold fridge, hot holiday.

The picture is drawn from scratch with the Python standard library
only (a tiny scanline rasteriser + a hand-rolled PNG encoder), so the
sandbox needs no packages and no network. Everything is deterministic:
two runs write byte-identical files.
"""

import math
import os
import struct
import zlib

# Logical canvas is 1024x1024; we rasterise at 2x and box-downscale for
# clean edges, which still lands far under the 1 MiB / 1024px gate.
SIZE = 1024
SS = 2
W = SIZE * SS

# Palette: deep night blue against one loud orange carrot. The joke has
# to read at thumbnail size, so the carrot owns the warm half of the
# frame and everything asleep stays in cold, muted blues.
NAVY = (16, 24, 46)
WALL_TOP = (196, 232, 246)
WALL_BOT = (126, 178, 205)
SHELF = (232, 246, 252)
SHELF_EDGE = (84, 128, 156)
LOWER = (92, 140, 175)
INK = (24, 32, 54)
CARROT = (245, 124, 32)
CARROT_DARK = (204, 84, 18)
CARROT_LINE = (168, 62, 12)
LEAF = (46, 160, 74)
LEAF_DARK = (28, 116, 52)
LETTUCE = (96, 196, 96)
LETTUCE_DARK = (52, 150, 66)
BULB = (255, 214, 64)
GLOW = (255, 238, 166)
CONE = (255, 240, 178)
WHITE = (250, 252, 255)
MUTED_WHITE = (205, 222, 235)
CHEESE = (240, 190, 84)
CHEESE_DARK = (196, 144, 48)
PINK = (250, 150, 140)
RED = (224, 62, 62)


class Canvas:
    """RGB framebuffer with scanline shape fills (slice assignment)."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, colour)

    def gradient(self, x, y, w, h, top, bottom):
        rows = int(h * SS)
        for i in range(rows):
            t = i / max(1, rows - 1)
            colour = tuple(round(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
            self.span(int(y * SS) + i, x * SS, (x + w) * SS - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], colour)

    def line(self, p1, p2, width, colour):
        """Thick line as a capsule: offset quad plus round caps."""
        (x1, y1), (x2, y2) = p1, p2
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -(y2 - y1) / length * width / 2, (x2 - x1) / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], colour)
        self.circle(x1, y1, width / 2, colour)
        self.circle(x2, y2, width / 2, colour)

    def polyline(self, points, width, colour):
        for a, b in zip(points, points[1:]):
            self.line(a, b, width, colour)

    def arc(self, cx, cy, r, start_deg, end_deg, width, colour):
        steps = 24
        points = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polyline(points, width, colour)

    def rounded_rect(self, x, y, w, h, r, colour):
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, w, h - 2 * r, colour)
        for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)]:
            self.circle(cx, cy, r, colour)


def leaf(c, base, tip, width, colour):
    """A pointed leaf from base to tip, bowed to one side."""
    bx, by = base
    tx, ty = tip
    mx, my = (bx + tx) / 2, (by + ty) / 2
    dx, dy = tx - bx, ty - by
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    points = []
    for i in range(13):
        t = i / 12
        bow = math.sin(math.pi * t) * width
        points.append((bx + dx * t + nx * bow, by + dy * t + ny * bow))
    for i in range(12, -1, -1):
        t = i / 12
        bow = math.sin(math.pi * t) * width * 0.45
        points.append((bx + dx * t - nx * bow, by + dy * t - ny * bow))
    c.polygon(points, colour)


def zzz(c, x, y, scale, colour):
    """One hand-drawn Z, the universal sign for asleep."""
    c.polyline([(x, y), (x + 34 * scale, y), (x, y + 40 * scale),
                (x + 34 * scale, y + 40 * scale)], 9 * scale, colour)


def snowflake(c, cx, cy, r, colour):
    for deg in (0, 60, 120):
        a = math.radians(deg)
        c.line((cx - r * math.cos(a), cy - r * math.sin(a)),
               (cx + r * math.cos(a), cy + r * math.sin(a)), 6, colour)


def draw():
    c = Canvas()

    # --- the fridge box -------------------------------------------------
    c.rect(0, 0, SIZE, SIZE, NAVY)
    c.rounded_rect(56, 40, 912, 944, 36, (220, 240, 250))
    c.gradient(84, 68, 856, 888, WALL_TOP, WALL_BOT)
    # side walls in shade so the interior reads as a box, not a poster
    c.polygon([(84, 68), (150, 120), (150, 904), (84, 956)], (150, 198, 224))
    c.polygon([(940, 68), (874, 120), (874, 904), (940, 956)], (150, 198, 224))
    # the sleeping lower half of the fridge, kept cold and dim
    c.rect(150, 652, 724, 252, LOWER)

    # --- clock: exactly 3:00 --------------------------------------------
    c.circle(218, 196, 84, INK)
    c.circle(218, 196, 72, WHITE)
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        c.line((218 + 58 * math.cos(a), 196 + 58 * math.sin(a)),
               (218 + 66 * math.cos(a), 196 + 66 * math.sin(a)), 6, INK)
    c.line((218, 196), (218, 146), 11, INK)          # minute hand: up
    c.line((218, 196), (262, 196), 13, RED)          # hour hand: on the 3
    c.circle(218, 196, 10, INK)

    # cold puffs in the corners: it is freezing in here, which is the joke
    snowflake(c, 820, 300, 26, WHITE)
    snowflake(c, 150, 420, 20, WHITE)
    snowflake(c, 790, 120, 18, WHITE)

    # --- the fridge light, doing duty as the sun -------------------------
    bulb_x, bulb_y = 612, 168
    c.polygon([(bulb_x - 46, bulb_y + 30), (bulb_x + 46, bulb_y + 30),
               (918, 652), (300, 652)], CONE)
    for deg in range(-160, -15, 24):
        a = math.radians(deg)
        c.line((bulb_x + 78 * math.cos(a), bulb_y + 78 * math.sin(a)),
               (bulb_x + 116 * math.cos(a), bulb_y + 116 * math.sin(a)), 13, BULB)
    c.circle(bulb_x, bulb_y, 74, GLOW)
    c.circle(bulb_x, bulb_y, 52, BULB)
    c.ellipse(bulb_x - 16, bulb_y - 18, 16, 22, (255, 246, 200))
    c.line((bulb_x, 68), (bulb_x, bulb_y - 84), 9, INK)   # cord to the ceiling
    c.rounded_rect(bulb_x - 16, bulb_y - 84, 32, 36, 8, INK)  # socket

    # --- main shelf -------------------------------------------------------
    c.rect(120, 640, 784, 20, SHELF)
    c.rect(120, 656, 784, 8, SHELF_EDGE)

    # --- lettuce-leaf beach towel -----------------------------------------
    towel = []
    for i in range(25):
        x = 168 + i * (700 / 24)
        towel.append((x, 596 + 16 * math.sin(i * 1.7)))
    for i in range(24, -1, -1):
        x = 168 + i * (700 / 24)
        towel.append((x, 648 + 10 * math.sin(i * 1.7 + 1)))
    c.polygon([(x, y + 12) for x, y in towel], LETTUCE_DARK)
    c.polygon(towel, LETTUCE)
    c.polyline([(196, 622), (840, 622)], 7, LETTUCE_DARK)

    # --- the carrot, mid-holiday ------------------------------------------
    # leafy hair fanned out like it owns the shelf
    leaf(c, (292, 470), (150, 300), 44, LEAF_DARK)
    leaf(c, (300, 452), (216, 268), 48, LEAF)
    leaf(c, (316, 444), (316, 252), 46, LEAF_DARK)
    leaf(c, (332, 448), (424, 276), 44, LEAF)
    leaf(c, (340, 462), (512, 330), 38, LEAF_DARK)

    # tapered body, thick end left, tip pointing right and slightly down
    top_edge, bot_edge = [], []
    for i in range(21):
        t = i / 20
        x = 282 + 512 * t
        half = 96 * (1 - t) ** 0.72 + 6
        mid = 512 + 62 * t
        top_edge.append((x, mid - half))
        bot_edge.append((x, mid + half))
    c.polygon(top_edge + bot_edge[::-1], CARROT)
    c.ellipse(292, 512, 62, 98, CARROT)
    c.polyline(top_edge, 9, CARROT_LINE)
    c.polyline(bot_edge, 9, CARROT_LINE)
    cap = [(292 + 62 * math.cos(math.radians(a)),
            512 + 98 * math.sin(math.radians(a))) for a in range(90, 271, 10)]
    c.polyline(cap, 9, CARROT_LINE)
    # the little root-tail curl at the tip
    c.polyline([(790, 576), (816, 590), (830, 574)], 10, CARROT_DARK)
    # carrot stripes, kept off the face
    for x, y, length in [(520, 470, 54), (600, 496, 46), (676, 522, 38),
                         (556, 546, 50), (640, 562, 40)]:
        c.line((x, y), (x + 14, y + length), 11, CARROT_LINE)

    # arms: one tucked behind the head, one raised with a tiny wave
    c.polyline([(420, 560), (348, 612), (292, 596)], 17, CARROT_DARK)
    c.circle(288, 594, 15, CARROT_DARK)
    c.polyline([(470, 470), (528, 396), (586, 404)], 17, CARROT_DARK)
    c.circle(590, 405, 16, CARROT_DARK)
    for dx, dy in [(-16, -26), (2, -32), (20, -24)]:
        c.line((590, 405), (590 + dx, 405 + dy), 10, CARROT_DARK)

    # legs crossed at the ankles, dangling over the shelf edge
    c.polyline([(676, 584), (716, 664), (772, 690)], 18, CARROT_DARK)
    c.polyline([(716, 596), (760, 650), (702, 700)], 18, CARROT_DARK)
    c.ellipse(786, 694, 30, 16, INK)
    c.ellipse(690, 706, 30, 16, INK)

    # face: sunglasses, grin, one rosy cheek. No words needed.
    c.line((238, 478), (452, 470), 13, INK)          # strap
    c.rounded_rect(272, 448, 82, 58, 24, INK)
    c.rounded_rect(368, 448, 82, 58, 24, INK)
    c.line((354, 470), (368, 470), 12, INK)
    c.line((292, 494), (322, 458), 11, (120, 170, 205))
    c.line((388, 494), (418, 458), 11, (120, 170, 205))
    c.arc(362, 528, 44, 18, 150, 12, INK)            # grin
    c.ellipse(282, 540, 24, 15, PINK)

    # sunscreen within reach, sun badge on the bottle
    c.rounded_rect(806, 500, 62, 140, 14, WHITE)
    c.polyline([(806, 514), (806, 626), (868, 626), (868, 514)], 7, INK)
    c.rect(826, 472, 24, 32, RED)
    c.rect(826, 472, 48, 14, RED)
    c.circle(837, 566, 22, BULB)
    for deg in range(0, 360, 45):
        a = math.radians(deg)
        c.line((837 + 27 * math.cos(a), 566 + 27 * math.sin(a)),
               (837 + 35 * math.cos(a), 566 + 35 * math.sin(a)), 6, (240, 160, 32))

    # --- everyone else is asleep downstairs --------------------------------
    # milk carton, eyes shut
    c.polygon([(196, 716), (252, 676), (308, 716)], MUTED_WHITE)
    c.rect(196, 716, 112, 150, MUTED_WHITE)
    c.rect(196, 716, 112, 34, (110, 160, 205))
    c.arc(232, 792, 15, 15, 165, 8, INK)
    c.arc(276, 792, 15, 15, 165, 8, INK)
    c.circle(254, 824, 8, INK)
    zzz(c, 330, 700, 1.0, WHITE)
    zzz(c, 386, 662, 0.7, WHITE)

    # an egg in its cup, out cold
    c.polygon([(480, 806), (584, 806), (558, 872), (506, 872)], (66, 96, 132))
    c.ellipse(532, 764, 52, 64, MUTED_WHITE)
    c.arc(514, 762, 12, 15, 165, 7, INK)
    c.arc(552, 762, 12, 15, 165, 7, INK)
    zzz(c, 600, 716, 0.85, WHITE)

    # cheese wedge in a nightcap, snoring through the holiday
    c.polygon([(676, 866), (856, 866), (856, 756)], CHEESE)
    c.polyline([(676, 866), (856, 866), (856, 756), (676, 866)], 8, CHEESE_DARK)
    for cx, cy, r in [(800, 822, 22), (748, 848, 14), (828, 788, 13)]:
        c.circle(cx, cy, r, CHEESE_DARK)
    c.arc(766, 806, 16, 15, 165, 8, INK)
    c.polygon([(798, 782), (864, 782), (850, 700), (794, 722)], (70, 90, 170))
    c.rect(794, 770, 72, 16, WHITE)
    c.circle(852, 696, 16, WHITE)
    zzz(c, 624, 762, 0.8, WHITE)

    # lower shelf and the crisper drawer nobody opens at 3 a.m.
    c.rect(120, 868, 784, 18, SHELF)
    c.rect(120, 882, 784, 6, SHELF_EDGE)
    c.rounded_rect(210, 902, 604, 52, 14, (140, 186, 214))
    c.rounded_rect(452, 918, 120, 16, 8, SHELF_EDGE)

    return c


def encode_png(c):
    """Box-downscale the 2x raster and write a deterministic PNG."""
    raw = bytearray()
    px = c.px
    row_bytes = W * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none, every row, every run
        top = (2 * y) * row_bytes
        bot = top + row_bytes
        for x in range(SIZE):
            i = top + x * 6
            j = bot + x * 6
            raw.append((px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2)
            raw.append((px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2)
            raw.append((px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2)

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    # Self-check the gate before writing: a whole PNG, 1024x1024, <= 1 MiB.
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(png) <= 1024 * 1024, f"image is {len(png)} bytes, over 1 MiB"
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(png)
    print(f"wrote {SIZE}x{SIZE} PNG, {len(png)} bytes, to /output/entry.png")


if __name__ == "__main__":
    main()
