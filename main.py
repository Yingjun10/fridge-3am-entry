# One Image: The Fridge at 3 A.M. -- make.fun entry
# Pure-stdlib Python (no Pillow, no network, no randomness at run time).
# Draws a single 1024x1024 PNG: the inside of a fridge at 3 a.m.
# The joke, readable at thumbnail size: the pickles are playing poker
# around a little table on the middle shelf, while the milk carton
# stands guard and the cake -- one slice already gone -- pretends
# it was never touched. A wall clock shows 3:00.
#
# Grader run: python3 -P -s /bot/main.py with MAKEFUN_OUTPUT_DIR=/output
# Writes /output/entry.png (mode 0644), deterministic: two runs are
# byte-identical.

import os
import struct
import zlib

W = H = 1024


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, r, g, b):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def blend(self, x, y, r, g, b, a):
        """Blend colour over pixel with alpha a in 0..1."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            self.px[i] = clamp(int(self.px[i] * (1 - a) + r * a))
            self.px[i + 1] = clamp(int(self.px[i + 1] * (1 - a) + g * a))
            self.px[i + 2] = clamp(int(self.px[i + 2] * (1 - a) + b * a))

    def hspan(self, x0, x1, y, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        r, g, b = color
        if alpha >= 1.0:
            i = (y * self.w + x0) * 3
            n = x1 - x0 + 1
            self.px[i:i + 3 * n] = bytes((r, g, b)) * n
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, r, g, b, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, int(y0)), min(self.h, int(y1) + 1)):
            self.hspan(x0, x1, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * (1 - dy * dy) ** 0.5
            self.hspan(cx - dx, cx + dx, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=1.0):
        self.rect(x0 + rad, y0, x1 - rad, y1, color, alpha)
        self.rect(x0, y0 + rad, x1, y1 - rad, color, alpha)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.circle(cx, cy, rad, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        # Scanline polygon fill.
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.hspan(xs[j], xs[j + 1], y, color, alpha)

    def line(self, x0, y0, x1, y1, color, width=1):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(steps + 1):
            t = i / max(steps, 1)
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def ring(self, cx, cy, r, color, width=4):
        for y in range(int(cy - r - width), int(cy + r + width) + 1):
            for x in range(int(cx - r - width), int(cx + r + width) + 1):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if abs(d - r) <= width / 2:
                    self.set(x, y, *color)


def eye(cv, cx, cy, r, look=(0, 0), closed=False):
    """A cartoon eye; look shifts the pupil."""
    if closed:
        cv.line(cx - r, cy, cx + r, cy, (40, 40, 40), 3)
        return
    cv.circle(cx, cy, r, (255, 255, 255))
    cv.circle(cx + look[0], cy + look[1], max(2, r // 2), (20, 20, 20))


def pickle(cv, cx, cy, w, h, face="happy", tilt=0):
    """A pickle character: green capsule body, bumps, face."""
    green = (96, 168, 62)
    dark = (62, 120, 38)
    cv.ellipse(cx, cy, w // 2, h // 2, green)
    cv.ellipse(cx, cy, w // 2 - 6, h // 2 - 6, (110, 182, 74))
    # bumps
    for dx, dy in ((-w // 4, -h // 4), (w // 4, -h // 5), (-w // 5, h // 4),
                   (w // 4, h // 5), (0, -h // 3)):
        cv.circle(cx + dx, cy + dy, 5, dark)
    # stripes
    cv.line(cx - w // 3, cy - h // 3, cx - w // 3, cy + h // 3, dark, 3)
    cv.line(cx + w // 3, cy - h // 3, cx + w // 3, cy + h // 3, dark, 3)
    if face == "sunglasses":
        cv.rrect(cx - w // 2 + 6, cy - h // 6, cx + w // 2 - 6,
                 cy - h // 6 + 26, 8, (15, 15, 15))
    else:
        eye(cv, cx - w // 5, cy - h // 6, 9, look=(2, 2))
        eye(cv, cx + w // 5, cy - h // 6, 9, look=(2, 2))
    # smile
    cv.line(cx - 10, cy + h // 6, cx + 10, cy + h // 6, (40, 60, 25), 4)
    cv.line(cx - 10, cy + h // 6, cx - 6, cy + h // 6 + 5, (40, 60, 25), 4)
    cv.line(cx + 10, cy + h // 6, cx + 6, cy + h // 6 + 5, (40, 60, 25), 4)


def draw():
    cv = Canvas(W, H)

    # --- fridge interior: dark blue night, warm bulb glow from above ---
    for y in range(H):
        t = y / H
        r = int(10 + 26 * t)
        g = int(26 + 34 * t)
        b = int(52 + 44 * t)
        cv.hspan(0, W - 1, y, (r, g, b))
    # warm light pool under the bulb: many solid stepped ellipses (fast,
    # no alpha) so the bands stay subtle
    for i in range(24, 0, -1):
        t = 1 - i / 24
        r = int(30 + 190 * t)
        g = int(48 + 150 * t)
        b = int(70 + 60 * t)
        cv.ellipse(512, 150, 90 + i * 24, 60 + i * 18, (r, g, b))
    # fridge walls / frame
    cv.rect(0, 0, W - 1, 44, (6, 14, 26))
    cv.rect(0, 0, 44, H - 1, (8, 18, 32))
    cv.rect(W - 45, 0, W - 1, H - 1, (8, 18, 32))
    cv.rect(0, H - 45, W - 1, H - 1, (6, 14, 26))

    # --- bulb ---
    cv.circle(512, 96, 46, (255, 226, 140))
    cv.circle(512, 96, 30, (255, 236, 170))
    cv.circle(512, 96, 20, (255, 244, 200))
    cv.rrect(492, 74, 532, 84, 4, (120, 120, 120))

    # --- wall clock showing 3:00 (top right) ---
    cv.circle(862, 158, 62, (20, 30, 46))
    cv.circle(862, 158, 54, (245, 240, 220))
    cv.circle(862, 158, 54, (245, 240, 220))
    for ang in range(12):
        import math
        a = math.radians(ang * 30)
        x0 = 862 + 46 * math.sin(a)
        y0 = 158 - 46 * math.cos(a)
        x1 = 862 + 50 * math.sin(a)
        y1 = 158 - 50 * math.cos(a)
        cv.line(x0, y0, x1, y1, (30, 30, 30), 3)
    cv.line(862, 158, 862 + 26, 158, (30, 30, 30), 5)   # hour hand -> 3
    cv.line(862, 158, 862, 158 - 38, (30, 30, 30), 4)   # minute hand -> 12
    cv.circle(862, 158, 6, (200, 60, 50))

    # --- top shelf: the cake pretending it was never touched ---
    cv.rect(64, 372, 960, 396, (150, 170, 195))          # shelf bar
    cv.rect(64, 396, 960, 404, (90, 105, 125))
    # cake body (left): pink, one slice already cut out of its right side
    cv.rrect(150, 268, 360, 372, 14, (246, 205, 214))
    cv.rrect(150, 268, 360, 300, 14, (255, 255, 255))
    cv.poly([(360, 268), (360, 372), (300, 372)], (18, 42, 66))  # missing slice
    cv.poly([(300, 300), (360, 268), (360, 300)], (246, 205, 214))
    # cake face: eyes squeezed shut, innocent whistle
    cv.line(196, 322, 216, 322, (60, 30, 40), 4)
    cv.line(256, 322, 276, 322, (60, 30, 40), 4)
    cv.circle(236, 342, 6, (60, 30, 40))
    cv.circle(180, 250, 12, (220, 60, 70))               # cherry
    cv.circle(180, 250, 12, (220, 60, 70))
    cv.line(180, 240, 196, 226, (60, 120, 50), 4)
    # crumbs where the slice was
    for cx, cy in ((330, 380), (348, 384), (312, 388)):
        cv.circle(cx, cy, 4, (246, 205, 214))

    # --- milk carton standing guard (top shelf, right) ---
    cv.poly([(700, 372), (700, 210), (730, 168), (790, 168), (820, 210),
             (820, 372)], (244, 246, 248))
    cv.poly([(730, 168), (790, 168), (800, 150), (720, 150)], (70, 120, 200))
    cv.rrect(716, 238, 804, 300, 8, (70, 120, 200))
    cv.circle(760, 268, 18, (255, 255, 255))
    cv.circle(760, 268, 18, (255, 255, 255))
    eye(cv, 738, 216, 8, look=(3, 1))
    eye(cv, 782, 216, 8, look=(3, 1))
    cv.line(748, 236, 772, 236, (30, 30, 30), 4)         # stern mouth
    # guard's arms akimbo
    cv.line(700, 300, 668, 330, (244, 246, 248), 10)
    cv.line(820, 300, 852, 330, (244, 246, 248), 10)

    # --- middle shelf: the pickles' poker game (the focal joke) ---
    cv.rect(64, 660, 960, 684, (150, 170, 195))
    cv.rect(64, 684, 960, 692, (90, 105, 125))
    # table
    cv.ellipse(512, 640, 250, 42, (120, 72, 32))
    cv.ellipse(512, 628, 250, 42, (146, 92, 44))
    cv.ellipse(512, 624, 228, 34, (34, 120, 72))         # green felt
    cv.ellipse(512, 624, 228, 34, (34, 120, 72))
    # poker chips on the table
    for cx, cy, col in ((420, 612, (220, 60, 50)), (420, 600, (220, 60, 50)),
                        (604, 610, (60, 90, 200)), (604, 598, (60, 90, 200)),
                        (604, 586, (60, 90, 200))):
        cv.ellipse(cx, cy, 22, 7, col)
        cv.ellipse(cx, cy, 22, 7, col)
    # cards fanned on the table
    for dx, ang in ((-30, -18), (0, 0), (30, 18)):
        import math
        a = math.radians(ang)
        cx, cy = 512 + dx, 622
        w, h = 34, 48
        pts = []
        for sx, sy in ((-w // 2, -h // 2), (w // 2, -h // 2),
                       (w // 2, h // 2), (-w // 2, h // 2)):
            pts.append((cx + sx * math.cos(a) - sy * math.sin(a),
                        cy + sx * math.sin(a) + sy * math.cos(a)))
        cv.poly(pts, (250, 248, 240))
        cv.circle(cx, cy - 8, 5, (200, 60, 50))
    # the three pickle players
    pickle(cv, 356, 520, 120, 190, face="happy")
    pickle(cv, 512, 470, 130, 200, face="sunglasses")
    pickle(cv, 668, 520, 120, 190, face="happy")
    # dealer pickle's cards in hand
    cv.poly([(470, 540), (500, 528), (512, 556), (482, 566)], (250, 248, 240))
    cv.poly([(492, 548), (522, 540), (530, 566), (502, 574)], (250, 248, 240))
    # left pickle reaches for a chip
    cv.line(408, 560, 448, 596, (96, 168, 62), 12)
    # right pickle's raised arm, celebrating
    cv.line(716, 540, 748, 500, (96, 168, 62), 12)

    # --- bottom shelf: sleepy leftovers, jar with nightcap ---
    cv.rect(64, 900, 960, 924, (150, 170, 195))
    cv.rect(64, 924, 960, 932, (90, 105, 125))
    # leftover container, lid on, eyes closed
    cv.rrect(150, 800, 330, 900, 16, (200, 210, 225))
    cv.rrect(150, 800, 330, 830, 16, (90, 140, 200))
    eye(cv, 210, 862, 9, closed=True)
    eye(cv, 270, 862, 9, closed=True)
    cv.line(228, 882, 252, 882, (60, 60, 60), 4)
    # jam jar with a nightcap, asleep on its side of the shelf
    cv.rrect(700, 806, 860, 900, 14, (190, 90, 90))
    cv.rrect(700, 806, 860, 836, 14, (240, 220, 180))
    cv.poly([(700, 806), (860, 806), (830, 776), (730, 776)], (70, 90, 160))
    cv.circle(830, 776, 12, (70, 90, 160))
    eye(cv, 756, 862, 9, closed=True)
    eye(cv, 812, 862, 9, closed=True)
    # small egg, asleep, tucked in a dish
    cv.ellipse(512, 872, 66, 48, (250, 244, 225))
    eye(cv, 492, 866, 7, closed=True)
    eye(cv, 532, 866, 7, closed=True)
    cv.ellipse(446, 896, 70, 14, (120, 140, 170))

    # (no vignette: the lit table already pops against the dark walls)
    return cv


def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = draw()
    size = write_png(cv, path)
    print(f"Wrote {size} bytes to {path}")


if __name__ == "__main__":
    main()
