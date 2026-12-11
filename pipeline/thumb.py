#!/usr/bin/env python3
"""Channel-style thumbnail (1080x1920): world frame from the spec, big 2-line title, red series badge.

Usage: python3 thumb.py spec.json scene_index t out.jpg "LINE ONE" "*YELLOW LINE*"
Keep this style unless the owner approves a change.
"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
import render as R

spec = json.load(open(sys.argv[1]))
sc = dict(spec["scenes"][int(sys.argv[2])]); t = float(sys.argv[3]); out = sys.argv[4]
lines = sys.argv[5:]
sc["fx"] = []
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, R.W, R.H)
cr = cairo.Context(surf)
cr.save(); cr.translate(540, 1150); cr.scale(1.12, 1.12); cr.translate(-540, -1150)
R.draw_world(cr, sc, t); cr.restore()
# darken top for title legibility
g = cairo.LinearGradient(0, 0, 0, 700)
g.add_color_stop_rgba(0, 0, 0, 0, 0.35); g.add_color_stop_rgba(1, 0, 0, 0, 0)
cr.set_source(g); cr.rectangle(0, 0, R.W, 700); cr.fill()
for i, ln in enumerate(lines):
    R.draw_marked_line(cr, 540, 300 + i * 165, ln, 150, max_w=1000)
# series badge
p = {"type": "sign", "text": "WORST JOBS IN HISTORY", "size": 70, "x": 540, "y": 1760, "anim": "none", "tilt": -3}
R.draw_prop(cr, p, 10, 0)
png = out + ".png"
surf.write_to_png(png)
os.system(f'ffmpeg -v error -y -i "{png}" -q:v 2 "{out}" && rm "{png}"')
