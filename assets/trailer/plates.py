#!/usr/bin/env python3
"""Draw the plaster plates of the trailer: what is carved (and into which liquid) and what is printed.
Run with Pillow installed: plates.py OUTDIR. 16 x 9 units, 100 px a unit carved, 200 px a unit printed."""
import math, sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; S = 4                       # carve supersampling
HN = '/System/Library/Fonts/HelveticaNeue.ttc'
def face(index, units, scale): return ImageFont.truetype(HN, int(units * scale), index=index)
BOLD, REG, MED = 1, 0, 10
class Plate:
    def __init__(p, n):
        p.n = n; p.cut = Image.new('RGB', (1600*S, 900*S)); p.d = ImageDraw.Draw(p.cut)
        p.ink = Image.new('L', (3200, 1800)); p.i = ImageDraw.Draw(p.ink)
    def px(p, x, z, k): return ((x + 8) * k, (z + 4.5) * k)
    def text(p, s, x, z, units, font=BOLD, anchor='mm', c=(255, 0, 0)):
        p.d.text(p.px(x, z, 100*S), s, font=face(font, units, 100*S), fill=c, anchor=anchor)
    def label(p, s, x, z, units, font=MED, anchor='mm', v=255):
        p.i.text(p.px(x, z, 200), s, font=face(font, units, 200), fill=v, anchor=anchor)
    def disc(p, x, z, r, c=(255, 0, 0)):
        p.d.ellipse([*p.px(x-r, z-r, 100*S), *p.px(x+r, z+r, 100*S)], fill=c)
    def box(p, x0, z0, x1, z1, r, c=(255, 0, 0)):
        p.d.rounded_rectangle([*p.px(x0, z0, 100*S), *p.px(x1, z1, 100*S)], r*100*S, fill=c)
    def save(p):
        p.cut.resize((1600, 900), Image.LANCZOS).save(f'{out}/cut{p.n}.ppm'); p.ink.save(f'{out}/ink{p.n}.pgm')
RUST = (255, 255, 0)
p = Plate(0); p.text('PaperFlow', 0, -0.2, 2.75); p.label('Live wallpapers for Mac', 0, 2.05, 0.46); p.save()
p = Plate(1); p.box(-4.6, -3.2, 4.6, 2.35, 0.34); p.box(-0.75, -3.4, 0.75, -2.92, 0.12, (0, 0, 0)); p.box(-5.6, 2.85, 5.6, 3.05, 0.1); p.save()
p = Plate(2); r = 2.45; q = r * math.sqrt(5.2/25.3)
p.disc(-2.9, -0.35, r, RUST); p.disc(3.0, -0.35, q)
p.label('25.3 MB', -2.9, 2.75, 0.62, BOLD); p.label('Rust', -2.9, 3.35, 0.4); p.label('5.2 MB', 3.0, 2.75, 0.62, BOLD); p.label('Blood', 3.0, 3.35, 0.4); p.save()
p = Plate(3); k = 10.4/18.6
p.box(-5.2, -1.75, -5.2 + 18.6*k, -0.75, 0.5, RUST); p.box(-5.2, 0.85, -5.2 + 13.9*k, 1.85, 0.5)
p.label('18.6% CPU', -5.1, -2.2, 0.56, BOLD, 'ls'); p.label('Rust', 5.1, -2.2, 0.4, MED, 'rs')
p.label('13.9% CPU', -5.1, 0.42, 0.56, BOLD, 'ls'); p.label('Blood', -5.2 + 13.9*k - 0.1, 0.42, 0.4, MED, 'rs')
p.label('of one core, average of 8 wallpapers', -5.1, 2.65, 0.3, REG, 'ls'); p.save()
p = Plate(4)
for i in range(131): p.disc(-5.75 + 0.47*(i % 12), 1.95 - 0.47*(i // 12), 0.165, RUST)
p.text('0', 3.6, -0.35, 5.6)
p.label('131 crates', -3.16, 2.85, 0.62, BOLD); p.label('Rust', -3.16, 3.45, 0.4); p.label('Blood', 3.6, 2.85, 0.4); p.save()
p = Plate(5)
# The app icon: its three waves (path from assets/logos/app-icon.svg, 1024 px) and the dot.
u = 4.6/1024; ox, oz = -2.3, -3.75
def bez(a, b, c, d, n=60):
    for j in range(n+1):
        t = j/n; m = 1-t; yield tuple(m**3*a[k]+3*m*m*t*b[k]+3*m*t*t*c[k]+t**3*d[k] for k in (0, 1))
for dy in (0, 169, 338):
    for seg in (((167,363),(284,363),(284,276),(401,276)), ((401,276),(518,276),(518,363),(638,363)), ((638,363),(755,363),(755,307),(858,307))):
        for x, y in bez(*seg): p.disc(ox + x*u, oz + (y+dy)*u, 26*u)
n = 5.0
def sup(r): return [p.px(ox + (512 + r*abs(math.cos(a))**(2/n)*math.copysign(1, math.cos(a)))*u, oz + (512 + r*abs(math.sin(a))**(2/n)*math.copysign(1, math.sin(a)))*u, 100*S) for a in [j*math.tau/720 for j in range(720)]]
rim = Image.new('L', p.cut.size); d = ImageDraw.Draw(rim); d.polygon(sup(512), fill=255); d.polygon(sup(490), fill=0)
p.cut.paste((255, 0, 0), mask=rim)
p.label('PaperFlow', 0, 1.75, 0.95, BOLD); p.label('Free and open source. Written in Blood.', 0, 2.6, 0.36); p.label('github.com/NOOB-3301/LiveWallpaper', 0, 3.15, 0.3, REG); p.save()
