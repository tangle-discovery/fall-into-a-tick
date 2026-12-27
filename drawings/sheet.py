"""The drawing board: an A3 sheet, three pens, one typeface. Writes the same strokes to SVG and to PDF.

Paper is in mm, x to the right, y down. A View puts model millimetres on the paper at a true scale. Every text is a template
('Ø{P.balance.pivot_diameter:.3f}') that is filled when it is drawn and kept beside the text in the SVG (data-t), so a test can
fill it again and compare. The sheet also checks itself: no text on a line, no text on a text, nothing off the paper.
"""
import base64, hashlib, io, math
from pathlib import Path
import numpy as np
import pymupdf
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "page/fonts/routed-gothic.ttf"           # Routed Gothic, the lettering of Leroy drafting sets, SIL Open Font License
_F = pymupdf.Font(fontfile=str(FONT))
W, H = 420.0, 297.0                                     # A3
THICK, MID, THIN = 0.50, 0.25, 0.13                    # visible edges; dimensions, axes, hidden edges; hatching and ghosts
INK = "#111111"
DASH = {"axis": [5, 1, .6, 1], "hidden": [1.6, .9], "ghost": [7, 1, .7, 1, .7, 1], "": None}
K = 0.5522847498
SMALL = 2.75; DIM = 3.3; HEAD = 4.4                    # lettering, mm of type size; capitals stand 0.72 of that


def width(s, size): return _F.text_length(s, size)


def rotp(p, a):
    c, s = math.cos(a), math.sin(a); return (c * p[0] - s * p[1], s * p[0] + c * p[1])


class Sheet:
    def __init__(self, data, n, part, title, scale, of=10):
        self.d, self.n, self.part, self.title, self.scale, self.of = data, n, part, title, scale, of
        self.items, self.texts, self.solid_lines, self.count = [], [], [], {}
        self.warn = []; self.issue = ""

    # ---------------------------------------------------------------- strokes
    def path(self, cmds, w=THICK, dash="", fill=None, stroke=True, watch=True, layer="line"):
        """cmds: [('M',x,y),('L',x,y),('C',x1,y1,x2,y2,x,y),('Z',)] on paper."""
        self.items.append(dict(k="path", c=cmds, w=w, dash=dash, fill=fill, stroke=stroke, layer=layer))
        if watch and stroke:
            last = start = None
            for c in cmds:
                if c[0] == "M": last = start = c[1:3]
                elif c[0] == "L": self.solid_lines.append((last, c[1:3], w, layer)); last = c[1:3]
                elif c[0] == "C":
                    a = last
                    for i in range(1, 9):
                        t = i / 8; q = tuple((1 - t) ** 3 * a[j] + 3 * (1 - t) ** 2 * t * c[1 + j] + 3 * (1 - t) * t * t * c[3 + j] + t ** 3 * c[5 + j] for j in (0, 1)); self.solid_lines.append((last, q, w, layer)); last = q
                elif c[0] == "Z" and last and start: self.solid_lines.append((last, start, w, layer)); last = start

    def line(self, a, b, w=MID, dash="", **k): self.path([("M", *a), ("L", *b)], w, dash, **k)

    def poly(self, pts, w=THICK, dash="", close=True, fill=None, stroke=True, **k):
        self.path([("M", *pts[0])] + [("L", *p) for p in pts[1:]] + ([("Z",)] if close else []), w, dash, fill, stroke, **k)

    def arc(self, c, r, a0, a1, w=THICK, dash="", **k):
        """Angles in paper sense, radians, y down."""
        n = max(1, int(math.ceil(abs(a1 - a0) / (math.pi / 2) - 1e-9))); d = (a1 - a0) / n; h = 4 / 3 * math.tan(d / 4) * r
        P = lambda a: (c[0] + r * math.cos(a), c[1] + r * math.sin(a)); cmds = [("M", *P(a0))]
        for i in range(n):
            u, v = a0 + i * d, a0 + (i + 1) * d; p, q = P(u), P(v)
            cmds.append(("C", p[0] - h * math.sin(u), p[1] + h * math.cos(u), q[0] + h * math.sin(v), q[1] - h * math.cos(v), *q))
        self.path(cmds, w, dash, **k)

    def circle(self, c, r, w=THICK, dash="", fill=None, stroke=True, **k):
        n = len(self.items); self.arc(c, r, 0, 2 * math.pi, w, dash, **k)
        self.items[n]["c"].append(("Z",)); self.items[n]["fill"] = fill; self.items[n]["stroke"] = stroke

    def arrow(self, tip, ang, size=2.4, half=.36):
        """Slim filled head, pointing along ang."""
        a = rotp((-size, half), ang); b = rotp((-size, -half), ang); self.poly([tip, (tip[0] + a[0], tip[1] + a[1]), (tip[0] + b[0], tip[1] + b[1])], fill=INK, stroke=False, watch=False)

    def hatch(self, poly, ang=45, gap=1.4, w=THIN):
        """poly: shapely polygon on paper."""
        if poly.is_empty: return
        x0, y0, x1, y1 = poly.bounds; c = ((x0 + x1) / 2, (y0 + y1) / 2); R = math.hypot(x1 - x0, y1 - y0) / 2 + gap; a = math.radians(-ang); u, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        off0 = c[0] * n[0] + c[1] * n[1]; k0 = math.floor((off0 - R) / gap); cmds = []
        for k in range(k0, int((off0 + R) / gap) + 2):
            o = k * gap - off0; p = (c[0] + n[0] * o, c[1] + n[1] * o); q = LineString([(p[0] - u[0] * R, p[1] - u[1] * R), (p[0] + u[0] * R, p[1] + u[1] * R)]).intersection(poly)
            for g in (q.geoms if hasattr(q, "geoms") else [q]):
                if g.geom_type == "LineString" and g.length > .05: (xa, ya), (xb, yb) = g.coords[0], g.coords[-1]; cmds += [("M", xa, ya), ("L", xb, yb)]
        if cmds: self.path(cmds, w, layer="hatch", watch=False)

    # ---------------------------------------------------------------- lettering
    def text(self, x, y, t, size=DIM, anchor="start", rot=0.0, clear=False, block=None, free=False):
        """rot in degrees, anticlockwise as read. clear: wipe the paper behind it first. free: may touch lines."""
        s = self.d.fill(t); w = width(s, size); dx = {"start": 0, "middle": -w / 2, "end": -w}[anchor]; a = -math.radians(rot)
        o = rotp((dx, 0), a); p = (x + o[0], y + o[1]); cap = .74 * size
        q = [(p[0] + v[0], p[1] + v[1]) for v in (rotp(c, a) for c in ((0, .06 * size), (w, .06 * size), (w, -cap), (0, -cap)))]
        if clear: self.poly([(p[0] + v[0], p[1] + v[1]) for v in (rotp(c, a) for c in ((-.5, .5), (w + .5, .5), (w + .5, -cap - .5), (-.5, -cap - .5)))], fill="#ffffff", stroke=False)
        self.items.append(dict(k="text", x=p[0], y=p[1], s=s, t=t, size=size, rot=rot)); self.texts.append((Polygon(q), s, block, free or ("soft" if clear or getattr(self, '_soft', 0) else False))); return w

    def rich(self, x, y, runs, anchor="start", rot=0.0, clear=False, free=False):
        """runs: [(template, size, dy)] or a stack [(upper, lower, size)] with 3 strings... laid side by side on one base line."""
        ws = []
        for r in runs: ws.append(max(width(self.d.fill(r["up"]), r["size"]), width(self.d.fill(r["lo"]), r["size"])) if "up" in r else width(self.d.fill(r["t"]), r["size"]))
        g = [r.get("gap", 0) for r in runs]; tot = sum(ws) + sum(g); dx = {"start": 0, "middle": -tot / 2, "end": -tot}[anchor]; a = -math.radians(rot); b = object()
        put = lambda t, size, ox, oy: self.text(*(lambda o: (x + o[0], y + o[1]))(rotp((ox, oy), a)), t, size, "start", rot, block=b, free=free)
        if clear: self.poly([(x + v[0], y + v[1]) for v in (rotp(c, a) for c in ((dx - .4, .5), (dx + tot + .4, .5), (dx + tot + .4, -2.9), (dx - .4, -2.9)))], fill="#ffffff", stroke=False)
        self._soft = clear
        for r, w, gg in zip(runs, ws, g):
            dx += gg
            if "up" in r: put(r["up"], r["size"], dx, -1.75); put(r["lo"], r["size"], dx, .55)
            else: put(r["t"], r["size"], dx, r.get("dy", 0))
            dx += w
        self._soft = False; return tot

    def wrap(self, t, size, w):
        """Words into lines; the template stays whole."""
        out, cur = [], ""
        for q in self.d.fill(t).split(" "):
            if cur and width(cur + " " + q, size) > w: out.append(cur); cur = q
            else: cur = (cur + " " + q) if cur else q
        return out + [cur]

    def para(self, x, y, w, t, size=SMALL, lead=1.32, hang=0.0):
        """One paragraph. Returns the y under it."""
        L = self.wrap(t, size, w - hang); self.items.append(dict(k="para", x=x + hang, y=y, lines=L, t=t, size=size, lead=lead * size))
        for i, l in enumerate(L):
            yy = y + i * lead * size; self.texts.append((box(x + hang, yy - .74 * size, x + hang + width(l, size), yy + .06 * size), l, "para" + str(id(L)), False))
        return y + len(L) * lead * size

    def notes(self, x, y, w, head, items, size=SMALL, numbered=True):
        self.text(x, y, head, 3.3); y += 1.4; self.line((x, y), (x + w, y), THIN, watch=False); y += size * 1.35
        for i, t in enumerate(items, 1):
            if numbered: self.text(x, y, str(i), size)
            y = self.para(x, y, w, t, size, hang=4.2 if numbered else 0) + .8
        return y + 2.2

    def table(self, x, y, cols, rows, size=SMALL, lead=4.1, head=True, rule=True):
        """cols: [(title, width, anchor)]."""
        X = x
        def row(cells, yy):
            X = x
            for (t, w, a), c in zip(cols, cells):
                if c: self.text(X + {"start": .6, "middle": w / 2, "end": w - .8}[a], yy, c, size, a)
                X += w
        tw = sum(c[1] for c in cols)
        if head: row([c[0] for c in cols], y); self.line((x, y + 1.2), (x + tw, y + 1.2), MID, watch=False); y += lead + .5
        for r in rows: row(r, y); y += lead
        if rule: self.line((x, y - lead + 1.3), (x + tw, y - lead + 1.3), THIN, watch=False)
        return y + 1

    # ---------------------------------------------------------------- signs
    def dim_runs(self, t, src="", lim="", size=DIM, digits=3, tsrc=True, deg=False, extra=""):
        """A dimension: number, letter of its source, tolerance, letter of the tolerance's source.
        src: a letter, a row of movement.yaml, or '1981:roller/hole|A', the factory sheet of 1981 with the letter to use when it prints something else ('*2' after the name: the sheet prints twice this)."""
        R = [dict(t=t, size=size)]
        if src.startswith("1981:"):
            k, other = src[5:].split("|"); k, _, f = k.partition("*"); e = t[t.index("{") + 1:t.rindex("}")]; e = f"{f or 1}*({e[:e.rfind(':')]})"; other = f"'{other}'" if len(other) == 1 else f"s('{other}')"; q = "{said('%s', %s, %s)}" % (k, e, other)
            R.append(dict(t=q, size=1.9, dy=-1.25, gap=.25)); self.tally(self.d.fill(q)); src = ""
        if src: R.append(dict(t=src if len(src) == 1 else "{s('%s')}" % src, size=1.9, dy=-1.25, gap=.25)); self.tally(src)
        if lim:
            u = "°" if deg else ""; lo, up = self.d.lo(lim), self.d.up(lim)
            if abs(lo + up) < 1e-12: R.append(dict(t="±{up('%s'):.%df}%s" % (lim, digits, u), size=size * .86, gap=1.0))
            else: z = lambda f, v: "{%s('%s'):+.%df}%s" % (f, lim, digits, u) if abs(v) > 1e-12 else "0"; R.append(dict(up=z("up", up), lo=z("lo", lo), size=2.15, gap=.9))
            if tsrc: R.append(dict(t="{src('%s')}" % lim, size=1.9, dy=-1.25, gap=.25)); self.tally(self.d.src(lim))
        if extra: R.append(dict(t=extra, size=size, gap=1.2))
        return R

    def tally(self, src):
        l = src if len(src) == 1 else self.d.s(src); self.count[l] = self.count.get(l, 0) + 1

    def leader(self, tip, to, runs, side=None, dot=False, clear=False, under=None):
        """Arrow at tip, knee at `to`, then a shelf under the words, away from the tip."""
        tot = sum((max(width(self.d.fill(r["up"]), r["size"]), width(self.d.fill(r["lo"]), r["size"])) if "up" in r else width(self.d.fill(r["t"]), r["size"])) + r.get("gap", 0) for r in runs)
        if under: tot = max(tot, max(width(self.d.fill(u), SMALL) for u in under))
        side = side or (1 if to[0] >= tip[0] else -1); end = (to[0] + side * (tot + 1.6), to[1])
        a = math.atan2(tip[1] - to[1], tip[0] - to[0])
        self.path([("M", *tip), ("L", *to), ("L", *end)], MID, layer="dim")
        if dot: self.circle(tip, .45, MID, fill=INK)
        else: self.arrow(tip, a)
        x = to[0] + .8 if side > 0 else end[0] + .8
        self.rich(x, to[1] - .9, runs, clear=clear)
        for i, u in enumerate(under or []): self.text(x, to[1] + 3.1 + i * 3.6, u, SMALL)
        return end

    def frame(self, x, y, cells, h=5.2):
        """Geometrical tolerance frame, top left at x, y. First cell the name of the sign, then templates."""
        X = x
        for i, c in enumerate(cells):
            w = 5.6 if i == 0 else width(self.d.fill(c), 3.0) + 2.6; w = max(w, 5.0); self.poly([(X, y), (X + w, y), (X + w, y + h), (X, y + h)], MID, watch=False)
            if i == 0: self.sign(c, X + w / 2, y + h / 2)
            else: self.text(X + w / 2, y + h / 2 + 1.1, c, 3.0, "middle")
            X += w
        self.solid_lines += [((x, y), (X, y), MID, "dim"), ((x, y + h), (X, y + h), MID, "dim")]
        return X

    def sign(self, n, x, y, r=1.45):
        L = lambda a, b: self.line((x + a[0], y + a[1]), (x + b[0], y + b[1]), MID, watch=False)
        if n == "position": self.circle((x, y), r * .62, MID, watch=False); L((-r, 0), (r, 0)); L((0, -r), (0, r))
        elif n == "runout": L((-r * .8, r), (r * .75, -r * .8)); self.arrow((x + r * .95, y - r), math.atan2(-1.8, 1.55), 1.5, .38)
        elif n == "total runout":
            for k in (-.8, .8): L((-r * .8 + k, r), (r * .6 + k, -r * .7)); self.arrow((x + r * .8 + k, y - r), math.atan2(-1.7, 1.4), 1.3, .33)
            L((-r * .8 - .8, r), (-r * .8 + .8, r))
        elif n == "flat": self.poly([(x - r * 1.2, y + r * .55), (x + r * .6, y + r * .55), (x + r * 1.2, y - r * .55), (x - r * .6, y - r * .55)], MID, watch=False)
        elif n == "parallel": [L((-r * .8 + k, r), (r * .1 + k, -r)) for k in (0, r * .75)]
        elif n == "square": L((-r, r * .8), (r, r * .8)); L((0, r * .8), (0, -r))
        elif n == "coaxial": self.circle((x, y), r, MID, watch=False); self.circle((x, y), r * .55, MID, watch=False)
        elif n == "symmetry": L((-r * .6, -r * .6), (r * .6, -r * .6)); L((-r, 0), (r, 0)); L((-r * .6, r * .6), (r * .6, r * .6))
        elif n == "profile": self.arc((x, y + r * .6), r, math.pi, 2 * math.pi, MID, watch=False)
        elif n == "surface": self.arc((x, y + r * .6), r, math.pi, 2 * math.pi, MID, watch=False); L((-r, r * .6), (r, r * .6))
        elif n == "round": self.circle((x, y), r * .8, MID, watch=False)

    def datum(self, tip, ang, letter, reach=6.0):
        """Filled triangle standing on the feature, box with the letter. ang: from the feature outward, paper sense."""
        u = (math.cos(ang), math.sin(ang)); n = (-u[1], u[0]); b = 2.1; q = (tip[0] + u[0] * b, tip[1] + u[1] * b)
        self.poly([(tip[0] + n[0] * 1.2, tip[1] + n[1] * 1.2), (tip[0] - n[0] * 1.2, tip[1] - n[1] * 1.2), q], fill=INK, w=MID, watch=False); e = (tip[0] + u[0] * reach, tip[1] + u[1] * reach); self.line(q, e, MID, layer="dim")
        c = (e[0] + u[0] * 2.4, e[1] + u[1] * 2.4); self.poly([(c[0] - 2.4, c[1] - 2.4), (c[0] + 2.4, c[1] - 2.4), (c[0] + 2.4, c[1] + 2.4), (c[0] - 2.4, c[1] + 2.4)], MID, watch=False); self.text(c[0], c[1] + 1.2, letter, 3.3, "middle")

    def rough(self, tip, t, ang=0.0, src="", flip=False, lead=None):
        """Surface sign standing on the face at tip. ang turns it (degrees, anticlockwise as read). lead: put it out there with an arrow to the face."""
        if lead: self.path([("M", *tip), ("L", *lead)], MID, layer="dim"); self.arrow(tip, math.atan2(tip[1] - lead[1], tip[0] - lead[0])); tip = lead
        a = -math.radians(ang); m = -1 if flip else 1; Q = lambda p: (lambda o: (tip[0] + o[0], tip[1] + o[1]))(rotp((p[0] * m, p[1]), a)); h = 2.5
        w = sum(width(self.d.fill(q), z) for q, z in ((t, 2.6), (src and "A", 1.9))) + 1.2
        self.path([("M", *Q((-h * .577, -h))), ("L", *Q((0, 0))), ("L", *Q((2 * h * .577, -2 * h))), ("L", *Q((2 * h * .577 + w, -2 * h)))], MID, watch=False); self.path([("M", *Q((-h * .577, -h))), ("L", *Q((h * .577, -h)))], MID, watch=False)
        o = Q((2 * h * .577 + .6, -h * 2 + 3.0)) if not flip else Q((2 * h * .577 + w - .2, -h * 2 + 3.0)); R = [dict(t=t, size=2.6)] + ([dict(t=src, size=1.9, dy=-1.0, gap=.2)] if src else [])
        self.rich(*o, R, rot=ang)

    # ---------------------------------------------------------------- the frame of the sheet
    def border(self):
        L, T, R, B = 20, 10, W - 10, H - 10; self.poly([(L, T), (R, T), (R, B), (L, B)], THICK, watch=False)
        for a, b in (((W / 2, 5), (W / 2, T)), ((W / 2, B), (W / 2, H - 5)), ((5, H / 2), (L, H / 2)), ((R, H / 2), (W - 5, H / 2))): self.line(a, b, MID, watch=False)
        for i in range(8):
            x = L + (R - L) * (i + .5) / 8
            for y in (T - 1.6, B + 3.9): self.text(x + (4 if abs(x - W / 2) < 2 else 0), y, str(i + 1), 2.6, "middle")
            if i: xx = L + (R - L) * i / 8; [self.line((xx, u), (xx, v), THIN, watch=False) for u, v in ((T - 3, T), (B, B + 3))]
        for i in range(6):
            y = T + (B - T) * (i + .5) / 6
            for x in (L - 2.6, R + 2.8): self.text(x, y + 1, "ABCDEF"[i], 2.6, "middle")
            if i: yy = T + (B - T) * i / 6; [self.line((u, yy), (v, yy), THIN, watch=False) for u, v in ((L - 3, L), (R, R + 3))]

    def title_block(self, rows, date, issue):
        """180 wide as ISO 7200 asks, bottom right."""
        x1, y1 = W - 10, H - 10; x0, y0 = x1 - 180, y1 - 46; ln = lambda a, b, w=MID: self.line(a, b, w, watch=False); self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THICK, watch=False)
        cap = lambda x, y, t: self.text(x + 1.2, y + 3.0, t, 2.05)
        xa = x0 + 104
        for i, (k, v) in enumerate(rows): y = y0 + i * 7.667; cap(x0, y, k); self.text(x0 + 1.2, y + 6.5, v, min(2.85, 2.85 * 101 / max(1, width(self.d.fill(v), 2.85)))); i and ln((x0, y), (xa, y), THIN)
        ln((xa, y0), (xa, y1)); cap(xa, y0, "Part"); self.text(xa + 1.2, y0 + 8.4, self.title, min(4.9, 4.9 * 73 / width(self.title, 4.9))); self.text(xa + 1.2, y0 + 13.3, self.part, 3.1); y = y0 + 15.3; ln((xa, y), (x1, y))
        cap(xa, y, "Open 16 1/2 ligne movement, after ETA/Unitas 6497-1."); self.text(xa + 1.2, y + 6.2, "Own reconstruction. Not a drawing by ETA.", 2.5); y += 7.7; ln((xa, y), (x1, y))
        c = self.count; cells = [("Scale", self.scale, 27), ("Units", "mm, degrees", 21), ("Projection", None, 28)]; x = xa
        for k, v, w in cells:
            cap(x, y, k)
            if v: self.text(x + 1.2, y + 7.6, v, 3.1)
            x += w
            if x < x1 - 1: ln((x, y), (x, y + 10.2))
        px, py = x1 - 21, y + 6.4                                                       # first angle: the frustum, and its end seen on the far side
        self.poly([(px, py - 1.35), (px + 6.6, py - 2.5), (px + 6.6, py + 2.5), (px, py + 1.35)], MID, watch=False); self.circle((px + 13, py), 2.5, MID, watch=False); self.circle((px + 13, py), 1.35, MID, watch=False)
        self.line((px - 1.2, py), (px + 7.8, py), THIN, "axis", watch=False); self.line((px + 9.6, py), (px + 16.4, py), THIN, "axis", watch=False); self.line((px + 13, py - 3.4), (px + 13, py + 3.4), THIN, "axis", watch=False)
        y += 10.2; ln((xa, y), (x1, y)); x = xa
        for k, v, w in (("Drawn", date, 27), ("Issue", issue, 21), ("Sheet", f"{self.n} / {self.of}", 28)): cap(x, y, k); self.text(x + 1.2, y + 7.6, v, 3.1 if k != "Sheet" else 4.2); x += w; (x < x1 - 1) and ln((x, y), (x, y1))
        n = sum(c.values()) or 1                                                         # the key to the small letters, left of the title block
        self.text(x0 - 2.5, y1 - 1.6, "P published {0}   M measured {1}   C computed {2}   A assumed {3}".format(*(c.get(l, 0) for l in "PMCA")), 2.6, "end")
        self.text(x0 - 2.5, y1 - 5.4, "The small letter after a number says where it comes from:", 2.6, "end")

    # ---------------------------------------------------------------- does it read?
    def check(self):
        out = []; T = [t for t in self.texts if t[1].strip()]; geo = [t[0].buffer(-.12) for t in T]
        tree = STRtree(geo)
        for i, g in enumerate(geo):
            for j in tree.query(g):
                if j > i and g.intersects(geo[j]) and not (T[i][2] is not None and T[i][2] is T[j][2]) and g.intersection(geo[j]).area > .05: out.append(f"text on text: '{T[i][1]}' and '{T[j][1]}'")
            x0, y0, x1, y1 = g.bounds
            if x0 < 5 or y0 < 3 or x1 > W - 5 or y1 > H - 3: out.append(f"off the paper: '{T[i][1]}'")
        hit = {}
        for a, b, w, l in self.solid_lines:
            if a is None or math.dist(a, b) < 1e-6: continue
            q = LineString([a, b])
            for j in tree.query(q):
                if not (T[j][3] is True or T[j][3] == 'soft' and l in ('axis', 'ghost', 'hatch')) and q.intersects(geo[j]) and q.intersection(geo[j]).length > .15: hit[j] = l
        out += [f"line ({l}) through text: '{T[j][1]}' at {T[j][0].centroid.x:.0f}, {T[j][0].centroid.y:.0f}" for j, l in hit.items()]
        return out

    # ---------------------------------------------------------------- files
    def body(self):
        f = lambda v: f"{v:.3f}".rstrip("0").rstrip("."); esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"); o = []
        for q in self.items:
            if q["k"] == "path":
                d = "".join(c[0] + " ".join(f(v) for v in c[1:]) for c in q["c"]); a = ' style="stroke:none"' if not q["stroke"] else f' stroke-width="{q["w"]}"'
                if DASH.get(q["dash"]) and q["stroke"]: a += ' stroke-dasharray="' + " ".join(str(v) for v in DASH[q["dash"]]) + '"'
                o.append(f'<path d="{d}" fill="{q["fill"] or "none"}"{a}/>')
            elif q["k"] == "text":
                r = f' transform="rotate({f(-q["rot"])} {f(q["x"])} {f(q["y"])})"' if q["rot"] else ""; t = f' data-t="{esc(q["t"])}"' if "{" in q["t"] else ""
                o.append(f'<text x="{f(q["x"])}" y="{f(q["y"])}" font-size="{f(q["size"])}"{r}{t}>{esc(q["s"])}</text>')
            else:
                t = f' data-t="{esc(q["t"])}"' if "{" in q["t"] else ""
                o.append(f'<text x="{f(q["x"])}" y="{f(q["y"])}" font-size="{f(q["size"])}"{t}>' + "".join(f'<tspan x="{f(q["x"])}"' + (f' dy="{f(q["lead"])}"' if i else "") + f'>{esc(l)}{" " if i < len(q["lines"]) - 1 else ""}</tspan>' for i, l in enumerate(q["lines"])) + "</text>")
        return "\n".join(o)

    def svg(self):
        from fontTools import subset, ttLib
        chars = "".join(sorted({c for q in self.items for c in (q.get("s") or "".join(q.get("lines", [])) or "")})) + " "
        ft = ttLib.TTFont(str(FONT), recalcTimestamp=False); op = subset.Options(); op.hinting = False; s = subset.Subsetter(op); s.populate(text=chars); s.subset(ft); b = io.BytesIO(); ft.save(b); f64 = base64.b64encode(b.getvalue()).decode()
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:g}mm" height="{H:g}mm" viewBox="0 0 {W:g} {H:g}">\n<title>{self.title}, sheet {self.n} of {self.of}, scale {self.scale}</title>\n'
                f'<style>@font-face{{font-family:"Routed Gothic";src:url(data:font/ttf;base64,{f64})}}text{{font-family:"Routed Gothic",sans-serif;fill:{INK};white-space:pre}}path{{stroke:{INK};stroke-linecap:round;stroke-linejoin:round}}</style>\n'
                f'<rect width="{W:g}" height="{H:g}" fill="#fff"/>\n{self.body()}\n</svg>\n')

    def pdf(self, path):
        k = 72 / 25.4; doc = pymupdf.open(); pg = doc.new_page(width=W * k, height=H * k); pg.insert_font(fontname="RG", fontfile=str(FONT)); P = lambda x, y: pymupdf.Point(x * k, y * k); ink = (.067,) * 3; o = []
        num = lambda v: f"{v:.3f}".rstrip("0").rstrip(".")
        o.append("q 1 J 1 j 0.067 G 0.067 g")
        flush = lambda: None
        for q in self.items:                                                              # straight into the page's own language: smaller, and curves stay curves
            if q["k"] == "path":
                fill = q["fill"]; o.append(f'{q["w"]*k:.3f} w ' + ("[" + " ".join(num(v * k) for v in DASH[q["dash"]]) + "] 0 d" if DASH.get(q["dash"]) else "[] 0 d")); last = None
                if fill: o.append(f"{int(fill[1:3], 16) / 255:.3f} g")
                for c in q["c"]:
                    v = [num(u * k) if i % 2 == 0 else num((H - u) * k) for i, u in enumerate(c[1:])]; o.append(" ".join(v) + {"M": " m", "L": " l", "C": " c", "Z": "h"}[c[0]])
                o.append({(True, True): "B", (True, False): "f", (False, True): "S", (False, False): "n"}[(bool(fill), q["stroke"])])
            else:
                L = [(q["x"], q["y"], q["s"])] if q["k"] == "text" else [(q["x"], q["y"] + i * q["lead"], l) for i, l in enumerate(q["lines"])]
                for x, y, s in L:
                    a = math.radians(q.get("rot", 0)); c, n = math.cos(a), math.sin(a); g = "".join(f"{_F.has_glyph(ord(ch)):04x}" for ch in s)
                    o.append(f'BT 0.067 g /RG {q["size"]*k:.3f} Tf {c:.5f} {n:.5f} {-n:.5f} {c:.5f} {num(x*k)} {num((H-y)*k)} Tm <{g}> Tj ET')
        o.append("Q"); xref = doc.get_new_xref(); doc.update_object(xref, "<<>>"); doc.update_stream(xref, "\n".join(o).encode()); pg.set_contents(xref)
        doc.set_metadata({"title": f"{self.title}, sheet {self.n} of {self.of}", "creator": "drawings/draw.py", "producer": "", "creationDate": "", "modDate": "", "author": "", "subject": self.scale, "keywords": self.issue})
        try: doc.subset_fonts()
        except Exception: pass
        doc.save(path, garbage=4, deflate=True, no_new_id=True); doc.close()


class View:
    """Model millimetres on paper: at = where the model's `o` stands, k = scale, turn = degrees anticlockwise."""
    def __init__(self, sh, at, k, o=(0, 0), turn=0.0, mirror=False):
        self.s, self.at, self.k, self.o, self.a, self.m = sh, at, k, o, math.radians(turn), -1 if mirror else 1

    def p(self, q):
        x, y = self.m * (q[0] - self.o[0]), q[1] - self.o[1]; c, s = math.cos(self.a), math.sin(self.a); return (self.at[0] + self.k * (c * x - s * y), self.at[1] - self.k * (s * x + c * y))

    def dirn(self, v):
        """A model direction as a paper angle."""
        a, b = self.p(self.o), self.p((self.o[0] + v[0], self.o[1] + v[1])); return math.atan2(b[1] - a[1], b[0] - a[0])

    def poly(self, pts, w=THICK, dash="", close=True, clip=None, **k):
        q = [self.p(p) for p in pts]
        if clip is None: self.s.poly(q, w, dash, close, **k); return
        g = LineString(q + ([q[0]] if close else [])).intersection(clip)
        for l in (g.geoms if hasattr(g, "geoms") else [g]):
            if l.geom_type == "LineString" and l.length > .02: self.s.poly(list(l.coords), w, dash, False, **k)

    def smooth(self, pts, w=THICK, clip=None, corner=22.0, close=True, dash="", **k):
        """A curve given by close points, drawn as a curve: cubic pieces through every point, corners kept."""
        q = np.array([self.p(p) for p in pts], float)
        if close and np.hypot(*(q[0] - q[-1])) < 1e-9: q = q[:-1]
        n = len(q); g = lambda i: q[i % n] if close else q[min(max(i, 0), n - 1)]; m = []
        for i in range(n):
            a, b = g(i) - g(i - 1), g(i + 1) - g(i); la, lb = np.hypot(*a), np.hypot(*b)
            if la < 1e-9 or lb < 1e-9: m.append((b / max(lb, 1e-9),) * 2 if lb > la else (a / max(la, 1e-9),) * 2); continue
            t = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))); u = a / la * lb + b / lb * la; u = u / max(np.hypot(*u), 1e-12); m.append((a / la, b / lb) if t > corner or max(la, lb) > 12 * min(la, lb) else (u, u))
        segs = []
        for i in range(n if close else n - 1): a, b = g(i), g(i + 1); L = np.hypot(*(b - a)) / 3; segs.append((a, a + m[i][1] * L, b - m[(i + 1) % n][0] * L, b))
        if clip is None: self.s.path([("M", *segs[0][0])] + [("C", *s[1], *s[2], *s[3]) for s in segs] + ([("Z",)] if close else []), w, dash, **k); return
        run = []
        for s in segs:
            inn = [clip.contains(Point(*x)) for x in (s[0], s[3])]
            if all(inn): run = run or [("M", *s[0])]; run.append(("C", *s[1], *s[2], *s[3])); continue
            if any(inn):
                f = np.array([(1 - u) ** 3 * s[0] + 3 * (1 - u) ** 2 * u * s[1] + 3 * (1 - u) * u * u * s[2] + u ** 3 * s[3] for u in np.linspace(0, 1, 13)]); l = LineString(f).intersection(clip)
                if l.geom_type == "LineString" and not l.is_empty:
                    c = list(l.coords)
                    if inn[0]: run = run or [("M", *s[0])]; run += [("L", *x) for x in c[1:]]; self.s.path(run, w, dash, **k); run = []
                    else: run = [("M", *c[0])] + [("L", *x) for x in c[1:]]
            elif run: self.s.path(run, w, dash, **k); run = []
        if run: self.s.path(run, w, dash, **k)

    def shape(self, ps, ang=45, gap=1.4, w=THICK, clip=None, fill=None):
        """Section: outline and hatching of model polygons."""
        for g in ps if isinstance(ps, (list, tuple)) else [ps]:
            q = Polygon([self.p(c) for c in g.exterior.coords], [[self.p(c) for c in r.coords] for r in g.interiors])
            if clip is not None: q = q.buffer(0).intersection(clip)
            for h in (q.geoms if hasattr(q, "geoms") else [q]):
                if h.is_empty or h.geom_type != "Polygon": continue
                if fill: self.s.path([c for r in (h.exterior, *h.interiors) for c in [("M", *r.coords[0])] + [("L", *u) for u in r.coords[1:-1]] + [("Z",)]], w, fill=fill, stroke=False, watch=False)
                if ang is not None: self.s.hatch(h, ang, gap)
                for r in (h.exterior, *h.interiors):
                    if clip is None: self.s.poly(list(r.coords)[:-1], w)
                    else:
                        e = LineString(r.coords).difference(clip.exterior.buffer(.02))
                        for l in (e.geoms if hasattr(e, "geoms") else [e]):
                            if l.length > .02: self.s.poly(list(l.coords), w, close=False)

    def circle(self, c, r, w=THICK, dash="", **k): self.s.circle(self.p(c), r * self.k, w, dash, **k)

    def arc(self, c, r, a0, a1, w=THICK, dash="", **k):
        """a0 to a1 in model degrees, anticlockwise."""
        n = max(6, int(abs(a1 - a0) / 6)); q = [self.p((c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]
        self.s.poly(q, w, dash, False, **k)

    def axis(self, a, b, w=THIN): self.s.line(self.p(a), self.p(b), w, "axis", layer="axis")

    def cross(self, c, r, w=THIN): self.axis((c[0] - r, c[1]), (c[0] + r, c[1]), w); self.axis((c[0], c[1] - r), (c[0], c[1] + r), w)

    def dim(self, p, q, at, runs, way=None, t=None, clear=False, under=None):
        """Between two model points. way 'x', 'y' or None (along them). at: how far the line stands from p on paper, + is right of the way p to q... for 'x' + is up, for 'y' + is right.
        t: where the words go along the line when they do not fit: 1 past q, -1 before p."""
        S = self.s; a, b = self.p(p), self.p(q)
        if way == "x": u, n = (1, 0), (0, -1)
        elif way == "y": u, n = (0, -1), (1, 0)
        else: L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (u[1], -u[0])
        if (b[0] - a[0]) * u[0] + (b[1] - a[1]) * u[1] < 0: a, b = b, a; t = -t if t else t
        lev = a[0] * n[0] + a[1] * n[1] + at if way != "y" and way != "x" else (max if at > 0 else min)(a[0] * n[0] + a[1] * n[1], b[0] * n[0] + b[1] * n[1]) + at
        A, B = ((lambda z: (z[0] + n[0] * (lev - z[0] * n[0] - z[1] * n[1]), z[1] + n[1] * (lev - z[0] * n[0] - z[1] * n[1])))(z) for z in (a, b))
        for z, Z in ((a, A), (b, B)):
            d = math.dist(z, Z)
            if d > 1.2: g = ((Z[0] - z[0]) / d, (Z[1] - z[1]) / d); S.line((z[0] + g[0] * .7, z[1] + g[1] * .7), (Z[0] + g[0] * 1.3, Z[1] + g[1] * 1.3), THIN, layer="ext")
        L = math.dist(A, B); ang = math.atan2(u[1], u[0]); tot = sum((max(width(S.d.fill(r["up"]), r["size"]), width(S.d.fill(r["lo"]), r["size"])) if "up" in r else width(S.d.fill(r["t"]), r["size"])) + r.get("gap", 0) for r in runs)
        rd = -math.degrees(ang); rd = (rd + 90.001) % 180 - 90.001; r_ = -math.radians(rd); un = rotp((0, -1), r_); rt = rotp((1, 0), r_)
        fits = L > tot + 1.5 and t is None; tight = L < 6.5
        if tight: S.arrow(A, ang); S.arrow(B, ang + math.pi); ex = 4.2
        else: S.arrow(A, ang + math.pi); S.arrow(B, ang); ex = 0
        s0, s1 = -ex, L + ex
        if not fits:
            t = t or 1; base = (L + max(ex, 1.2) + .8) if t > 0 else (-max(ex, 1.2) - .8)
            if t > 0: s1 = base + tot + .6
            else: s0 = base - tot - .6
            m = base + (tot / 2 if t > 0 else -tot / 2)
        else: m = L / 2
        S.line((A[0] + u[0] * s0, A[1] + u[1] * s0), (A[0] + u[0] * s1, A[1] + u[1] * s1), MID, layer="dim")
        c = (A[0] + u[0] * m + un[0] * .9, A[1] + u[1] * m + un[1] * .9); S.rich(*c, runs, "middle", rd, clear)
        for i, x in enumerate(under or []): S.text(A[0] + u[0] * m - un[0] * (3.2 + 3.5 * i), A[1] + u[1] * m - un[1] * (3.2 + 3.5 * i), x, SMALL, "middle", rd)

    def angle(self, c, r, a0, a1, runs, at=None, ext=None, side=None, pos=None, clear=False):
        """Arc of paper radius r round model point c from model angle a0 to a1 (deg). ext: (r0) draws the two legs from paper radius r0 to r."""
        S = self.s; o = self.p(c); A = lambda a: self.dirn((math.cos(math.radians(a)), math.sin(math.radians(a)))); u, v = A(a0), A(a1); d = (v - u + math.pi) % (2 * math.pi) - math.pi; d -= math.copysign(2 * math.pi, d) if abs(a1 - a0) > 180 else 0; Q = lambda a, R: (o[0] + R * math.cos(a), o[1] + R * math.sin(a))
        if ext is not None:
            for a in (u, v): S.line(Q(a, ext), Q(a, r + 1.5), THIN, layer="ext")
        sg = 1 if d > 0 else -1; big = abs(d) * r > 6.5
        if big: S.arc(o, r, u, u + d, MID, layer="dim"); S.arrow(Q(u, r), u - sg * math.pi / 2 + sg * 1.2 / r); S.arrow(Q(v, r), v + sg * math.pi / 2 - sg * 1.2 / r)
        else: e = 4.5 / r; S.arc(o, r, u - sg * e, u + d + sg * e, MID, layer="dim"); S.arrow(Q(u, r), u + sg * math.pi / 2 - sg * 1.2 / r); S.arrow(Q(v, r), v - sg * math.pi / 2 + sg * 1.2 / r)
        if pos: S.rich(*pos, runs, side or "start", clear=clear); return
        m = u + d / 2 if at is None else A(at); R = r + (2.2 if abs(math.sin(m)) > .5 else 1.6); q = Q(m, R); an = side or ("start" if math.cos(m) > .35 else "end" if math.cos(m) < -.35 else "middle"); S.rich(q[0], q[1] + (2.4 * max(0, math.sin(m)) + (1.2 if abs(math.sin(m)) < .5 else 0)), runs, an, clear=clear)
