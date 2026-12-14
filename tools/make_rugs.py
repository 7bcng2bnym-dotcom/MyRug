#!/usr/bin/env python3
"""Draws the four rug pictures in Resources/.  Needs: pip install cairocffi opencv-python numpy
Only the top left quarter is designed; it is mirrored, the way a weaver repeats a cartoon."""
import math, os, random
import cairocffi as cairo, cv2, numpy as np

W, H = 1800, 1200
CX, CY = W / 2, H / 2
FIELD = 204   # width of the borders

WAYS = {
    'red':   dict(field=(138, 47, 45), border=(33, 43, 70), dark=(31, 27, 37), light=(218, 200, 166),
                  gold=(186, 137, 80), blue=(84, 117, 135), rose=(184, 101, 84), fill=('light', 'border', 'gold', 'blue'),
                  med=('border', 'light', 'field'), corner=('light', 'border')),
    'navy':  dict(field=(37, 51, 84), border=(133, 50, 47), dark=(20, 25, 40), light=(219, 203, 172),
                  gold=(190, 142, 84), blue=(96, 132, 148), rose=(178, 92, 76), fill=('light', 'border', 'gold', 'blue'),
                  med=('border', 'light', 'field'), corner=('light', 'border')),
    'teal':  dict(field=(41, 78, 82), border=(30, 44, 68), dark=(19, 28, 36), light=(216, 204, 174),
                  gold=(180, 146, 90), blue=(112, 146, 142), rose=(160, 92, 70), fill=('light', 'border', 'gold', 'blue'),
                  med=('border', 'light', 'field'), corner=('light', 'border')),
    'cream': dict(field=(214, 200, 172), border=(48, 62, 92), dark=(44, 44, 58), light=(228, 217, 192),
                  gold=(176, 141, 94), blue=(110, 137, 157), rose=(166, 90, 70), fill=('border', 'blue', 'rose', 'gold'),
                  med=('border', 'light', 'rose'), corner=('border', 'light')),
}


class Pen:
    def __init__(self, ctx, way):
        self.c, self.way = ctx, way

    def colour(self, name):
        r, g, b = self.way[name]
        self.c.set_source_rgb(r / 255, g / 255, b / 255)

    def paint(self, fill, line='dark', width=3):
        self.colour(fill)
        if line is None:
            self.c.fill()
            return
        self.c.fill_preserve()
        self.colour(line)
        self.c.set_line_width(width)
        self.c.stroke()

    def circle(self, x, y, r, fill, line='dark', width=2.5):
        self.c.new_sub_path()
        self.c.arc(x, y, r, 0, 2 * math.pi)
        self.paint(fill, line, width)

    def rect(self, inset, fill):
        self.c.rectangle(inset, inset, W - 2 * inset, H - 2 * inset)
        self.paint(fill, None)

    def petal(self, x, y, a, length, width, fill, line='dark', lw=2.5):
        c, L, B = self.c, length, width
        c.save(); c.translate(x, y); c.rotate(a)
        c.move_to(0, 0)
        c.curve_to(L * .25, -B * .25, L * .5, -B * .75, L * .82, -B * .5)
        c.curve_to(L * 1.04, -B * .3, L * 1.04, B * .3, L * .82, B * .5)
        c.curve_to(L * .5, B * .75, L * .25, B * .25, 0, 0)
        c.close_path(); c.restore()
        self.paint(fill, line, lw)

    def leaf(self, x, y, a, length, width, fill, line='dark', lw=2.5, teeth=True):
        c, n = self.c, 14
        c.save(); c.translate(x, y); c.rotate(a)
        for side in (1, -1):
            for k in range(n + 1):
                t = k / n if side == 1 else 1 - k / n
                w = math.sin(math.pi * t) ** .8 * width / 2 * (1 - .22 * (teeth and k % 2))
                p = (-length / 2 + length * t, side * w + math.sin(math.pi * t) * width * .18)
                c.line_to(*p)
        c.close_path(); c.restore()
        self.paint(fill, line, lw)
        c.save(); c.translate(x, y); c.rotate(a)
        c.move_to(-length * .42, width * .1)
        c.curve_to(-length * .1, width * .28, length * .15, width * .28, length * .42, width * .08)
        c.restore()
        self.colour(line or 'dark'); c.set_line_width(lw * .8); c.stroke()

    def rosette(self, x, y, r, n, outer, inner, eye):
        for k in range(n):
            self.petal(x, y, 2 * math.pi * k / n, r, r * 3.6 / n, outer)
        for k in range(n):
            self.petal(x, y, 2 * math.pi * (k + .5) / n, r * .68, r * 2.6 / n, inner, lw=2)
        self.circle(x, y, r * .28, eye)
        self.circle(x, y, r * .11, outer, width=2)

    def palmette(self, x, y, s, a, c1, c2, c3, c4):
        """The fan-shaped 'Shah Abbasi' flower, pointing in direction a."""
        for d in (-1, 1):
            self.leaf(x + s * .5 * math.cos(a + d * 2.3), y + s * .5 * math.sin(a + d * 2.3), a + d * 2.3, s * .8, s * .36, c4)
        for k in range(-3, 4):
            self.petal(x, y, a + k * .5, s * (1 - .03 * abs(k)), s * .46, c1)
        for k in range(-2, 3):
            self.petal(x, y, a + k * .46, s * .72, s * .34, c2)
        for k in (-1, 0, 1):
            self.petal(x, y, a + k * .55, s * .5, s * .26, c3, lw=2)
        self.circle(x + s * .1 * math.cos(a), y + s * .1 * math.sin(a), s * .17, c1)
        self.circle(x + s * .1 * math.cos(a), y + s * .1 * math.sin(a), s * .07, c3, width=2)

    def lobed(self, x, y, rx, ry, lobes, depth, fill, line='dark', lw=4):
        for k in range(721):
            t = 2 * math.pi * k / 720
            r = 1 + depth * (abs(math.cos(lobes * t / 2)) ** .55 - .7)
            self.c.line_to(x + rx * r * math.cos(t), y + ry * r * math.sin(t))
        self.c.close_path()
        self.paint(fill, line, lw)

    def curve(self, pts, name, width):
        self.c.move_to(*pts[0])
        self.c.curve_to(*pts[1], *pts[2], *pts[3])
        self.colour(name); self.c.set_line_width(width); self.c.stroke()


def filler(p):
    """The repeating 'Herati' pattern of the field: a rosette in a diamond, four curling leaves."""
    f1, f2, f3, f4 = p.way['fill']
    dx, dy = 168, 144
    for i in range(-5, 6):
        for j in range(-4, 5):
            x, y = CX + i * dx + dx / 2, CY + j * dy
            hx, hy = dx * .31, dy * .34
            # vines to the neighbouring flowers
            for sx in (-1, 1):
                for sy in (-1, 1):
                    p.curve([(x + sx * hx, y), (x + sx * dx * .62, y + sy * dy * .12),
                             (x + sx * dx * .28, y + sy * dy * .5), (x + sx * dx * .5, y + sy * dy * .5)], f3, 3.5)
            p.c.move_to(x - hx, y); p.c.line_to(x, y - hy); p.c.line_to(x + hx, y); p.c.line_to(x, y + hy)
            p.c.close_path(); p.colour(f1); p.c.set_line_width(5); p.c.stroke()
            for sx in (-1, 1):
                for sy in (-1, 1):
                    ang = math.atan2(sy * hy, -sx * hx)
                    p.leaf(x + sx * dx * .27, y + sy * dy * .29, ang if sx > 0 else ang + math.pi,
                           70, 27, f4 if sx * sy > 0 else f2, f1 if f2 == 'border' else 'dark', 2.5)
            p.rosette(x, y, 27, 8, f1, f2, f3)
            for sx in (-1, 1):
                p.palmette(x + sx * hx, y, 23, 0 if sx > 0 else math.pi, f3, f2, f1, f4)
                p.rosette(x, y + sx * hy, 14, 6, f2, f1, f3)
            # the flower between four diamonds
            u, v = x + dx / 2, y + dy / 2
            p.rosette(u, v, 20, 6, f3, f1, f2)
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                p.leaf(u + 31 * math.cos(a), v + 27 * math.sin(a), a, 26, 12, f4, lw=1.8, teeth=False)
            for ox, oy in ((0, -dy * .5), (-dx * .5, 0)):
                for k in range(5):
                    p.circle(x + ox + 7 * math.cos(k * 1.26), y + oy + 7 * math.sin(k * 1.26), 4.5, f1, None)
                p.circle(x + ox, y + oy, 4, f3, None)


def medallion(p):
    m1, m2, m3 = p.way['med']
    p.lobed(CX, CY, 352, 262, 16, .16, 'dark')
    p.lobed(CX, CY, 338, 250, 16, .16, 'gold')
    p.lobed(CX, CY, 320, 236, 16, .15, m1)
    for k in range(32):
        t = 2 * math.pi * k / 32
        x, y = CX + 290 * math.cos(t), CY + 212 * math.sin(t)
        if k % 2 == 0:
            p.rosette(x, y, 19, 8, 'light', 'rose', 'gold')
        else:
            for d in (-1, 1):
                p.leaf(x, y, t + math.pi / 2 + d * .5, 34, 13, 'blue' if m1 != 'blue' else 'gold', lw=2)
    p.lobed(CX, CY, 264, 192, 16, .12, 'dark')
    p.lobed(CX, CY, 252, 182, 16, .12, m2)
    for k in range(16):
        t = 2 * math.pi * k / 16
        u = 2 * math.pi * (k + .5) / 16
        p.curve([(CX + 222 * math.cos(t), CY + 158 * math.sin(t)), (CX + 250 * math.cos(u), CY + 182 * math.sin(u)),
                 (CX + 175 * math.cos(u), CY + 125 * math.sin(u)), (CX + 222 * math.cos(t + math.pi / 8), CY + 158 * math.sin(t + math.pi / 8))], 'blue', 4)
        x, y = CX + 218 * math.cos(t), CY + 156 * math.sin(t)
        if k % 2 == 0:
            p.palmette(x, y, 30, t, 'rose', 'border', 'gold', 'blue')
        else:
            p.rosette(x, y, 18, 6, 'border', 'gold', 'rose')
    p.lobed(CX, CY, 184, 138, 8, .34, 'dark')
    p.lobed(CX, CY, 172, 128, 8, .34, m3)
    p.lobed(CX, CY, 158, 117, 8, .34, m3, 'gold', 3)
    for k in range(8):
        t = 2 * math.pi * k / 8
        x, y = CX + 76 * math.cos(t), CY + 58 * math.sin(t)
        p.palmette(x, y, 52 if k % 2 == 0 else 44, math.atan2(math.sin(t) * 58, math.cos(t) * 76),
                   'light', 'rose' if k % 2 == 0 else 'blue', 'gold', 'blue')
    p.lobed(CX, CY, 92, 72, 8, .24, 'border')
    p.rosette(CX, CY, 74, 12, 'light', 'rose', 'gold')
    p.rosette(CX, CY, 36, 8, 'border', 'light', 'rose')
    # pendants on the left and above
    x = CX - 436
    p.lobed(x, CY, 82, 66, 8, .32, 'dark'); p.lobed(x, CY, 72, 57, 8, .32, m2)
    p.rosette(x, CY, 40, 10, 'border', 'rose', 'gold')
    p.palmette(x - 78, CY, 50, math.pi, 'light', 'border', 'gold', 'blue')
    p.rosette(CX - 362, CY, 17, 8, 'light', 'rose', 'gold')
    p.palmette(CX, CY - 270, 62, -math.pi / 2, 'light', 'border', 'gold', 'blue')


def corner(p):
    g, inner = p.way['corner']
    p.c.save()
    p.c.rectangle(FIELD, FIELD, W - 2 * FIELD, H - 2 * FIELD); p.c.clip()
    x, y = FIELD, FIELD
    p.c.translate(x, y); p.c.scale(.89, .89); p.c.translate(-x, -y)
    p.lobed(x, y, 436, 300, 24, .13, 'dark')
    p.lobed(x, y, 420, 288, 24, .13, 'gold')
    p.lobed(x, y, 402, 272, 24, .13, g)
    red = 'rose' if g != 'rose' else 'border'
    for k in range(9):
        t = math.pi / 2 * (k + .5) / 9
        u = x + 340 * math.cos(t), y + 228 * math.sin(t)
        p.curve([(x + 340 * math.cos(t - .09), y + 228 * math.sin(t - .09)), (x + 400 * math.cos(t), y + 270 * math.sin(t)),
                 (x + 290 * math.cos(t), y + 190 * math.sin(t)), (x + 340 * math.cos(t + .09), y + 228 * math.sin(t + .09))], 'blue', 4)
        if k % 2 == 0:
            p.palmette(*u, 34, t, red, 'border', 'gold', 'blue')
        else:
            p.rosette(*u, 22, 8, 'border', red, 'gold')
    p.lobed(x, y, 282, 186, 16, .18, 'dark')
    p.lobed(x, y, 268, 174, 16, .18, inner)
    for k in range(5):
        t = math.pi / 2 * (k + .5) / 5
        u = x + 200 * math.cos(t), y + 128 * math.sin(t)
        for d in (-1, 1):
            p.leaf(u[0] + 30 * math.cos(t + d * 1.6), u[1] + 30 * math.sin(t + d * 1.6), t + d * 1.1, 46, 18, 'blue', lw=2)
        p.rosette(*u, 26, 8, g, 'rose', 'gold')
    p.palmette(x + 46, y + 36, 100, math.atan2(2, 3), 'rose', g, 'gold', 'blue')
    p.c.restore()


def borders(p):
    p.rect(0, 'dark'); p.rect(10, 'light'); p.rect(16, 'field'); p.rect(48, 'dark'); p.rect(53, 'gold')
    p.rect(60, 'border'); p.rect(156, 'gold'); p.rect(163, 'dark'); p.rect(168, 'light'); p.rect(196, 'dark')
    p.rect(200, 'gold'); p.rect(FIELD, 'field')
    on_cream = p.way['fill'][0] == 'border'
    small = 'border' if on_cream else 'light'
    for side in (0, 1):                                   # 0: along the top, 1: down the left side
        def at(t, d):
            return (t, d) if side == 0 else (d, t)
        mid = CX if side == 0 else CY
        turn = 0 if side == 0 else -math.pi / 2
        # outer guard: little flowers and diamonds
        for k in range(30):
            t = mid - k * 40
            if t < 40:
                break
            if k % 2 == 0:
                p.rosette(*at(t, 32), 13, 6, small, 'gold', 'rose')
            else:
                x, y = at(t, 32)
                p.c.move_to(x - 10, y); p.c.line_to(x, y - 10); p.c.line_to(x + 10, y); p.c.line_to(x, y + 10)
                p.c.close_path(); p.paint('blue', 'dark', 2)
        # inner guard: a running vine
        for k in range(30):
            t = mid - k * 44
            if t < 190:
                break
            d = 1 if k % 2 == 0 else -1
            p.curve([at(t, 182), at(t - 15, 182 - 16 * d), at(t - 30, 182 - 16 * d), at(t - 44, 182)], 'border', 3.5)
            p.rosette(*at(t, 182), 11, 6, 'rose' if k % 2 == 0 else 'border', 'gold', 'light')
            p.leaf(*at(t - 22, 182 + 6 * d), .7 * d + turn, 18, 8, 'blue', lw=1.5, teeth=False)
        # main border: palmettes and rosettes joined by a vine
        step = 184
        for k in range(8):
            t = mid - k * step
            if t < 250:
                break
            for d in (-1, 1):
                p.curve([at(t, 108), at(t - step * .3, 108 + 60 * d), at(t - step * .7, 108 + 60 * d), at(t - step, 108)], 'gold', 4)
                p.leaf(*at(t - step * .27, 108 + 38 * d), d * .8 + turn, 42, 17, 'blue', lw=2)
                p.leaf(*at(t - step * .73, 108 + 38 * d), -d * .8 + turn, 42, 17, 'rose', lw=2)
        for k in range(16):
            t = mid - k * step / 2
            if t < 180:
                break
            if k % 2 == 0:
                d = 1 if k % 4 == 0 else -1
                a = (d * math.pi / 2) if side == 0 else (0 if d > 0 else math.pi)
                p.palmette(*at(t, 108 - 12 * d), 45, a, 'light', 'field' if p.way['field'] != p.way['light'] else 'rose', 'gold', 'blue')
            else:
                p.rosette(*at(t, 108), 27, 8, 'rose', 'light', 'gold')
    p.circle(108, 108, 47, 'dark'); p.rosette(108, 108, 44, 12, 'light', 'field', 'gold'); p.rosette(108, 108, 23, 8, 'rose', 'light', 'gold')


def noise(rng, h, w, cells):
    small = rng.random((max(2, int(cells * h / w)), cells)).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def weave(img, way, seed):
    """Turn the clean drawing into an old hand-knotted rug: knots, uneven dye, wear."""
    rng = np.random.default_rng(seed)
    kw, kh = 900, 600
    small = cv2.resize(img, (kw, kh), interpolation=cv2.INTER_AREA).astype(np.float32)
    colours = np.array([v for v in way.values() if isinstance(v[0], int)], np.float32)
    best = np.stack([((small - c) ** 2).sum(axis=2) for c in colours]).argmin(axis=0)
    k = colours[best]                                          # every knot gets one yarn colour
    k = k * (1 + (noise(rng, 1, kw, 90)[..., None] - .5) * .13)           # uneven dye, in stripes
    k = k * (1 + (rng.random((kh, kw, 1)).astype(np.float32) - .5) * .15)
    grey = k.mean(axis=2, keepdims=True)
    k = k * .9 + grey * .1
    wear = .55 * noise(rng, kh, kw, 9) + .3 * noise(rng, kh, kw, 34) + .15 * noise(rng, kh, kw, 140)
    wear = np.clip((wear - .47) * 3.2, 0, 1)[..., None]
    pale = np.array((196, 184, 166), np.float32)
    k += (pale - k) * (wear * .28 + .04)
    flecks = ((rng.random((kh, kw)) < .16) & (wear[..., 0] > .55))[..., None]
    k = np.where(flecks, k + (pale - k) * .45, k)
    big = cv2.resize(np.clip(k, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(np.float32)
    pile = np.tile(np.array([[1.07, 1.02], [.96, .88]], np.float32), (H // 2, W // 2))
    big = big * pile[..., None] + (rng.random((H, W, 1)).astype(np.float32) - .5) * 14
    return cv2.GaussianBlur(np.clip(big, 0, 255).astype(np.uint8), (3, 3), .55)


def make(name, way, out):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    p = Pen(cairo.Context(surface), way)
    p.c.set_line_join(cairo.LINE_JOIN_ROUND)
    borders(p)
    p.c.save(); p.c.rectangle(FIELD, FIELD, W - 2 * FIELD, H - 2 * FIELD); p.c.clip()
    filler(p)
    p.c.restore()
    corner(p)
    medallion(p)
    surface.flush()
    bgr = np.frombuffer(surface.get_data(), np.uint8).reshape(H, W, 4)[..., :3]
    q = bgr[:H // 2, :W // 2, ::-1]                             # top left quarter, as RGB
    top = np.concatenate([q, q[:, ::-1]], axis=1)
    full = np.ascontiguousarray(np.concatenate([top, top[::-1]], axis=0))
    rug = weave(full, way, len(name) * 7)
    cv2.imwrite(os.path.join(out, name + '.jpg'), rug[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Resources')
    os.makedirs(out, exist_ok=True)
    for name, way in WAYS.items():
        make(name, way, out)
        print('drew', name)
