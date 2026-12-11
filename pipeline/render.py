#!/usr/bin/env python3
"""Sketchy History Media - stickman Short renderer.

Usage: python3 render.py spec.json out_bed.mp4 [--preview t1,t2,...]

Renders 1080x1920@30 visuals + burned captions + music + sfx (NO voice).
The voice is added afterwards by vidiq_compose (voiceover = vidIQ Liam).
See README.md for the spec format.
"""
import json, math, random, subprocess, sys, os
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
TITLE_FONT = "Permanent Marker"
HAND_FONT = "Patrick Hand"
YELLOW = (0.98, 0.78, 0.18)
RED = (0.90, 0.25, 0.20)
WHITE = (1, 1, 1)
INK = (0.13, 0.12, 0.12)

COLORS = {
    "green": (0.22, 0.60, 0.30), "purple": (0.42, 0.22, 0.62), "brown": (0.45, 0.28, 0.16),
    "red": (0.80, 0.22, 0.20), "blue": (0.20, 0.40, 0.75), "gray": (0.50, 0.50, 0.52),
    "black": (0.15, 0.15, 0.17), "gold": (0.85, 0.65, 0.15), "white": (0.95, 0.95, 0.93),
    "orange": (0.90, 0.50, 0.15), "navy": (0.15, 0.20, 0.40), "rags": (0.55, 0.47, 0.36),
}
SKIN = {"light": (0.96, 0.84, 0.70), "mid": (0.87, 0.68, 0.50), "tan": (0.74, 0.53, 0.36),
        "dark": (0.50, 0.33, 0.22), "pale": (0.97, 0.95, 0.92)}


def col(c):
    if isinstance(c, (list, tuple)):
        return tuple(c)
    if isinstance(c, str) and c.startswith("#"):
        return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return COLORS.get(c, SKIN.get(c, (0.5, 0.5, 0.5)))


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


# ------------------------------------------------------------------ text
def text_path_width(cr, text, size, font=TITLE_FONT, sx=0.88):
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    return cr.text_extents(text)[4] * sx


def draw_word(cr, x, y, text, size, fill, font=TITLE_FONT, stroke=None, sx=0.88, shadow=True):
    """x,y = left baseline. Outlined marker text."""
    stroke = size * 0.16 if stroke is None else stroke
    cr.save()
    cr.translate(x, y)
    cr.scale(sx, 1)
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    if shadow:
        cr.save(); cr.translate(size * 0.05, size * 0.07)
        cr.text_path(text); cr.set_source_rgba(0, 0, 0, 0.35)
        cr.set_line_width(stroke); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke_preserve(); cr.fill(); cr.restore()
    cr.move_to(0, 0)
    cr.text_path(text)
    cr.set_source_rgb(*INK)
    cr.set_line_width(stroke)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.stroke_preserve()
    cr.set_source_rgb(*fill)
    cr.fill()
    cr.restore()


def parse_marked(line):
    """'PAID TO *POISON TOADS* ^DEATH^' -> [(word,color)]; markers may span words."""
    out, cur = [], WHITE
    for w in line.split():
        c = cur
        if w.startswith("*"):
            c = cur = YELLOW; w = w[1:]
        elif w.startswith("^"):
            c = cur = RED; w = w[1:]
        if w.endswith("*") or w.endswith("^"):
            w = w[:-1]; cur = WHITE
        out.append((w, c))
    return out


def draw_marked_line(cr, cx, y, line, size, max_w=980):
    words = parse_marked(line)
    sp = size * 0.28
    while True:
        widths = [text_path_width(cr, w, size) for w, _ in words]
        total = sum(widths) + sp * (len(words) - 1)
        if total <= max_w or size < 40:
            break
        size *= 0.93; sp = size * 0.28
    x = cx - total / 2
    for (w, c), ww in zip(words, widths):
        draw_word(cr, x, y, w, size, c)
        x += ww + sp


# ------------------------------------------------------------------ backgrounds
def bg_room(cr, wall=(0.97, 0.91, 0.80), floor=(0.62, 0.44, 0.28), floor_y=1560):
    cr.set_source_rgb(*wall); cr.paint()
    g = cairo.RadialGradient(W / 2, H * 0.45, 200, W / 2, H * 0.45, 1300)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.10)
    cr.set_source(g); cr.paint()
    cr.rectangle(0, floor_y, W, H - floor_y); cr.set_source_rgb(*floor); cr.fill()
    cr.rectangle(0, floor_y - 10, W, 18); cr.set_source_rgb(floor[0] * .7, floor[1] * .7, floor[2] * .7); cr.fill()


def bg_tent(cr):
    bg_room(cr)
    cr.save()
    n = 14
    for i in range(n):
        a0 = math.pi * i / n; a1 = math.pi * (i + 1) / n
        cr.move_to(W / 2, -260)
        cr.line_to(W / 2 - math.cos(a0) * 1400, -260 + math.sin(a0) * 520)
        cr.line_to(W / 2 - math.cos(a1) * 1400, -260 + math.sin(a1) * 520)
        cr.close_path()
        cr.set_source_rgb(*(RED if i % 2 == 0 else (0.98, 0.95, 0.90))); cr.fill()
    cr.restore()


def bg_brick(cr, base=(0.80, 0.76, 0.70)):
    cr.set_source_rgb(*base); cr.paint()
    cr.set_source_rgba(0, 0, 0, 0.12); cr.set_line_width(4)
    bh, bw = 70, 180
    for r in range(0, H // bh + 1):
        y = r * bh
        cr.move_to(0, y); cr.line_to(W, y); cr.stroke()
        off = (r % 2) * bw / 2
        x = -off
        while x < W:
            cr.move_to(x, y); cr.line_to(x, y + bh); cr.stroke(); x += bw
    cr.rectangle(0, 1560, W, H - 1560); cr.set_source_rgb(0.45, 0.42, 0.40); cr.fill()


def bg_outdoor(cr, sky=(0.62, 0.82, 0.95), ground=(0.45, 0.68, 0.32), horizon=1350):
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgb(0, *sky); g.add_color_stop_rgb(1, min(1, sky[0] + .2), min(1, sky[1] + .12), min(1, sky[2] + .05))
    cr.set_source(g); cr.paint()
    cr.rectangle(0, horizon, W, H - horizon); cr.set_source_rgb(*ground); cr.fill()
    for (x, y, s) in [(200, 330, 1.0), (760, 250, 0.8)]:
        cr.set_source_rgba(1, 1, 1, 0.9)
        for dx, dy, r in [(0, 0, 60), (60, -20, 70), (125, 0, 55)]:
            cr.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); cr.fill()


def bg_river(cr):
    bg_outdoor(cr, ground=(0.45, 0.66, 0.35), horizon=1200)
    cr.rectangle(0, 1380, W, 540); cr.set_source_rgb(0.30, 0.55, 0.78); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.5); cr.set_line_width(6)
    for i in range(8):
        y = 1450 + i * 60; x = (i * 170) % W
        cr.move_to(x, y); cr.curve_to(x + 40, y - 15, x + 80, y + 15, x + 120, y); cr.stroke()


def bg_night(cr):
    cr.set_source_rgb(0.10, 0.12, 0.25); cr.paint()
    rnd = random.Random(3)
    cr.set_source_rgba(1, 1, 0.9, 0.8)
    for _ in range(60):
        cr.arc(rnd.uniform(0, W), rnd.uniform(0, 1100), rnd.uniform(2, 5), 0, 2 * math.pi); cr.fill()
    cr.arc(820, 380, 90, 0, 2 * math.pi); cr.set_source_rgb(0.98, 0.95, 0.80); cr.fill()
    cr.rectangle(0, 1500, W, 420); cr.set_source_rgb(0.12, 0.20, 0.14); cr.fill()


def bg_palace(cr):
    bg_room(cr, wall=(0.93, 0.86, 0.68), floor=(0.62, 0.18, 0.18))
    cr.set_source_rgba(0.75, 0.6, 0.25, 0.5); cr.set_line_width(14)
    for x in (120, 960):
        cr.rectangle(x - 45, 300, 90, 1260); cr.stroke()
    cr.move_to(0, 300); cr.line_to(W, 300); cr.stroke()


def bg_plain(cr, color=(0.97, 0.93, 0.85)):
    cr.set_source_rgb(*color); cr.paint()


def bg_sea(cr):
    bg_outdoor(cr, sky=(0.55, 0.70, 0.85), ground=(0.20, 0.42, 0.65), horizon=1250)
    cr.rectangle(0, 1450, W, 470); cr.set_source_rgb(0.45, 0.30, 0.18); cr.fill()  # ship deck
    cr.set_source_rgba(0, 0, 0, 0.2); cr.set_line_width(5)
    for x in range(0, W, 120):
        cr.move_to(x, 1450); cr.line_to(x, H); cr.stroke()


def bg_mine(cr):
    cr.set_source_rgb(0.20, 0.17, 0.15); cr.paint()
    g = cairo.RadialGradient(W / 2, 900, 100, W / 2, 900, 900)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.35); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(g); cr.paint()
    cr.rectangle(0, 1560, W, 360); cr.set_source_rgb(0.12, 0.10, 0.09); cr.fill()


BACKGROUNDS = {"room": bg_room, "tent": bg_tent, "brick": bg_brick, "outdoor": bg_outdoor,
               "river": bg_river, "night": bg_night, "palace": bg_palace, "plain": bg_plain,
               "sea": bg_sea, "mine": bg_mine}


# ------------------------------------------------------------------ stickman
def stroke_line(cr, pts, w=9, c=INK):
    cr.set_source_rgb(*c); cr.set_line_width(w)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.stroke()


def draw_face(cr, r, face, t):
    cr.set_source_rgb(*INK)
    blink = (int(t * 10) % 37) == 0
    ex, ey = r * 0.33, -r * 0.12
    if face in ("happy", "smug"):
        for sx in (-1, 1):
            cr.set_line_width(6); cr.arc(sx * ex, ey + 6, r * 0.13, math.pi * 1.1, math.pi * 1.9); cr.stroke()
        cr.set_line_width(7)
        if face == "smug":
            cr.move_to(-r * .25, r * .35); cr.curve_to(-r * .05, r * .45, r * .2, r * .40, r * .35, r * .22); cr.stroke()
        else:
            cr.arc(0, r * 0.18, r * 0.32, 0.15 * math.pi, 0.85 * math.pi); cr.stroke()
        return
    if face == "dead":
        cr.set_line_width(6)
        for sx in (-1, 1):
            x = sx * ex
            cr.move_to(x - 12, ey - 12); cr.line_to(x + 12, ey + 12); cr.stroke()
            cr.move_to(x + 12, ey - 12); cr.line_to(x - 12, ey + 12); cr.stroke()
        cr.move_to(-r * .25, r * .4); cr.line_to(r * .25, r * .4); cr.stroke(); return
    # eyes
    er = r * (0.16 if face in ("shock", "scared") else 0.11)
    for sx in (-1, 1):
        if blink and face == "neutral":
            cr.set_line_width(5); cr.move_to(sx * ex - er, ey); cr.line_to(sx * ex + er, ey); cr.stroke()
        else:
            cr.arc(sx * ex, ey, er, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill_preserve()
            cr.set_source_rgb(*INK); cr.set_line_width(4); cr.stroke()
            cr.arc(sx * ex, ey, er * 0.5, 0, 2 * math.pi); cr.fill()
    cr.set_line_width(7)
    if face in ("shock", "scared"):
        cr.save(); cr.translate(0, r * 0.42); cr.scale(1, 1.35)
        cr.arc(0, 0, r * 0.13, 0, 2 * math.pi); cr.restore(); cr.fill()
        if face == "scared":
            cr.set_line_width(5)
            for sx in (-1, 1):
                cr.move_to(sx * ex - 15 * sx, ey - er - 18); cr.line_to(sx * ex + 15 * sx, ey - er - 8); cr.stroke()
    elif face == "sad":
        cr.arc(0, r * 0.6, r * 0.25, 1.2 * math.pi, 1.8 * math.pi); cr.stroke()
    elif face == "angry":
        cr.set_line_width(6)
        for sx in (-1, 1):
            cr.move_to(sx * ex + 20 * sx, ey - er - 16); cr.line_to(sx * ex - 14 * sx, ey - er - 4); cr.stroke()
        cr.move_to(-r * .25, r * .42); cr.line_to(r * .25, r * .42); cr.stroke()
    elif face == "sick":
        cr.move_to(-r * .3, r * .4)
        for i in range(1, 5):
            cr.line_to(-r * .3 + i * r * .15, r * (.33 if i % 2 else .45))
        cr.stroke()
    else:
        cr.move_to(-r * 0.18, r * 0.40); cr.line_to(r * 0.18, r * 0.40); cr.stroke()


def draw_hat(cr, r, hat):
    if not hat:
        return
    cr.set_line_width(5)
    if hat == "tophat":
        cr.rectangle(-r * .8, -r * .95, r * 1.6, r * .14); cr.set_source_rgb(*INK); cr.fill()
        cr.rectangle(-r * .55, -r * 1.85, r * 1.1, r * .95); cr.fill()
    elif hat == "crown":
        cr.move_to(-r * .7, -r * .75); cr.line_to(-r * .7, -r * 1.35); cr.line_to(-r * .35, -r * 1.05)
        cr.line_to(0, -r * 1.45); cr.line_to(r * .35, -r * 1.05); cr.line_to(r * .7, -r * 1.35); cr.line_to(r * .7, -r * .75)
        cr.close_path(); cr.set_source_rgb(*YELLOW); cr.fill_preserve(); cr.set_source_rgb(*INK); cr.stroke()
    elif hat == "jester":
        for sx, c in ((-1, RED), (1, YELLOW)):
            cr.move_to(0, -r * .8); cr.curve_to(sx * r * .5, -r * 1.6, sx * r * 1.1, -r * 1.4, sx * r * 1.2, -r * .9)
            cr.line_to(sx * r * .2, -r * .75); cr.close_path(); cr.set_source_rgb(*c); cr.fill_preserve()
            cr.set_source_rgb(*INK); cr.stroke()
            cr.arc(sx * r * 1.2, -r * .9, r * .13, 0, 2 * math.pi); cr.set_source_rgb(*YELLOW); cr.fill_preserve(); cr.set_source_rgb(*INK); cr.stroke()
    elif hat == "cap":
        cr.arc(0, -r * .35, r * .95, math.pi, 2 * math.pi); cr.set_source_rgb(0.3, 0.3, 0.35); cr.fill()
        cr.rectangle(0, -r * .45, r * 1.3, r * .14); cr.fill()
    elif hat == "helmet":
        cr.arc(0, -r * .3, r * 1.02, math.pi, 2 * math.pi); cr.set_source_rgb(0.6, 0.6, 0.62); cr.fill_preserve()
        cr.set_source_rgb(*INK); cr.stroke()
    elif hat == "wig":
        cr.set_source_rgb(0.95, 0.95, 0.95)
        for sx in (-1, 1):
            for k in range(3):
                cr.arc(sx * r * .95, -r * .3 + k * r * .38, r * .25, 0, 2 * math.pi); cr.fill()
        cr.arc(0, -r * .55, r * .85, math.pi, 2 * math.pi); cr.fill()
    elif hat == "hood":
        cr.arc(0, 0, r * 1.18, 0, 2 * math.pi); cr.set_source_rgb(0.35, 0.28, 0.22); cr.fill()


ARM_POSES = {  # right arm (upper, lower) angles in degrees; 0=right, 90=down. Left arm = mirror unless "l" given.
    "down": {"r": (75, 95)}, "point": {"r": (-10, -15), "l": (100, 95)}, "wave": {"r": (-50, -95), "l": (100, 95)},
    "up": {"r": (-60, -80)}, "hips": {"r": (40, 140)}, "hold": {"r": (20, -10)},
    "shrug": {"r": (30, -60)}, "cover": {"r": (-120, -200)}, "eat": {"r": (40, -150), "l": (100, 95)},
    "cheer": {"r": (-45, -60)}, "think": {"r": (60, -130), "l": (100, 95)},
}


def draw_stickman(cr, a, t):
    x, y = a.get("x", 540), a.get("y", 1900)
    s = a.get("scale", 1.2)
    anim = a.get("anim", "bob")
    flip = -1 if a.get("flip") else 1
    phase = a.get("phase", 0.0)
    dy = 0; rot = 0; dx = 0
    if anim == "bob":
        dy = math.sin((t + phase) * 6) * 6
    elif anim == "shake":
        dx = math.sin((t + phase) * 70) * 7
    elif anim == "jump":
        dy = -abs(math.sin((t + phase) * 7)) * 60
    elif anim == "walk":
        dy = -abs(math.sin((t + phase) * 9)) * 10
    elif anim == "tremble":
        dx = math.sin((t + phase) * 90) * 3
    elif anim == "fall":
        rot = min(90, (t - a.get("t0", 0)) * 260)
    cr.save()
    cr.translate(x + dx, y + dy)
    cr.scale(s * flip, s)
    if rot:
        cr.rotate(math.radians(rot))
    skin = col(a.get("skin", "light")); body = col(a.get("body", "green"))
    r = 62
    hip = (0, -250); neck = (0, -470)
    # legs
    sw = math.sin((t + phase) * 9) * 25 if anim == "walk" else 0
    for side, swing in ((-1, sw), (1, -sw)):
        ang = math.radians(90 + side * 10 + swing)
        knee = (hip[0] + math.cos(ang) * 125, hip[1] + math.sin(ang) * 125)
        foot = (knee[0] + math.cos(ang) * 125, knee[1] + math.sin(ang) * 125)
        stroke_line(cr, [hip, knee, foot], 9)
    # arms (behind body)
    # torso
    cr.rectangle(-52, -460, 104, 225)
    cr.set_source_rgb(*body); cr.fill_preserve(); cr.set_source_rgb(*INK); cr.set_line_width(5); cr.stroke()
    stroke_line(cr, [(0, -470), (0, -455)], 9)
    pose = dict(ARM_POSES.get(a.get("arm", "down"), ARM_POSES["down"]))
    if a.get("arm") == "wave":
        wob = math.sin((t + phase) * 10) * 18
        pose["r"] = (-50 + wob, -95 + wob)
    rpose = pose["r"]
    lpose = pose.get("l", (180 - rpose[0], 180 - rpose[1]))
    for (a1, a2), side in ((lpose, -1), (rpose, 1)):
        p0 = (side * 46, -440)
        e = (p0[0] + math.cos(math.radians(a1)) * 95, p0[1] + math.sin(math.radians(a1)) * 95)
        h = (e[0] + math.cos(math.radians(a2)) * 95, e[1] + math.sin(math.radians(a2)) * 95)
        stroke_line(cr, [p0, e, h], 9)
    # head
    cr.save(); cr.translate(0, -470 - r + 6)
    if a.get("hat") == "hood":
        draw_hat(cr, r, "hood")
    cr.arc(0, 0, r, 0, 2 * math.pi); cr.set_source_rgb(*skin); cr.fill_preserve()
    cr.set_source_rgb(*INK); cr.set_line_width(6); cr.stroke()
    if not a.get("hat"):
        cr.set_line_width(4)
        for k in (-1, 1):
            cr.move_to(k * 8, -r + 2); cr.line_to(k * 14, -r - 14); cr.stroke()
    draw_face(cr, r, a.get("face", "neutral"), t + phase)
    if a.get("sweat"):
        cr.set_source_rgb(0.35, 0.65, 0.95)
        yy = -r * 0.1 + ((t * 80) % 60)
        cr.move_to(r * 0.95, yy - 18); cr.curve_to(r * 1.15, yy + 10, r * 0.75, yy + 10, r * 0.95, yy - 18); cr.fill()
    if a.get("hat") != "hood":
        draw_hat(cr, r, a.get("hat"))
    cr.restore()
    cr.restore()


# ------------------------------------------------------------------ props
def outline(cr, w=6):
    cr.set_source_rgb(*INK); cr.set_line_width(w); cr.stroke()


def p_toad(cr, p, t):
    cr.save(); cr.scale(1.25, 1)
    cr.arc(0, 0, 90, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgb(0.40, 0.68, 0.32); cr.fill_preserve(); outline(cr)
    for sx in (-1, 1):
        cr.arc(sx * 55, -70, 32, 0, 2 * math.pi); cr.set_source_rgb(0.40, 0.68, 0.32); cr.fill_preserve(); outline(cr)
        cr.arc(sx * 55, -70, 18, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); outline(cr, 3)
        cr.arc(sx * 55, -70, 8, 0, 2 * math.pi); cr.set_source_rgb(*INK); cr.fill()
    cr.set_source_rgba(0.2, 0.4, 0.15, 0.6)
    for (dx, dy) in [(-50, 20), (40, 35), (-10, 50), (60, -5)]:
        cr.arc(dx, dy, 10, 0, 2 * math.pi); cr.fill()
    cr.arc(0, 0, 55, 0.2 * math.pi, 0.8 * math.pi); outline(cr, 6)


def p_potion(cr, p, t):
    c = col(p.get("color", (0.62, 0.35, 0.95)))
    cr.arc(0, 30, 75, 0, 2 * math.pi); cr.set_source_rgb(*c); cr.fill_preserve(); outline(cr)
    cr.rectangle(-25, -95, 50, 70); cr.set_source_rgb(*c); cr.fill_preserve(); outline(cr)
    cr.rectangle(-30, -125, 60, 32); cr.set_source_rgb(0.65, 0.45, 0.25); cr.fill_preserve(); outline(cr)
    cr.set_source_rgba(1, 1, 1, 0.5); cr.arc(-25, 10, 15, 0, 2 * math.pi); cr.fill()


def p_coins(cr, p, t):
    cr.move_to(-90, 90); cr.curve_to(-120, -20, -60, -60, -30, -70); cr.line_to(30, -70)
    cr.curve_to(60, -60, 120, -20, 90, 90); cr.close_path()
    cr.set_source_rgb(0.72, 0.55, 0.32); cr.fill_preserve(); outline(cr)
    cr.rectangle(-35, -95, 70, 28); cr.set_source_rgb(0.62, 0.45, 0.25); cr.fill_preserve(); outline(cr)
    draw_word(cr, -30, 50, "$", 110, YELLOW, shadow=False)


def p_coin(cr, p, t):
    sx = abs(math.cos(t * 5))
    cr.save(); cr.scale(max(0.15, sx), 1); cr.arc(0, 0, 70, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgb(*YELLOW); cr.fill_preserve(); outline(cr)


def p_skull(cr, p, t):
    cr.arc(0, -20, 90, 0, 2 * math.pi); cr.set_source_rgb(0.97, 0.96, 0.92); cr.fill_preserve(); outline(cr)
    cr.rectangle(-50, 50, 100, 55); cr.set_source_rgb(0.97, 0.96, 0.92); cr.fill_preserve(); outline(cr)
    cr.set_source_rgb(*INK)
    for sx in (-1, 1):
        cr.arc(sx * 35, -20, 24, 0, 2 * math.pi); cr.fill()
    cr.move_to(0, 15); cr.line_to(-12, 40); cr.line_to(12, 40); cr.close_path(); cr.fill()
    for k in (-25, 0, 25):
        cr.move_to(k, 60); cr.line_to(k, 100); cr.set_line_width(4); cr.stroke()


def p_bars(cr, p, t):
    w, h = p.get("w", 700), p.get("h", 800)
    cr.set_source_rgb(0.25, 0.25, 0.28); cr.set_line_width(22)
    for i in range(7):
        x = -w / 2 + i * w / 6
        cr.move_to(x, -h / 2); cr.line_to(x, h / 2); cr.stroke()
    cr.set_line_width(28)
    for y in (-h / 2, h / 2):
        cr.move_to(-w / 2 - 20, y); cr.line_to(w / 2 + 20, y); cr.stroke()


def p_swan(cr, p, t):
    cr.save(); cr.scale(1.5, 1); cr.arc(0, 0, 80, 0, math.pi * 2); cr.restore()
    cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); outline(cr)
    cr.move_to(80, -20); cr.curve_to(150, -60, 60, -180, 110, -230)
    cr.set_line_width(36); cr.set_source_rgb(*INK); cr.stroke_preserve()
    cr.set_line_width(26); cr.set_source_rgb(1, 1, 1); cr.stroke()
    cr.arc(115, -235, 30, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); outline(cr)
    cr.move_to(140, -245); cr.line_to(195, -225); cr.line_to(140, -220); cr.close_path()
    cr.set_source_rgb(*col("orange")); cr.fill_preserve(); outline(cr, 4)
    cr.arc(118, -242, 6, 0, 2 * math.pi); cr.set_source_rgb(*INK); cr.fill()


def p_rat(cr, p, t):
    cr.save(); cr.scale(1.6, 1); cr.arc(0, 0, 55, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgb(0.55, 0.52, 0.50); cr.fill_preserve(); outline(cr)
    cr.arc(95, -20, 38, 0, 2 * math.pi); cr.set_source_rgb(0.55, 0.52, 0.50); cr.fill_preserve(); outline(cr)
    cr.arc(85, -60, 20, 0, 2 * math.pi); cr.set_source_rgb(0.85, 0.65, 0.65); cr.fill_preserve(); outline(cr, 4)
    cr.arc(108, -28, 6, 0, 2 * math.pi); cr.set_source_rgb(*INK); cr.fill()
    cr.move_to(-85, 10); cr.curve_to(-160, 40, -170, -40, -230, -10); cr.set_line_width(7); cr.stroke()


def p_leech(cr, p, t):
    wig = math.sin(t * 8) * 15
    cr.move_to(-90, 0); cr.curve_to(-40, -40 + wig, 40, 40 - wig, 90, 0)
    cr.set_line_width(48); cr.set_source_rgb(*INK); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke_preserve()
    cr.set_line_width(38); cr.set_source_rgb(0.30, 0.25, 0.18); cr.stroke()


def p_cannon(cr, p, t):
    cr.save(); cr.rotate(-0.3)
    cr.rectangle(-160, -50, 300, 100); cr.set_source_rgb(0.25, 0.25, 0.27); cr.fill_preserve(); outline(cr)
    cr.restore()
    cr.arc(-20, 70, 70, 0, 2 * math.pi); cr.set_source_rgb(0.55, 0.35, 0.18); cr.fill_preserve(); outline(cr)


def p_fire(cr, p, t):
    f = math.sin(t * 14) * 12
    for c, s in ((RED, 1.0), (col("orange"), 0.7), (YELLOW, 0.4)):
        cr.move_to(-90 * s, 80); cr.curve_to(-120 * s, -40, -20 * s, -80 * s + f, 0, -200 * s - f)
        cr.curve_to(20 * s, -80 * s - f, 120 * s, -40, 90 * s, 80); cr.close_path()
        cr.set_source_rgb(*c); cr.fill()


def p_bucket(cr, p, t):
    cr.move_to(-80, -80); cr.line_to(80, -80); cr.line_to(60, 90); cr.line_to(-60, 90); cr.close_path()
    cr.set_source_rgb(0.58, 0.40, 0.22); cr.fill_preserve(); outline(cr)
    cr.arc(0, -80, 80, math.pi, 2 * math.pi); outline(cr, 5)
    if p.get("stink", True):
        cr.set_source_rgb(0.4, 0.6, 0.2); cr.set_line_width(7)
        for k in (-40, 0, 40):
            yy = -110 - (t * 60 % 40)
            cr.move_to(k, yy); cr.curve_to(k - 20, yy - 30, k + 20, yy - 50, k, yy - 80); cr.stroke()


def p_scroll(cr, p, t):
    cr.rectangle(-150, -200, 300, 400); cr.set_source_rgb(0.96, 0.90, 0.75); cr.fill_preserve(); outline(cr)
    for y in (-200, 200):
        cr.save(); cr.translate(0, y); cr.scale(1, 0.35); cr.arc(0, 0, 170, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgb(0.88, 0.78, 0.58); cr.fill_preserve(); outline(cr, 5)
    cr.set_source_rgba(0, 0, 0, 0.4); cr.set_line_width(5)
    for k in range(6):
        cr.move_to(-110, -130 + k * 50); cr.line_to(110 - (k % 3) * 30, -130 + k * 50); cr.stroke()


def p_card(cr, p, t):
    """Handwritten index card: p.lines = [..] first line bigger; p.footer red."""
    w, h = p.get("w", 640), p.get("h", 440)
    cr.save(); cr.rotate(math.radians(p.get("tilt", -2)))
    cr.rectangle(-w / 2 + 10, -h / 2 + 14, w, h); cr.set_source_rgba(0, 0, 0, 0.25); cr.fill()
    cr.rectangle(-w / 2, -h / 2, w, h); cr.set_source_rgb(1, 0.99, 0.95); cr.fill_preserve(); outline(cr, 5)
    cr.select_font_face(HAND_FONT); y = -h / 2 + 90
    for i, ln in enumerate(p.get("lines", [])):
        cr.set_font_size(56 if i == 0 else 40); cr.set_source_rgb(*INK)
        cr.move_to(-w / 2 + 40, y); cr.show_text(ln); y += 80 if i == 0 else 55
    if p.get("footer"):
        cr.set_font_size(38); cr.set_source_rgb(*RED); cr.move_to(-w / 2 + 40, h / 2 - 40); cr.show_text(p["footer"])
    cr.restore()


def p_sign(cr, p, t):
    """Big text badge. p.text, p.color (bg)."""
    txt = p.get("text", "")
    size = p.get("size", 90)
    tw = text_path_width(cr, txt, size)
    pad = 40
    cr.save(); cr.rotate(math.radians(p.get("tilt", -3)))
    rr(cr, -tw / 2 - pad, -size * 0.95, tw + pad * 2, size * 1.35, 24)
    cr.set_source_rgb(*col(p.get("color", RED))); cr.fill_preserve(); outline(cr, 7)
    draw_word(cr, -tw / 2, size * 0.18, txt, size, col(p.get("fg", WHITE)), shadow=False)
    cr.restore()


def p_bignum(cr, p, t):
    txt = p.get("text", "")
    size = p.get("size", 260)
    tw = text_path_width(cr, txt, size)
    draw_word(cr, -tw / 2, size * 0.35, txt, size, col(p.get("color", YELLOW)))


def p_crowd(cr, p, t):
    """Row of shocked heads along the bottom edge."""
    n = p.get("n", 8); y = 0
    rnd = random.Random(7)
    for i in range(n):
        x = -W / 2 + 70 + i * (W - 140) / max(1, n - 1)
        bob = math.sin(t * 8 + i) * 6
        cr.save(); cr.translate(x, y + bob)
        cr.arc(0, 0, 58, 0, 2 * math.pi)
        cr.set_source_rgb(*list(SKIN.values())[rnd.randrange(4)]); cr.fill_preserve(); outline(cr, 5)
        draw_face(cr, 58, p.get("face", "shock"), t + i)
        cr.restore()


def p_arrow(cr, p, t):
    L = p.get("len", 220); wob = math.sin(t * 10) * 10
    cr.save(); cr.rotate(math.radians(p.get("angle", 90))); cr.translate(wob, 0)
    cr.move_to(-L / 2, 0); cr.line_to(L / 2 - 50, 0); cr.set_line_width(30); cr.set_source_rgb(*INK); cr.stroke()
    cr.move_to(L / 2, 0); cr.line_to(L / 2 - 90, -60); cr.line_to(L / 2 - 90, 60); cr.close_path(); cr.fill()
    cr.move_to(-L / 2 + 6, 0); cr.line_to(L / 2 - 56, 0); cr.set_line_width(16); cr.set_source_rgb(*RED); cr.stroke()
    cr.move_to(L / 2 - 14, 0); cr.line_to(L / 2 - 80, -44); cr.line_to(L / 2 - 80, 44); cr.close_path(); cr.fill()
    cr.restore()


def p_x(cr, p, t):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, c in ((60, INK), (40, RED)):
        cr.set_line_width(w); cr.set_source_rgb(*c)
        cr.move_to(-150, -150); cr.line_to(150, 150); cr.stroke(); cr.move_to(150, -150); cr.line_to(-150, 150); cr.stroke()


def p_check(cr, p, t):
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, c in ((60, INK), (40, (0.25, 0.7, 0.3))):
        cr.set_line_width(w); cr.set_source_rgb(*c)
        cr.move_to(-130, 0); cr.line_to(-40, 100); cr.line_to(150, -130); cr.stroke()


def p_table(cr, p, t):
    w = p.get("w", 520)
    cr.rectangle(-w / 2, -30, w, 40); cr.set_source_rgb(0.55, 0.36, 0.20); cr.fill_preserve(); outline(cr)
    for x in (-w / 2 + 30, w / 2 - 50):
        cr.rectangle(x, 10, 22, 220); cr.set_source_rgb(0.50, 0.32, 0.18); cr.fill_preserve(); outline(cr, 5)


def p_plate(cr, p, t):
    cr.save(); cr.scale(1, 0.35); cr.arc(0, 0, 110, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); outline(cr, 5)
    cr.save(); cr.scale(1, 0.6); cr.arc(0, -50, 60, math.pi, 2 * math.pi); cr.restore()
    cr.set_source_rgb(0.75, 0.45, 0.25); cr.fill_preserve(); outline(cr, 5)


def p_steam(cr, p, t):
    cr.set_source_rgba(1, 1, 1, 0.8); cr.set_line_width(10)
    for k in (-40, 0, 40):
        yy = -(t * 60 % 40)
        cr.move_to(k, yy); cr.curve_to(k - 20, yy - 30, k + 20, yy - 50, k, yy - 80); cr.stroke()


def p_image(cr, p, t):
    """Raster PNG (transparent) from file, centered."""
    path = p["src"]
    if path not in IMG_CACHE:
        IMG_CACHE[path] = cairo.ImageSurface.create_from_png(path)
    im = IMG_CACHE[path]
    sc = p.get("w", im.get_width()) / im.get_width()
    cr.save(); cr.scale(sc, sc)
    cr.set_source_surface(im, -im.get_width() / 2, -im.get_height() / 2); cr.paint(); cr.restore()


IMG_CACHE = {}


def rr(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


PROPS = {"toad": p_toad, "potion": p_potion, "coins": p_coins, "coin": p_coin, "skull": p_skull,
         "bars": p_bars, "swan": p_swan, "rat": p_rat, "leech": p_leech, "cannon": p_cannon,
         "fire": p_fire, "bucket": p_bucket, "scroll": p_scroll, "card": p_card, "sign": p_sign,
         "bignum": p_bignum, "crowd": p_crowd, "arrow": p_arrow, "x": p_x, "check": p_check,
         "table": p_table, "plate": p_plate, "steam": p_steam, "image": p_image}


def draw_prop(cr, p, t, st):
    lt = t - st - p.get("delay", 0)
    if lt < 0:
        return
    anim = p.get("anim", "pop")
    sc = p.get("scale", 1.0); dx = dy = 0; rot = 0
    if anim in ("pop", "pop_float"):
        sc *= ease_back(lt / 0.28)
    if anim in ("float", "pop_float"):
        dy = math.sin(t * 3) * 12
    if anim == "drop":
        dy = -900 * (1 - ease_out(lt / 0.35))
    if anim == "slide":
        dx = 1000 * (1 - ease_out(lt / 0.3)) * (1 if p.get("x", 540) > 540 else -1)
    if anim == "spin":
        rot = lt * 4
    if anim == "pulse":
        sc *= 1 + 0.06 * math.sin(t * 9)
    if anim == "shake":
        dx = math.sin(t * 70) * 8
    if sc <= 0.001:
        return
    cr.save()
    cr.translate(p.get("x", 540) + dx, p.get("y", 1000) + dy)
    cr.rotate(rot + math.radians(p.get("rot", 0)))
    cr.scale(sc * (-1 if p.get("flip") else 1), sc)
    if p.get("glow"):
        g = cairo.RadialGradient(0, 0, 10, 0, 0, 220)
        g.add_color_stop_rgba(0, *col(p["glow"]), 0.55); g.add_color_stop_rgba(1, *col(p["glow"]), 0)
        cr.set_source(g); cr.arc(0, 0, 220, 0, 2 * math.pi); cr.fill()
    PROPS[p["type"]](cr, p, t)
    cr.restore()


# ------------------------------------------------------------------ scene
def draw_world(cr, sc, t):
    BACKGROUNDS.get(sc.get("bg", "room"), bg_room)(cr)
    items = [("a", a) for a in sc.get("actors", [])] + [("p", p) for p in sc.get("props", [])]
    items.sort(key=lambda it: it[1].get("z", 0))
    for kind, it in items:
        if kind == "a":
            if t - sc["start"] >= it.get("delay", 0):
                draw_stickman(cr, it, t)
        else:
            draw_prop(cr, it, t, sc["start"])


def camera(cr, sc, t):
    lt = t - sc["start"]
    fx = sc.get("fx", [])
    z = 1.0; dx = dy = 0
    focus = sc.get("focus", (540, 1100))
    if "punch" in fx:
        z *= 1 + 0.12 * (1 - ease_out(lt / 0.35))
    if "zoomin" in fx:
        z *= 1 + 0.10 * min(1, lt / max(0.1, sc["end"] - sc["start"]))
    if "facezoom" in fx:
        z *= 1 + 0.55 * ease_out(lt / 0.25)
    if "shake" in fx and lt < 0.45:
        k = (0.45 - lt) / 0.45
        dx = math.sin(lt * 80) * 22 * k; dy = math.cos(lt * 67) * 18 * k
    cr.translate(focus[0] + dx, focus[1] + dy); cr.scale(z, z); cr.translate(-focus[0], -focus[1])


def draw_title(cr, lines, t, t0):
    if not lines:
        return
    lt = t - t0
    pop = ease_back(lt / 0.25) if lt < 0.25 else 1.0
    y = 205
    sizes = [118, 118, 100]
    cr.save()
    cr.translate(540, y); cr.scale(pop, pop); cr.translate(-540, -y)
    for i, ln in enumerate(lines):
        draw_marked_line(cr, 540, y + i * 125, ln, sizes[min(i, 2)])
    cr.restore()


def caption_chunks(words, maxw=3):
    """words=[(w,s,e)] -> chunks of up to maxw words, break on punctuation."""
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or w[0][-1] in ".,!?;:":
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    return chunks


def draw_caption(cr, chunks, t, y=1010):
    for ch in chunks:
        s, e = ch[0][1], ch[-1][2]
        if s <= t < e + 0.05:
            size = 84
            words = [w[0].upper() for w in ch]
            widths = [text_path_width(cr, w, size) for w in words]
            sp = size * 0.28
            total = sum(widths) + sp * (len(words) - 1)
            if total > 980:
                size *= 980 / total; widths = [x * 980 / total for x in widths]; sp *= 980 / total; total = 980
            lt = t - s
            pop = 1 + 0.12 * (1 - ease_out(lt / 0.15))
            cr.save(); cr.translate(540, y); cr.scale(pop, pop); cr.translate(-540, -y)
            x = 540 - total / 2
            for (w, ws, we), txt, ww in zip(ch, words, widths):
                active = ws <= t
                c = YELLOW if (ws <= t < we + 0.02) else WHITE
                draw_word(cr, x, y, txt, size, c if active else (0.85, 0.85, 0.85))
                x += ww + sp
            cr.restore()
            return


def word_timings(lines):
    """lines=[{text,start,dur}] -> [(word,s,e)] spread by syllable-ish weight."""
    out = []
    for ln in lines:
        ws = ln["text"].replace("—", " ").split()
        weights = [max(2, len(w.strip(".,!?\"'"))) + (3 if w[-1] in ".,!?" else 0) for w in ws]
        tot = sum(weights)
        lead = 0.05; usable = ln["dur"] - 0.15
        t = ln["start"] + lead
        for w, wt in zip(ws, weights):
            d = usable * wt / tot
            out.append((w.strip('"'), t, t + d)); t += d
    return out


# ------------------------------------------------------------------ main render
def render(spec, out, preview=None):
    scenes = spec["scenes"]
    dur = spec.get("duration") or scenes[-1]["end"]
    words = word_timings(spec.get("lines", []))
    chunks = caption_chunks(words, spec.get("caption_words", 3))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)

    def scene_at(t):
        for i, s in enumerate(scenes):
            if s["start"] <= t < s["end"]:
                return i
        return len(scenes) - 1

    def frame(t):
        i = scene_at(t); sc = scenes[i]
        cr = cairo.Context(surf)
        cr.save(); camera(cr, sc, t); draw_world(cr, sc, t); cr.restore()
        lt = t - sc["start"]
        trans = sc.get("transition", "swipe" if i > 0 else None)
        if trans == "swipe" and lt < 0.18 and i > 0:  # old scene slides out
            k = ease_out(lt / 0.18)
            prev = scenes[i - 1]
            c2 = cairo.Context(tmp); c2.save(); camera(c2, prev, prev["end"] - 0.001); draw_world(c2, prev, t); c2.restore()
            cr.save(); cr.translate(-W * k, 0); cr.set_source_surface(tmp, 0, 0); cr.paint(); cr.restore()
            cr.save(); cr.rectangle(W * (1 - k), 0, W, H); cr.clip(); cr.restore()
        if trans == "flash" and lt < 0.12:
            cr.set_source_rgba(1, 1, 1, 1 - lt / 0.12); cr.paint()
        title = sc.get("title")
        if title is None:  # inherit
            for j in range(i, -1, -1):
                if scenes[j].get("title") is not None:
                    title = scenes[j]["title"]; tstart = scenes[j]["start"]; break
            else:
                title, tstart = [], 0
        else:
            tstart = sc["start"]
        draw_title(cr, title, t, tstart)
        if not sc.get("no_caption"):
            draw_caption(cr, chunks, t, sc.get("caption_y", 1010))
        return surf

    if preview:
        for t in preview:
            frame(t).write_to_png(f"{out}_{t:.2f}.png")
        return
    n = int(round(dur * FPS))
    silent = out + ".silent.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for k in range(n):
        s = frame(k / FPS); s.flush()
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
    # audio bed: music + sfx (whoosh on scene cuts, boom on 'boom' scenes)
    import audio
    wav = out + ".bed.wav"
    audio.make_bed(wav, dur, [s["start"] for s in scenes[1:]],
                   [s["start"] for s in scenes if "shake" in s.get("fx", [])],
                   spec.get("music", {}))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", out], check=True)
    os.remove(silent); os.remove(wav)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    sys.path.insert(0, HERE)
    pv = None
    if len(sys.argv) > 3 and sys.argv[3] == "--preview":
        pv = [float(x) for x in sys.argv[4].split(",")]
    render(spec, sys.argv[2], pv)
