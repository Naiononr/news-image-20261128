#!/usr/bin/env python3
"""The Daily World - Saturday 28 November 2026.

Draws a one-page newspaper front page summing up the world news of
Saturday 28 November 2026 and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png).

Pure Python standard library: the PNG is encoded by hand (zlib + struct)
and every glyph comes from a small 5x7 bitmap font embedded below.
No network, no randomness, no timestamps: repeated runs are byte-identical.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap glyphs. Each glyph is 7 rows of 5 cells; '#' is ink.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".....", ".##..", ".....", ".....", "....."),
    ";": (".....", ".##..", ".....", ".##..", ".....", ".##..", ".#..."),
    "'": (".#...", ".#...", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}

CHAR_W = 6  # 5 glyph columns + 1 spacing column, in font units
CHAR_H = 7


def text_width(text, scale):
    """Pixel width of text drawn at the given scale."""
    if not text:
        return 0
    return len(text) * CHAR_W * scale - scale


def wrap_text(text, max_px, scale):
    """Wrap text on word boundaries to fit max_px wide. Returns lines."""
    unit = CHAR_W * scale
    max_chars = max(1, (max_px + scale) // unit)
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, width, height, bg):
        self.width = width
        self.height = height
        self.pixels = bytearray(bg * (width * height))

    def _idx(self, x, y):
        return (y * self.width + x) * 3

    def set_px(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = self._idx(x, y)
            self.pixels[i:i + 3] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            self.pixels[base:(base + (x1 - x0) * 3)] = color * (x1 - x0)

    def rect_border(self, x, y, w, h, color, thick=2):
        self.fill_rect(x, y, w, thick, color)
        self.fill_rect(x, y + h - thick, w, thick, color)
        self.fill_rect(x, y, thick, h, color)
        self.fill_rect(x + w - thick, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            if thick <= 1:
                self.set_px(x, y, color)
            else:
                self.fill_rect(x - thick // 2, y - thick // 2, thick, thick, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def filled_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set_px(xx, yy, color)

    def filled_triangle(self, p1, p2, p3, color):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        d = (p2[1] - p3[1]) * (p1[0] - p3[0]) + (p3[0] - p2[0]) * (p1[1] - p3[1])
        if d == 0:
            return
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                a = ((p2[1] - p3[1]) * (xx - p3[0]) + (p3[0] - p2[0]) * (yy - p3[1])) / d
                b = ((p3[1] - p1[1]) * (xx - p3[0]) + (p1[0] - p3[0]) * (yy - p3[1])) / d
                c = 1 - a - b
                if a >= 0 and b >= 0 and c >= 0:
                    self.set_px(xx, yy, color)

    def burst(self, cx, cy, r, color, spikes=12):
        """Starburst: radiating spikes plus a filled core."""
        import math
        for i in range(spikes):
            ang = 2 * math.pi * i / spikes
            x2 = cx + int(r * math.cos(ang))
            y2 = cy + int(r * math.sin(ang))
            self.line(cx, cy, x2, y2, color, thick=3)
        self.filled_circle(cx, cy, max(3, r // 3), color)

    def draw_text(self, x, y, text, scale, color):
        """Draw uppercase text; unknown glyphs become a blank."""
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(CHAR_H):
                for col in range(5):
                    if glyph[row][col] == "#":
                        self.fill_rect(
                            cx + col * scale, y + row * scale,
                            scale, scale, color,
                        )
            cx += CHAR_W * scale
        return cx

    def draw_text_centered(self, y, text, scale, color):
        x = (self.width - text_width(text, scale)) // 2
        self.draw_text(x, y, text, scale, color)

    def draw_wrapped(self, x, y, text, max_px, scale, color, leading=None):
        if leading is None:
            leading = CHAR_H * scale + 4
        lines = wrap_text(text, max_px, scale)
        for i, ln in enumerate(lines):
            self.draw_text(x, y + i * leading, ln, scale, color)
        return y + len(lines) * leading


# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)  # filter: none
        start = y * stride
        raw += canvas.pixels[start:start + stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.width, canvas.height,
                                       8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- colours
PAPER = bytes((247, 243, 232))
INK = bytes((26, 26, 26))
NAVY = bytes((20, 38, 78))
NAVY_DARK = bytes((12, 24, 52))
RED = bytes((179, 38, 30))
GOLD = bytes((201, 162, 39))
SKY = bytes((178, 205, 225))
SKY_DARK = bytes((120, 150, 185))
WHITE = bytes((255, 255, 255))
GREY = bytes((120, 120, 115))
LIGHT_GREY = bytes((205, 205, 198))
ORANGE = bytes((232, 120, 30))
YELLOW = bytes((245, 200, 60))
GREEN = bytes((46, 125, 70))
BROWN = bytes((122, 82, 46))
CREAM = bytes((238, 222, 180))

# ---------------------------------------------------------------- pictograms
# Each draws a small flat scene inside the box (x, y, w, h).


def pic_school_strike(cv, x, y, w, h):
    """Lead: a school building under a burst in the sky."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 18, w, 18, GREEN)  # ground
    # school building
    bx, by = x + w // 6, y + h // 3
    bw, bh = w * 2 // 3, h * 2 // 3 - 18
    cv.fill_rect(bx, by, bw, bh, CREAM)
    cv.filled_triangle((bx - 12, by), (bx + bw // 2, by - 34),
                       (bx + bw + 12, by), BROWN)
    cv.fill_rect(bx + bw // 2 - 10, by + bh - 34, 20, 34, BROWN)  # door
    for i in range(3):
        wx = bx + 14 + i * (bw // 3)
        cv.fill_rect(wx, by + 16, 22, 22, NAVY)
    # burst above the roof
    cv.burst(bx + bw - 6, by - 44, 34, ORANGE)
    cv.burst(bx + bw - 6, by - 44, 18, YELLOW)
    cv.filled_circle(bx + 8, by - 30, 10, GREY)
    cv.filled_circle(bx + 26, by - 42, 7, GREY)


def pic_blast(cv, x, y, w, h):
    """Kunar: a depot shed, a big burst and a smoke plume."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 10, w, 10, GREY)
    # shed
    sh = max(20, h * 2 // 5)
    sx, sy = x + w // 5, y + h - 10 - sh
    cv.fill_rect(sx, sy, w // 2, sh, BROWN)
    cv.filled_triangle((sx - 6, sy), (sx + w // 4, sy - h // 4),
                       (sx + w // 2 + 6, sy), INK)
    # big burst
    br = max(10, h // 3)
    bx, by = x + w * 3 // 4, y + h // 3
    cv.burst(bx, by, br, ORANGE)
    cv.burst(bx, by, br * 2 // 3, YELLOW)
    cv.burst(bx, by, br // 3, RED)
    # smoke plume
    cv.filled_circle(x + w // 4, y + h // 5, 9, GREY)
    cv.filled_circle(x + w // 4 + 16, y + h // 8, 7, LIGHT_GREY)
    cv.filled_circle(x + w // 4 - 14, y + h // 8, 6, LIGHT_GREY)


def pic_drones(cv, x, y, w, h):
    """Ukraine: night sky, a drone silhouette and tracer lines."""
    cv.fill_rect(x, y, w, h, NAVY_DARK)
    for sx, sy in ((x + 30, y + 18), (x + w - 40, y + 30), (x + w // 2, y + 12)):
        cv.filled_circle(sx, sy, 2, WHITE)
    # drone
    cx, cy = x + w // 2, y + h // 2 + 6
    cv.fill_rect(cx - 26, cy - 8, 52, 16, LIGHT_GREY)
    cv.filled_circle(cx, cy, 6, INK)
    for dx in (-34, 34):
        cv.line(cx - 20, cy - 4, cx + dx, cy - 16, LIGHT_GREY, thick=3)
        cv.filled_circle(cx + dx, cy - 18, 7, GREY)
        cv.line(cx + dx - 14, cy - 18, cx + dx + 14, cy - 18, WHITE, thick=2)
    # tracer lines
    cv.line(x + 12, y + h - 8, x + w // 3, y + 20, GOLD, thick=2)
    cv.line(x + w - 12, y + h - 8, x + w * 2 // 3, y + 26, GOLD, thick=2)


def pic_ballot(cv, x, y, w, h):
    """Taiwan: a ballot box and a ballot paper with a check mark."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 6, w, 6, GREEN)
    # ballot box
    bh = max(16, h * 2 // 5)
    bx, by = x + w // 4, y + h - 6 - bh
    cv.fill_rect(bx, by, w // 2, bh, NAVY)
    cv.fill_rect(bx - 4, by - 5, w // 2 + 8, 6, INK)
    cv.fill_rect(bx + w // 4 - 12, by - 4, 24, 3, GOLD)
    # ballot paper going in (kept inside the strip)
    pw, ph = 22, max(12, h // 3)
    px, py = bx + w // 4 - pw // 2, max(y + 2, by - ph + 8)
    cv.fill_rect(px, py, pw, ph, WHITE)
    cv.rect_border(px, py, pw, ph, INK, thick=2)
    cv.line(px + 4, py + ph - 6, px + 9, py + ph - 2, RED, thick=2)
    cv.line(px + 9, py + ph - 2, px + 18, py + 4, RED, thick=2)
    # flag pole
    fx = x + w - 26
    cv.line(fx, y + 4, fx, y + h - 6, INK, thick=2)
    cv.fill_rect(fx, y + 5, 20, 12, RED)
    cv.filled_circle(fx + 10, y + 11, 3, WHITE)


def pic_parliament(cv, x, y, w, h):
    """Victoria: a parliament building with a dome and columns."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 6, w, 6, GREEN)
    bx = x + w // 6
    bw = w * 2 // 3
    bh = max(14, h * 2 // 5)
    by = y + h - 6 - bh
    cv.fill_rect(bx, by, bw, bh, CREAM)
    dr = max(6, h // 4)
    cv.filled_circle(bx + bw // 2, by, dr, BROWN)
    cv.fill_rect(bx + bw // 2 - dr, by - 2, 2 * dr, 4, BROWN)
    for i in range(4):
        cx = bx + 10 + i * (bw // 4)
        cv.fill_rect(cx, by + 4, 6, bh - 4, WHITE)
    pole_top = max(y + 2, by - dr - 8)
    cv.line(bx + bw // 2, pole_top, bx + bw // 2, by - dr + 2, INK, thick=2)
    cv.fill_rect(bx + bw // 2, pole_top, 16, 7, RED)
    cv.fill_rect(bx + bw // 2, pole_top + 7, 16, 7, WHITE)


def pic_scales(cv, x, y, w, h):
    """Kenya: scales of justice."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 6, w, 6, GREY)
    cx = x + w // 2
    base_y = y + h - 6
    beam_y = y + max(8, h // 4)
    pan_y = y + h * 2 // 3
    cv.line(cx, y + 4, cx, base_y, INK, thick=3)
    cv.fill_rect(cx - 20, base_y - 3, 40, 4, INK)
    cv.line(cx - w // 3, beam_y, cx + w // 3, beam_y, INK, thick=3)
    for dx in (-w // 3, w // 3):
        cv.line(cx + dx, beam_y, cx + dx - 14, pan_y, INK, thick=2)
        cv.line(cx + dx, beam_y, cx + dx + 14, pan_y, INK, thick=2)
        cv.filled_triangle((cx + dx - 17, pan_y), (cx + dx + 17, pan_y),
                           (cx + dx, pan_y + 10), GOLD)
    cv.filled_circle(cx, y + 8, 4, RED)


# ---------------------------------------------------------------- page
def panel(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, WHITE)
    cv.rect_border(x, y, w, h, NAVY, thick=2)


def story_block(cv, x, y, w, h, kicker, headline, body, pic, pic_h,
                head_scale=3, body_leading=17):
    """A story panel: pictogram strip, kicker, headline, body."""
    panel(cv, x, y, w, h)
    inner = 14
    pic(cv, x + inner, y + inner, w - 2 * inner, pic_h)
    ty = y + inner + pic_h + 8
    cv.draw_text(x + inner, ty, kicker, 2, RED)
    ty += 19
    hy = cv.draw_wrapped(x + inner, ty, headline, w - 2 * inner,
                         head_scale, INK,
                         leading=CHAR_H * head_scale + 4)
    cv.draw_wrapped(x + inner, hy + 5, body, w - 2 * inner, 2, INK,
                    leading=body_leading)


def build_image():
    cv = Canvas(WIDTH, HEIGHT, PAPER)

    # ---- masthead
    cv.fill_rect(0, 0, WIDTH, 158, NAVY)
    cv.fill_rect(0, 158, WIDTH, 4, GOLD)
    cv.draw_text_centered(26, "THE DAILY WORLD", 6, WHITE)
    cv.draw_text_centered(84, "SATURDAY 28 NOVEMBER 2026", 3, GOLD)
    cv.draw_text_centered(122, "ONE DAY IN WORLD NEWS - SIX STORIES", 2, WHITE)

    # ---- lead story: Myanmar school airstrike
    lx, ly, lw, lh = 20, 178, 984, 272
    panel(cv, lx, ly, lw, lh)
    pic_school_strike(cv, lx + 16, ly + 16, 300, lh - 32)
    tx = lx + 336
    tw = lw - 336 - 20
    cv.draw_text(tx, ly + 18, "LEAD - MYANMAR", 2, RED)
    hy = cv.draw_wrapped(tx, ly + 44, "MYANMAR JETS HIT A SCHOOL: AT LEAST 30 KILLED",
                         tw, 3, INK, leading=25)
    cv.draw_wrapped(
        tx, hy + 10,
        "A MILITARY AIRSTRIKE HIT A SCHOOL IN A REBEL-HELD VILLAGE IN "
        "CENTRAL MAGWAY REGION. AT LEAST 30 PEOPLE WERE KILLED, INCLUDING "
        "AN INFANT AND SEVERAL SCHOOLCHILDREN, WITNESSES AND THE "
        "OPPOSITION SAID.",
        tw, 2, INK, leading=18)
    cv.draw_text(tx, ly + lh - 30,
                 "REPORTED SATURDAY BY REUTERS", 2, GREY)

    # ---- row 2: Kunar and Ukraine
    ry, rh = 462, 228
    story_block(cv, 20, ry, 480, rh, "AFGHANISTAN",
                "BLAST BESIDE AFGHAN SCHOOL KILLS 7 PUPILS",
                "AN EXPLOSION AT A DEPOT STORING MINING EXPLOSIVES BESIDE A "
                "MIDDLE SCHOOL IN ASADABAD KILLED SEVEN STUDENTS AND INJURED "
                "UP TO 99 PEOPLE. OFFICIALS BLAMED NEGLIGENCE.",
                pic_blast, 52)
    story_block(cv, 524, ry, 480, rh, "UKRAINE - RUSSIA",
                "RUSSIA SAYS IT DOWNED 1,246 DRONES IN A NIGHT",
                "RUSSIA SAID IT SHOT DOWN 1,246 UKRAINIAN DRONES OVERNIGHT, "
                "MORE THAN 400 OF THEM HEADED FOR MOSCOW. KYIV OFFERED A "
                "BLACK SEA CEASEFIRE.",
                pic_drones, 52)

    # ---- row 3: Taiwan, Victoria, Kenya
    ry3, rh3 = 702, 248
    story_block(cv, 20, ry3, 312, rh3, "TAIWAN",
                "TAIWAN VOTES AS CHINA SENDS WARPLANES",
                "VOTERS IN 22 CITIES AND COUNTIES CAST BALLOTS IN LOCAL "
                "ELECTIONS AND A REFERENDUM ON NUCLEAR POWER, AS CHINA SENT "
                "33 WARPLANES AND EIGHT WARSHIPS AROUND THE ISLAND.",
                pic_ballot, 34, head_scale=2, body_leading=15)
    story_block(cv, 356, ry3, 312, rh3, "AUSTRALIA",
                "LABOR LOSES VICTORIA AFTER 12 YEARS",
                "AUSTRALIA'S CONSERVATIVES WON A LANDSLIDE IN VICTORIA, "
                "ENDING 12 YEARS OF LABOR RULE. JESS WILSON IS SET TO "
                "BECOME THE FIRST POPULARLY ELECTED FEMALE PREMIER.",
                pic_parliament, 34, head_scale=2, body_leading=15)
    story_block(cv, 692, ry3, 312, rh3, "KENYA",
                "CULT LEADER GUILTY OVER 123 DEATHS",
                "A COURT IN MOMBASA FOUND DOOMSDAY CULT LEADER PAUL "
                "MACKENZIE GUILTY OF THE MANSLAUGHTER OF 123 FOLLOWERS HE "
                "TOLD TO FAST TO DEATH IN SHAKAHOLA FOREST.",
                pic_scales, 34, head_scale=2, body_leading=15)

    # ---- footer ticker
    cv.fill_rect(0, 962, WIDTH, 62, NAVY)
    cv.fill_rect(0, 962, WIDTH, 3, GOLD)
    cv.draw_text(24, 976,
                 "ALSO: GERMANY PASSES RECORD 556 BILLION EURO BUDGET FOR 2027",
                 2, WHITE)
    cv.draw_text(24, 999,
                 "SAUDI ARABIA STOPS HOUTHI MISSILE OVER RIYADH - SPAIN VOTES SUNDAY",
                 2, GOLD)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output/entry.png")
    out_path = out_dir if out_dir.endswith(".png") else os.path.join(out_dir, "entry.png")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas = build_image()
    size = write_png(canvas, out_path)
    print(f"wrote {out_path} ({canvas.width}x{canvas.height}, {size} bytes)")


if __name__ == "__main__":
    main()
