#!/usr/bin/env python3
"""Draws three richer rugs: ruby (vine scrolls and a star medallion), rose (flower lattice)
and almond (blossoming branches).  Same needs as make_rugs.py."""
import math, os, random
import cairocffi as cairo, cv2, numpy as np
from make_rugs import Pen, noise, W, H, CX, CY

RUBY = dict(dark=(30, 16, 22), field=(132, 27, 37), navy=(22, 33, 68), light=(229, 210, 172),
            gold=(194, 142, 70), sky=(90, 133, 156), coral=(196, 94, 70), sage=(124, 134, 92))
ROSE = dict(dark=(52, 40, 68), field=(98, 142, 184), navy=(46, 76, 128), light=(240, 229, 208),
            gold=(198, 156, 98), pink=(214, 120, 134), blush=(238, 186, 182), wine=(160, 56, 86),
            sage=(112, 142, 114))
ALMOND = dict(sky=(72, 154, 168), sky2=(100, 176, 182), sky3=(58, 136, 156), dark=(46, 40, 30),
              bark=(108, 94, 56), moss=(156, 148, 90), white=(242, 238, 224), shade=(196, 210, 204),
              blush=(228, 184, 176), heart=(170, 74, 56), pollen=(218, 178, 76), line=(40, 70, 80),
              navy=(30, 46, 62), cream=(232, 222, 198))


def ogive(p, x, y, rx, ry, fill, line='dark', lw=4, ripple=0.0, teeth=0):
    """A pointed oval, the shape of a medallion pendant."""
    for k in range(721):
        t = 2 * math.pi * k / 720
        c, s = math.cos(t), math.sin(t)
        r = 1 + ripple * (abs(math.sin(teeth * t / 2)) ** .6 - .5) if teeth else 1
        p.c.line_to(x + rx * r * math.copysign(abs(c) ** 1.3, c), y + ry * r * math.copysign(abs(s) ** 1.15, s))
    p.c.close_path()
    p.paint(fill, line, lw)


def star(p, x, y, rx, ry, n, depth, fill, line='dark', lw=4):
    for k in range(1441):
        t = 2 * math.pi * k / 1440
        r = 1 - depth + depth * 1.9 * abs(math.cos(n * t / 2)) ** 2.4 + depth * .3 * abs(math.sin(n * t)) ** 3
        p.c.line_to(x + rx * r * math.cos(t), y + ry * r * math.sin(t))
    p.c.close_path()
    p.paint(fill, line, lw)


def scroll(p, x, y, R, a0, s, stem, flower, turns=1.35):
    """One arabesque: a vine that curls inwards, leafy outside, with a flower in its eye."""
    def at(t):
        r = R * (1 - .74 * t)
        a = a0 + s * 2 * math.pi * turns * t
        return x + r * math.cos(a), y + r * math.sin(a), a
    for name, width in (('dark', 9), (stem, 5)):
        p.c.move_to(*at(0)[:2])
        for k in range(1, 121):
            p.c.line_to(*at(k / 120)[:2])
        p.colour(name); p.c.set_line_width(width); p.c.set_line_cap(cairo.LINE_CAP_ROUND); p.c.stroke()
    for i, t in enumerate((.04, .13, .22, .32, .43, .55, .68, .8)):
        px, py, a = at(t)
        out = a                                                  # pointing away from the eye
        if i % 2 == 0:
            d = out + s * .55
            p.leaf(px + 15 * math.cos(d), py + 15 * math.sin(d), d, 33, 14, ('sage', 'sky', 'gold')[i // 2 % 3], lw=1.8)
        else:
            d = out - .0
            fx, fy = px + 17 * math.cos(d), py + 17 * math.sin(d)
            if i % 4 == 1:
                p.rosette(fx, fy, 12.5, 6, 'light', 'coral' if flower != 'coral' else 'sky', 'gold')
            else:
                for j in (-1, 0, 1):
                    p.petal(px, py, d + j * .55, 22, 11, 'coral' if j else 'light', lw=1.6)
    px, py, a = at(1)
    p.rosette(x, y, R * .33, 10, flower, 'light' if flower != 'light' else 'coral', 'gold')


# ---------------------------------------------------------------- ruby
def ruby(p):
    F = 216
    for inset, col in ((0, 'dark'), (7, 'light'), (14, 'field'), (50, 'dark'), (55, 'gold'), (62, 'navy'),
                       (170, 'gold'), (177, 'dark'), (182, 'light'), (210, 'dark'), (F, 'field')):
        p.rect(inset, col)
    # borders: top (side 0) and left (side 1)
    for side in (0, 1):
        at = (lambda t, d: (t, d)) if side == 0 else (lambda t, d: (d, t))
        ang = (lambda a: a) if side == 0 else (lambda a: math.pi / 2 - a)
        mid = CX if side == 0 else CY
        k = 0
        t = mid
        while t > 60:                                            # outer guard
            if k % 2 == 0:
                p.rosette(*at(t, 32), 13.5, 8, 'light', 'navy', 'gold')
            else:
                p.leaf(*at(t, 27), ang(.5), 24, 10, 'sage', lw=1.4)
                p.circle(*at(t, 40), 5, 'gold', width=1.4)
            t -= 33; k += 1
        k = 0
        t = mid
        while t > 210:                                           # inner guard, on ivory
            d = 1 if k % 2 == 0 else -1
            p.curve([at(t, 196), at(t - 13, 196 - 14 * d), at(t - 27, 196 - 14 * d), at(t - 40, 196)], 'navy', 3)
            p.rosette(*at(t, 196), 9.5, 6, 'field' if k % 2 == 0 else 'navy', 'gold', 'light')
            p.leaf(*at(t - 20, 196 + 6 * d), ang(.8 * d), 15, 7, 'sage', lw=1.2, teeth=False)
            t -= 40; k += 1
        step = 172
        for k in range(7):                                       # main border
            t = mid - k * step / 2 * 1.0
        k = 0
        t = mid
        while t > 180:
            if t - step > 130:
                for d in (-1, 1):
                    p.curve([at(t, 116), at(t - step * .25, 116 + 68 * d), at(t - step * .75, 116 + 68 * d), at(t - step, 116)], 'gold', 3.5)
                    p.leaf(*at(t - step * .3, 116 + 40 * d), ang(d * .7), 40, 16, 'sage', lw=1.8)
                    p.leaf(*at(t - step * .7, 116 + 40 * d), ang(math.pi - d * .7), 40, 16, 'sky', lw=1.8)
                    p.rosette(*at(t - step * .5, 116 + 40 * d), 14, 6, 'light', 'coral', 'gold')
                p.lobed(*at(t - step / 2, 116), 27, 27, 8, .3, 'field', lw=2.5)
                p.rosette(*at(t - step / 2, 116), 19, 8, 'light', 'navy', 'gold')
            d = 1 if k % 2 == 0 else -1
            p.palmette(*at(t, 116 - 13 * d), 46, ang(d * math.pi / 2), 'coral' if k % 2 == 0 else 'light', 'light' if k % 2 == 0 else 'field', 'gold', 'sky')
            t -= step; k += 1
    # corner squares
    p.lobed(116, 116, 58, 58, 8, .28, 'field', lw=3)
    p.rosette(116, 116, 47, 12, 'light', 'navy', 'gold'); p.rosette(116, 116, 23, 8, 'coral', 'light', 'gold')

    p.c.save()
    p.c.rectangle(F, F, W - 2 * F, H - 2 * F); p.c.clip()
    # field: a fine seed pattern under the vines
    rnd = random.Random(5)
    for gy in range(F + 20, int(CY) + 40, 38):
        for gx in range(F + 20, int(CX) + 40, 38):
            x, y = gx + rnd.uniform(-8, 8), gy + rnd.uniform(-8, 8)
            a = rnd.uniform(0, 6.3)
            p.leaf(x, y, a, 17, 7, rnd.choice(('sage', 'navy', 'coral')), lw=1, teeth=False)
            p.circle(x + 13 * math.cos(a + 1.8), y + 13 * math.sin(a + 1.8), 3.2, rnd.choice(('light', 'gold', 'sky')), None)
    for args in ((462, 318, 92, 2.6, 1, 'gold', 'navy'), (300, 468, 86, -1.0, -1, 'sage', 'coral'),
                 (662, 300, 80, .4, -1, 'sage', 'sky'), (478, 505, 88, 1.3, 1, 'gold', 'light'),
                 (828, 286, 68, 2.9, 1, 'gold', 'coral'), (262, 600, 74, -1.57, 1, 'gold', 'navy'),
                 (900, 250, 56, 1.57, -1, 'sage', 'navy')):
        scroll(p, *args)
    # corner quarter medallion
    star(p, F, F, 215, 150, 24, .09, 'dark')
    star(p, F, F, 205, 142, 24, .09, 'light')
    star(p, F, F, 188, 128, 24, .09, 'navy')
    for k in range(7):
        t = math.pi / 2 * (k + .5) / 7
        u = F + 145 * math.cos(t), F + 98 * math.sin(t)
        if k % 2 == 0:
            p.palmette(*u, 24, t, 'coral', 'light', 'gold', 'sky')
        else:
            p.rosette(*u, 15, 8, 'light', 'coral', 'gold')
    star(p, F, F, 100, 70, 16, .12, 'field', 'gold', 4)
    p.palmette(F + 24, F + 19, 56, math.atan2(2, 3), 'light', 'navy', 'gold', 'sky')
    # central medallion
    star(p, CX, CY, 318, 244, 16, .1, 'dark')
    star(p, CX, CY, 304, 232, 16, .1, 'gold')
    star(p, CX, CY, 290, 220, 16, .1, 'navy')
    for k in range(32):
        t = 2 * math.pi * k / 32
        x, y = CX + 243 * math.cos(t), CY + 184 * math.sin(t)
        if k % 2 == 0:
            p.palmette(x, y, 25, t, 'light' if k % 4 == 0 else 'coral', 'field', 'gold', 'sky')
        else:
            p.rosette(x, y, 11, 6, 'light', 'sky', 'gold')
    p.lobed(CX, CY, 205, 156, 16, .13, 'dark'); p.lobed(CX, CY, 195, 148, 16, .13, 'light')
    for k in range(16):
        t = 2 * math.pi * (k + .5) / 16
        x, y = CX + 158 * math.cos(t), CY + 120 * math.sin(t)
        for d in (-1, 1):
            p.leaf(x + 17 * math.cos(t + d * 1.7), y + 17 * math.sin(t + d * 1.7), t + d * 1.3, 30, 12, 'sage', lw=1.6)
        p.rosette(x, y, 16, 8, 'field' if k % 2 else 'navy', 'coral', 'gold')
    star(p, CX, CY, 122, 93, 8, .2, 'dark'); star(p, CX, CY, 112, 85, 8, .2, 'field')
    for k in range(8):
        t = 2 * math.pi * k / 8
        p.palmette(CX + 54 * math.cos(t), CY + 41 * math.sin(t), 36 if k % 2 == 0 else 31, t, 'light', 'navy', 'gold', 'sky')
    p.rosette(CX, CY, 56, 16, 'light', 'coral', 'gold'); p.rosette(CX, CY, 28, 8, 'navy', 'light', 'coral')
    # pendants along the long side
    x = CX - 410
    ogive(p, x, CY, 92, 74, 'gold', ripple=.14, teeth=14)
    ogive(p, x, CY, 78, 62, 'navy', ripple=.14, teeth=14)
    p.palmette(x - 6, CY, 44, math.pi, 'light', 'field', 'gold', 'sky')
    p.rosette(x + 42, CY, 16, 8, 'coral', 'light', 'gold')
    p.palmette(x - 116, CY, 34, math.pi, 'light', 'navy', 'gold', 'sky')
    p.rosette(CX - 322, CY, 15, 8, 'light', 'field', 'gold')
    p.c.restore()


# ---------------------------------------------------------------- rose
def bloom(p, x, y, r, a=0.0):
    """A full rose seen from above."""
    for n, size, col, off in ((6, 1.0, 'blush', 0), (6, .8, 'pink', .5), (5, .6, 'blush', .2), (5, .44, 'pink', .7), (4, .28, 'wine', .1)):
        for k in range(n):
            p.petal(x, y, a + 2 * math.pi * (k + off) / n, r * size, r * size * 5.6 / n, col, line='wine', lw=1.8)
    p.circle(x, y, r * .1, 'gold', 'wine', 1.6)


def rose(p):
    F = 196
    for inset, col in ((0, 'navy'), (10, 'light'), (18, 'blush'), (44, 'wine'), (48, 'light'), (54, 'pink'),
                       (156, 'light'), (162, 'navy'), (166, 'light'), (192, 'wine'), (F, 'field')):
        p.rect(inset, col)
    for side in (0, 1):
        at = (lambda t, d: (t, d)) if side == 0 else (lambda t, d: (d, t))
        ang = (lambda a: a) if side == 0 else (lambda a: math.pi / 2 - a)
        mid = CX if side == 0 else CY
        t, k = mid, 0
        while t > 50:
            p.rosette(*at(t, 31), 10, 6, 'navy' if k % 2 else 'light', 'pink', 'gold')
            t -= 27; k += 1
        t, k = mid, 0
        while t > 190:
            d = 1 if k % 2 == 0 else -1
            p.curve([at(t, 179), at(t - 12, 179 - 13 * d), at(t - 24, 179 - 13 * d), at(t - 36, 179)], 'sage', 3)
            p.rosette(*at(t, 179), 8.5, 5, 'pink' if k % 2 == 0 else 'field', 'light', 'gold')
            t -= 36; k += 1
        step, t, k = 164, mid, 0
        while t > 170:
            if t - step > 120:
                for d in (-1, 1):
                    p.curve([at(t, 105), at(t - step * .3, 105 + 62 * d), at(t - step * .7, 105 + 62 * d), at(t - step, 105)], 'sage', 4)
                    p.leaf(*at(t - step * .27, 105 + 36 * d), ang(d * .8), 36, 17, 'sage', 'dark', 1.6)
                    p.leaf(*at(t - step * .73, 105 + 36 * d), ang(math.pi - d * .8), 36, 17, 'sage', 'dark', 1.6)
                    p.rosette(*at(t - step * .5, 105 + 34 * d), 15, 6, 'light', 'blush', 'gold')
                p.rosette(*at(t - step / 2, 105), 20, 8, 'field', 'light', 'gold')
            if k % 2 == 0:
                bloom(p, *at(t, 105), 45, k * .3)
            else:
                p.palmette(*at(t, 112), 38, ang(-math.pi / 2), 'navy', 'field', 'light', 'sage')
            t -= step; k += 1
    p.circle(105, 105, 56, 'light', 'wine', 3); bloom(p, 105, 105, 50, .4)

    p.c.save()
    p.c.rectangle(F, F, W - 2 * F, H - 2 * F); p.c.clip()
    rnd = random.Random(9)
    for gy in range(F + 14, int(CY) + 30, 31):
        for gx in range(F + 14, int(CX) + 30, 31):
            x, y = gx + rnd.uniform(-7, 7), gy + rnd.uniform(-7, 7)
            p.leaf(x, y, rnd.uniform(0, 6.3), 14, 6, rnd.choice(('navy', 'sage', 'navy')), None, 1, teeth=False)
    dx, dy = 236, 186
    ox, oy = CX - 3 * dx - dx / 2, CY - 2 * dy - dy / 2 + dy / 2
    for i in range(-1, 8):                                       # the lattice of curved diamonds
        for j in range(-1, 6):
            x, y = CX - i * dx / 1.0, CY - j * dy
            for sx in (-1, 1):
                p.curve([(x, y - dy / 2), (x + sx * dx * .06, y - dy * .14), (x + sx * dx * .42, y - dy * .14), (x + sx * dx / 2, y)], 'light', 5)
                p.curve([(x + sx * dx / 2, y), (x + sx * dx * .42, y + dy * .14), (x + sx * dx * .06, y + dy * .14), (x, y + dy / 2)], 'light', 5)
    for i in range(0, 8):
        for j in range(0, 6):
            x, y = CX - i * dx / 2, CY - j * dy / 2
            if (i + j) % 2:
                p.rosette(x, y, 17, 8, 'light', 'pink', 'gold')
                for d in (0, math.pi):
                    p.leaf(x + 28 * math.cos(d), y + 28 * math.sin(d), d, 28, 13, 'sage', lw=1.5)
                continue
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                p.leaf(x + 52 * math.cos(a), y + 42 * math.sin(a), a, 44, 20, 'sage', lw=1.8)
            if i % 2 == 0:
                bloom(p, x, y, 46, (i + 2 * j) * .5)
            else:
                for k in range(4):
                    a = k * math.pi / 2
                    for d in (-1, 0, 1):
                        p.petal(x + 26 * math.cos(a), y + 26 * math.sin(a), a + d * .5, 24, 13, 'blush' if d else 'light', 'wine', 1.6)
                p.rosette(x, y, 32, 8, 'wine', 'blush', 'gold')
    # oval medallion with a bouquet
    p.lobed(CX, CY, 276, 214, 20, .09, 'dark'); p.lobed(CX, CY, 264, 203, 20, .09, 'pink')
    p.lobed(CX, CY, 238, 182, 20, .09, 'light', 'wine', 4)
    for k in range(24):
        t = 2 * math.pi * k / 24
        x, y = CX + 190 * math.cos(t), CY + 145 * math.sin(t)
        if k % 2 == 0:
            p.rosette(x, y, 17, 6, 'field' if k % 4 else 'pink', 'light', 'gold')
        else:
            for d in (-1, 1):
                p.leaf(x, y, t + math.pi / 2 + d * .5, 34, 13, 'sage', lw=1.6)
    p.lobed(CX, CY, 154, 116, 12, .16, 'navy', 'gold', 4)
    for k in range(10):
        t = 2 * math.pi * k / 10
        p.leaf(CX + 96 * math.cos(t), CY + 72 * math.sin(t), t, 62, 26, 'sage', lw=1.8)
    for k in range(6):
        t = 2 * math.pi * (k + .5) / 6
        bloom(p, CX + 86 * math.cos(t), CY + 64 * math.sin(t), 34, t)
    bloom(p, CX, CY, 62, .2)
    for x in (CX - 340,):                                        # pendants
        ogive(p, x, CY, 68, 84, 'pink', 'dark', 4, .12, 12); ogive(p, x, CY, 56, 70, 'light', 'wine', 3, .12, 12)
        bloom(p, x, CY, 33, 1.0)
    p.c.restore()


# ---------------------------------------------------------------- almond
def almond(p):
    c = p.c
    rnd = random.Random(21)
    p.colour('sky'); c.paint()
    for _ in range(5200):                                        # brush strokes in the sky
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        a = rnd.uniform(-.5, .5) + math.sin(x / 260) * .7
        L = rnd.uniform(14, 36)
        c.move_to(x, y); c.line_to(x + L * math.cos(a), y + L * math.sin(a))
        p.colour(rnd.choice(('sky2', 'sky2', 'sky3'))); c.set_line_width(rnd.uniform(4, 9)); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    flowers = []

    def smooth(pts, n=16):                                       # Catmull-Rom through the points
        q = [pts[0]] + pts + [pts[-1]]
        out = []
        for i in range(1, len(q) - 2):
            for k in range(n):
                t = k / n
                out.append(tuple(.5 * (2 * q[i][j] + (q[i + 1][j] - q[i - 1][j]) * t
                                       + (2 * q[i - 1][j] - 5 * q[i][j] + 4 * q[i + 1][j] - q[i + 2][j]) * t * t
                                       + (3 * q[i][j] - q[i - 1][j] - 3 * q[i + 1][j] + q[i + 2][j]) * t ** 3) for j in (0, 1)))
        return out + [pts[-1]]

    def normal(line, i):
        (ax, ay), (bx, by) = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        d = math.hypot(bx - ax, by - ay) or 1
        return -(by - ay) / d, (bx - ax) / d

    def branch(pts, w0, w1):
        line = smooth(pts)
        widths = [w0 + (w1 - w0) * i / (len(line) - 1) + 3 * math.sin(i * .7) + rnd.uniform(-1.5, 1.5) for i in range(len(line))]
        sides = []
        for sign in (1, -1):
            sides.append([(x + sign * normal(line, i)[0] * widths[i] / 2, y + sign * normal(line, i)[1] * widths[i] / 2)
                          for i, (x, y) in enumerate(line)])
        for pt in sides[0] + sides[1][::-1]:
            c.line_to(*pt)
        c.close_path(); p.paint('bark', 'dark', 6)
        for col, off, size in (('moss', -.22, .2), ('dark', .24, .14)):   # light and shadow streaks
            for i in range(0, len(line) - 4, 5):
                nx, ny = normal(line, i)
                c.move_to(line[i][0] + nx * widths[i] * off, line[i][1] + ny * widths[i] * off)
                c.line_to(line[i + 3][0] + nx * widths[i] * off, line[i + 3][1] + ny * widths[i] * off)
                p.colour(col); c.set_line_width(max(2, widths[i] * size)); c.stroke()
        return line

    limbs = [([(-60, 1130), (250, 940), (420, 720), (700, 640), (960, 500), (1190, 450), (1370, 310)], 92, 14),
             ([(370, 790), (290, 580), (420, 400), (370, 240), (500, 90)], 48, 8),
             ([(1870, 930), (1590, 850), (1340, 900), (1110, 780), (880, 870), (740, 1010)], 70, 10),
             ([(690, 640), (750, 440), (920, 320), (880, 150), (1010, 70)], 38, 8),
             ([(1870, 250), (1660, 250), (1500, 130), (1290, 160), (1150, 90)], 46, 8),
             ([(1600, 850), (1620, 640), (1480, 540), (1550, 390), (1700, 330)], 38, 7),
             ([(250, 940), (170, 700), (240, 560), (120, 400), (170, 260)], 42, 7)]
    lines = []
    for pts, w0, w1 in limbs:
        line = smooth(pts)
        for i in range(12, len(line) - 6, 11):                  # side twigs
            x, y = line[i]
            nx, ny = normal(line, i)
            side = 1 if (i // 11) % 2 else -1
            L = rnd.uniform(70, 150)
            tx, ty = x + side * nx * L + rnd.uniform(-45, 45), y + side * ny * L + rnd.uniform(-45, 45)
            twig = branch([(x, y), ((x + tx) / 2 + rnd.uniform(-22, 22), (y + ty) / 2 + rnd.uniform(-22, 22)), (tx, ty)], 17, 6)
            lines.append(twig)
    for pts, w0, w1 in limbs:
        lines.append(branch(pts, w0, w1))
    spots = [(pt, i == len(line) - 1) for line in lines for i, pt in enumerate(line) if i % 7 == 3 or i == len(line) - 1]
    rnd.shuffle(spots)
    spots.sort(key=lambda s: not s[1])                           # tips blossom first
    for (x, y), tip in spots:
        for _ in range(6):
            fx, fy, r = x + rnd.uniform(-48, 48), y + rnd.uniform(-48, 48), rnd.uniform(28, 48)
            if 70 < fx < W - 70 and 70 < fy < H - 70 and all(math.hypot(fx - u, fy - v) > (r + q) * .88 for u, v, q in flowers):
                flowers.append((fx, fy, r))
                break

    def petal(x, y, a, r, fill):
        c.save(); c.translate(x, y); c.rotate(a)
        c.move_to(0, 0)
        c.curve_to(r * .2, -r * .5, r * .95, -r * .62, r, -r * .12)
        c.line_to(r * .9, 0); c.line_to(r, r * .12)                 # the little notch of almond petals
        c.curve_to(r * .95, r * .62, r * .2, r * .5, 0, 0)
        c.close_path(); c.restore()
        p.paint(fill, 'line', 2.6)

    for x, y, r in flowers:
        if not (-20 < x < W + 20 and -20 < y < H + 20):
            continue
        turn = rnd.uniform(0, 6.3)
        if rnd.random() < .17:                                   # a bud
            for d in (-.35, .35, 0):
                petal(x, y, turn + d, r * .7, 'blush' if d else 'white')
            p.circle(x - 5 * math.cos(turn), y - 5 * math.sin(turn), r * .17, 'bark', 'dark', 2)
            continue
        base = 'blush' if rnd.random() < .2 else 'white'
        for k in range(5):
            petal(x, y, turn + k * 2 * math.pi / 5, r * rnd.uniform(.9, 1.08), base if k % 2 == 0 else ('shade' if base == 'white' else 'white'))
        p.circle(x, y, r * .2, 'heart', None)
        for k in range(9):
            t = turn + k * .7
            ex, ey = x + r * .5 * math.cos(t), y + r * .5 * math.sin(t)
            c.move_to(x, y); c.line_to(ex, ey); p.colour('heart'); c.set_line_width(2.4); c.stroke()
            p.circle(ex, ey, 4.2, 'pollen', None)
    # the woven edge, with square corners
    c.set_line_join(cairo.LINE_JOIN_MITER)
    for inset, col, width in ((15, 'navy', 30), (37, 'cream', 14), (48, 'navy', 8)):
        c.rectangle(inset, inset, W - 2 * inset, H - 2 * inset); p.colour(col); c.set_line_width(width); c.stroke()


# ---------------------------------------------------------------- weaving
def weave(img, way, seed, mixes=True):
    """Knots and uneven dye, with much less wear than the faded set."""
    rng = np.random.default_rng(seed)
    kw, kh = 900, 600
    small = cv2.resize(img, (kw, kh), interpolation=cv2.INTER_AREA).astype(np.float32)
    colours = [np.array(v, np.float32) for v in way.values()]
    if mixes:                                                    # blended yarns keep edges soft
        colours += [(a + b) / 2 for i, a in enumerate(colours) for b in colours[i + 1:]]
    best = np.full((kh, kw), 1e9, np.float32)
    k = np.zeros_like(small)
    for col in colours:
        d = ((small - col) ** 2).sum(axis=2)
        nearer = d < best
        best[nearer] = d[nearer]; k[nearer] = col
    k = k * (1 + (noise(rng, kh, 1, 2) if False else cv2.resize(rng.random((70, 1)).astype(np.float32), (kw, kh))[..., None] - .5) * .1)
    k = k * (1 + (rng.random((kh, kw, 1)).astype(np.float32) - .5) * .13)
    wear = .7 * noise(rng, kh, kw, 12) + .3 * noise(rng, kh, kw, 70)
    wear = np.clip((wear - .55) * 2.4, 0, 1)[..., None]
    k += (np.array((206, 190, 166), np.float32) - k) * wear * .11
    big = cv2.resize(np.clip(k, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(np.float32)
    pile = np.tile(np.array([[1.07, 1.02], [.97, .9]], np.float32), (H // 2, W // 2))
    big = big * pile[..., None] + (rng.random((H, W, 1)).astype(np.float32) - .5) * 12
    return cv2.GaussianBlur(np.clip(big, 0, 255).astype(np.uint8), (3, 3), .5)


def make(name, draw, way, mirrored, out):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    p = Pen(cairo.Context(surface), way)
    p.c.set_line_join(cairo.LINE_JOIN_ROUND)
    draw(p)
    surface.flush()
    rgb = np.frombuffer(surface.get_data(), np.uint8).reshape(H, W, 4)[..., 2::-1]
    if mirrored:                                                 # only the top left quarter was designed
        q = rgb[:H // 2, :W // 2]
        top = np.concatenate([q, q[:, ::-1]], axis=1)
        rgb = np.concatenate([top, top[::-1]], axis=0)
    rug = weave(np.ascontiguousarray(rgb), way, len(name) * 11)
    cv2.imwrite(os.path.join(out, name + '.jpg'), rug[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Resources')
    for name, draw, way, mirrored in (('ruby', ruby, RUBY, True), ('rose', rose, ROSE, True), ('almond', almond, ALMOND, False)):
        make(name, draw, way, mirrored, out)
        print('drew', name)
